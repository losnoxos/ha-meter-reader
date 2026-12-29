"""Diagnostic export without camera IDs, readings, images or credentials."""

from .const import AUTO, MINUTES, PROFILE


async def async_get_config_entry_diagnostics(hass, entry):
    meter = entry.runtime_data
    return {
        "profile": entry.data[PROFILE],
        "auto": entry.options.get(AUTO, False),
        "minutes": entry.options.get(MINUTES, 5),
        "status": meter.status,
        "image_bytes": meter.size,
        "analysis_ms": meter.water.diagnostic("duration"),
        "attempts": meter.water.diagnostic("attempts"),
    }
