"""Camera platform for China Weather Radar."""

from __future__ import annotations

from aiohttp import ClientError

from homeassistant.components.camera import Camera
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    ATTR_IMAGE_NAME,
    ATTR_IMAGE_URL,
    ATTR_OBSERVED_AT,
    ATTR_RADAR_URL,
    DEFAULT_NAME,
    DOMAIN,
)
from .coordinator import (
    ChinaWeatherRadarCoordinator,
    RadarData,
    async_fetch_bytes,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the radar camera entity."""
    coordinator: ChinaWeatherRadarCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([ChinaWeatherRadarCamera(coordinator, entry)])


class ChinaWeatherRadarCamera(CoordinatorEntity[ChinaWeatherRadarCoordinator], Camera):
    """Camera that exposes the latest China Weather radar image."""

    _attr_has_entity_name = True
    _attr_translation_key = "radar"

    def __init__(
        self,
        coordinator: ChinaWeatherRadarCoordinator,
        entry: ConfigEntry,
    ) -> None:
        """Initialize the camera."""
        super().__init__(coordinator)
        Camera.__init__(self)
        self.content_type = "image/png"
        self._attr_unique_id = f"{entry.entry_id}_radar"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": entry.data.get(CONF_NAME, DEFAULT_NAME),
            "manufacturer": "China Weather",
        }

    @property
    def extra_state_attributes(self) -> dict[str, str | None]:
        """Return radar metadata."""
        data = self.coordinator.data
        if data is None:
            return {ATTR_RADAR_URL: self.coordinator.radar_url}
        image = data.image
        return {
            ATTR_RADAR_URL: data.radar_url,
            ATTR_IMAGE_URL: image.url,
            ATTR_IMAGE_NAME: image.name,
            ATTR_OBSERVED_AT: image.timestamp.isoformat() if image.timestamp else None,
        }

    async def async_camera_image(
        self,
        width: int | None = None,
        height: int | None = None,
    ) -> bytes | None:
        """Return the latest radar image bytes."""
        data: RadarData | None = self.coordinator.data
        if data is None:
            return None

        try:
            return await async_fetch_bytes(self.coordinator.session, data.image.url)
        except (TimeoutError, ClientError):
            return None
