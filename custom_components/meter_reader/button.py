"""Manual readings share the same controller as scheduled readings."""

from homeassistant.components.button import ButtonEntity

from .entity import MeterEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([ReadButton(entry.runtime_data, "read")])


class ReadButton(MeterEntity, ButtonEntity):
    _attr_icon = "mdi:camera-metering-center"

    @property
    def available(self):
        return not self.meter.wizard.active

    async def async_press(self):
        await self.meter.measure()
