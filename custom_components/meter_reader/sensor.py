"""Only the confirmed total feeds Home Assistant long-term statistics."""

from decimal import Decimal

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import (
    EntityCategory,
    UnitOfInformation,
    UnitOfTime,
    UnitOfVolume,
)
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from .const import DOMAIN, STATES
from .entity import MeterEntity
from .water import SELECTABLE

SENSORS = {
    "total": (SensorDeviceClass.WATER, UnitOfVolume.CUBIC_METERS, "mdi:water"),
    "delta": (None, UnitOfVolume.LITERS, "mdi:delta"),
    **{p: (None, UnitOfVolume.LITERS, "mdi:calendar-clock") for p in SELECTABLE},
    "day_start": (None, UnitOfVolume.CUBIC_METERS, "mdi:water-outline"),
    **{
        key: (SensorDeviceClass.TIMESTAMP, None, "mdi:clock-outline")
        for key in ("base_time", "start", "next_read", "last_attempt", "error_time")
    },
    **{
        key: (None, None, "mdi:counter")
        for key in ("cycles", "successes", "failures", "streak")
    },
    "rate": (None, "%", "mdi:percent"),
    "last_error": (SensorDeviceClass.ENUM, None, "mdi:alert-circle-outline"),
    "value": (None, UnitOfVolume.CUBIC_METERS, "mdi:water"),
    "status": (SensorDeviceClass.ENUM, None, "mdi:list-status"),
    "success_local": (None, None, "mdi:clock-check-outline"),
    "last_success": (SensorDeviceClass.TIMESTAMP, None, "mdi:clock-check-outline"),
    "size": (SensorDeviceClass.DATA_SIZE, UnitOfInformation.KIBIBYTES, "mdi:memory"),
    "duration": (
        SensorDeviceClass.DURATION,
        UnitOfTime.MILLISECONDS,
        "mdi:timer-outline",
    ),
    "attempts": (None, None, "mdi:counter"),
}


async def async_setup_entry(hass, entry, async_add_entities):
    # 0.2.0 exposed the same instant twice. Keep the old text state by ID
    # for existing dashboards, outside the device's list of measurements.
    registry = er.async_get(hass)
    legacy_id = registry.async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_success_local"
    )
    legacy = registry.async_get(legacy_id) if legacy_id else None
    async_add_entities(
        MeterSensor(entry.runtime_data, key)
        for key in SENSORS
        if key != "success_local"
        or (legacy and legacy.config_entry_id == entry.entry_id)
    )


class MeterSensor(MeterEntity, SensorEntity):
    def __init__(self, meter, key):
        super().__init__(meter, key)
        (
            self._attr_device_class,
            self._attr_native_unit_of_measurement,
            self._attr_icon,
        ) = SENSORS[key]
        if key in ("status", "last_error"):
            self._attr_options = list(STATES)
        if key == "day_start":
            self._attr_suggested_display_precision = 3
        if key == "total":
            self._attr_state_class = SensorStateClass.TOTAL
            self._attr_suggested_display_precision = 3
        if key in SELECTABLE:
            self._attr_entity_registry_enabled_default = key in meter.entry.options.get(
                "periods", SELECTABLE
            )
        if key == "success_local":
            self._attr_device_info = None
        if key not in ("last_success", "status", "total", "delta", *SELECTABLE):
            self._attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self):
        if self.key in ("total", "delta", "day_start", "base_time", *SELECTABLE):
            return self.meter.water.value(self.key)
        if self.key in (
            "last_error",
            "error_time",
            "start",
            "last_attempt",
            "cycles",
            "attempts",
            "duration",
            "successes",
            "failures",
            "rate",
            "streak",
        ):
            return self.meter.water.diagnostic(self.key)
        if self.key == "success_local":
            stamp = self.meter.last_success
            if stamp is None:
                return None
            return dt_util.as_local(stamp).strftime(
                "%d.%m.%Y %H:%M:%S"
                if self.hass.config.language == "de"
                else "%Y-%m-%d %H:%M:%S"
            )
        if self.key == "size":
            return round(self.meter.size / 1024, 1)
        if self.key == "value" and self.meter.value is not None:
            return Decimal(self.meter.last.exact or f"{self.meter.value:.3f}")
        return getattr(self.meter, self.key)
