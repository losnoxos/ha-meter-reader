"""Local optical meter readings from camera entities."""

from datetime import datetime

from homeassistant.const import Platform
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import config_validation as cv

from .calibration import DRAFTS
from .const import DOMAIN
from .panel import ACTIVE, attach, register
from .periods import apply_periods
from .runtime import Meter
from .water import storage

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = (
    Platform.SENSOR,
    Platform.BUTTON,
    Platform.IMAGE,
    Platform.NUMBER,
    Platform.SWITCH,
)


async def async_setup(hass, config):
    await register(hass)
    return True


async def async_setup_entry(hass, entry):
    meter = entry.runtime_data = Meter(hass, entry)
    await meter.water.load()
    # Transfer the verified photo reading once, before publishing any entities.
    if initial := entry.data.get("initial_reading"):
        # Only the live setup draft can supply the in-memory JPEG fingerprint.
        for draft in hass.data.get(DRAFTS, {}).values():
            if draft.data.get("initial_reading") is initial:
                meter.last_frame = draft.runtime_data.last_frame
                break
        if not meter.water.current:
            try:
                await meter.water.update(
                    initial["litres"], datetime.fromisoformat(initial["stamp"])
                )
            except OSError as err:
                raise ConfigEntryNotReady("Could not save starting reading") from err
        data = dict(entry.data)
        del data["initial_reading"]
        hass.config_entries.async_update_entry(entry, data=data)
    meter.last_success = meter.water.observed
    stats = meter.water.data.get("stats", {})
    if entry.data.get("calibration"):
        meter.status = stats.get("status", "idle")
    meter.attempts = stats.get("attempts", 0)
    meter.duration = stats.get("duration")
    entry.async_on_unload(meter.close)
    meter.direct = await attach(hass, entry)
    apply_periods(hass, entry)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    meter.start()
    return True


async def async_unload_entry(hass, entry):
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    meter = entry.runtime_data
    meter.close()
    await meter.water.drain()
    return True


async def async_remove_entry(hass, entry):
    if editor := hass.data.get(ACTIVE, {}).get(entry.entry_id):
        editor.expire()
    if meter := getattr(entry, "runtime_data", None):
        meter.close()
        await meter.water.drain()
    await storage(hass, entry).async_remove()
