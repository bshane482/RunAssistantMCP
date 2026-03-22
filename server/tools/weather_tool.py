import os
import requests

# Load API key
WEATHER_KEY = os.environ.get("WEATHER_API_KEY")
if not WEATHER_KEY:
    raise RuntimeError("WEATHER_API_KEY is required")


def get_weather_for_coords(lat: float, lng: float):
    """
    Gets the current weather for specific coordinates (latitude/longitude)
    from weatherapi.com.
    """

    url = "https://api.weatherapi.com/v1/current.json"
    params = {
        "key": WEATHER_KEY,
        "q": f"{lat},{lng}",
        "aqi": "no"
    }

    r = requests.get(url, params=params)
    r.raise_for_status()
    data = r.json()

    weather = data["current"]
    location = data["location"]

    return {
        "temp_f": weather["temp_f"],
        "conditions": weather["condition"]["text"],
        "wind_speed_mph": weather["wind_mph"],
        "feels_like_f": weather["feelslike_f"],
        "location": location["name"],
        "raw": data
    }


def get_weather_for_place(place: str):
    """
    Get the current weather for any place name from weatherapi.com;
    includes city name, ZIP code, etc.
    """

    url = "https://api.weatherapi.com/v1/current.json"
    params = {
        "key": WEATHER_KEY,
        "q": place,
        "aqi": "no"
    }

    r = requests.get(url, params=params)
    r.raise_for_status()
    data = r.json()

    weather = data["current"]
    location = data["location"]

    return {
        "place": location["name"],
        "temp_f": weather["temp_f"],
        "conditions": weather["condition"]["text"],
        "wind_speed_mph": weather["wind_mph"],
        "feels_like_f": weather["feelslike_f"],
        "raw": data
    }
