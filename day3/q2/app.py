import json
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen

import streamlit as st


GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    56: "Light freezing drizzle",
    57: "Dense freezing drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    66: "Light freezing rain",
    67: "Heavy freezing rain",
    71: "Slight snow",
    73: "Moderate snow",
    75: "Heavy snow",
    77: "Snow grains",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    85: "Slight snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}


def _get_json(url: str, params: dict[str, object]) -> dict[str, object]:
    request_url = f"{url}?{urlencode(params)}"
    with urlopen(request_url, timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))


def get_current_weather(city: str) -> tuple[str, str, dict[str, object]]:
    """Look up a city and return its display name, country, and current conditions."""
    location_data = _get_json(
        GEOCODING_URL,
        {"name": city, "count": 1, "language": "en", "format": "json"},
    )
    locations = location_data.get("results")
    if not locations:
        raise ValueError(f"No location found for '{city}'. Check the spelling and try again.")

    location = locations[0]
    weather_data = _get_json(
        WEATHER_URL,
        {
            "latitude": location["latitude"],
            "longitude": location["longitude"],
            "current": (
                "temperature_2m,relative_humidity_2m,apparent_temperature,"
                "is_day,precipitation,weather_code,wind_speed_10m"
            ),
            "timezone": "auto",
        },
    )
    current = weather_data.get("current")
    if not current:
        raise ValueError("Current weather data is unavailable for this location.")
    current.update(
        {
            f"{name}_unit": unit
            for name, unit in weather_data.get("current_units", {}).items()
        }
    )
    country = location.get("country", "")
    return str(location["name"]), str(country), current


st.set_page_config(page_title="City Weather", page_icon="🌤️")
st.title("City Weather")

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if "logged_out" not in st.session_state:
    st.session_state.logged_out = False

if st.session_state.logged_out:
    st.success("Thanks for using City Weather!")
    if st.button("Log in again"):
        st.session_state.logged_out = False
        st.rerun()
elif not st.session_state.authenticated:
    st.write("Sign in to check the current weather in any city.")
    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log in", type="primary")

    if submitted:
        if username and password and username == password:
            st.session_state.authenticated = True
            st.session_state.logged_out = False
            st.rerun()
        else:
            st.error("Invalid login. For this demo, use the same non-empty value for both fields.")
else:
    st.write("Enter a city to see its current weather.")
    with st.form("weather_form"):
        city = st.text_input("City name", placeholder="e.g. Tokyo")
        search_submitted = st.form_submit_button("Get weather", type="primary")

    if search_submitted:
        if not city.strip():
            st.error("Enter a city name.")
        else:
            try:
                city_name, country, current = get_current_weather(city.strip())
            except (URLError, TimeoutError, json.JSONDecodeError, KeyError, ValueError) as error:
                st.error(f"Could not load weather: {error}")
            else:
                place = ", ".join(part for part in (city_name, country) if part)
                st.subheader(f"Weather in {place}")
                st.caption(f"Local time: {current.get('time', 'Unavailable')}")
                weather_code = current.get("weather_code")
                st.write(WEATHER_CODES.get(weather_code, "Conditions unavailable"))

                temperature_unit = current.get("temperature_2m_unit", "°C")
                wind_unit = current.get("wind_speed_10m_unit", "km/h")
                precipitation_unit = current.get("precipitation_unit", "mm")
                first, second, third = st.columns(3)
                first.metric(
                    "Temperature",
                    f"{current['temperature_2m']} {temperature_unit}",
                    help="Current air temperature",
                )
                second.metric("Feels like", f"{current['apparent_temperature']} {temperature_unit}")
                third.metric("Humidity", f"{current['relative_humidity_2m']}%")

                fourth, fifth = st.columns(2)
                fourth.metric("Wind", f"{current['wind_speed_10m']} {wind_unit}")
                fifth.metric(
                    "Precipitation",
                    f"{current['precipitation']} {precipitation_unit}",
                )

    if st.button("Log out"):
        st.session_state.authenticated = False
        st.session_state.logged_out = True
        st.rerun()
