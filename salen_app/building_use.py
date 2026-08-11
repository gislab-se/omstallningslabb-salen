from __future__ import annotations

import json
import math
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import streamlit as st

from salen_app.spatial_context import distance_km


OVERPASS_URL = "https://overpass-api.de/api/interpreter"
MAX_QUERY_RADIUS_KM = 15
CATEGORY_COLORS: dict[str, list[int]] = {
    "Småhus": [80, 127, 174, 205],
    "Flerbostadshus": [54, 95, 145, 220],
    "Stug- och fritidskaraktär": [44, 142, 104, 220],
    "Besöksboende": [194, 62, 55, 225],
    "Bostad, ospecificerad": [117, 133, 143, 190],
    "Verksamhetsbyggnad": [203, 126, 35, 215],
}


def _category(building_type: str) -> str:
    if building_type in {"house", "detached", "semidetached_house", "terrace"}:
        return "Småhus"
    if building_type == "apartments":
        return "Flerbostadshus"
    if building_type in {"cabin", "bungalow"}:
        return "Stug- och fritidskaraktär"
    if building_type == "hotel":
        return "Besöksboende"
    if building_type == "commercial":
        return "Verksamhetsbyggnad"
    return "Bostad, ospecificerad"


@st.cache_data(show_spinner=False, ttl=21_600, max_entries=16)
def _fetch_building_use(latitude: float, longitude: float, radius_km: int) -> dict[str, Any]:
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
    [out:json][timeout:35];
    way({south},{west},{north},{east})
      ["building"~"^(house|detached|semidetached_house|terrace|apartments|residential|cabin|bungalow|hotel|commercial)$"];
    out center tags;
    """
    request = Request(
        OVERPASS_URL,
        data=urlencode({"data": query}).encode("utf-8"),
        headers={"User-Agent": "omstallningslabb-salen/0.1 (kontakt: gislab.se)"},
    )
    with urlopen(request, timeout=45) as response:
        payload = json.load(response)

    buildings: list[dict[str, Any]] = []
    for element in payload.get("elements", []):
        tags = element.get("tags") or {}
        center = element.get("center") or {}
        if center.get("lat") is None or center.get("lon") is None:
            continue
        if distance_km(
            float(center["lat"]), float(center["lon"]), latitude, longitude
        ) > query_radius_km:
            continue
        building_type = str(tags.get("building") or "residential")
        category = _category(building_type)
        osm_id = int(element.get("id") or 0)
        buildings.append(
            {
                "id": f"osm-way-{osm_id}",
                "name": str(tags.get("name") or category),
                "lat": float(center["lat"]),
                "lon": float(center["lon"]),
                "building_type": building_type.replace("_", " ").capitalize(),
                "category": category,
                "color": CATEGORY_COLORS[category],
                "osm_url": f"https://www.openstreetmap.org/way/{osm_id}",
                "source_status": "OSM – byggnadstyp behöver verifieras",
            }
        )
    return {
        "available": True,
        "buildings": buildings,
        "message": "",
        "query_radius_km": query_radius_km,
        "requested_radius_km": int(radius_km),
    }


def load_building_use(latitude: float, longitude: float, radius_km: int) -> dict[str, Any]:
    try:
        return _fetch_building_use(latitude, longitude, int(radius_km))
    except Exception as error:
        return {
            "available": False,
            "buildings": [],
            "message": f"OSM-byggnader kunde inte hämtas just nu: {error}",
            "query_radius_km": min(max(int(radius_km), 1), MAX_QUERY_RADIUS_KM),
            "requested_radius_km": int(radius_km),
        }


def clear_building_use_cache() -> None:
    _fetch_building_use.clear()
