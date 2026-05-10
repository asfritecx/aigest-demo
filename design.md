# Weather CLI — Design

Tiny Python CLI that prints current weather for a given city, fetched from
Open-Meteo (a free public API that needs no API key).

## Layout

```
weather-cli/
├─ src/
│  ├─ __init__.py
│  ├─ weather_cli.py     # argparse entrypoint: parses --city, prints result
│  └─ api_client.py      # HTTP client: geocode + forecast, returns dataclass
├─ config/
│  ├─ __init__.py
│  └─ settings.py        # loads units (metric|imperial) and request timeout from env
├─ tests/
│  ├─ __init__.py
│  └─ test_api_client.py # pytest, requests mocked via responses or requests-mock
├─ requirements.txt
└─ README.md
```

## Behaviour

- `python -m src.weather_cli --city "Singapore"` → prints a line like:
  `Singapore: 29.4 °C, partly cloudy`
- Geocoding: `https://geocoding-api.open-meteo.com/v1/search?name=<city>&count=1`
- Forecast: `https://api.open-meteo.com/v1/forecast?latitude=...&longitude=...&current_weather=true`
- Exit codes: `0` on success, `1` on unknown city, `2` on network/HTTP failure.

## Dependencies

- `requests` for HTTP
- `pytest` + `requests-mock` for tests
- Everything else stdlib (argparse, dataclasses, os).

## Configuration

| Env var | Default | Meaning |
|---|---|---|
| `WEATHER_UNITS` | `metric` | `metric` (°C) or `imperial` (°F) |
| `WEATHER_TIMEOUT_SECONDS` | `10` | HTTP request timeout |

## Architecture

- `api_client.py` is the only module that talks to the network. It exposes
  `WeatherClient.fetch(city: str) -> Weather` returning a `Weather` dataclass.
- `weather_cli.py` is the thin CLI shell. It owns argparse and exit codes.
- `config/settings.py` reads env vars into a `Settings` dataclass that
  `api_client.py` consumes (units conversion + timeout).
- Tests mock the two upstream HTTP endpoints; no live network calls in CI.
