"""Constants for the China Weather Radar integration."""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "china_weather_radar"

DEFAULT_NAME = "China Weather Radar"
DEFAULT_RADAR_URL = (
    "https://products.weather.com.cn/product/radar1/index/procode/"
    "JC_RADAR_AZ9230_JB_V3.shtml"
)
DEFAULT_SCAN_INTERVAL = timedelta(minutes=5)
DEFAULT_SCAN_INTERVAL_MINUTES = 5

CONF_SCAN_INTERVAL_MINUTES = "scan_interval_minutes"

ATTR_IMAGE_NAME = "image_name"
ATTR_IMAGE_URL = "image_url"
ATTR_OBSERVED_AT = "observed_at"
ATTR_RADAR_URL = "radar_url"
