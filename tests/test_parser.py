"""Tests for the radar page parser."""

from pathlib import Path
import importlib.util
import sys


PARSER_PATH = (
    Path(__file__).parents[1]
    / "custom_components"
    / "china_weather_radar"
    / "parser.py"
)
spec = importlib.util.spec_from_file_location("radar_parser", PARSER_PATH)
assert spec is not None
radar_parser = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = radar_parser
assert spec.loader is not None
spec.loader.exec_module(radar_parser)

extract_latest_radar_image = radar_parser.extract_latest_radar_image
normalize_radar_url = radar_parser.normalize_radar_url


def test_normalize_radar_url_adds_https() -> None:
    assert (
        normalize_radar_url(
            "products.weather.com.cn/product/radar1/index/procode/"
            "JC_RADAR_AZ9230_JB_V3.shtml"
        )
        == "https://products.weather.com.cn/product/radar1/index/procode/"
        "JC_RADAR_AZ9230_JB_V3.shtml"
    )


def test_extract_latest_radar_image_from_options() -> None:
    html = """
    <select>
      <option value="https://pi.weather.com.cn/i/product/pic/sl/z_rada_c_babj_20260707154404_p_dor_z9230_cref_20260707_153558.png">2026年07月07日23时35分</option>
      <option value="https://pi.weather.com.cn/i/product/pic/sl/z_rada_c_babj_20260707155454_p_dor_z9230_cref_20260707_154715.png">2026年07月07日23时47分</option>
      <option value="https://i.i8tq.com/radar/play.png">icon</option>
    </select>
    """

    image = extract_latest_radar_image(
        html,
        "https://products.weather.com.cn/product/radar1/index/procode/JC_RADAR_AZ9230_JB_V3.shtml",
    )

    assert image is not None
    assert (
        image.name
        == "z_rada_c_babj_20260707155454_p_dor_z9230_cref_20260707_154715.png"
    )
    assert image.label == "2026年07月07日23时47分"


def test_extract_latest_radar_image_handles_protocol_relative_urls() -> None:
    html = """
    <option bigPic="//pi.weather.com.cn/i/product/pic/sl/z_rada_c_babj_20260707154404_p_dor_z9230_cref_20260707_153558.png">latest</option>
    """

    image = extract_latest_radar_image(
        html,
        "https://products.weather.com.cn/product/radar1/index/procode/JC_RADAR_AZ9230_JB_V3.shtml",
    )

    assert image is not None
    assert image.url.startswith("https://pi.weather.com.cn/")
