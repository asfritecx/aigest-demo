from dataclasses import dataclass
from typing import Dict, Optional

import requests

from config.settings import Settings


@dataclass
class Weather:
    city: str
    temperature: float
    condition: str
    units: str


class WeatherClient:
    """Client for the Open-Meteo weather API."""

    class UnknownCity(Exception):
        """Raised when the city cannot be found via geocoding."""

    class NetworkError(Exception):
        """Raised on HTTP or network failures."""

    # Mapping of Open-Meteo weather codes to short human-readable conditions.
    WEATHER_CODES: Dict[int, str] = {
        0: "clear sky",
        1: "mainly clear",
        2: "partly cloudy",
        3: "overcast",
        45: "foggy",
        48: "rime fog",
        51: "light drizzle",
        53: "moderate drizzle",
        55: "dense drizzle",
        61: "slight rain",
        63: "moderate rain",
        65: "heavy rain",
        71: "slight snow",
        73: "moderate snow",
        75: "heavy snow",
        80: "slight rain showers",
        81: "moderate rain showers",
        82: "violent rain showers",
        95: "thunderstorm",
    }

    GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
    FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._http = requests.Session()

    def fetch(self, city: str) -> Weather:
        """Resolve *city* to coordinates and return the current weather."""
        latitude, longitude, resolved_name = self._geocode(city)
        units_param = "celsius" if self._settings.units == "metric" else "fahrenheit"
        try:
            resp = self._http.get(
                self.FORECAST_URL,
                params={
                    "latitude": latitude,
                    "longitude": longitude,
                    "current_weather": "true",
                    "temperature_unit": units_param,
                },
                timeout=self._settings.timeout_seconds,
            )
            resp.raise_for_status()
        except requests.RequestException as e:
            raise self.NetworkError(
                f"Failed to fetch forecast for {city!r}: {e}"
            ) from e

        data = resp.json()
        if "current_weather" not in data:
            raise self.NetworkError(
                f"Unexpected forecast response for {city!r}: missing 'current_weather'"
            )

        current = data["current_weather"]
        temperature = current["temperature"]
        weather_code = current.get("weathercode", 0)
        condition = self.WEATHER_CODES.get(weather_code, "unknown")
        return Weather(
            city=resolved_name,
            temperature=temperature,
            condition=condition,
            units=self._settings.units,
        )

    def _geocode(self, city: str):
        """Return (latitude, longitude, resolved_name) for the given city."""
        try:
            resp = self._http.get(
                self.GEOCODING_URL,
                params={"name": city, "count": 1},
                timeout=self._settings.timeout_seconds,
            )
            resp.raise_for_status()
        except requests.RequestException as e:
            raise self.NetworkError(
                f"Failed to geocode city {city!r}: {e}"
            ) from e

        data = resp.json()
        results = data.get("results")
        if not results:
            raise self.UnknownCity(f"City not found: {city!r}")

        result = results[0]
        return (
            result["latitude"],
            result["longitude"],
            result.get("name", city),
        )
