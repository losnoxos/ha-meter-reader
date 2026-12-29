"""Registry ownership and period selection for one config entry."""

from homeassistant.helpers import entity_registry as er

from .const import DOMAIN
from .water import SELECTABLE


def period_entries(hass, entry):
    registry = er.async_get(hass)
    for key in SELECTABLE:
        entity_id = registry.async_get_entity_id(
            "sensor", DOMAIN, f"{entry.entry_id}_{key}"
        )
        if (
            entity_id
            and (item := registry.async_get(entity_id))
            and item.config_entry_id == entry.entry_id
        ):
            yield key, item


def selected(hass, entry):
    return [k for k, item in period_entries(hass, entry) if not item.disabled]


def apply_periods(hass, entry, choices=None):
    """Only migrate integration-disabled entities. Keep HA and user overrides."""
    if choices is None and (
        "periods" in entry.options or entry.pref_disable_new_entities
    ):
        return
    for key, item in period_entries(hass, entry):
        if item.disabled_by not in (None, er.RegistryEntryDisabler.INTEGRATION):
            continue
        enabled = choices is None or key in choices
        if enabled == item.disabled:
            er.async_get(hass).async_update_entity(
                item.entity_id,
                disabled_by=None if enabled else er.RegistryEntryDisabler.INTEGRATION,
            )
