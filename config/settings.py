from dataclasses import dataclass
import os


@dataclass
class Settings:
    units: str
    timeout_seconds: int

    @classmethod
    def load(cls) -> "Settings":
        units = os.getenv("WEATHER_UNITS", "metric")
        if units not in ("metric", "imperial"):
            raise ValueError(f"Invalid units: {units!r}. Must be 'metric' or 'imperial'.")
        timeout_seconds = int(os.getenv("WEATHER_TIMEOUT_SECONDS", "10"))
        return cls(units=units, timeout_seconds=timeout_seconds)
