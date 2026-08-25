"""Exportera klippta och förenklade NVDB-vägar från en GeoPackage till GeoJSON."""
from __future__ import annotations

import argparse
import json
import math
import sqlite3
import struct
from pathlib import Path

from pyproj import Transformer


DEFAULT_SOURCE = Path(r"C:\gislab\data\data_handpalagd\dalarna\funkvagklass_salen.gpkg")
LAYER = "funkvagklass_valid_terrain_1kmbuff"


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--layer", default=LAYER, help="GeoPackage-lager med väggeometrier")
    parser.add_argument("--bbox", type=float, nargs=4, default=(387500, 6780000, 410000, 6787500), metavar=("WEST", "SOUTH", "EAST", "NORTH"))
    parser.add_argument("--tolerance", type=float, default=10.0, help="Förenklingstolerans i meter")
    parser.add_argument("--output", type=Path, default=Path("public/data/roads.geojson"))
    return parser.parse_args()


def _wkb_lines(blob: bytes, offset: int) -> tuple[list[list[tuple[float, float]]], int]:
    """Read a LineString or MultiLineString WKB payload without GDAL."""
    byte_order = "<" if blob[offset] == 1 else ">"
    geometry_type = struct.unpack_from(f"{byte_order}I", blob, offset + 1)[0]
    base_type = geometry_type % 1000
    dimensions = 2 + (1 if 1000 <= geometry_type < 2000 or geometry_type >= 3000 else 0) + (1 if 2000 <= geometry_type < 4000 else 0)
    if base_type == 2:
        count = struct.unpack_from(f"{byte_order}I", blob, offset + 5)[0]
        start = offset + 9
        points = [
            struct.unpack_from(f"{byte_order}dd", blob, start + index * dimensions * 8)
            for index in range(count)
        ]
        return [points], start + count * dimensions * 8
    if base_type == 5:
        count = struct.unpack_from(f"{byte_order}I", blob, offset + 5)[0]
        lines: list[list[tuple[float, float]]] = []
        cursor = offset + 9
        for _ in range(count):
            part, cursor = _wkb_lines(blob, cursor)
            lines.extend(part)
        return lines, cursor
    raise ValueError(f"Förväntade LineString eller MultiLineString, fick WKB-typ {geometry_type}")


def gpkg_lines(blob: bytes) -> list[list[tuple[float, float]]]:
    """Read a non-empty GeoPackage line geometry (header + WKB) without GDAL."""
    if blob[:2] != b"GP":
        raise ValueError("Inte en GeoPackage-geometri")
    flags = blob[3]
    envelope_code = (flags >> 1) & 0b111
    envelope_sizes = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}
    offset = 8 + envelope_sizes[envelope_code]
    lines, _ = _wkb_lines(blob, offset)
    return lines


def point_distance(point: tuple[float, float], start: tuple[float, float], end: tuple[float, float]) -> float:
    dx, dy = end[0] - start[0], end[1] - start[1]
    if dx == dy == 0:
        return math.dist(point, start)
    factor = max(0.0, min(1.0, ((point[0] - start[0]) * dx + (point[1] - start[1]) * dy) / (dx * dx + dy * dy)))
    return math.dist(point, (start[0] + factor * dx, start[1] + factor * dy))


def simplify(points: list[tuple[float, float]], tolerance: float) -> list[tuple[float, float]]:
    if len(points) < 3:
        return points
    farthest_distance, farthest_index = 0.0, 0
    for index in range(1, len(points) - 1):
        distance = point_distance(points[index], points[0], points[-1])
        if distance > farthest_distance:
            farthest_distance, farthest_index = distance, index
    if farthest_distance <= tolerance:
        return [points[0], points[-1]]
    return simplify(points[:farthest_index + 1], tolerance)[:-1] + simplify(points[farthest_index:], tolerance)


def main() -> None:
    args = parse_arguments()
    if not args.source.exists():
        raise SystemExit(f"Saknar NVDB-fil: {args.source}")
    west, south, east, north = args.bbox
    transform = Transformer.from_crs("EPSG:3006", "EPSG:4326", always_xy=True)
    connection = sqlite3.connect(args.source)
    rows = connection.execute(f"SELECT fid, geom, Klass FROM {args.layer}").fetchall()
    features = []
    for fid, blob, road_class in rows:
        try:
            lines = gpkg_lines(blob)
        except ValueError:
            continue
        for part_index, points in enumerate(lines):
            xs, ys = zip(*points)
            if max(xs) < west or min(xs) > east or max(ys) < south or min(ys) > north:
                continue
            simplified = simplify(points, args.tolerance)
            coordinates = [transform.transform(x, y) for x, y in simplified]
            features.append({
                "type": "Feature",
                "properties": {"id": f"{fid}-{part_index}", "klass": road_class or "Okänd"},
                "geometry": {"type": "LineString", "coordinates": coordinates},
            })
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({"type": "FeatureCollection", "features": features}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Skrev {args.output} med {len(features)} NVDB-vägar")


if __name__ == "__main__":
    main()
