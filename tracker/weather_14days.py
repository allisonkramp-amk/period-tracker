import openmeteo_requests

import pandas as pd
import requests_cache
from retry_requests import retry
import os
import streamlit as st
import datetime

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


# Setup the Open-Meteo API client with cache and retry on error
cache_session = requests_cache.CachedSession('.cache', expire_after = 3600)
retry_session = retry(cache_session, retries = 5, backoff_factor = 0.2)
openmeteo = openmeteo_requests.Client(session = retry_session)

home_lat, home_lon = _get_home_coords()



def _map_weather_code_to_description(weather_code: int) -> str:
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
    return weather_code_map.get(weather_code, "Unknown weather code")


def fetch_weather(date):
    home_lat, home_lon = _get_home_coords()

    if date is None:
        date = datetime.datetime.now().date()
    elif date > datetime.datetime.now().date() or date < (datetime.datetime.now().date() - datetime.timedelta(days=14)):
        raise ValueError("Date is in the future or more than 14 days ago")

    # Make sure all required weather variables are listed here
    # The order of variables in hourly or daily is important to assign them correctly below
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": home_lat,
        "longitude": home_lon,
	    "daily": ["weather_code", "temperature_2m_mean", "apparent_temperature_mean", "cloud_cover_mean", "daylight_duration", "sunshine_duration", "uv_index_max", "rain_sum", "snowfall_sum"],
        "timezone": "America/New_York",
        "past_days": 14,
        "forecast_days": 1,
        "wind_speed_unit": "mph",
        "temperature_unit": "fahrenheit",
        "precipitation_unit": "inch",
    }
    responses = openmeteo.weather_api(url, params = params)

    # Process first location. Add a for-loop for multiple locations or weather models
    response = responses[0]
    print(f"Coordinates: {response.Latitude()}°N {response.Longitude()}°E")
    print(f"Elevation: {response.Elevation()} m asl")
    print(f"Timezone difference to GMT+0: {response.UtcOffsetSeconds()}s")

    # Process daily data. The order of variables needs to be the same as requested.
    daily = response.Daily()
    daily_weather_code = daily.Variables(0).ValuesAsNumpy()
    daily_temperature_2m_mean = daily.Variables(1).ValuesAsNumpy()
    daily_apparent_temperature_mean = daily.Variables(2).ValuesAsNumpy()
    daily_cloud_cover_mean = daily.Variables(3).ValuesAsNumpy()
    daily_daylight_duration = daily.Variables(4).ValuesAsNumpy()
    daily_sunshine_duration = daily.Variables(5).ValuesAsNumpy()
    daily_uv_index_max = daily.Variables(6).ValuesAsNumpy()
    daily_rain_sum = daily.Variables(7).ValuesAsNumpy()
    daily_snowfall_sum = daily.Variables(8).ValuesAsNumpy()

    daily_date_range = pd.date_range(
        start = pd.to_datetime(daily.Time(), unit = "s", utc = True),
        end =  pd.to_datetime(daily.TimeEnd(), unit = "s", utc = True),
        freq = pd.Timedelta(seconds = daily.Interval()),
        inclusive = "left"
    )

    daily_data = {"date": daily_date_range.date}

    daily_data["weather_code"] = daily_weather_code
    daily_data["weather_description"] = [
        _map_weather_code_to_description(int(code)) for code in daily_weather_code
    ]
    daily_data["temperature_2m_mean"] = daily_temperature_2m_mean
    daily_data["apparent_temperature_mean"] = daily_apparent_temperature_mean
    daily_data["cloud_cover_mean"] = daily_cloud_cover_mean
    daily_data["daylight_duration"] = daily_daylight_duration
    daily_data["sunshine_duration"] = daily_sunshine_duration
    daily_data["uv_index_max"] = daily_uv_index_max
    daily_data["rain_sum"] = daily_rain_sum
    daily_data["snowfall_sum"] = daily_snowfall_sum

    daily_dataframe = pd.DataFrame(data = daily_data)
    print("\nDaily data\n", daily_dataframe)

    date_row = daily_dataframe[daily_dataframe["date"] == date].to_dict()

    return {
        "weather_source": "auto_web",
        "weather": date_row,
    }
