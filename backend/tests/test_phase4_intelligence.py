# backend/tests/test_phase4_intelligence.py
"""Tests for external travel intelligence integrations."""

import httpx

from app.services.intelligence import TravelIntelligenceService


def test_geocode_returns_normalized_location(monkeypatch):
    service = TravelIntelligenceService()

    monkeypatch.setattr(
        service,
        "_get",
        lambda url, params: [
            {
                "display_name": "Kandy, Sri Lanka",
                "lat": "7.2906",
                "lon": "80.6337",
            }
        ],
    )

    result = service.geocode("Kandy")

    assert result == {
        "name": "Kandy, Sri Lanka",
        "latitude": 7.2906,
        "longitude": 80.6337,
    }


def test_geocode_returns_none_for_invalid_response(monkeypatch):
    service = TravelIntelligenceService()

    monkeypatch.setattr(service, "_get", lambda url, params: [])

    assert service.geocode("Unknown place") is None


def test_find_places_handles_nodes_and_way_centres(monkeypatch):
    service = TravelIntelligenceService()

    monkeypatch.setattr(
        service,
        "_get",
        lambda url, params: {
            "elements": [
                {
                    "type": "node",
                    "lat": 7.2906,
                    "lon": 80.6337,
                    "tags": {
                        "name": "Temple",
                        "amenity": "place_of_worship",
                    },
                },
                {
                    "type": "way",
                    "center": {
                        "lat": 7.3000,
                        "lon": 80.6400,
                    },
                    "tags": {
                        "name": "Museum",
                        "tourism": "museum",
                        "website": "https://example.com",
                    },
                },
                {
                    "type": "node",
                    "tags": {"name": "Missing coordinates"},
                },
            ]
        },
    )

    result = service.find_places(7.2906, 80.6337)

    assert result is not None
    assert len(result) == 2
    assert result[0]["name"] == "Temple"
    assert result[0]["category"] == "place_of_worship"
    assert result[1]["name"] == "Museum"
    assert result[1]["latitude"] == 7.3000
    assert result[1]["longitude"] == 80.6400
    assert result[1]["website"] == "https://example.com"


def test_find_places_returns_none_when_overpass_unavailable(monkeypatch):
    service = TravelIntelligenceService()

    monkeypatch.setattr(service, "_get", lambda url, params: None)

    assert service.find_places(7.2906, 80.6337) is None


def test_weather_returns_forecast(monkeypatch):
    service = TravelIntelligenceService()

    forecast = {
        "daily": {
            "time": ["2026-12-21"],
            "temperature_2m_max": [29.5],
            "temperature_2m_min": [23.0],
            "precipitation_probability_max": [40],
        }
    }

    monkeypatch.setattr(service, "_get", lambda url, params: forecast)

    result = service.get_weather(7.2906, 80.6337)

    assert result == forecast


def test_weather_returns_none_for_invalid_response(monkeypatch):
    service = TravelIntelligenceService()

    monkeypatch.setattr(service, "_get", lambda url, params: {"error": "unavailable"})

    assert service.get_weather(7.2906, 80.6337) is None


def test_route_calculates_distance_and_duration(monkeypatch):
    service = TravelIntelligenceService()

    monkeypatch.setattr(
        service,
        "_get",
        lambda url, params: {
            "routes": [
                {
                    "distance": 12500,
                    "duration": 1800,
                }
            ]
        },
    )

    result = service.get_route(
        origin=(79.8612, 6.9271),
        destination=(80.6337, 7.2906),
    )

    assert result == {
        "distance_km": 12.5,
        "duration_minutes": 30,
        "profile": "driving",
        "source": "OSRM",
    }


def test_route_returns_none_when_no_routes_available(monkeypatch):
    service = TravelIntelligenceService()

    monkeypatch.setattr(service, "_get", lambda url, params: {"routes": []})

    result = service.get_route(
        origin=(79.8612, 6.9271),
        destination=(80.6337, 7.2906),
    )

    assert result is None


def test_destination_context_records_unavailable_geocoding(monkeypatch):
    service = TravelIntelligenceService()

    monkeypatch.setattr(service, "geocode", lambda destination: None)

    result = service.collect_destination_context("Unknown place")

    assert result["location"] is None
    assert result["places"] is None
    assert result["weather"] is None
    assert result["sources"] == {
        "nominatim": "unavailable",
        "overpass": "not_requested",
        "open_meteo": "not_requested",
    }


def test_destination_context_collects_available_sources(monkeypatch):
    service = TravelIntelligenceService()

    location = {
        "name": "Kandy, Sri Lanka",
        "latitude": 7.2906,
        "longitude": 80.6337,
    }
    places = [{"name": "Temple", "category": "attraction"}]
    weather = {"daily": {"temperature_2m_max": [29]}}

    monkeypatch.setattr(service, "geocode", lambda destination: location)
    monkeypatch.setattr(
        service,
        "find_places",
        lambda latitude, longitude: places,
    )
    monkeypatch.setattr(
        service,
        "get_weather",
        lambda latitude, longitude: weather,
    )

    result = service.collect_destination_context("Kandy")

    assert result["location"] == location
    assert result["places"] == places
    assert result["weather"] == weather
    assert result["sources"] == {
        "nominatim": "available",
        "overpass": "available",
        "open_meteo": "available",
    }


def test_http_failure_returns_none(monkeypatch):
    service = TravelIntelligenceService()

    def raise_http_error(*args, **kwargs):
        raise httpx.ConnectError("Connection unavailable")

    monkeypatch.setattr("app.services.intelligence.httpx.get", raise_http_error)
    monkeypatch.setattr("app.services.intelligence.time.sleep", lambda delay: None)

    result = service._get("https://example.com", {})

    assert result is None


def test_get_retries_temporary_http_failure_then_succeeds(monkeypatch):
    service = TravelIntelligenceService()
    responses = [
        httpx.Response(
            503,
            request=httpx.Request("GET", "https://example.com"),
        ),
        httpx.Response(
            200,
            json={"status": "available"},
            request=httpx.Request("GET", "https://example.com"),
        ),
    ]
    delays = []
    calls = []

    def mock_get(*args, **kwargs):
        calls.append(1)
        return responses.pop(0)

    monkeypatch.setattr("app.services.intelligence.httpx.get", mock_get)
    monkeypatch.setattr(
        "app.services.intelligence.time.sleep",
        lambda delay: delays.append(delay),
    )

    result = service._get("https://example.com", {})

    assert result == {"status": "available"}
    assert len(calls) == 2
    assert delays == [1]


def test_get_stops_after_three_transient_failures(monkeypatch):
    service = TravelIntelligenceService()
    calls = []
    delays = []

    def mock_get(*args, **kwargs):
        calls.append(1)
        return httpx.Response(
            503,
            request=httpx.Request("GET", "https://example.com"),
        )

    monkeypatch.setattr("app.services.intelligence.httpx.get", mock_get)
    monkeypatch.setattr(
        "app.services.intelligence.time.sleep",
        lambda delay: delays.append(delay),
    )

    result = service._get("https://example.com", {})

    assert result is None
    assert len(calls) == 3
    assert delays == [1, 2]


def test_get_does_not_retry_non_transient_http_failure(monkeypatch):
    service = TravelIntelligenceService()
    calls = []

    def mock_get(*args, **kwargs):
        calls.append(1)
        return httpx.Response(
            404,
            request=httpx.Request("GET", "https://example.com"),
        )

    monkeypatch.setattr("app.services.intelligence.httpx.get", mock_get)
    monkeypatch.setattr(
        "app.services.intelligence.time.sleep",
        lambda delay: None,
    )

    result = service._get("https://example.com", {})

    assert result is None
    assert len(calls) == 1


def test_geocode_rejects_out_of_range_coordinates(monkeypatch):
    service = TravelIntelligenceService()

    monkeypatch.setattr(
        service,
        "_get",
        lambda url, params: [{"display_name": "Invalid", "lat": "200", "lon": "80"}],
    )

    assert service.geocode("Invalid") is None


def test_find_places_skips_malformed_elements(monkeypatch):
    service = TravelIntelligenceService()

    monkeypatch.setattr(
        service,
        "_get",
        lambda url, params: {
            "elements": [
                None,
                {"tags": "invalid", "lat": "not-a-number", "lon": "80"},
                {
                    "tags": {"name": "Valid place", "tourism": "attraction"},
                    "lat": "7.29",
                    "lon": "80.63",
                },
            ]
        },
    )

    result = service.find_places(7.29, 80.63)

    assert result == [
        {
            "name": "Valid place",
            "category": "attraction",
            "latitude": 7.29,
            "longitude": 80.63,
            "website": None,
        }
    ]


def test_weather_rejects_malformed_daily_data(monkeypatch):
    service = TravelIntelligenceService()

    monkeypatch.setattr(
        service,
        "_get",
        lambda url, params: {"daily": "invalid"},
    )

    assert service.get_weather(7.29, 80.63) is None


def test_route_rejects_malformed_route_data(monkeypatch):
    service = TravelIntelligenceService()

    monkeypatch.setattr(
        service,
        "_get",
        lambda url, params: {"routes": [{"distance": "invalid", "duration": 1800}]},
    )

    assert service.get_route((79.86, 6.92), (80.63, 7.29)) is None


def test_route_rejects_negative_distance(monkeypatch):
    service = TravelIntelligenceService()

    monkeypatch.setattr(
        service,
        "_get",
        lambda url, params: {"routes": [{"distance": -100, "duration": 1800}]},
    )

    assert service.get_route((79.86, 6.92), (80.63, 7.29)) is None
