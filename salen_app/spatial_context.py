from __future__ import annotations

import math
import os
from pathlib import Path
import sqlite3
from typing import Any
import base64
import io
import json

import streamlit as st
from shapely import from_wkb, make_valid
from shapely.geometry import MultiPolygon, Polygon
from PIL import Image, ImageChops, ImageDraw


TANDADALEN = {"name": "Tandådalen", "lat": 61.177, "lon": 12.999}
PROJECT_DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "map_context"
PROJECT_GPKG = PROJECT_DATA_DIR / "lst_layers.gpkg"
PROJECT_BOREAL_META = PROJECT_DATA_DIR / "tathetsanalys_3000m_procent.overlay.json"
DEFAULT_GPKG = Path(
    os.environ.get(
        "SALEN_CONTEXT_GPKG",
        str(PROJECT_GPKG),
    )
)
DEFAULT_BOREAL_META = Path(
    os.environ.get(
        "SALEN_BOREAL_META",
        str(PROJECT_BOREAL_META),
    )
)
BOREAL_LAYER_LABEL = "Skoglig värdekärna"
BOREAL_LEGEND_ITEMS = [
    ("1–30", "linear-gradient(90deg, rgba(27,94,32,0.08), rgba(27,94,32,0.60))"),
    ("31–60", "#8bc34a"),
    ("61–70", "#fdd835"),
    ("71–80", "#fb8c00"),
    ("81–90", "#e53935"),
    ("91–94", "#7f0000"),
]

LAYER_CONFIG: dict[str, dict[str, Any]] = {
    "landskapstyp": {
        "label": "Landskapstyp",
        "name": "Namn",
        "category": None,
        "detail": None,
        "link": "Beskrivnin",
        "fill_color": [91, 143, 88, 55],
        "line_color": [54, 105, 57, 190],
        "source_caption": "Länsstyrelsen Dalarnas landskapsanalys.",
    },
    "landskapskaraktar": {
        "label": "Landskapskaraktär",
        "name": "LK_namn",
        "category": "Ingar_i_LT",
        "detail": None,
        "link": "LK_beskr",
        "fill_color": [211, 163, 73, 38],
        "line_color": [164, 111, 29, 190],
        "source_caption": "Länsstyrelsen Dalarnas landskapskaraktärsanalys.",
    },
    "kulturmiljovard": {
        "label": "Riksintresse kulturmiljövård",
        "name": "NAMN",
        "category": "ORIGINALID",
        "detail": "BESKRIVNIN",
        "link": "OBJEKTLANK",
        "fill_color": [168, 82, 130, 58],
        "line_color": [121, 48, 91, 210],
        "source_caption": "Riksantikvarieämbetets riksintresseunderlag.",
    },
    "rorligt_friluftsliv": {
        "label": "Riksintresse rörligt friluftsliv",
        "name": "namn",
        "category": "originalid",
        "detail": "beskrivnin",
        "link": "objektlank",
        "fill_color": [55, 129, 173, 45],
        "line_color": [32, 91, 129, 210],
        "source_caption": "Riksintresse enligt miljöbalkens fjärde kapitel.",
    },
    "nature_reserve": {
        "label": "Skyddad natur",
        "name": "name",
        "category": "objekttyp",
        "detail": "djurskyddstyp",
        "link": None,
        "fill_color": [42, 133, 91, 62],
        "line_color": [25, 91, 60, 210],
        "source_caption": "Länsstyrelsens bearbetade underlag för skyddad natur.",
    },
}

LAYER_LABEL_TO_ID = {config["label"]: layer_id for layer_id, config in LAYER_CONFIG.items()}
BACKGROUND_LAYER_LABELS = [*LAYER_LABEL_TO_ID, BOREAL_LAYER_LABEL]


def geodesic_circle(
    radius_km: float,
    center_lat: float = float(TANDADALEN["lat"]),
    center_lon: float = float(TANDADALEN["lon"]),
    segments: int = 96,
) -> list[list[float]]:
    """Return a WGS84 circle around the supplied center using spherical direct geodesics."""
    earth_radius_km = 6_371.0088
    angular_distance = radius_km / earth_radius_km
    latitude = math.radians(center_lat)
    longitude = math.radians(center_lon)
    coordinates: list[list[float]] = []

    for index in range(segments):
        bearing = 2 * math.pi * index / segments
        result_latitude = math.asin(
            math.sin(latitude) * math.cos(angular_distance)
            + math.cos(latitude) * math.sin(angular_distance) * math.cos(bearing)
        )
        result_longitude = longitude + math.atan2(
            math.sin(bearing) * math.sin(angular_distance) * math.cos(latitude),
            math.cos(angular_distance) - math.sin(latitude) * math.sin(result_latitude),
        )
        coordinates.append([math.degrees(result_longitude), math.degrees(result_latitude)])

    coordinates.append(coordinates[0])
    return coordinates


def distance_km(
    latitude: float,
    longitude: float,
    center_lat: float = float(TANDADALEN["lat"]),
    center_lon: float = float(TANDADALEN["lon"]),
) -> float:
    earth_radius_km = 6_371.0088
    latitude_1 = math.radians(center_lat)
    latitude_2 = math.radians(latitude)
    delta_latitude = latitude_2 - latitude_1
    delta_longitude = math.radians(longitude - center_lon)
    haversine = (
        math.sin(delta_latitude / 2) ** 2
        + math.cos(latitude_1) * math.cos(latitude_2) * math.sin(delta_longitude / 2) ** 2
    )
    return 2 * earth_radius_km * math.asin(math.sqrt(haversine))


def _mercator_y(latitude: float) -> float:
    latitude = max(-85.05112878, min(85.05112878, latitude))
    latitude_radians = math.radians(latitude)
    return math.log(math.tan(math.pi / 4 + latitude_radians / 2))


def _inverse_mercator_y(value: float) -> float:
    return math.degrees(2 * math.atan(math.exp(value)) - math.pi / 2)


@st.cache_data(show_spinner=False, max_entries=16)
def load_boreal_overlay(
    radius_km: int,
    center_lat: float = float(TANDADALEN["lat"]),
    center_lon: float = float(TANDADALEN["lon"]),
    metadata_path: str = str(DEFAULT_BOREAL_META),
) -> dict[str, Any]:
    """Crop and mask the forest-core density overlay to the selected study area."""
    config_path = Path(metadata_path)
    if not config_path.exists():
        return {"available": False, "message": "Rastermetadata saknas."}

    config = json.loads(config_path.read_text(encoding="utf-8"))
    image_path = config_path.parent / str(config.get("image", ""))
    if not image_path.exists():
        return {"available": False, "message": "Rasterbilden saknas."}

    bounds = config["bounds_4326"]
    south, west = map(float, bounds[0])
    north, east = map(float, bounds[1])
    image = Image.open(image_path).convert("RGBA")
    width, height = image.size
    north_y = _mercator_y(north)
    south_y = _mercator_y(south)

    def to_pixel(longitude: float, latitude: float) -> tuple[float, float]:
        x = (longitude - west) / (east - west) * width
        y = (north_y - _mercator_y(latitude)) / (north_y - south_y) * height
        return x, y

    circle_pixels = [
        to_pixel(longitude, latitude)
        for longitude, latitude in geodesic_circle(radius_km, center_lat, center_lon)
    ]
    min_x = max(0, math.floor(min(point[0] for point in circle_pixels)))
    max_x = min(width, math.ceil(max(point[0] for point in circle_pixels)))
    min_y = max(0, math.floor(min(point[1] for point in circle_pixels)))
    max_y = min(height, math.ceil(max(point[1] for point in circle_pixels)))
    if min_x >= max_x or min_y >= max_y:
        return {"available": False, "message": "Arbetsområdet ligger utanför rastret."}

    cropped = image.crop((min_x, min_y, max_x, max_y))
    mask = Image.new("L", cropped.size, 0)
    ImageDraw.Draw(mask).polygon(
        [(x - min_x, y - min_y) for x, y in circle_pixels],
        fill=255,
    )
    cropped.putalpha(ImageChops.multiply(cropped.getchannel("A"), mask))

    statistics_result: dict[str, float | int] | None = None
    sample_image_path = config_path.parent / str(config.get("sample_image", ""))
    if sample_image_path.exists():
        sample_image = Image.open(sample_image_path).convert("LA")
        if sample_image.size == image.size:
            sample_crop = sample_image.crop((min_x, min_y, max_x, max_y))
            values, source_alpha = sample_crop.split()
            valid_mask = ImageChops.multiply(source_alpha, mask)
            histogram = values.histogram(mask=valid_mask)
            raster_min = int(config.get("raster_min", 1))
            raster_max = int(config.get("raster_max", 94))
            valid_counts = histogram[raster_min : raster_max + 1]
            pixel_count = sum(valid_counts)
            if pixel_count:
                minimum = next(
                    value for value in range(raster_min, raster_max + 1) if histogram[value]
                )
                maximum = next(
                    value
                    for value in range(raster_max, raster_min - 1, -1)
                    if histogram[value]
                )
                middle_positions = {(pixel_count - 1) // 2, pixel_count // 2}
                middle_values: list[int] = []
                cumulative = 0
                for value in range(raster_min, raster_max + 1):
                    next_cumulative = cumulative + histogram[value]
                    middle_values.extend(
                        value
                        for position in sorted(middle_positions)
                        if cumulative <= position < next_cumulative
                    )
                    cumulative = next_cumulative
                    if len(middle_values) == len(middle_positions):
                        break
                median = sum(middle_values) / len(middle_values)
                mean = sum(value * histogram[value] for value in range(256)) / pixel_count
                statistics_result = {
                    "minimum": minimum,
                    "maximum": maximum,
                    "median": round(median, 1),
                    "mean": round(mean, 1),
                    "pixel_count": pixel_count,
                }

    buffer = io.BytesIO()
    cropped.save(buffer, format="PNG", optimize=True)
    image_data = "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")

    crop_west = west + min_x / width * (east - west)
    crop_east = west + max_x / width * (east - west)
    crop_north_y = north_y - min_y / height * (north_y - south_y)
    crop_south_y = north_y - max_y / height * (north_y - south_y)
    return {
        "available": True,
        "image": image_data,
        "bounds": [crop_west, _inverse_mercator_y(crop_south_y), crop_east, _inverse_mercator_y(crop_north_y)],
        "raster_min": int(config.get("raster_min", 1)),
        "raster_max": int(config.get("raster_max", 94)),
        "statistics": statistics_result,
        "report_url": "https://geodata.naturvardsverket.se/nedladdning/Skog/Slutrapport_Landskapsanalys_av_skogliga_vardekarnor_i_boreal_region.pdf",
    }


def _geometry_from_gpkg(blob: bytes):
    if blob[:2] != b"GP":
        return from_wkb(blob)
    envelope_code = (blob[3] >> 1) & 0b111
    envelope_size = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}.get(envelope_code)
    if envelope_size is None:
        raise ValueError(f"Okänd GeoPackage-envelope: {envelope_code}")
    return from_wkb(blob[8 + envelope_size :])


def _quote(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def _polygon_parts(geometry) -> list[Polygon]:
    if geometry.is_empty:
        return []
    if isinstance(geometry, Polygon):
        return [geometry]
    if isinstance(geometry, MultiPolygon):
        return list(geometry.geoms)
    return [part for part in getattr(geometry, "geoms", []) if isinstance(part, Polygon)]


def _select_columns(config: dict[str, Any]) -> list[str]:
    columns = ["fid", "geom", config["name"]]
    for key in ("category", "detail", "link"):
        column = config.get(key)
        if column and column not in columns:
            columns.append(column)
    return columns


@st.cache_data(show_spinner=False, max_entries=16)
def load_context_layers(
    radius_km: int,
    layer_ids: tuple[str, ...],
    center_lat: float = float(TANDADALEN["lat"]),
    center_lon: float = float(TANDADALEN["lon"]),
    gpkg_path: str = str(DEFAULT_GPKG),
) -> dict[str, Any]:
    """Read, clip and simplify public context layers within the selected circle."""
    source_path = Path(gpkg_path)
    if not source_path.exists():
        return {"available": False, "source": str(source_path), "layers": {}, "message": "Datakällan saknas."}

    circle_coordinates = geodesic_circle(radius_km, center_lat, center_lon)
    circle = Polygon(circle_coordinates)
    min_x, min_y, max_x, max_y = circle.bounds
    result: dict[str, Any] = {"available": True, "source": str(source_path), "layers": {}}

    with sqlite3.connect(source_path) as connection:
        for layer_id in layer_ids:
            config = LAYER_CONFIG[layer_id]
            columns = _select_columns(config)
            table = _quote(layer_id)
            rtree = _quote(f"rtree_{layer_id}_geom")
            select_clause = ", ".join(f"t.{_quote(column)}" for column in columns)
            query = (
                f"SELECT {select_clause} FROM {table} t "
                f"JOIN {rtree} r ON t.fid = r.id "
                "WHERE r.maxx >= ? AND r.minx <= ? AND r.maxy >= ? AND r.miny <= ?"
            )
            rows = connection.execute(query, (min_x, max_x, min_y, max_y)).fetchall()
            polygons: list[dict[str, Any]] = []
            features: list[dict[str, Any]] = []

            for row in rows:
                values = dict(zip(columns, row))
                geometry = _geometry_from_gpkg(values.pop("geom"))
                if not geometry.is_valid:
                    geometry = make_valid(geometry)
                clipped = geometry.intersection(circle)
                if clipped.is_empty:
                    continue
                simplified = clipped.simplify(0.00015, preserve_topology=True)
                feature = {
                    "feature_id": f"{layer_id}-{values['fid']}",
                    "name": str(values.get(config["name"]) or "Namnlöst område").strip(),
                    "category": str(values.get(config.get("category")) or config["label"]).strip(),
                    "detail": str(values.get(config.get("detail")) or config["source_caption"]).strip(),
                    "link": str(values.get(config.get("link")) or "").strip(),
                }
                features.append(feature)
                for part_index, polygon in enumerate(_polygon_parts(simplified)):
                    polygons.append(
                        {
                            **feature,
                            "part_id": f"{feature['feature_id']}-{part_index}",
                            "polygon": [[float(x), float(y)] for x, y in polygon.exterior.coords],
                            "layer_label": config["label"],
                            "fill_color": config["fill_color"],
                            "line_color": config["line_color"],
                        }
                    )

            unique_features = {feature["feature_id"]: feature for feature in features}
            result["layers"][layer_id] = {
                "label": config["label"],
                "polygons": polygons,
                "features": sorted(unique_features.values(), key=lambda item: item["name"]),
            }

    return result
