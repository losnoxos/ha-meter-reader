"""Two expiring images. No request path from a dashboard to the camera."""

from homeassistant.components.image import ImageEntity
from homeassistant.const import EntityCategory
from homeassistant.core import callback

from .entity import MeterEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(
        MeterImage(entry.runtime_data, key) for key in ("raw", "overlay")
    )


class MeterImage(MeterEntity, ImageEntity):
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, meter, key):
        ImageEntity.__init__(self, meter.hass)
        MeterEntity.__init__(self, meter, key)
        self._attr_content_type = "image/jpeg" if key == "raw" else "image/png"
        self._attr_image_last_updated = meter.image_time if self.available else None

    @property
    def available(self):
        return getattr(self.meter, self.key) is not None

    @callback
    def changed(self):
        self._attr_image_last_updated = (
            self.meter.image_time if self.available else None
        )
        super().changed()

    async def async_image(self):
        return getattr(self.meter, self.key)
