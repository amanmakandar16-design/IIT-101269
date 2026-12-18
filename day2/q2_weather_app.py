import requests

city = input("Enter city name: ").strip()

geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={city}&count=1&format=json"
geo_response = requests.get(geo_url)

if geo_response.status_code == 200:
    geo_data = geo_response.json()
    if "results" in geo_data and len(geo_data["results"]) > 0:
        location = geo_data["results"][0]
        lat = location["latitude"]
        lon = location["longitude"]
        city_name = location["name"]
        country = location.get("country", "")

        weather_url = (
            f"https://api.open-meteo.com/v1/forecast?"
            f"latitude={lat}&longitude={lon}&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max&timezone=auto"
        )
        weather_response = requests.get(weather_url)

        if weather_response.status_code == 200:
            data = weather_response.json()["daily"]
            print(f"\n7-Day Weather Forecast for {city_name}, {country}:")
            for i in range(len(data["time"])):
                print(
                    f"{data['time'][i]} | "
                    f"Max: {data['temperature_2m_max'][i]}°C | "
                    f"Min: {data['temperature_2m_min'][i]}°C | "
                    f"Rain Chance: {data['precipitation_probability_max'][i]}%"
                )
        else:
            print("Failed to fetch weather forecast.")
    else:
        print(f"City '{city}' not found.")
else:
    print("Error connecting to the geocoding service.")