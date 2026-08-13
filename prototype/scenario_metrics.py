from __future__ import annotations

from copy import deepcopy
import math
from typing import Any

from shapely import affinity
from shapely.geometry import Polygon, mapping, shape
from shapely.ops import transform, unary_union


EARTH_RADIUS_M = 6_371_008.8


def _origin(boundary_geojson: dict[str, Any]) -> tuple[float, float]:
    polygon = shape(boundary_geojson)
    point = polygon.centroid
    return float(point.y), float(point.x)


def _projector(origin_lat: float, origin_lon: float):
    latitude_scale = math.pi * EARTH_RADIUS_M / 180.0
    longitude_scale = latitude_scale * math.cos(math.radians(origin_lat))

    def project(x: float, y: float, z: float | None = None):
        projected = ((x - origin_lon) * longitude_scale, (y - origin_lat) * latitude_scale)
        return (*projected, z) if z is not None else projected

    def unproject(x: float, y: float, z: float | None = None):
        geographic = (origin_lon + x / longitude_scale, origin_lat + y / latitude_scale)
        return (*geographic, z) if z is not None else geographic

    return project, unproject


def boundary_to_local(boundary_geojson: dict[str, Any]) -> dict[str, Any]:
    """Project a WGS84 plan polygon to a local metre-based coordinate system."""
    origin_lat, origin_lon = _origin(boundary_geojson)
    project, _ = _projector(origin_lat, origin_lon)
    polygon = transform(project, shape(boundary_geojson))
    return {
        "origin": {"lat": origin_lat, "lon": origin_lon},
        "polygon": mapping(polygon),
        "area_m2": float(polygon.area),
    }


def building_polygon(building: dict[str, Any]) -> Polygon:
    width = max(float(building.get("width_m", 0)), 1.0)
    depth = max(float(building.get("depth_m", 0)), 1.0)
    center_x = float(building.get("x", 0))
    center_y = float(building.get("y", 0))
    rotation = float(building.get("rotation", 0))
    rectangle = Polygon(
        [
            (-width / 2, -depth / 2),
            (width / 2, -depth / 2),
            (width / 2, depth / 2),
            (-width / 2, depth / 2),
        ]
    )
    rectangle = affinity.rotate(rectangle, rotation, origin=(0, 0))
    return affinity.translate(rectangle, center_x, center_y)


def calculate_metrics(
    boundary_geojson: dict[str, Any],
    buildings: list[dict[str, Any]],
    *,
    impact_buffer_m: float = 4.0,
) -> dict[str, Any]:
    local = boundary_to_local(boundary_geojson)
    boundary = shape(local["polygon"])
    footprints = [building_polygon(item) for item in buildings]
    building_union = unary_union(footprints) if footprints else Polygon()
    affected_union = (
        unary_union([item.buffer(impact_buffer_m, cap_style="square") for item in footprints])
        if footprints
        else Polygon()
    )
    unbuilt = boundary.difference(affected_union)
    components = [unbuilt] if isinstance(unbuilt, Polygon) else list(getattr(unbuilt, "geoms", []))
    largest_unbuilt = max((part.area for part in components if isinstance(part, Polygon)), default=0.0)
    outside_count = sum(not boundary.covers(footprint) for footprint in footprints)
    footprint_area = float(building_union.intersection(boundary).area)
    boundary_area = float(boundary.area)
    dwellings = sum(int(item.get("dwellings", 0)) for item in buildings)
    return {
        "building_count": len(buildings),
        "dwellings": dwellings,
        "boundary_area_m2": boundary_area,
        "footprint_area_m2": footprint_area,
        "coverage_percent": 100 * footprint_area / boundary_area if boundary_area else 0.0,
        "unbuilt_area_m2": float(unbuilt.area),
        "largest_unbuilt_area_m2": float(largest_unbuilt),
        "outside_count": outside_count,
        "impact_buffer_m": impact_buffer_m,
    }


def scenario_feature_collection(
    boundary_geojson: dict[str, Any], buildings: list[dict[str, Any]]
) -> dict[str, Any]:
    """Export the boundary and building footprints as WGS84 GeoJSON."""
    origin_lat, origin_lon = _origin(boundary_geojson)
    _, unproject = _projector(origin_lat, origin_lon)
    features: list[dict[str, Any]] = [
        {
            "type": "Feature",
            "geometry": deepcopy(boundary_geojson),
            "properties": {
                "feature_type": "preliminary_plan_area",
                "status": "Preliminärt arbetsunderlag",
            },
        }
    ]
    for item in buildings:
        footprint = transform(unproject, building_polygon(item))
        features.append(
            {
                "type": "Feature",
                "id": str(item.get("id", "building")),
                "geometry": mapping(footprint),
                "properties": {
                    "feature_type": "scenario_building",
                    "building_type": item.get("type", "Byggnad"),
                    "width_m": float(item.get("width_m", 0)),
                    "depth_m": float(item.get("depth_m", 0)),
                    "rotation_degrees": float(item.get("rotation", 0)),
                    "dwellings": int(item.get("dwellings", 0)),
                    "status": "Scenariogeometri – ej projekterad byggnad",
                },
            }
        )
    return {"type": "FeatureCollection", "features": features}
