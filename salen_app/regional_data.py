"""Shared, local population and public transport layers for all map renderers."""
from __future__ import annotations

import base64
import gzip
from html import escape
import io
import json
from pathlib import Path
from typing import Any

import folium
import numpy as np
from PIL import Image
import pydeck as pdk
from pydeck.types import String
import rasterio
from rasterio.enums import Resampling
from rasterio.features import geometry_mask
from rasterio.transform import from_bounds as grid_from_bounds
from rasterio.warp import reproject, transform_bounds, transform_geom
from rasterio.windows import Window, from_bounds
from shapely.geometry import Point, Polygon, box, mapping, shape
import streamlit as st

from salen_app.catalog import place_by_id
from salen_app.spatial_context import geodesic_circle

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "regional"
POPULATION_LABEL = "Befolkning 2026 (WorldPop)"
TRANSIT_LABEL = "Kollektivtrafik (Dalatrafik)"
POPULATION_BINS = [1, 5, 20, 100]
POPULATION_COLORS = np.array([
    [255, 237, 160, 195], [254, 178, 76, 210], [253, 141, 60, 225],
    [240, 59, 32, 235], [189, 0, 38, 245],
], dtype=np.uint8)
POPULATION_LEGEND = "Gul → mörkröd: >0–<1 · 1–<5 · 5–<20 · 20–<100 · ≥100 personer/originalruta."


def _stamp(*names: str) -> tuple[int, ...]:
    return tuple((DATA_DIR / name).stat().st_mtime_ns for name in names)


def transit_reference_period() -> str:
    try:
        metadata = json.loads((DATA_DIR / "transit_metadata.json").read_text(encoding="utf-8"))
        return f"{metadata['reference_week_start']}–{metadata['reference_week_end']}"
    except (OSError, ValueError, KeyError):
        return "referensvecka saknas"


def colorize(values: np.ndarray) -> np.ndarray:
    """NoData and zero are both transparent, but stay distinct in statistics."""
    rgba = POPULATION_COLORS[np.digitize(np.maximum(values, 0), POPULATION_BINS)].copy()
    rgba[..., 3][~np.isfinite(values) | (values <= 0)] = 0
    return rgba


@st.cache_data(show_spinner=False, max_entries=24)
def _population(lat: float, lon: float, radius: int, stamp: tuple[int, ...]) -> dict[str, Any]:
    area = Polygon(geodesic_circle(radius, lat, lon))
    with rasterio.open(DATA_DIR / "worldpop_2026.tif") as src:
        intersection = area.intersection(box(*src.bounds))
        if intersection.is_empty:
            return {"available": False, "message": "WorldPop: arbetsområdet ligger utanför det paketerade utsnittet."}
        requested = from_bounds(*intersection.bounds, transform=src.transform)
        left, top = np.floor([requested.col_off, requested.row_off]).astype(int)
        right, bottom = np.ceil([requested.col_off + requested.width,
                                 requested.row_off + requested.height]).astype(int)
        window = Window(left, top, right - left, bottom - top).intersection(
            Window(0, 0, src.width, src.height))
        original = src.read(1, window=window, masked=True)
        native_transform = src.window_transform(window)
        inside = geometry_mask([mapping(area)], original.shape, native_transform,
                               invert=True, all_touched=False)
        valid = inside & ~np.ma.getmaskarray(original) & np.isfinite(original.data) & (original.data >= 0)
        if not valid.any():
            return {"available": False, "message": "WorldPop: inga giltiga befolkningsvärden i området (NoData är inte noll)."}
        total = float(original.data[valid].sum(dtype=np.float64))
        native = np.where(valid, original.data, src.nodata).astype("float32")
        native_bounds = src.window_bounds(window)
        projected = transform_bounds(src.crs, "EPSG:3857", *native_bounds)
        x_span, y_span = projected[2] - projected[0], projected[3] - projected[1]
        scale = 900 / max(x_span, y_span)
        width, height = max(1, round(x_span * scale)), max(1, round(y_span * scale))
        display = np.full((height, width), src.nodata, dtype="float32")
        reproject(native, display, src_transform=native_transform, src_crs=src.crs,
                  src_nodata=src.nodata, dst_transform=grid_from_bounds(*projected, width, height),
                  dst_crs="EPSG:3857", dst_nodata=src.nodata, resampling=Resampling.max)
        display_inside = geometry_mask([transform_geom(src.crs, "EPSG:3857", mapping(area))],
            display.shape, grid_from_bounds(*projected, width, height), invert=True)
        display[~display_inside] = src.nodata
        png = io.BytesIO()
        Image.fromarray(colorize(display)).save(png, format="PNG")
        return {"available": True, "image": "data:image/png;base64," + base64.b64encode(png.getvalue()).decode(),
                "bounds": [float(value) for value in native_bounds], "total": total, "valid_cells": int(valid.sum()),
                "zero_cells": int((valid & (original.data == 0)).sum()),
                "partial": not box(*src.bounds).covers(area),
                "message": "Arbetsområdet går utanför WorldPop-utsknittet; summan avser enbart tillgänglig täckning."
                if not box(*src.bounds).covers(area) else ""}


@st.cache_data(show_spinner=False, max_entries=2)
def _transit_source(stamp: tuple[int, ...]) -> dict[str, Any]:
    with gzip.open(DATA_DIR / "transit.json.gz", "rt", encoding="utf-8") as src:
        return json.load(src)


@st.cache_data(show_spinner=False, max_entries=24)
def _transit(lat: float, lon: float, radius: int, stamp: tuple[int, ...]) -> dict[str, Any]:
    source = _transit_source(stamp)
    area = Polygon(geodesic_circle(radius, lat, lon))
    metadata = json.loads((DATA_DIR / "transit_metadata.json").read_text(encoding="utf-8"))
    period = f"{metadata['reference_week_start']}–{metadata['reference_week_end']}"
    stops, routes = [], []
    for stop in source["stops"]:
        if not area.covers(Point(stop["stop_lon"], stop["stop_lat"])):
            continue
        departures = int(stop.get("departures") or 0)
        label = (f"{escape(stop['stop_name'])} · {departures} avgångar {period}"
                 f" · Linjer: {escape(str(stop.get('served_routes') or 'inga under referensveckan'))}")
        stops.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [stop["stop_lon"], stop["stop_lat"]]},
                      "properties": {"label": label, "name": escape(stop["stop_name"]),
                          "stop_id": stop["stop_id"], "departures": departures,
                          "color": "#1877b8" if departures else "#828a91", "radius": 5 if departures else 3,
                          "fill_opacity": 0.9}})
    for route in source["routes"]:
        clipped = shape(route["geometry"]).intersection(area)
        if clipped.is_empty or clipped.geom_type not in ("LineString", "MultiLineString"):
            continue
        props = route["properties"]
        routes.append({"type": "Feature", "geometry": mapping(clipped), "properties": {
            **props, "name": "Linje " + escape(props["route_name"]),
            "label": f"Linje {escape(props['route_name'])} · GTFS-sträckning; trafik kan variera mellan linjevarianter",
            "color": "#1877b8", "fill_opacity": 0}})
    partial = not box(*metadata["delivery_bounds"]).covers(area)
    message = "Inga hållplatser eller linjesträckningar i underlaget för detta arbetsområde." if not stops and not routes else ""
    if partial:
        message += " Kollektivtrafikens utsnitt täcker inte hela arbetsområdet."
    return {"available": True, "stops": stops, "routes": routes, "period": period,
            "active_stops": sum(s["properties"]["departures"] > 0 for s in stops),
            "message": message.strip()}


def load_regional_layers(sidebar: dict[str, Any]) -> dict[str, Any]:
    place = place_by_id(sidebar["selected_id"])
    args = (float(place["lat"]), float(place["lon"]), int(sidebar["study_radius_km"]))
    result: dict[str, Any] = {"population": {}, "transit": {},
                             "show_stops": sidebar.get("show_transit_stops", False),
                             "show_routes": sidebar.get("show_transit_routes", False)}
    if sidebar.get("show_worldpop"):
        try:
            result["population"] = _population(*args, _stamp("worldpop_2026.tif"))
        except (OSError, ValueError, rasterio.errors.RasterioError) as error:
            result["population"] = {"available": False, "message": f"WorldPop kunde inte läsas: {error}"}
    if result["show_stops"] or result["show_routes"]:
        try:
            result["transit"] = _transit(*args, _stamp("transit.json.gz", "transit_metadata.json"))
        except (OSError, ValueError) as error:
            result["transit"] = {"available": False, "message": f"Kollektivtrafik kunde inte läsas: {error}"}
    return result


def transit_features(layers: dict[str, Any]) -> list[dict[str, Any]]:
    transit = layers.get("transit", {})
    return ((transit.get("routes", []) if layers.get("show_routes") else [])
            + (transit.get("stops", []) if layers.get("show_stops") else []))


def add_folium_layers(map_object: folium.Map, layers: dict[str, Any]) -> None:
    population = layers.get("population", {})
    if population.get("available"):
        west, south, east, north = population["bounds"]
        folium.raster_layers.ImageOverlay(image=population["image"], bounds=[[south, west], [north, east]],
            name=POPULATION_LABEL, opacity=0.8, zindex=350,
            attr="WorldPop 2026 R2025A/v1 · CC BY 4.0").add_to(map_object)
    for key, label in [("routes", "Linjesträckningar (Dalatrafik)"), ("stops", "Hållplatslägen (Dalatrafik)")]:
        features = layers.get("transit", {}).get(key, []) if layers.get("show_" + key) else []
        if features:
            folium.GeoJson({"type": "FeatureCollection", "features": features}, name=label,
                marker=folium.CircleMarker(radius=5, fill=True, fill_opacity=0.9),
                style_function=lambda feature: {"color": feature["properties"]["color"],
                    "weight": 2, "fillColor": feature["properties"]["color"],
                    "radius": feature["properties"].get("radius", 5)},
                tooltip=folium.GeoJsonTooltip(fields=["label"], labels=False)).add_to(map_object)


def deck_layers(layers: dict[str, Any]) -> list[pdk.Layer]:
    result = []
    population = layers.get("population", {})
    if population.get("available"):
        result.append(pdk.Layer("BitmapLayer", id="worldpop-2026", image=String(population["image"]),
            bounds=population["bounds"], opacity=0.8, pickable=False,
            _image_coordinate_system=String("cartesian")))
    features = transit_features(layers)
    if features:
        stops, paths = [], []
        for feature in features:
            props = feature["properties"]
            row = {**props, "layer_label": TRANSIT_LABEL,
                "category": "Hållplatsläge" if feature["geometry"]["type"] == "Point" else "Linjesträckning",
                "detail": props["label"], "rgb": [24, 119, 184] if props["color"] == "#1877b8" else [130, 138, 145]}
            geometry = feature["geometry"]
            if geometry["type"] == "Point":
                stops.append({**row, "position": geometry["coordinates"]})
            else:
                segments = [geometry["coordinates"]] if geometry["type"] == "LineString" else geometry["coordinates"]
                paths.extend({**row, "path": segment} for segment in segments)
        if paths:
            result.append(pdk.Layer("PathLayer", id="transit-routes", data=paths,
                get_path="path", get_color="rgb", get_width=2, width_units=String("pixels"), pickable=True))
        if stops:
            result.append(pdk.Layer("ScatterplotLayer", id="transit-stops", data=stops,
                get_position="position", get_fill_color="rgb", get_radius="radius",
                radius_units=String("pixels"), get_line_color=[255, 255, 255], stroked=True,
                line_width_min_pixels=1, pickable=True, auto_highlight=True))
    return result


def render_regional_summary(layers: dict[str, Any]) -> None:
    """Keep the source period and meaning next to the views that use the layers."""
    population, transit = layers.get("population", {}), layers.get("transit", {})
    if not population and not transit:
        return
    with st.expander("Befolkning och kollektivtrafik · underlag", expanded=True):
        if population.get("available"):
            st.markdown(f"**WorldPop 2026: cirka {population['total']:,.0f} modellerade personer** inom arbetsområdets tillgängliga rastertäckning.".replace(",", " "))
            st.caption(POPULATION_LEGEND)
            st.caption("Modellerad befolkning, inte besöksbeläggning. Summan räknas på originalrutor vars mittpunkt ligger i området. "
                       "Färgerna visar högsta originalvärde per bildpixel vid översikt; noll och NoData är transparenta.")
            st.markdown("[WorldPop · R2025A/v1 · CC BY 4.0](https://doi.org/10.5258/SOTON/WP00839)")
        if transit.get("available"):
            st.markdown(f"**{len(transit['stops'])} hållplatslägen**, varav **{transit['active_stops']} med avgångar** under {transit['period']}.")
            st.caption("Blått: avgångar under referensveckan. Grått: inga avgångar. Linjer visar GTFS-sträckningar, "
                       "även varianter som kan sakna trafik denna vecka. Vissa linjegeometrier är schematiska. "
                       "Avser Dalatrafiks underlag, inte all trafik eller realtid.")
            st.markdown("[Trafiklab GTFS Regional / Dalatrafik](https://www.trafiklab.se/api/gtfs-datasets/gtfs-regional/)")
        for result in (population, transit):
            if result.get("message"):
                st.info(result["message"])
