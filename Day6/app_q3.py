import os
import requests
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

from appcsv import GROQ_API_KEY

from appcsv import GROQ_API_KEY

# 1. Load GROQ_API_KEY from your .env file
load_dotenv()
WEATHER_API_KEY = os.getenv("WEATHER_API_KEY")

# 2. Page setup
st.set_page_config(page_title="AI Weather Explainer", page_icon="🌤️")
st.title("🌤️ AI Weather Explainer")

# 3. Take city name input from user
city = st.text_input("Enter city name:", placeholder="e.g., Pune, Mumbai, London")

if st.button("Get Weather") and city:
    if not  GROQ_API_KEY:
        st.error("GROQ_API_KEY not found in your .env file.")
        st.stop()

    # Step A: Convert city name into latitude & longitude
    geo_response = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": city, "count": 1},
    ).json()

    if "results" not in geo_response:
        st.error("City not found. Please check the spelling.")
        st.stop()

    location = geo_response["results"][0]
    lat = location["latitude"]
    lon = location["longitude"]
    full_city_name = f"{location['name']}, {location.get('country', '')}"

    # Step B: Fetch current weather from Open-Meteo Weather API
    weather_response = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m,relative_humidity_2m,apparent_temperature,wind_speed_10m,weather_code",
        },
    ).json()

    current_weather = weather_response["current"]

    # Show raw weather metrics on screen
    st.subheader(f"Current Weather in {full_city_name}")
    col1, col2, col3 = st.columns(3)
    col1.metric("Temperature", f"{current_weather['temperature_2m']} °C")
    col2.metric("Humidity", f"{current_weather['relative_humidity_2m']} %")
    col3.metric("Wind Speed", f"{current_weather['wind_speed_10m']} km/h")

    # Step C: Use Groq LLM to explain the weather in simple English
    client = Groq(api_key=GROQ_API_KEY)
    prompt = (
        f"Explain the current weather in {full_city_name} in simple, everyday English "
        f"(3 to 4 short sentences). Mention how it feels outside and any simple advice "
        f"like carrying an umbrella or wearing light clothes.\n\n"
        f"Raw Weather Data: {current_weather}"
    )

    with st.spinner("Generating simple explanation..."):
        chat_completion = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.5,
        )

    st.subheader("Simple English Explanation")
    st.info(chat_completion.choices[0].message.content)