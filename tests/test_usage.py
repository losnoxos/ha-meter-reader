"""Calendar, gaps, rollback and regular-cycle tests."""

import asyncio
import unittest
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from zoneinfo import ZoneInfo

from homeassistant.core import CoreState

from custom_components.meter_reader.runtime import Meter, Reading
from custom_components.meter_reader.water import Water, advance, keys

BERLIN = ZoneInfo("Europe/Berlin")


class UsageTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.enterContext(
            patch(
                "custom_components.meter_reader.water.dt_util.as_local",
                side_effect=lambda t: t.astimezone(BERLIN),
            )
        )
        self.clock = self.enterContext(
            patch("custom_components.meter_reader.water.dt_util.utcnow")
        )
        self.store = AsyncMock()
        self.store.async_save.side_effect = lambda data: setattr(
            self.store.async_load, "return_value", data
        )
        self.enterContext(
            patch(
                "custom_components.meter_reader.water.storage", return_value=self.store
            )
        )
        self.hass = SimpleNamespace(state=CoreState.running)
        self.w = Water(self.hass, None)

    async def point(self, stamp, litres):
        self.clock.return_value = (
            datetime.fromisoformat(stamp).replace(tzinfo=BERLIN).astimezone(UTC)
        )
        await self.w.update(litres, self.clock.return_value)

    async def test_days(self):
        await self.point("2026-12-27T23:58", 333388)
        assert self.w.value("day") is self.w.value("delta") is None
        assert self.w.diagnostic("start") == self.clock.return_value
        await self.point("2026-12-28T00:03", 333488)
        assert self.w.value("day") == 100 and self.w.value("yesterday") is None
        assert self.w.value("week") == 100
        await self.point("2026-12-28T23:58", 333488)
        before = self.clock.return_value
        self.store.async_load.return_value = self.w.data
        self.w = Water(self.hass, None)
        await self.w.load()
        self.clock.return_value = before + timedelta(minutes=3)
        assert self.w.value("day") is None and self.w.value("yesterday") == 100
        await self.point("2026-12-29T00:03", 333518)
        assert self.w.value("day") == 30 and self.w.value("yesterday") == 100
        assert (
            self.w.value("base_time") == before and self.w.value("day_start") == 333.488
        )
        await self.point("2027-01-11T13:00", 333519)
        assert self.w.value("yesterday") is None
        assert all(self.w.value(k) == 1 for k in keys(self.clock.return_value))
        with self.assertRaises(ValueError):
            await self.w.update(333520, before)

    async def test_correction(self):
        await self.point("2026-12-30T23:58", 999)
        await self.point("2026-12-31T23:58", 1008)
        await self.point("2027-01-01T00:01", 1008)
        await self.w.update(1000, self.clock.return_value, correct=True)
        assert self.w.value("day_start") == 1 and self.w.value("yesterday") == 1
        assert self.w.value("year") == self.w.value("delta") == 0
        assert self.w.value("week") == 1
        for i in range(1, 20):
            await self.point(f"2027-01-{i:02}T00:03", 1000)
        await self.w.update(1001, self.clock.return_value, correct=True)
        assert self.w.value("day_start") == 1.001 and self.w.value("yesterday") == 0
        assert len(self.w.data["tail"]) == 3

    async def test_summer(self):
        for date in ("2026-03-29T00:55+00:00", "2026-10-25T00:55+00:00"):
            a = datetime.fromisoformat(date)
            b = a + timedelta(minutes=10)
            state = advance(advance(advance(None, 100, a), 101, a), 105, b)
            assert state["periods"]["hour"][1] == 4 and state["periods"]["day"][1] == 5

    async def test_flow_and_cycles(self):
        meter = Meter(self.hass, SimpleNamespace(data={"calibration": True}))
        self.clock.return_value = datetime.now(UTC)
        await meter.water.update(100, self.clock.return_value - timedelta(minutes=1))
        assert meter.water.diagnostic("rate") is None

        async def capture():
            meter.raw = next(frames)
            return Reading(int(meter.raw), None, "candidate")

        meter.capture = capture
        with patch.object(asyncio, "sleep", AsyncMock()):
            frames = iter([b"101", b"102", b"103"])
            await meter._read()
            assert meter.status == "unconfirmed" and meter.water.value("total") == 0.1
            assert (
                meter.water.diagnostic("failures")
                == meter.water.diagnostic("streak")
                == 1
            )
            assert meter.water.diagnostic("cycles") == 1
            assert meter.water.diagnostic("attempts") == 3
            frames = iter([b"104", b"0104"])
            await meter._read()
            assert (
                meter.water.value("delta") == 4 and meter.water.diagnostic("rate") == 50
            )
            assert meter.water.diagnostic("last_error") == "unconfirmed"
            assert meter.water.diagnostic("cycles") == 2
            assert meter.water.diagnostic("attempts") == 2
            self.clock.return_value += timedelta(days=1)
            assert meter.water.diagnostic("cycles") == 0
            assert meter.water.diagnostic("attempts") == 2
            assert (
                meter.water.diagnostic("rate") is None
                and meter.water.diagnostic("failures") == 0
            )

    async def test_daily_measurements(self):
        self.clock.return_value = datetime(2026, 12, 29, 12, tzinfo=UTC)
        self.w.data["stats"] = {
            "day": keys(self.clock.return_value)["day"],
            "successes": 29,
            "failures": 0,
            "attempts": 1,
            "duration": 145,
        }
        assert self.w.diagnostic("cycles") == 29
        assert self.w.diagnostic("rate") == 100
        assert self.w.diagnostic("attempts") == 1
        assert self.w.diagnostic("duration") == 145

    async def test_old_unchanged(self):
        before = datetime(2026, 12, 28, 21, tzinfo=UTC)
        now = before + timedelta(hours=3)
        self.clock.return_value = now
        old = advance(None, 1000, before)
        del old["observed"]
        old["delta"] = 0
        self.store.async_load.return_value = {
            "current": old,
            "previous": None,
            "observed": now.isoformat(),
        }
        await self.w.load()
        assert self.w.diagnostic("start") == before
        assert self.w.value("day_start") == 1 and self.w.value("base_time") == before
        assert self.w.value("yesterday") is None and self.w.value("day") == 0
