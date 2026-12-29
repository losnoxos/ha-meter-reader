"""One temporary calibration session per meter, isolated from consumption."""

import asyncio
import base64
from dataclasses import dataclass
from time import monotonic
from uuid import uuid4

from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_call_later
from homeassistant.util import dt as dt_util

from .const import CAMERA, DOMAIN, PROFILE
from .profiles import Reading, analyze
from .profiles.layout import normalize

DRAFTS = "meter_reader_setup_drafts"


@dataclass
class Draft:
    """Temporary setup state owned by a single config flow."""

    entry_id: str
    title: str
    data: dict
    runtime_data: object = None


class Refused(Exception):
    """Expected, translatable wizard failure."""


def encode(data):
    return base64.b64encode(data).decode("ascii") if data else None


def inspect_frame(raw, profile, geometry):
    reading = analyze(raw, profile, calibration=geometry)
    return dict(
        reason=reading.reason,
        litres=reading.litres,
        exact=reading.exact,
        overlay=encode(reading.overlay),
    )


class Calibration:
    def __init__(self, meter):
        self.meter = meter
        self.generation = 0
        self.work = None
        self.busy = False
        self.cancel = self.connection = None
        self.clear()

    @property
    def active(self):
        return self.busy or self.raw is not None

    @callback
    def clear(self, now=None):
        self.generation += 1
        if self.connection is not None:
            self.connection.subscriptions.pop(self, None)
            self.connection = None
        if self.cancel:
            self.cancel()
        self.cancel = None
        self.raw = self.owner = self.session = self.revision = self.passed = None
        self.verified_frame = None
        self.layout = self.points = self.litres = self.verified = None
        if now is not None:
            self.meter.notify()

    @callback
    def stop(self):
        self.clear()
        if self.work:
            self.work.cancel()

    def ensure(self, session):
        if (
            self.meter.closed
            or not self.session
            or session != self.session
            or monotonic() - self.started >= self.limit
        ):
            raise Refused("expired")

    async def run(self, owner, msg, connection=None, source=None):
        meter = self.meter
        action = msg["action"]
        if self.connection is not None and self.connection is not connection:
            raise Refused("busy")
        if (
            action == "cancel"
            and self.busy
            and self.owner == owner
            and self.session
            and self.session == msg.get("session")
        ):
            # Invalidate a pending preview or verification before its await returns.
            self.clear()
            return {}
        if meter.closed or meter.task or meter.water.busy or self.busy:
            raise Refused("busy")
        if action != "reference":
            self.ensure(msg.get("session"))
        if self.owner is not None and owner != self.owner:
            raise Refused("busy")
        self.busy = True
        try:
            self.work = meter.hass.async_create_task(
                self._execute(owner, msg, connection, source or meter.entry.data),
                eager_start=True,
            )
            return await self.work
        except asyncio.CancelledError:
            if meter.closed:
                raise Refused("expired") from None
            raise
        finally:
            self.work = None
            self.busy = False
            if self.raw is None and not meter.closed:
                if self.connection is not None:
                    self.clear()
                meter.notify()

    @callback
    def disconnected(self):
        # HA deletes the subscription key after this callback returns.
        self.connection = None
        self.clear()
        if not self.meter.closed:
            self.meter.notify()

    async def _execute(self, owner, msg, connection, source):
        meter = self.meter
        action = msg["action"]
        profile = source[PROFILE]
        camera_id = source[CAMERA]
        if action in ("reference", "verify", "save"):
            entity = er.async_get(meter.hass).async_get(camera_id)
            if (
                not entity
                or entity.disabled
                or any(
                    e is not meter.entry and e.data.get(CAMERA) == camera_id
                    for e in meter.hass.config_entries.async_entries(DOMAIN)
                )
            ):
                raise Refused("camera_error")
        job = meter.hass.async_add_executor_job
        if action == "reference":
            self.clear()
            generation = self.generation
            if connection is not None:
                self.connection = connection
                connection.subscriptions[self] = self.disconnected
            meter.notify()
            raw = await meter.snapshot(camera_id)
            if meter.closed or generation != self.generation:
                raise Refused("expired")
            if isinstance(raw, Reading):
                raise Refused(raw.reason)
            started = monotonic()
            result = await job(analyze, raw, profile)
            if result.reason in ("invalid_image", "wrong_size", "dark"):
                raise Refused(result.reason)
            if meter.closed or generation != self.generation:
                raise Refused("expired")
            self.started = started
            self.limit = meter.retention
            self.raw = raw
            self.session = uuid4().hex
            self.owner = owner
            self.cancel = async_call_later(
                meter.hass, max(0, self.limit - (monotonic() - started)), self.clear
            )
            meter.notify()
            return dict(
                session=self.session,
                image=encode(raw),
                ttl=self.limit,
                points=meter.entry.data.get("calibration_points"),
            )

        session = msg["session"]
        if action == "cancel":
            self.clear()
            meter.notify()
            return {}
        if action == "preview":
            self.passed = self.revision = None
            try:
                layout = normalize(msg.get("points"))
            except ValueError as exc:
                raise Refused("bounds") from exc
            result = await job(inspect_frame, self.raw, profile, layout)
            self.ensure(session)
            if result["litres"] is not None:
                self.litres = result["litres"]
                self.layout = layout
                self.points = msg["points"]
                self.revision = uuid4().hex
            return dict(result, revision=self.revision)
        if (
            not self.revision
            or self.revision != msg.get("revision")
            or msg.get("confirmed") is not True
        ):
            raise Refused("confirm")
        if action == "verify":
            self.passed = self.verified = None
            raw = await meter.snapshot(camera_id)
            captured = dt_util.utcnow()
            self.ensure(session)
            if isinstance(raw, Reading):
                raise Refused(raw.reason)
            if raw == self.raw:
                raise Refused("same_image")
            elapsed = monotonic() - self.started
            result = await job(inspect_frame, raw, profile, self.layout)
            self.ensure(session)
            if result["litres"] is not None:
                diff = result["litres"] - self.litres
                result["delta"] = diff
                if diff < 0:
                    result["reason"] = "decrease"
                elif diff == 0:
                    result["reason"] = "unchanged"
                elif diff > 2 + elapsed * 100 / 60:
                    result["reason"] = "jump"
                else:
                    self.verified_frame = hash(raw)
                    self.verified = dict(
                        litres=result["litres"], stamp=captured.isoformat()
                    )
                    self.passed = uuid4().hex
            return dict(result, image=encode(raw), proof=self.passed)
        if action != "save" or not self.passed or self.passed != msg.get("proof"):
            raise Refused("verify_first")
        # No client-supplied geometry or measurement is accepted on save.
        data = {
            **meter.entry.data,
            CAMERA: camera_id,
            PROFILE: profile,
            "calibration": self.layout,
            "calibration_points": self.points,
        }
        if isinstance(meter.entry, Draft):
            meter.last_frame = self.verified_frame
            meter.entry.data = {**data, "initial_reading": self.verified}
        else:
            meter.hass.config_entries.async_update_entry(
                meter.entry, data=data, unique_id=camera_id
            )
            meter.last_frame = self.verified_frame
            meter.has_candidate = False
            if meter.cancel_expiry:
                meter.cancel_expiry()
            meter.expire()
            if meter.status == "needs_calibration":
                meter.status = "idle"
        self.clear()
        meter.notify()
        return {"saved": True}
