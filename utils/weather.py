"""Live weather + soil data from Open-Meteo (free, no API key)."""
import pandas as pd
import requests
import streamlit as st

BASE = "https://api.open-meteo.com/v1/forecast"
TZ = "Asia/Kolkata"

WMO = {
    0: ("Clear sky", "☀️"), 1: ("Mainly clear", "🌤️"), 2: ("Partly cloudy", "⛅"), 3: ("Overcast", "☁️"),
    45: ("Fog", "🌫️"), 48: ("Rime fog", "🌫️"), 51: ("Light drizzle", "🌦️"), 53: ("Drizzle", "🌦️"),
    55: ("Dense drizzle", "🌦️"), 61: ("Light rain", "🌧️"), 63: ("Rain", "🌧️"), 65: ("Heavy rain", "🌧️"),
    80: ("Rain showers", "🌦️"), 81: ("Heavy showers", "🌧️"), 82: ("Violent showers", "⛈️"),
    95: ("Thunderstorm", "⛈️"), 96: ("Thunderstorm + hail", "⛈️"), 99: ("Severe thunderstorm", "⛈️"),
}


def describe(code):
    try:
        return WMO.get(int(code), ("—", "🌡️"))
    except (TypeError, ValueError):
        return ("—", "🌡️")


def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return float("nan")


@st.cache_data(ttl=600, show_spinner="Fetching live weather for all districts…")
def fetch_districts(lats: tuple, lons: tuple) -> pd.DataFrame:
    """One API call for all districts. Returns one row per district, same order as input."""
    params = {
        "latitude": ",".join(map(str, lats)),
        "longitude": ",".join(map(str, lons)),
        "current": "temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,wind_speed_10m",
        "hourly": "soil_moisture_3_to_9cm,soil_temperature_6cm",
        "daily": "precipitation_sum,precipitation_probability_max,uv_index_max",
        "timezone": TZ,
        "forecast_days": 1,
    }
    r = requests.get(BASE, params=params, timeout=25)
    r.raise_for_status()
    data = r.json()
    if isinstance(data, dict):
        data = [data]
    rows = []
    for d in data:
        cur, hr, day = d["current"], d["hourly"], d["daily"]
        key = cur["time"][:13] + ":00"
        i = hr["time"].index(key) if key in hr["time"] else 0
        rows.append(dict(
            temp=_f(cur.get("temperature_2m")), feels=_f(cur.get("apparent_temperature")),
            humidity=_f(cur.get("relative_humidity_2m")), rain_now=_f(cur.get("precipitation")),
            wind=_f(cur.get("wind_speed_10m")), code=cur.get("weather_code"),
            soil_moist=_f(hr["soil_moisture_3_to_9cm"][i]), soil_temp=_f(hr["soil_temperature_6cm"][i]),
            rain_day=_f(day["precipitation_sum"][0]), rain_prob=_f(day["precipitation_probability_max"][0]),
            uv=_f(day["uv_index_max"][0]),
        ))
    return pd.DataFrame(rows)


@st.cache_data(ttl=1800, show_spinner=False)
def fetch_forecast(lat: float, lon: float) -> pd.DataFrame:
    """7-day daily forecast for one location."""
    params = {
        "latitude": lat, "longitude": lon, "timezone": TZ, "forecast_days": 7,
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,"
                 "precipitation_probability_max,et0_fao_evapotranspiration",
    }
    r = requests.get(BASE, params=params, timeout=25)
    r.raise_for_status()
    d = r.json()["daily"]
    out = pd.DataFrame({
        "date": pd.to_datetime(d["time"]), "tmax": d["temperature_2m_max"], "tmin": d["temperature_2m_min"],
        "rain": d["precipitation_sum"], "prob": d["precipitation_probability_max"],
        "et0": d["et0_fao_evapotranspiration"],
    })
    out["day"] = out["date"].dt.strftime("%a %d")
    return out
