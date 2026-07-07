"""Config flow for China Weather Radar."""

from __future__ import annotations

import asyncio
from typing import Any
from urllib.parse import urlparse

from aiohttp import ClientError
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_NAME, CONF_URL
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    CONF_SCAN_INTERVAL_MINUTES,
    DEFAULT_NAME,
    DEFAULT_RADAR_URL,
    DEFAULT_SCAN_INTERVAL_MINUTES,
    DOMAIN,
)
from .coordinator import async_fetch_text
from .parser import extract_latest_radar_image, normalize_radar_url


class CannotConnect(Exception):
    """Error to indicate we cannot connect."""


class NoRadarImage(Exception):
    """Error to indicate no radar image was found."""


class ChinaWeatherRadarConfigFlow(
    config_entries.ConfigFlow,
    domain=DOMAIN,
):
    """Handle a config flow for China Weather Radar."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> ChinaWeatherRadarOptionsFlow:
        """Create the options flow."""
        return ChinaWeatherRadarOptionsFlow()

    async def async_step_user(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> FlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            name = user_input[CONF_NAME].strip() or DEFAULT_NAME
            url = normalize_radar_url(user_input[CONF_URL])

            if not _looks_like_http_url(url):
                errors["base"] = "invalid_url"
            else:
                try:
                    await _async_validate_radar_url(self.hass, url)
                except CannotConnect:
                    errors["base"] = "cannot_connect"
                except NoRadarImage:
                    errors["base"] = "no_radar_image"
                else:
                    await self.async_set_unique_id(url)
                    self._abort_if_unique_id_configured()
                    return self.async_create_entry(
                        title=name,
                        data={
                            CONF_NAME: name,
                            CONF_URL: url,
                            CONF_SCAN_INTERVAL_MINUTES: DEFAULT_SCAN_INTERVAL_MINUTES,
                        },
                    )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Optional(CONF_NAME, default=DEFAULT_NAME): str,
                    vol.Optional(CONF_URL, default=DEFAULT_RADAR_URL): str,
                }
            ),
            errors=errors,
        )


class ChinaWeatherRadarOptionsFlow(config_entries.OptionsFlow):
    """Handle China Weather Radar options."""

    async def async_step_init(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> FlowResult:
        """Manage options."""
        errors: dict[str, str] = {}

        if user_input is not None:
            url = normalize_radar_url(user_input[CONF_URL])
            scan_interval = int(user_input[CONF_SCAN_INTERVAL_MINUTES])

            if not _looks_like_http_url(url):
                errors["base"] = "invalid_url"
            else:
                try:
                    await _async_validate_radar_url(self.hass, url)
                except CannotConnect:
                    errors["base"] = "cannot_connect"
                except NoRadarImage:
                    errors["base"] = "no_radar_image"
                else:
                    return self.async_create_entry(
                        title="",
                        data={
                            CONF_URL: url,
                            CONF_SCAN_INTERVAL_MINUTES: scan_interval,
                        },
                    )

        current_url = self.config_entry.options.get(
            CONF_URL,
            self.config_entry.data.get(CONF_URL, DEFAULT_RADAR_URL),
        )
        current_interval = self.config_entry.options.get(
            CONF_SCAN_INTERVAL_MINUTES,
            self.config_entry.data.get(
                CONF_SCAN_INTERVAL_MINUTES,
                DEFAULT_SCAN_INTERVAL_MINUTES,
            ),
        )

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Optional(CONF_URL, default=current_url): str,
                    vol.Optional(
                        CONF_SCAN_INTERVAL_MINUTES,
                        default=current_interval,
                    ): vol.All(vol.Coerce(int), vol.Range(min=1, max=60)),
                }
            ),
            errors=errors,
        )


async def _async_validate_radar_url(hass: HomeAssistant, url: str) -> None:
    session = async_get_clientsession(hass)
    try:
        page_html = await async_fetch_text(session, url)
    except (TimeoutError, ClientError, asyncio.TimeoutError) as err:
        raise CannotConnect from err

    if extract_latest_radar_image(page_html, url) is None:
        raise NoRadarImage


def _looks_like_http_url(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)
