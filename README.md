# China Weather Radar

Home Assistant custom integration for China Weather radar product pages. It creates a camera entity that always displays the latest parsed radar PNG.

Default radar page:

```text
https://products.weather.com.cn/product/radar1/index/procode/JC_RADAR_AZ9230_JB_V3.shtml
```

## Install

Copy `custom_components/china_weather_radar` into your Home Assistant `custom_components` directory, then restart Home Assistant.

## Configure

Go to **Settings -> Devices & services -> Add integration** and search for **China Weather Radar**.

You can paste either a full URL or a host/path without the scheme. For example:

```text
products.weather.com.cn/product/radar1/index/procode/JC_RADAR_AZ9230_JB_V3.shtml
```

The integration validates that the page contains a timestamped radar PNG such as:

```text
z_rada_c_babj_20260707154404_p_dor_z9230_cref_20260707_153558.png
```

## Dashboard Card

Use Home Assistant's built-in Picture Entity card:

```yaml
type: picture-entity
entity: camera.china_weather_radar_radar
show_name: false
show_state: false
camera_view: auto
```

The camera attributes include the parsed `image_url`, `image_name`, `observed_at`, and source `radar_url`.
