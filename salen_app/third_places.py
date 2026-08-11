from __future__ import annotations

import json
import math
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import streamlit as st

from salen_app.spatial_context import distance_km


OVERPASS_URL = "https://overpass-api.de/api/interpreter"
OSM_ATTRIBUTION_URL = "https://www.openstreetmap.org/copyright"
MAX_QUERY_RADIUS_KM = 50

CATEGORY_COLORS: dict[str, list[int]] = {
    "Mat och fika": [198, 100, 38, 230],
    "Samhälle och kultur": [128, 73, 150, 230],
    "Aktivitet och fritid": [36, 137, 92, 230],
    "Handel och vardagsservice": [35, 114, 155, 230],
    "Besöksboende": [194, 62, 55, 230],
}


def _category(tags: dict[str, str]) -> str:
    amenity = tags.get("amenity", "")
    leisure = tags.get("leisure", "")
    tourism = tags.get("tourism", "")
    if amenity in {"cafe", "restaurant", "pub", "bar", "food_court"}:
        return "Mat och fika"
    if amenity in {
        "library",
        "community_centre",
        "social_centre",
        "arts_centre",
        "marketplace",
        "place_of_worship",
    }:
        return "Samhälle och kultur"
    if leisure:
        return "Aktivitet och fritid"
    if tourism:
        return "Besöksboende"
    return "Handel och vardagsservice"


def _display_type(tags: dict[str, str]) -> str:
    value = tags.get("amenity") or tags.get("leisure") or tags.get("tourism") or tags.get("shop")
    return str(value or "plats").replace("_", " ").capitalize()


@st.cache_data(show_spinner=False, ttl=21_600, max_entries=16)
def _fetch_third_places(latitude: float, longitude: float, radius_km: int) -> dict[str, Any]:
    """Fetch and cache successful OSM responses. Exceptions must not be cached."""
    query_radius_km = min(max(int(radius_km), 1), MAX_QUERY_RADIUS_KM)
    latitude_delta = query_radius_km / 110.574
    longitude_delta = query_radius_km / (
        111.320 * max(math.cos(math.radians(latitude)), 0.2)
    )
    south = latitude - latitude_delta
    west = longitude - longitude_delta
    north = latitude + latitude_delta
    east = longitude + longitude_delta
    query = f"""
    [out:json][timeout:30];
    (
      nwr({south},{west},{north},{east})["amenity"~"^(cafe|restaurant|pub|bar|food_court|library|community_centre|social_centre|arts_centre|marketplace|place_of_worship)$"];
      nwr({south},{west},{north},{east})["leisure"~"^(sports_centre|fitness_centre|park|playground|swimming_pool)$"];
      nwr({south},{west},{north},{east})["tourism"~"^(hotel|hostel|motel|chalet|guest_house|camp_site|alpine_hut)$"];
      nwr({south},{west},{north},{east})["shop"~"^(supermarket|convenience|mall|department_store)$"];
    );
    out center tags;
    """
    request = Request(
        OVERPASS_URL,
        data=urlencode({"data": query}).encode("utf-8"),
        headers={"User-Agent": "omstallningslabb-salen/0.1 (kontakt: gislab.se)"},
    )
    with urlopen(request, timeout=40) as response:
        payload = json.load(response)

    places: list[dict[str, Any]] = []
    seen: set[tuple[str, str, int, int]] = set()
    for element in payload.get("elements", []):
        tags = element.get("tags") or {}
        center = element.get("center") or element
        lat = center.get("lat")
        lon = center.get("lon")
        if lat is None or lon is None:
            continue
        if distance_km(float(lat), float(lon), latitude, longitude) > query_radius_km:
            continue
        name = str(tags.get("name") or tags.get("brand") or _display_type(tags)).strip()
        dedupe_key = (name.casefold(), _category(tags), round(float(lat), 5), round(float(lon), 5))
        if dedupe_key in seen:
            continue
        seen.add(dedupe_key)
        category = _category(tags)
        osm_type = str(element.get("type") or "node")
        osm_id = int(element.get("id") or 0)
        places.append(
            {
                "id": f"osm-{osm_type}-{osm_id}",
                "name": name,
                "lat": float(lat),
                "lon": float(lon),
                "category": category,
                "type_label": _display_type(tags),
                "opening_hours": str(tags.get("opening_hours") or "Ej angivet"),
                "website": str(tags.get("website") or tags.get("contact:website") or ""),
                "osm_url": f"https://www.openstreetmap.org/{osm_type}/{osm_id}",
                "color": CATEGORY_COLORS[category],
                "source_status": "OSM – behöver verifieras",
            }
        )
    places.sort(key=lambda item: (item["category"], item["name"]))
    return {
        "available": True,
        "places": places,
        "message": "",
        "query_radius_km": query_radius_km,
        "requested_radius_km": int(radius_km),
    }


def load_third_places(latitude: float, longitude: float, radius_km: int) -> dict[str, Any]:
    """Return likely third places without caching temporary Overpass failures."""
    query_radius_km = min(max(int(radius_km), 1), MAX_QUERY_RADIUS_KM)
    try:
        return _fetch_third_places(latitude, longitude, radius_km)
    except Exception as error:
        return {
            "available": False,
            "places": [],
            "message": f"OSM kunde inte hämtas just nu: {error}",
            "query_radius_km": query_radius_km,
            "requested_radius_km": int(radius_km),
        }


def clear_third_places_cache() -> None:
    _fetch_third_places.clear()
