"""Whole minutes on the device page."""

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import UnitOfTime
from homeassistant.exceptions import ServiceValidationError

from .const import MINUTES
from .entity import MeterEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([Interval(entry.runtime_data, MINUTES)])


class Interval(MeterEntity, NumberEntity):
    _attr_icon = "mdi:timer-cog-outline"
    _attr_mode = NumberMode.BOX
    _attr_native_min_value = 1
    _attr_native_max_value = 1440
    _attr_native_step = 1
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES

    @property
    def native_value(self):
        return self.meter.entry.options.get(MINUTES, 5)

    async def async_set_native_value(self, value):
        if not 1 <= value <= 1440 or not float(value).is_integer():
            raise ServiceValidationError(
                translation_domain="meter_reader", translation_key="whole_minutes"
            )
        self.meter.configure(minutes=int(value))
