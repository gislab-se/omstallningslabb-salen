from __future__ import annotations

import json
import math
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import streamlit as st


SCB_WFS_URL = "https://geodata.scb.se/geoserver/stat/wfs"
SCB_DATASET_URL = (
    "https://www.scb.se/vara-tjanster/oppna-data/oppna-geodata/"
    "statistiska-fritidshusomraden/"
)
SCB_LAYER_NAME = "stat:Fritidshusomraden_2020"
FILL_COLOR = [116, 70, 153, 45]
LINE_COLOR = [116, 70, 153, 230]


def _bbox(latitude: float, longitude: float, radius_km: int) -> str:
    latitude_delta = radius_km / 110.574
    longitude_delta = radius_km / (111.320 * max(math.cos(math.radians(latitude)), 0.2))
    return ",".join(
        str(value)
        for value in (
            longitude - longitude_delta,
            latitude - latitude_delta,
            longitude + longitude_delta,
            latitude + latitude_delta,
        )
    ) + ",EPSG:4326"


def _polygon_parts(geometry: dict[str, Any]) -> list[list[list[float]]]:
    geometry_type = geometry.get("type")
    coordinates = geometry.get("coordinates") or []
    if geometry_type == "Polygon":
        return [coordinates]
    if geometry_type == "MultiPolygon":
        return list(coordinates)
    return []


@st.cache_data(show_spinner=False, ttl=86_400, max_entries=16)
def _fetch_holiday_home_areas(
    latitude: float, longitude: float, radius_km: int
) -> dict[str, Any]:
    params = {
        "service": "WFS",
        "version": "2.0.0",
        "request": "GetFeature",
        "typeNames": SCB_LAYER_NAME,
        "outputFormat": "application/json",
        "srsName": "EPSG:4326",
        "bbox": _bbox(latitude, longitude, radius_km),
    }
    request = Request(
        f"{SCB_WFS_URL}?{urlencode(params)}",
        headers={"User-Agent": "omstallningslabb-salen/0.1 (kontakt: gislab.se)"},
    )
    with urlopen(request, timeout=35) as response:
        payload = json.load(response)

    polygons: list[dict[str, Any]] = []
    areas: list[dict[str, Any]] = []
    for feature in payload.get("features", []):
        properties = feature.get("properties") or {}
        area_code = str(properties.get("fritidshus") or feature.get("id") or "Okänt område")
        area = {
            "id": str(feature.get("id") or area_code),
            "name": f"Fritidshusområde {area_code}",
            "area_code": area_code,
            "municipality": str(properties.get("kommunnamn") or ""),
            "area_ha": int(properties.get("area_ha") or 0),
            "reference_year": str(properties.get("ar") or "2020"),
            "valid_to": str(properties.get("validto") or ""),
            "source_status": "SCB:s statistiska avgränsning",
        }
        areas.append(area)
        for part_index, part in enumerate(_polygon_parts(feature.get("geometry") or {})):
            if not part:
                continue
            polygons.append(
                {
                    **area,
                    "part_id": f"{area['id']}-{part_index}",
                    "polygon": part[0],
                    "fill_color": FILL_COLOR,
                    "line_color": LINE_COLOR,
                    "layer_label": "Fritidshusområden 2020 (SCB)",
                    "category": f"{area['area_ha']} hektar",
                    "detail": "Område med minst 50 fritidshus enligt SCB:s definition.",
                }
            )
    areas.sort(key=lambda item: (item["municipality"], item["area_code"]))
    return {"available": True, "areas": areas, "polygons": polygons, "message": ""}


def load_holiday_home_areas(
    latitude: float, longitude: float, radius_km: int
) -> dict[str, Any]:
    """Load SCB 2020 statistical holiday-home areas without caching temporary errors."""
    try:
        return _fetch_holiday_home_areas(latitude, longitude, int(radius_km))
    except Exception as error:
        return {
            "available": False,
            "areas": [],
            "polygons": [],
            "message": f"SCB:s fritidshusområden kunde inte hämtas just nu: {error}",
        }


def clear_holiday_home_cache() -> None:
    _fetch_holiday_home_areas.clear()
