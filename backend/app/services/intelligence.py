# backend/app/services/intelligence.py
"""Live geographical, places, weather and routing intelligence."""

from __future__ import annotations

import logging
import math
import time
from typing import Any

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


class TravelIntelligenceService:
    """Collect external travel context without treating failures as live facts."""

    def __init__(self) -> None:
        self.timeout = settings.intelligence_timeout_seconds
        self.user_agent = settings.intelligence_user_agent

    def _get(self, url: str, params: dict[str, Any]) -> Any | None:
        """Request external data with bounded retries for transient failures."""
        transient_statuses = {429, 500, 502, 503, 504}
        max_attempts = 3

        for attempt in range(max_attempts):
            try:
                response = httpx.get(
                    url,
                    params=params,
                    timeout=self.timeout,
                    headers={"User-Agent": self.user_agent},
                )
                response.raise_for_status()
                return response.json()

            except httpx.HTTPStatusError as exc:
                status_code = exc.response.status_code

                if status_code not in transient_statuses:
                    logger.warning(
                        "Travel intelligence request failed with HTTP %s: %s",
                        status_code,
                        url,
                    )
                    return None

                if attempt == max_attempts - 1:
                    logger.warning(
                        "Travel intelligence request exhausted retries (HTTP %s): %s",
                        status_code,
                        url,
                    )
                    return None

            except httpx.TransportError as exc:
                if attempt == max_attempts - 1:
                    logger.warning(
                        "Travel intelligence request exhausted retries: %s (%s)",
                        url,
                        type(exc).__name__,
                    )
                    return None

            except (ValueError, TypeError):
                logger.warning("Travel intelligence returned invalid data: %s", url)
                return None

            delay = 2 ** attempt
            logger.info(
                "Retrying travel intelligence request in %s second(s): %s",
                delay,
                url,
            )
            time.sleep(delay)

        return None

    @staticmethod
    def _to_float(value: Any) -> float | None:
        if isinstance(value, bool) or not isinstance(value, (str, int, float)):
            return None
        try:
            result = float(value)
        except (TypeError, ValueError):
            return None
        return result if math.isfinite(result) else None

    @classmethod
    def _valid_coordinates(cls, latitude: Any, longitude: Any) -> bool:
        lat = cls._to_float(latitude)
        lon = cls._to_float(longitude)
        return lat is not None and lon is not None and -90 <= lat <= 90 and -180 <= lon <= 180

    def geocode(self, destination: str) -> dict[str, Any] | None:
        result = self._get(
            settings.nominatim_url,
            {"q": destination, "format": "jsonv2", "limit": 1, "countrycodes": "lk"},
        )
        if not isinstance(result, list) or not result:
            return None

        place = result[0]
        if not isinstance(place, dict):
            return None

        latitude = self._to_float(place.get("lat"))
        longitude = self._to_float(place.get("lon"))

        if (
            latitude is None
            or longitude is None
            or not self._valid_coordinates(latitude, longitude)
        ):
            return None

        return {
            "name": str(place.get("display_name") or destination),
            "latitude": latitude,
            "longitude": longitude,
        }

    def find_places(
        self, latitude: float, longitude: float, radius_metres: int = 5000
    ) -> list[dict[str, Any]] | None:
        if not self._valid_coordinates(latitude, longitude):
            return None

        radius = min(max(radius_metres, 500), 20000)
        query = (
            "[out:json][timeout:20];("
            f'node["tourism"~"attraction|museum|viewpoint|hotel|guest_house"]'
            f"(around:{radius},{latitude},{longitude});"
            f'way["tourism"~"attraction|museum|viewpoint|hotel|guest_house"]'
            f"(around:{radius},{latitude},{longitude});"
            f'node["amenity"~"restaurant|cafe|place_of_worship"]'
            f"(around:{radius},{latitude},{longitude});"
            ");out center tags;"
        )
        result = self._get(settings.overpass_url, {"data": query})

        if not isinstance(result, dict):
            return None

        elements = result.get("elements")
        if not isinstance(elements, list):
            return None

        places: list[dict[str, Any]] = []

        for element in elements:
            if not isinstance(element, dict):
                continue

            tags = element.get("tags")
            if not isinstance(tags, dict):
                tags = {}

            latitude_value = element.get("lat")
            longitude_value = element.get("lon")

            if latitude_value is None or longitude_value is None:
                center = element.get("center")
                if not isinstance(center, dict):
                    continue
                latitude_value = center.get("lat")
                longitude_value = center.get("lon")

            parsed_latitude = self._to_float(latitude_value)
            parsed_longitude = self._to_float(longitude_value)

            if (
                parsed_latitude is None
                or parsed_longitude is None
                or not self._valid_coordinates(parsed_latitude, parsed_longitude)
            ):
                continue

            places.append(
                {
                    "name": tags.get("name"),
                    "category": (tags.get("tourism") or tags.get("amenity") or "place"),
                    "latitude": parsed_latitude,
                    "longitude": parsed_longitude,
                    "website": tags.get("website"),
                }
            )

        return places

    def get_weather(self, latitude: float, longitude: float) -> dict[str, Any] | None:
        if not self._valid_coordinates(latitude, longitude):
            return None

        result = self._get(
            settings.open_meteo_url,
            {
                "latitude": latitude,
                "longitude": longitude,
                "daily": ("temperature_2m_max,temperature_2m_min,precipitation_probability_max"),
                "forecast_days": 7,
                "timezone": "auto",
            },
        )

        if not isinstance(result, dict):
            return None

        daily = result.get("daily")
        if not isinstance(daily, dict):
            return None

        return result

    def get_route(
        self,
        origin: tuple[float, float],
        destination: tuple[float, float],
    ) -> dict[str, Any] | None:
        """Return an OSRM driving estimate; coordinates are longitude, latitude."""
        if (
            len(origin) != 2
            or len(destination) != 2
            or not self._valid_coordinates(origin[1], origin[0])
            or not self._valid_coordinates(destination[1], destination[0])
        ):
            return None

        origin_lon, origin_lat = origin
        destination_lon, destination_lat = destination
        coordinates = f"{origin_lon},{origin_lat};{destination_lon},{destination_lat}"

        result = self._get(
            f"{settings.osrm_url.rstrip('/')}/route/v1/driving/{coordinates}",
            {"overview": "false", "alternatives": "false", "steps": "false"},
        )

        if not isinstance(result, dict):
            return None

        routes = result.get("routes")
        if not isinstance(routes, list) or not routes:
            return None

        route = routes[0]
        if not isinstance(route, dict):
            return None

        distance = self._to_float(route.get("distance"))
        duration = self._to_float(route.get("duration"))

        if distance is None or duration is None or distance < 0 or duration < 0:
            return None

        return {
            "distance_km": round(distance / 1000, 2),
            "duration_minutes": round(duration / 60),
            "profile": "driving",
            "source": "OSRM",
        }

    def collect_destination_context(self, destination: str) -> dict[str, Any]:
        """Collect available context and explicitly record unavailable sources."""
        location = self.geocode(destination)

        if location is None:
            return {
                "location": None,
                "places": None,
                "weather": None,
                "sources": {
                    "nominatim": "unavailable",
                    "overpass": "not_requested",
                    "open_meteo": "not_requested",
                },
            }

        latitude = location["latitude"]
        longitude = location["longitude"]
        places = self.find_places(latitude, longitude)
        weather = self.get_weather(latitude, longitude)

        return {
            "location": location,
            "places": places,
            "weather": weather,
            "sources": {
                "nominatim": "available",
                "overpass": "available" if places is not None else "unavailable",
                "open_meteo": "available" if weather is not None else "unavailable",
            },
        }
