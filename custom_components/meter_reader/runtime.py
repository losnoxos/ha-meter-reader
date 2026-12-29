"""Only the meter initiates captures. Viewing either image is passive."""

import asyncio
import logging
from datetime import timedelta
from time import perf_counter

from homeassistant.components import camera
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import (
    async_call_later,
    async_track_time_change,
)
from homeassistant.util import dt as dt_util

from .calibration import Calibration
from .const import AUTO, CAMERA, MAX_BYTES, MINUTES, PROFILE, TTL
from .profiles import Reading, analyze
from .water import Water, cycle_stats

_LOGGER = logging.getLogger(__name__)


def evaluate(raw, profile, calibration=None):
    start = perf_counter()
    result = analyze(raw, profile, calibration=calibration)
    return result, round(1000 * (perf_counter() - start), 1)


def check_change(litres, previous, seconds, pending):
    """Check plausibility and require confirmation for a changed whole-litre reading."""
    if previous is not None:
        if litres < previous:
            return "decrease"
        if litres - previous > 2 + max(seconds, 0) * 100 / 60:
            return "jump"
    if litres != previous and litres != pending:
        return "unconfirmed"
    return "candidate"


class Meter:
    def __init__(self, hass, entry):
        self.hass = hass
        self.entry = entry
        self.water = Water(hass, entry)
        self.wizard = Calibration(self)
        self.listeners = set()
        self.status = "idle" if entry.data.get("calibration") else "needs_calibration"
        self.last_success = self.image_time = self.duration = None
        self.raw = self.overlay = None
        self.last = Reading()
        self.last_frame = None
        self.has_candidate = False
        self.cancel_expiry = self.cancel_interval = None
        self.closed = False
        self.attempts = 0
        self.task = None
        self.generation = 0
        self.next_read = None
        self.plan = None
        self.retention = TTL

    @property
    def size(self):
        return (
            len(self.raw or b"")
            + len(self.overlay or b"")
            + len(self.wizard.raw or b"")
        )

    @property
    def value(self):
        if not self.has_candidate:
            return None
        if self.last.exact is not None:
            return float(self.last.exact)
        if self.last.litres is not None:
            return self.last.litres / 1000
        return None

    @callback
    def start(self):
        self.entry.async_on_unload(
            async_track_time_change(self.hass, self.rollover, minute=0, second=0)
        )
        self.apply_options()

    @callback
    def configure(self, **changes):
        if self.closed:
            return
        self.hass.config_entries.async_update_entry(
            self.entry, options={**self.entry.options, **changes}
        )
        self.apply_options()

    @callback
    def apply_options(self):
        opts = self.entry.options
        plan = (opts.get(AUTO, False), opts.get(MINUTES, 5))
        if plan != self.plan:
            self.plan = plan
            self.schedule()
        self.retention = 60 * opts.get("retention", 15)
        if self.image_time:
            self.schedule_expiry()
        self.notify()

    @callback
    def schedule_expiry(self):
        if self.cancel_expiry:
            self.cancel_expiry()
        remaining = (
            self.retention - (dt_util.utcnow() - self.image_time).total_seconds()
        )
        if remaining <= 0:
            self.expire()
        else:
            self.cancel_expiry = async_call_later(self.hass, remaining, self.expire)

    @callback
    def schedule(self):
        if self.cancel_interval:
            self.cancel_interval()
        self.generation += 1
        self.cancel_interval = self.next_read = None
        if self.plan[0] and not self.closed:
            delay = timedelta(minutes=self.plan[1])
            self.next_read = dt_util.utcnow() + delay
            generation = self.generation

            async def tick(now):
                if generation == self.generation:
                    await self.due(now)

            self.cancel_interval = async_call_later(self.hass, delay, tick)

    async def due(self, now):
        if self.closed:
            return
        self.cancel_interval = None
        self.schedule()
        self.notify()
        await self.measure()

    @callback
    def rollover(self, now):
        self.notify()

    @callback
    def notify(self):
        for listener in tuple(self.listeners):
            listener()

    @callback
    def expire(self, now=None):
        self.raw = self.overlay = self.image_time = None
        self.cancel_expiry = None
        self.notify()

    @callback
    def close(self):
        if self.closed:
            return
        self.closed = True
        self.listeners.clear()
        self.wizard.stop()
        self.next_read = None
        if self.cancel_interval:
            self.cancel_interval()
        if self.cancel_expiry:
            self.cancel_expiry()
        if self.task and not self.water.busy:
            self.task.cancel()
        self.expire()

    async def snapshot(self, camera_id=None):
        source = er.async_get(self.hass).async_get(camera_id or self.entry.data[CAMERA])
        if not source or source.disabled:
            return Reading(reason="camera_error")
        try:
            async with asyncio.timeout(12):
                image = await camera.async_get_image(
                    self.hass, source.entity_id, timeout=10
                )
        except Exception as exc:
            _LOGGER.debug("Snapshot failed (%s)", type(exc).__name__)
            return Reading(reason="camera_error")
        if not image.content or len(image.content) > MAX_BYTES:
            return Reading()
        return image.content

    async def capture(self):
        raw = await self.snapshot()
        if isinstance(raw, Reading):
            return raw
        if hash(raw) == self.last_frame:
            return Reading(reason="repeated_image")
        result, self.duration = await self.hass.async_add_executor_job(
            evaluate, raw, self.entry.data[PROFILE], self.entry.data["calibration"]
        )
        if not self.closed and result.reason not in ("invalid_image", "wrong_size"):
            if self.cancel_expiry:
                self.cancel_expiry()
            self.raw = raw
            self.overlay = result.overlay
            self.image_time = dt_util.utcnow()
            self.schedule_expiry()
        return result

    async def test_camera(self):
        async def test():
            raw = await self.snapshot()
            if isinstance(raw, Reading):
                return raw.reason
            result, _ = await self.hass.async_add_executor_job(
                evaluate, raw, self.entry.data[PROFILE], self.entry.data["calibration"]
            )
            return result.reason

        self.task = self.hass.async_create_task(test())
        try:
            return await self.task
        except asyncio.CancelledError:
            if not self.closed:
                raise
            return "closed"
        except Exception:
            return "processing_error"
        finally:
            self.task = None

    async def measure(self, now=None):
        if self.task or self.closed or self.water.busy or self.wizard.active:
            return
        # Legacy entries must never publish a reading from the example geometry.
        if not self.entry.data.get("calibration"):
            self.status = "needs_calibration"
            self.notify()
            return

        # Unloading this entry must never cancel the calling HA automation.
        async def cycle():
            try:
                await self._read()
            finally:
                self.task = None

        self.task = self.hass.async_create_task(cycle())
        try:
            await asyncio.shield(self.task)
        except asyncio.CancelledError:
            if not self.closed:
                raise

    async def _read(self):
        self.has_candidate = False
        if self.cancel_expiry:
            self.cancel_expiry()
        self.status = "reading"
        self.last = Reading()
        self.attempt_started = dt_util.utcnow()
        self.expire()
        self.duration = None
        self.attempts = 0
        pending = pending_frame = None
        try:
            self.notify()
            for attempt in range(3):
                if attempt:
                    await asyncio.sleep(2)
                if self.closed:
                    return
                self.attempts = attempt + 1
                result = await self.capture()
                if self.closed:
                    return
                if result.litres is None:
                    self.status = result.reason
                    if result.reason in (
                        "camera_error",
                        "repeated_image",
                        "invalid_image",
                        "wrong_size",
                        "dark",
                        "no_geometry",
                    ):
                        break
                    continue
                stamp = dt_util.utcnow()
                previous = None
                baseline = self.last_success
                if self.water.current:
                    previous = self.water.current["litres"]
                    baseline = max(
                        self.last_success or self.water.observed, self.water.observed
                    )
                elapsed = (stamp - baseline).total_seconds() if baseline else 0
                # A cached JPEG is not independent confirmation of a new value.
                frame = hash(self.raw)
                self.status = check_change(
                    result.litres,
                    previous,
                    elapsed,
                    pending if frame != pending_frame else None,
                )
                if self.status == "candidate":
                    await self.record(result.reason, result.litres, stamp)
                    # Never retain a second copy of an earlier control image.
                    if self.closed:
                        return
                    self.last_frame = frame
                    self.last = Reading(result.litres, result.exact, result.reason)
                    self.has_candidate = True
                    self.last_success = stamp
                    self.status = result.reason
                    self.notify()
                    return
                if self.status == "unconfirmed":
                    pending, pending_frame = result.litres, frame
        except OSError:
            self.status = "storage_error"
            _LOGGER.error("Meter storage failed")
        except Exception:
            self.status = "processing_error"
            _LOGGER.exception("Meter evaluation failed")
        if not self.closed:
            try:
                await self.record(self.status, None, dt_util.utcnow())
            except Exception:
                self.status = "storage_error"
                _LOGGER.error("Cannot save cycle diagnostics")
            self.notify()

    async def record(self, status, litres, stamp):
        stats = cycle_stats(
            self.water.data.get("stats", {}),
            stamp,
            status,
            self.attempts,
            self.duration,
            litres is not None,
        )
        stats["last_attempt"] = self.attempt_started.isoformat()
        await self.water.update(litres, stamp, stats=stats)
