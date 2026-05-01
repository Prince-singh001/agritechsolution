import os
import requests


def predict_weather_condition(temperature, humidity, wind_speed, pressure, rainfall, cloud_cover):
    """
    Rule-based weather prediction.
    Agar ML model nahi hai to ye logic basic prediction ke liye kaam karega.
    """

    temperature = float(temperature)
    humidity = float(humidity)
    wind_speed = float(wind_speed)
    pressure = float(pressure)
    rainfall = float(rainfall)

    cloud_cover = cloud_cover.lower()

    if rainfall > 20 or humidity > 85:
        prediction = "Rainy"
        recommendation = (
            "Heavy moisture or rainfall condition detected. Avoid pesticide spraying, "
            "check drainage, and protect crops from waterlogging."
        )

    elif rainfall > 5 or cloud_cover in ["cloudy", "overcast"]:
        prediction = "Cloudy with Rain Chances"
        recommendation = (
            "Rain chances are possible. Farmers should avoid irrigation today and "
            "keep harvested crops covered."
        )

    elif temperature >= 35 and humidity < 45:
        prediction = "Hot and Dry"
        recommendation = (
            "High temperature and low humidity detected. Irrigate crops properly and "
            "avoid field work during peak afternoon hours."
        )

    elif wind_speed > 30:
        prediction = "Windy"
        recommendation = (
            "Strong wind condition detected. Avoid spraying fertilizers or pesticides "
            "and provide support to weak plants."
        )

    elif pressure < 1000:
        prediction = "Unstable Weather"
        recommendation = (
            "Low pressure may indicate weather change. Monitor crops and avoid risky "
            "field operations."
        )

    elif cloud_cover == "clear" and rainfall == 0:
        prediction = "Clear Weather"
        recommendation = (
            "Weather looks clear. Good time for irrigation, field monitoring, and "
            "normal farming activities."
        )

    else:
        prediction = "Moderate Weather"
        recommendation = (
            "Weather condition is moderate. Continue regular farming activities and "
            "monitor soil moisture."
        )

    return prediction, recommendation


def get_current_weather(city=None):
    """
    OpenWeather API se current weather fetch karta hai.
    Agar API key missing hai ya error aata hai to None return karega.
    """

    api_key = os.getenv("OPENWEATHER_API_KEY")
    default_city = os.getenv("DEFAULT_CITY", "Bhopal")

    city = city or default_city

    if not api_key or api_key == "enter your api key here":
        return None

    try:
        url = "https://api.openweathermap.org/data/2.5/weather"

        params = {
            "q": city,
            "appid": api_key,
            "units": "metric"
        }

        response = requests.get(url, params=params, timeout=10)
        data = response.json()

        if response.status_code != 200:
            return None

        current_weather = {
            "city": data.get("name", city),
            "temperature": round(data["main"]["temp"], 1),
            "humidity": data["main"]["humidity"],
            "pressure": data["main"]["pressure"],
            "wind_speed": round(data["wind"]["speed"] * 3.6, 1),
            "condition": data["weather"][0]["main"],
            "description": data["weather"][0]["description"].title()
        }

        return current_weather

    except Exception as e:
        print("Current weather API error:", e)
        return None