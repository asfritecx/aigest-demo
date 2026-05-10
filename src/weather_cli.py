import argparse
import sys
from config.settings import Settings
from src.api_client import WeatherClient


def main() -> None:
    parser = argparse.ArgumentParser(description="Get current weather for a city.")
    parser.add_argument("--city", required=True, help="City name")
    args = parser.parse_args()

    settings = Settings.load()
    client = WeatherClient(settings)

    try:
        weather = client.fetch(args.city)
    except WeatherClient.UnknownCity as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except WeatherClient.NetworkError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(2)

    unit_symbol = "°C" if settings.units == "metric" else "°F"
    print(f"{weather.city}: {weather.temperature} {unit_symbol}, {weather.condition}")
    sys.exit(0)


if __name__ == "__main__":
    main()
