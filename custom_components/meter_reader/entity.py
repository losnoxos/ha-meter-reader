"""One device per meter. Entity IDs survive camera and device renames."""

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN, PROFILE
from .profiles import PROFILES


class MeterEntity(Entity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, meter, key):
        self.meter = meter
        self.key = key
        self._attr_unique_id = f"{meter.entry.entry_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, meter.entry.entry_id)},
            name=meter.entry.title,
            configuration_url=f"homeassistant://meter-reader?entry=direct_{meter.entry.entry_id}"
            if meter.direct
            else None,
            model=PROFILES[meter.entry.data[PROFILE]].MODEL,
        )

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.meter.listeners.add(self.changed)
        self.async_on_remove(lambda: self.meter.listeners.discard(self.changed))

    @callback
    def changed(self):
        self.async_write_ha_state()
