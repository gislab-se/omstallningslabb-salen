from __future__ import annotations

import base64
from collections.abc import Iterable, Mapping
import json
import math
from typing import Any

import pydeck as pdk
from pydeck.types import String

from salen_app.catalog import PLACES
from salen_app.spatial_context import TANDADALEN, geodesic_circle


KIND_COLORS = {
    "Åretruntort": [31, 107, 92, 220],
    "Ort": [70, 130, 110, 210],
    "Kommunalt centrum": [70, 130, 110, 180],
    "Mötesplats": [218, 145, 38, 230],
    "Möjligt pilotområde": [190, 62, 47, 235],
    "Planerat utvecklingsområde": [190, 62, 47, 190],
    "Fjällanläggning": [63, 101, 156, 220],
    "Transportnod": [100, 80, 145, 220],
}

SATELLITE_TILE_URL = (
    "https://server.arcgisonline.com/ArcGIS/rest/services/"
    "World_Imagery/MapServer/tile/{z}/{y}/{x}"
)

SATELLITE_MAP_STYLE = {
    "version": 8,
    "sources": {
        "esri-world-imagery": {
            "type": "raster",
            "tiles": [SATELLITE_TILE_URL],
            "tileSize": 256,
            "attribution": "Tiles © Esri — Source: Esri, Maxar, Earthstar Geographics",
        }
    },
    "layers": [
        {
            "id": "esri-world-imagery",
            "type": "raster",
            "source": "esri-world-imagery",
            "minzoom": 0,
            "maxzoom": 19,
        }
    ],
}
SATELLITE_MAP_STYLE_URL = "data:application/json;base64," + base64.b64encode(
    json.dumps(SATELLITE_MAP_STYLE, separators=(",", ":")).encode("utf-8")
).decode("ascii")


def _map_rows(places: Iterable[Mapping[str, Any]], selected_id: str) -> list[dict[str, Any]]:
    rows = []
    for place in places:
        selected = place["id"] == selected_id
        row = dict(place)
        row["color"] = KIND_COLORS.get(str(place["kind"]), [90, 110, 105, 210])
        row["radius"] = 1_700 if selected else (1_150 if place["priority"] == "Hög" else 850)
        row["line_color"] = [255, 255, 255, 255] if selected else [25, 55, 48, 180]
        row["line_width"] = 5 if selected else 1
        rows.append(row)
    return rows


def _arc_rows(places: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    by_id = {str(place["id"]): place for place in PLACES}
    visible_ids = {str(place["id"]) for place in places}
    arcs: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for place in places:
        source_id = str(place["id"])
        for target_id in place.get("connections", []):
            if target_id not in visible_ids or target_id not in by_id:
                continue
            edge_key = tuple(sorted((source_id, target_id)))
            if edge_key in seen:
                continue
            seen.add(edge_key)
            target = by_id[target_id]
            arcs.append(
                {
                    "source": [place["lon"], place["lat"]],
                    "target": [target["lon"], target["lat"]],
                    "from_name": place["name"],
                    "to_name": target["name"],
                }
            )
    return arcs


def build_deck(
    places: list[dict[str, Any]],
    selected_id: str,
    *,
    package_service_points: list[dict[str, Any]] | None = None,
    third_places: list[dict[str, Any]] | None = None,
    holiday_home_areas: list[dict[str, Any]] | None = None,
    building_use: list[dict[str, Any]] | None = None,
    show_connections: bool = True,
    study_radius_km: int | None = None,
    show_study_area: bool = True,
    context_layers: Mapping[str, Mapping[str, Any]] | None = None,
    boreal_overlay: Mapping[str, Any] | None = None,
    study_center: Mapping[str, Any] | None = None,
    satellite_basemap: bool = False,
    regional_layers: Mapping[str, Any] | None = None,
) -> pdk.Deck:
    rows = _map_rows(places, selected_id)
    for row in rows:
        row["layer_label"] = "Projektplats"
        row["category"] = row["kind"]
        row["detail"] = row["summary"]
    center = study_center or TANDADALEN
    center_lat = float(center["lat"])
    center_lon = float(center["lon"])
    layers: list[pdk.Layer] = []

    if boreal_overlay and boreal_overlay.get("available"):
        layers.append(
            pdk.Layer(
                "BitmapLayer",
                id="boreal-density",
                image=String(boreal_overlay["image"]),
                bounds=boreal_overlay["bounds"],
                opacity=0.78,
                pickable=False,
            )
        )
        if study_radius_km is not None:
            layers.append(
                pdk.Layer(
                    "PolygonLayer",
                    id="boreal-density-hover",
                    data=[
                        {
                            "polygon": geodesic_circle(study_radius_km, center_lat, center_lon),
                            "name": "Skoglig värdekärna",
                            "layer_label": "Täthetsraster",
                            "category": "Täthetsvärde 1–94",
                            "detail": "Låga värden visas mer transparent; höga värden går från gult till mörkrött.",
                        }
                    ],
                    get_polygon="polygon",
                    get_fill_color=[0, 0, 0, 0],
                    get_line_color=[0, 0, 0, 0],
                    stroked=False,
                    filled=True,
                    pickable=True,
                )
            )

    if study_radius_km is not None and show_study_area:
        layers.append(
            pdk.Layer(
                "PolygonLayer",
                id="study-area",
                data=[{"polygon": geodesic_circle(study_radius_km, center_lat, center_lon)}],
                get_polygon="polygon",
                get_fill_color=[31, 107, 92, 10],
                get_line_color=[31, 107, 92, 230],
                line_width_min_pixels=3,
                stroked=True,
                filled=True,
                pickable=False,
            )
        )

    if context_layers:
        for layer_id, layer_data in context_layers.items():
            polygons = layer_data.get("polygons", [])
            if not polygons:
                continue
            layers.append(
                pdk.Layer(
                    "PolygonLayer",
                    id=f"context-{layer_id}",
                    data=polygons,
                    get_polygon="polygon",
                    get_fill_color="fill_color",
                    get_line_color="line_color",
                    line_width_min_pixels=1,
                    stroked=True,
                    filled=True,
                    pickable=True,
                    auto_highlight=True,
                )
            )

    if holiday_home_areas:
        layers.append(
            pdk.Layer(
                "PolygonLayer",
                id="holiday-home-areas-scb",
                data=holiday_home_areas,
                get_polygon="polygon",
                get_fill_color="fill_color",
                get_line_color="line_color",
                line_width_min_pixels=2,
                stroked=True,
                filled=True,
                pickable=True,
                auto_highlight=True,
            )
        )

    if regional_layers:
        from salen_app.regional_data import deck_layers
        layers.extend(deck_layers(regional_layers))

    if show_connections:
        layers.append(
            pdk.Layer(
                "ArcLayer",
                id="place-connections",
                data=_arc_rows(places),
                get_source_position="source",
                get_target_position="target",
                get_source_color=[92, 124, 113, 95],
                get_target_color=[31, 107, 92, 150],
                get_width=2,
                pickable=False,
            )
        )

    if package_service_points:
        service_rows = []
        for point in package_service_points:
            row = dict(point)
            row["layer_label"] = "Paketservice 2026"
            row["category"] = row["node_type"]
            row["detail"] = f"{row['locality']} · {row['services']}"
            service_rows.append(row)
        layers.append(
            pdk.Layer(
                "ScatterplotLayer",
                id="package-service",
                data=service_rows,
                get_position="[lon, lat]",
                get_fill_color=[218, 145, 38, 235],
                get_line_color=[94, 61, 14, 230],
                get_radius=520,
                radius_min_pixels=5,
                radius_max_pixels=12,
                line_width_min_pixels=1,
                stroked=True,
                filled=True,
                pickable=True,
                auto_highlight=True,
            )
        )

    if third_places:
        third_place_rows = []
        for point in third_places:
            row = dict(point)
            row["layer_label"] = "Möjlig tredje plats"
            row["detail"] = f"{row['type_label']} · {row['source_status']}"
            third_place_rows.append(row)
        layers.append(
            pdk.Layer(
                "ScatterplotLayer",
                id="third-places-osm",
                data=third_place_rows,
                get_position="[lon, lat]",
                get_fill_color="color",
                get_line_color=[255, 255, 255, 235],
                get_radius=360,
                radius_min_pixels=5,
                radius_max_pixels=11,
                line_width_min_pixels=1,
                stroked=True,
                filled=True,
                pickable=True,
                auto_highlight=True,
            )
        )

    if building_use:
        building_rows = []
        for point in building_use:
            row = dict(point)
            row["layer_label"] = "Indikativ byggnadstyp (OSM)"
            row["detail"] = f"{row['building_type']} · {row['source_status']}"
            building_rows.append(row)
        layers.append(
            pdk.Layer(
                "ScatterplotLayer",
                id="building-use-osm",
                data=building_rows,
                get_position="[lon, lat]",
                get_fill_color="color",
                get_line_color=[255, 255, 255, 170],
                get_radius=85,
                radius_min_pixels=2,
                radius_max_pixels=6,
                line_width_min_pixels=1,
                stroked=True,
                filled=True,
                pickable=True,
                auto_highlight=True,
            )
        )

    layers.extend(
        [
            pdk.Layer(
                "ScatterplotLayer",
                id="places",
                data=rows,
                get_position="[lon, lat]",
                get_fill_color="color",
                get_line_color="line_color",
                get_line_width="line_width",
                get_radius="radius",
                radius_min_pixels=7,
                radius_max_pixels=22,
                line_width_min_pixels=1,
                stroked=True,
                filled=True,
                pickable=True,
                auto_highlight=True,
            ),
            pdk.Layer(
                "TextLayer",
                id="place-labels",
                data=rows,
                get_position="[lon, lat]",
                get_text="name",
                get_size=13,
                get_color=[255, 255, 255, 245] if satellite_basemap else [24, 51, 45, 235],
                get_alignment_baseline="'bottom'",
                get_pixel_offset=[0, -14],
                font_family="Arial, sans-serif",
                pickable=False,
            ),
        ]
    )

    deck = pdk.Deck(
        map_provider="maplibre",
        map_style=SATELLITE_MAP_STYLE_URL if satellite_basemap else pdk.map_styles.CARTO_LIGHT,
        initial_view_state=pdk.ViewState(
            latitude=float(center_lat if study_radius_km is not None else places[0]["lat"]),
            longitude=float(center_lon if study_radius_km is not None else places[0]["lon"]),
            zoom=(max(7.4, min(11.8, 12.8 - math.log2(max(study_radius_km or 8, 1))))),
            pitch=0,
        ),
        layers=layers,
        tooltip={
            "html": "<b>{name}</b><br>{layer_label}<br>{category}<br><small>{detail}</small>",
            "style": {"backgroundColor": "#18332D", "color": "white"},
        },
    )
    return deck


def selected_place_id(event: Any) -> str | None:
    """Read a selected place id from Streamlit's PyDeck selection payload."""
    if event is None:
        return None
    try:
        selection = event.selection
    except Exception:
        selection = event.get("selection", {}) if isinstance(event, Mapping) else {}
    try:
        objects = selection.objects
    except Exception:
        objects = selection.get("objects", {}) if isinstance(selection, Mapping) else {}
    if not isinstance(objects, Mapping):
        return None
    candidates = objects.get("places") or []
    if not candidates:
        return None
    first = candidates[0]
    if isinstance(first, Mapping):
        return str(first.get("id") or "") or None
    return None
