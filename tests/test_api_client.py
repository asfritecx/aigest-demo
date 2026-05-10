import pytest
import requests
import requests_mock

from config.settings import Settings
from src.api_client import WeatherClient, Weather


class TestWeatherClient:
    """Tests for WeatherClient using mocked HTTP endpoints."""

    GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
    FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

    @pytest.fixture
    def client(self):
        return WeatherClient(settings=Settings(units="metric", timeout_seconds=5))

    def test_fetch_returns_weather(self, client, requests_mock):
        """Valid geocoding + forecast returns Weather with expected fields."""
        geocode_payload = {
            "results": [
                {
                    "id": 1880252,
                    "name": "Singapore",
                    "latitude": 1.2899175,
                    "longitude": 103.8519072,
                    "country_code": "SG",
                    "timezone": "Asia/Singapore",
                }
            ]
        }
        forecast_payload = {
            "current_weather": {
                "temperature": 29.4,
                "weathercode": 2,
                "windspeed": 11.2,
                "winddirection": 200,
            }
        }

        requests_mock.get(self.GEOCODING_URL, json=geocode_payload)
        requests_mock.get(self.FORECAST_URL, json=forecast_payload)

        weather = client.fetch("Singapore")

        assert isinstance(weather, Weather)
        assert weather.city == "Singapore"
        assert weather.temperature == 29.4
        assert weather.condition == "partly cloudy"
        assert weather.units == "metric"

    def test_fetch_unknown_city(self, client, requests_mock):
        """Geocoding returns empty results -> UnknownCity raised."""
        requests_mock.get(
            self.GEOCODING_URL,
            json={"results": []},
        )

        with pytest.raises(WeatherClient.UnknownCity, match="City not found"):
            client.fetch("Atlantis")

    def test_fetch_network_error_on_geocoding(self, client, requests_mock):
        """HTTP failure during geocoding -> NetworkError."""
        requests_mock.get(self.GEOCODING_URL, exc=requests.exceptions.ConnectionError)

        with pytest.raises(WeatherClient.NetworkError, match="Failed to geocode"):
            client.fetch("Singapore")

    def test_fetch_network_error_on_forecast(self, client, requests_mock):
        """HTTP failure during forecast -> NetworkError."""
        geocode_payload = {
            "results": [{"latitude": 1.29, "longitude": 103.85, "name": "Singapore"}]
        }
        requests_mock.get(self.GEOCODING_URL, json=geocode_payload)
        requests_mock.get(self.FORECAST_URL, exc=requests.exceptions.Timeout)

        with pytest.raises(WeatherClient.NetworkError, match="Failed to fetch forecast"):
            client.fetch("Singapore")

    def test_weather_code_translation(self, client, requests_mock):
        """Verify known codes map to correct conditions."""
        geocode_payload = {
            "results": [{"latitude": 0.0, "longitude": 0.0, "name": "TestCity"}]
        }
        requests_mock.get(self.GEOCODING_URL, json=geocode_payload)

        # Test code 0 -> clear sky
        requests_mock.get(
            self.FORECAST_URL,
            json={
                "current_weather": {
                    "temperature": 20.0,
                    "weathercode": 0,
                    "windspeed": 5.0,
                    "winddirection": 90,
                }
            },
        )
        weather = client.fetch("TestCity")
        assert "clear" in weather.condition.lower()

        # Test code 95 -> thunderstorm
        requests_mock.get(
            self.FORECAST_URL,
            json={
                "current_weather": {
                    "temperature": 22.0,
                    "weathercode": 95,
                    "windspeed": 10.0,
                    "winddirection": 180,
                }
            },
        )
        weather = client.fetch("TestCity")
        assert "thunder" in weather.condition.lower()
