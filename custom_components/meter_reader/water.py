"""Whole litres only. Keep the current reading and one bounded undo point."""

import asyncio
import re
from datetime import datetime, timedelta
from decimal import Decimal

from homeassistant.core import CoreState
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN

PERIODS = ("hour", "day", "week", "month", "year")


SELECTABLE = (*PERIODS, "yesterday")


def storage(hass, entry):
    return Store(
        hass, 1, f"{DOMAIN}.{entry.entry_id}", atomic_writes=True, private=True
    )


def parse_total(text):
    """Accept German and English decimal separators, never group separators."""
    text = text.strip().replace(",", ".")
    if not re.fullmatch(r"[0-9]{1,5}(?:\.[0-9]{1,3})?", text):
        raise ValueError("Invalid m³")
    return int(Decimal(text) * 1000)


def keys(now):
    local = dt_util.as_local(now)
    return dict(
        zip(
            PERIODS,
            [
                local.strftime(fmt)
                for fmt in ("%Y-%m-%dT%H%z", "%Y-%m-%d", "%G-W%V", "%Y-%m", "%Y")
            ],
            strict=True,
        )
    )


def advance(previous, litres, stamp):
    """Assign the entire observed delta to the interval of the new observation."""
    delta = litres - previous["litres"] if previous else None
    if delta is not None and delta < 0:
        raise ValueError("Reading before previous checkpoint")
    if (
        previous
        and stamp.timestamp()
        < datetime.fromisoformat(
            previous.get("observed", previous["stamp"])
        ).timestamp()
    ):
        raise ValueError("Out of order")
    periods = {}
    for period, key in keys(stamp).items():
        old_key, amount = previous["periods"][period] if previous else (None, 0)
        periods[period] = [key, (amount if old_key == key else 0) + (delta or 0)]
    point = dict(
        litres=litres,
        stamp=stamp.isoformat(),
        observed=stamp.isoformat(),
        delta=delta,
        periods=periods,
    )
    if previous:
        same_day = previous["periods"]["day"][0] == periods["day"][0]
        if same_day:
            for field in ("base", "yesterday"):
                point[field] = previous.get(field)
        else:
            point["base"] = [
                previous["litres"],
                previous.get("observed", previous["stamp"]),
            ]
            point["yesterday"] = completed_day(previous, stamp)
    return point


def completed_day(point, now):
    yesterday = (dt_util.as_local(now).date() - timedelta(days=1)).isoformat()
    key, amount = point["periods"]["day"]
    return amount if key == yesterday and point.get("base") else None


def cycle_stats(old, stamp, status, attempts, duration, ok):
    day = keys(stamp)["day"]
    stats = dict(old)
    if stats.get("day") != day:
        stats.update(day=day, successes=0, failures=0)
    stats.update(
        last_attempt=stamp.isoformat(),
        status=status,
        attempts=attempts,
        duration=duration,
    )
    if ok:
        stats["successes"] += 1
        stats["streak"] = 0
    else:
        stats["failures"] += 1
        stats.update(
            streak=stats.get("streak", 0) + 1,
            last_error=status,
            error_time=stamp.isoformat(),
        )
    return stats


class Water:
    def __init__(self, hass, entry):
        self.hass = hass
        self.store = storage(hass, entry)
        self.data = {}
        self._writer = None
        self.closed = False

    @property
    def busy(self):
        return self._writer is not None and not self._writer.done()

    @property
    def observed(self):
        """Keep old installations readable without changing correction timestamps."""
        stamp = self.data.get("observed")
        return datetime.fromisoformat(stamp) if stamp else self.stamp

    async def drain(self):
        """Fence writes before a reload or removal, including a cancelled reader."""
        self.closed = True
        if self._writer is not None:
            await asyncio.gather(asyncio.shield(self._writer), return_exceptions=True)

    async def load(self):
        self.data = await self.store.async_load() or {}
        # 0.1.x did not record the first timestamp or midnight checkpoints.
        if self.current and "observed" not in self.current:
            old = self.current
            previous = self.data.get("previous")
            self.data["start"] = (
                old["stamp"]
                if not previous
                else (previous["stamp"] if previous.get("delta") is None else None)
            )
            if previous and previous["periods"]["day"][0] != old["periods"]["day"][0]:
                old["base"] = [previous["litres"], previous["stamp"]]
            self.data["tail"] = []
            if self.observed > self.stamp:
                self.data["tail"] = [self.observed.isoformat()]
                # Preserve the last provable prior observation, even across a gap.
                point = advance(old, old["litres"], self.observed)
                point["stamp"] = old["stamp"]
                self.data["current"] = point
            else:
                old["observed"] = old["stamp"]

    @property
    def current(self):
        return self.data.get("current")

    @property
    def stamp(self):
        return datetime.fromisoformat(self.current["stamp"]) if self.current else None

    def value(self, key):
        if not self.current:
            return None
        if key == "total":
            return self.current["litres"] / 1000
        if key == "delta":
            return self.current["delta"]
        now = dt_util.utcnow()
        current = self.current
        today = keys(now)
        same_day = current["periods"]["day"][0] == today["day"]
        if key == "yesterday":
            return current.get(key) if same_day else completed_day(current, now)
        if key in ("day_start", "base_time"):
            base = (
                current.get("base")
                if same_day
                else [current["litres"], self.observed.isoformat()]
            )
            if base:
                return (
                    base[0] / 1000
                    if key == "day_start"
                    else datetime.fromisoformat(base[1])
                )
            return None
        period, amount = current["periods"][key]
        return amount if period == today[key] and current["delta"] is not None else None

    def diagnostic(self, key):
        stats = self.data.get("stats", {})
        if key in ("cycles", "successes", "failures", "rate"):
            if stats.get("day") != keys(dt_util.utcnow())["day"]:
                return None if key == "rate" else 0
            count = stats["successes"] + stats["failures"]
            if key == "cycles":
                return count
            if key == "rate":
                return round(100 * stats["successes"] / count, 1) if count else None
        if key == "start":
            val = self.data.get("start")
        else:
            val = stats.get(key, 0 if key == "streak" else None)
        if key in ("start", "last_attempt", "error_time") and val:
            return datetime.fromisoformat(val)
        return val

    async def update(self, litres, stamp, *, correct=False, stats=None):
        data = dict(self.data)
        if stats is not None:
            data["stats"] = stats
        if litres is None:
            await self.save(data)
            return
        if not self.current:
            data["start"] = stamp.isoformat()
        if self.current and self.current["litres"] == litres:
            if correct:
                return
            current = advance(self.current, litres, stamp)
            current["stamp"] = self.current["stamp"]
            # Replay only the last observation of three days on correction.
            tail = list(data.get("tail", []))
            if (
                tail
                and keys(datetime.fromisoformat(tail[-1]))["day"] == keys(stamp)["day"]
            ):
                tail.pop()
            data["tail"] = (tail + [stamp.isoformat()])[-3:]
        else:
            previous = data.get("previous") if correct else self.current
            when = self.stamp if correct and self.current else stamp
            current = advance(previous, litres, when)
            data["previous"] = previous
            if not correct:
                data["tail"] = []
            for observed in data.get("tail", []):
                current = advance(current, litres, datetime.fromisoformat(observed))
            current["stamp"] = when.isoformat()
        data.update(current=current, observed=current["observed"])
        await self.save(data)

    async def save(self, data):
        if self.closed or self.busy:
            raise RuntimeError("Meter closed or busy")
        # Keep ownership even when a caller is cancelled during executor I/O.
        self._writer = asyncio.create_task(self._commit(data))
        await asyncio.shield(self._writer)

    async def _commit(self, data):
        # HA defers saves during shutdown past the lifetime of this entry.
        if self.hass.state is CoreState.stopping:
            raise RuntimeError("Home Assistant stopping")
        # Store logs certain write failures instead of raising. Never publish
        # an unverified total or discard the setup value on a failed transfer.
        try:
            await self.store.async_save(data)
            if await self.store.async_load() != data:
                raise OSError("Unconfirmed meter storage")
        except Exception as exc:
            raise OSError("Meter storage failed") from exc
        self.data = data
