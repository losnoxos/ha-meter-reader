"""Persistent automatic readings."""

from homeassistant.components.switch import SwitchEntity

from .const import AUTO
from .entity import MeterEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([Automatic(entry.runtime_data, AUTO)])


class Automatic(MeterEntity, SwitchEntity):
    _attr_icon = "mdi:calendar-sync"

    @property
    def is_on(self):
        return self.meter.entry.options.get(AUTO, False)

    async def async_turn_on(self, **kwargs):
        self.meter.configure(automatic=True)

    async def async_turn_off(self, **kwargs):
        self.meter.configure(automatic=False)
