from __future__ import annotations

import os
from typing import TypedDict

import requests
import streamlit as st

from tracker.schema import WeatherMapped


class WeatherResult(TypedDict):
    weather_source: str
    weather_condition_raw: str
    weather: WeatherMapped


def _get_home_coords() -> tuple[float, float]:
    # Prefer Streamlit secrets; fall back to environment variables for local debugging.
    lat = None
    lon = None

    if hasattr(st, "secrets"):
        try:
            lat = st.secrets["HOME_LAT"]  # type: ignore[index]
            lon = st.secrets["HOME_LON"]  # type: ignore[index]
        except Exception:
            lat = None
            lon = None

    lat = float(lat) if lat is not None else float(os.getenv("HOME_LAT")) if os.getenv("HOME_LAT") else None
    lon = float(lon) if lon is not None else float(os.getenv("HOME_LON")) if os.getenv("HOME_LON") else None

    if lat is None or lon is None:
        raise RuntimeError(
            "Missing home coordinates. Set `HOME_LAT`/`HOME_LON` in Streamlit secrets.toml or environment variables."
        )

    return float(lat), float(lon)


def _map_weather(cloud_cover_pct: float | None, weather_code: int | None) -> WeatherMapped:
    weather_code_map: dict[int, str] = {
        0: "Clear sky",
        1: "Mainly clear, partly cloudy, and overcast",
        2: "Mainly clear, partly cloudy, and overcast",
        3: "Mainly clear, partly cloudy, and overcast",
        45: "Fog and depositing rime fog",
        48: "Fog and depositing rime fog",
        51: "Drizzle: Light, moderate, and dense intensity",
        53: "Drizzle: Light, moderate, and dense intensity",
        55: "Drizzle: Light, moderate, and dense intensity",
        56: "Freezing Drizzle: Light and dense intensity",
        57: "Freezing Drizzle: Light and dense intensity",
        61: "Rain: Slight, moderate and heavy intensity",
        63: "Rain: Slight, moderate and heavy intensity",
        65: "Rain: Slight, moderate and heavy intensity",
        66: "Freezing Rain: Light and heavy intensity",
        67: "Freezing Rain: Light and heavy intensity",
        71: "Snow fall: Slight, moderate, and heavy intensity",
        73: "Snow fall: Slight, moderate, and heavy intensity",
        75: "Snow fall: Slight, moderate, and heavy intensity",
        77: "Snow grains",
        80: "Rain showers: Slight, moderate, and violent",
        81: "Rain showers: Slight, moderate, and violent",
        82: "Rain showers: Slight, moderate, and violent",
        85: "Snow showers slight and heavy",
        86: "Snow showers slight and heavy",
        95: "Thunderstorm: Slight or moderate",
        96: "Thunderstorm with slight and heavy hail",
        99: "Thunderstorm with slight and heavy hail",
    }

    if weather_code is not None:
        return weather_code_map.get(weather_code, "Unknown weather code")

    # open-meteo cloud_cover is roughly % (0..100).
    if cloud_cover_pct is not None:
        if cloud_cover_pct <= 20:
            return "Clear sky"
        if cloud_cover_pct >= 60:
            return "Mainly clear, partly cloudy, and overcast"
        return "Unknown weather code"

    return "Unknown weather code"


def fetch_weather_for_fixed_home() -> WeatherResult:
    home_lat, home_lon = _get_home_coords()

    # Using open-meteo (no API key) and scraping via HTTPS requests.
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": home_lat,
        "longitude": home_lon,
        "current_weather": "true",
        "hourly": "cloud_cover",
        "timezone": "UTC",
    }

    resp = requests.get(url, params=params, timeout=20)
    resp.raise_for_status()
    data = resp.json()

    current = data.get("current_weather") or {}
    weather_code = current.get("weathercode")

    cloud_cover_pct: float | None = None
    hourly = data.get("hourly") or {}
    cloud_covers = hourly.get("cloud_cover")
    if isinstance(cloud_covers, list) and cloud_covers:
        # Prefer the cloud cover near "now" if possible; otherwise just take the first value.
        # open-meteo returns hourly arrays aligned with "time" but we keep this simple.
        cloud_cover_pct = float(cloud_covers[0])

    mapped = _map_weather(cloud_cover_pct=cloud_cover_pct, weather_code=weather_code)
    raw = f"cloud_cover={cloud_cover_pct if cloud_cover_pct is not None else 'NA'}%;weathercode={weather_code if weather_code is not None else 'NA'}"

    return {
        "weather_source": "auto_web",
        "weather_condition_raw": raw,
        "weather": mapped,
    }

