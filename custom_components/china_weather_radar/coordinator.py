"""Data coordinator for China Weather Radar."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import timedelta
import logging

from aiohttp import ClientError, ClientSession

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CONF_SCAN_INTERVAL_MINUTES,
    DEFAULT_RADAR_URL,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL_MINUTES,
    DOMAIN,
)
from .parser import RadarImage, extract_latest_radar_image, normalize_radar_url

_LOGGER = logging.getLogger(__name__)

REQUEST_TIMEOUT = 20


@dataclass(frozen=True, slots=True)
class RadarData:
    """Latest radar page data."""

    radar_url: str
    image: RadarImage


class ChinaWeatherRadarCoordinator(DataUpdateCoordinator[RadarData]):
    """Fetch and parse the latest radar image."""

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize the coordinator."""
        self.config_entry = entry
        self.session = async_get_clientsession(hass)
        interval = _get_update_interval(entry)
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=interval,
            config_entry=entry,
        )

    @property
    def radar_url(self) -> str:
        """Return configured radar page URL."""
        return normalize_radar_url(
            self.config_entry.options.get(
                CONF_URL,
                self.config_entry.data.get(CONF_URL, DEFAULT_RADAR_URL),
            )
        )

    async def _async_update_data(self) -> RadarData:
        """Fetch data from the radar page."""
        try:
            html = await async_fetch_text(self.session, self.radar_url)
        except (TimeoutError, ClientError, asyncio.TimeoutError) as err:
            raise UpdateFailed(f"Unable to fetch radar page: {err}") from err

        image = extract_latest_radar_image(html, self.radar_url)
        if image is None:
            raise UpdateFailed("Radar page did not contain a radar PNG image")

        return RadarData(radar_url=self.radar_url, image=image)


async def async_fetch_text(session: ClientSession, url: str) -> str:
    """Fetch a text URL."""
    async with asyncio.timeout(REQUEST_TIMEOUT):
        async with session.get(url) as response:
            response.raise_for_status()
            return await response.text(errors="ignore")


async def async_fetch_bytes(session: ClientSession, url: str) -> bytes:
    """Fetch bytes from a URL."""
    async with asyncio.timeout(REQUEST_TIMEOUT):
        async with session.get(url) as response:
            response.raise_for_status()
            return await response.read()


def _get_update_interval(entry: ConfigEntry) -> timedelta:
    minutes = entry.options.get(
        CONF_SCAN_INTERVAL_MINUTES,
        entry.data.get(CONF_SCAN_INTERVAL_MINUTES, DEFAULT_SCAN_INTERVAL_MINUTES),
    )
    try:
        minutes = int(minutes)
    except (TypeError, ValueError):
        return DEFAULT_SCAN_INTERVAL
    return timedelta(minutes=max(1, minutes))
