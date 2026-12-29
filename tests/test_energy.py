import asyncio
import tempfile
import unittest
from datetime import UTC, datetime, timedelta

from homeassistant import bootstrap, config_entries, core, loader
from homeassistant.components import energy, recorder
from homeassistant.components.recorder.statistics import statistics_during_period
from homeassistant.components.recorder.tasks import StatisticsTask
from homeassistant.setup import async_setup_component
from homeassistant.util import dt


async def verify(h, day=None):
    r = recorder.get_instance(h)
    await r.async_block_till_done()
    today = dt.start_of_local_day(day).astimezone(UTC)
    yesterday = dt.start_of_local_day((day or dt.now()) - timedelta(days=1)).astimezone(
        UTC
    )
    meter = "sensor.test_water"
    attrs = {
        "state_class": "total",
        "device_class": "water",
        "unit_of_measurement": "m³",
        "friendly_name": "Gesamtzählerstand",
    }
    manager = await energy.async_get_manager(h)
    await manager.async_update(
        {
            "energy_sources": [
                dict(
                    type="water",
                    stat_energy_from=meter,
                    stat_cost=None,
                    entity_energy_price=None,
                    number_energy_price=None,
                )
            ]
        }
    )
    for stamp, value in [
        (yesterday - timedelta(hours=1), 333388),
        (yesterday, 333488),
        (today, 333520),
        (today + timedelta(hours=1), 333518),
    ]:
        h.states.async_set(
            meter,
            f"{value / 1000:.3f}",
            attrs,
            timestamp=(stamp + timedelta(minutes=56)).timestamp(),
        )
        await r.async_block_till_done()
        r.queue_task(StatisticsTask(stamp + timedelta(minutes=55), False))
        await r.async_block_till_done()
    for start, end, expected in [
        (yesterday, today, 100),
        (today, today + timedelta(hours=3), 30),
    ]:
        rows = await r.async_add_executor_job(
            statistics_during_period,
            h,
            start,
            end,
            {meter},
            "hour",
            {"volume": "m³"},
            {"change"},
        )
        assert list(rows) == [meter]
        assert round(1000 * sum(x["change"] or 0 for x in rows[meter])) == expected


class RecorderTest(unittest.TestCase):
    def test_energy(self):
        async def exercise():
            with tempfile.TemporaryDirectory() as d:
                h = core.HomeAssistant(d)
                old = dt.DEFAULT_TIME_ZONE
                try:
                    loader.async_setup(h)
                    h.config.skip_pip = True
                    h.config_entries = config_entries.ConfigEntries(h, {})
                    await h.config.async_set_time_zone("Europe/Berlin")
                    await bootstrap.async_load_base_functionality(h)
                    bootstrap.recorder.async_initialize_recorder(h)
                    config = {"recorder": {"commit_interval": 0}}
                    for name in ["recorder", "sensor"]:
                        assert await async_setup_component(h, name, config)
                    await h.async_start()
                    await verify(
                        h, datetime(2025, 10, 27, 12, tzinfo=dt.DEFAULT_TIME_ZONE)
                    )
                finally:
                    await h.async_stop(force=True)
                    dt.set_default_time_zone(old)

        asyncio.run(exercise())
