"""Package local WorldPop and GTFS inputs without changing their source files."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import Window, from_bounds, transform
from shapely import from_wkb
from shapely.geometry import box, mapping

ROOT = Path(__file__).resolve().parents[1]
# Rectangular delivery covering Dalarna and surroundings, NOT a county boundary.
BOUNDS = (12.0, 59.7, 17.0, 62.6)


def write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def prepare(worldpop: Path, transit: Path, output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    raster_path = output / "worldpop_2026.tif"
    with rasterio.open(worldpop) as src:
        if src.crs.to_epsg() != 4326:
            raise ValueError("Expected the original WorldPop EPSG:4326 raster")
        raw_window = from_bounds(*BOUNDS, transform=src.transform)
        col, row = np.floor([raw_window.col_off, raw_window.row_off]).astype(int)
        right, bottom = np.ceil([raw_window.col_off + raw_window.width,
                                 raw_window.row_off + raw_window.height]).astype(int)
        window = Window(col, row, right - col, bottom - row).intersection(
            Window(0, 0, src.width, src.height))
        values = src.read(1, window=window)
        profile = src.profile.copy()
        profile.update(width=values.shape[1], height=values.shape[0],
                       transform=transform(window, src.transform), compress="deflate")
        with rasterio.open(raster_path, "w", **profile) as dst:
            dst.write(values, 1)
            dst.update_tags(**src.tags())
    receipt = json.loads(worldpop.with_suffix(".tif.receipt.json").read_text(encoding="utf-8"))
    receipt.update({"source_file": worldpop.name, "delivery_bounds": BOUNDS,
                    "coverage_note": "Rektangulärt utsnitt för Dalarna med omnejd; svensk befolkning.",
                    "processing": "Window crop aligned to source grid; no resampling or value changes.",
                    "delivery_sha256": hashlib.sha256(raster_path.read_bytes()).hexdigest()})
    write_json(output / "worldpop_metadata.json", receipt)

    stops = pd.read_parquet(transit / "stops.parquet")
    location_type = stops.location_type.fillna("").astype(str)
    selected = stops[
        stops.stop_lon.between(BOUNDS[0], BOUNDS[2])
        & stops.stop_lat.between(BOUNDS[1], BOUNDS[3])
        & location_type.isin(["", "0", "0.0"])
    ].drop(columns="geometry")
    # pandas' JSON writer converts NaN to JSON null.
    stop_rows = json.loads(selected.to_json(orient="records", force_ascii=False))
    links = pd.read_parquet(transit / "links.parquet")
    route_names = links.groupby("route_id").route_name.first().to_dict()
    routes = []
    for item in pd.read_parquet(transit / "route_shapes.parquet").itertuples():
        geom = from_wkb(item.geometry).intersection(box(*BOUNDS))
        if geom.is_empty:
            continue
        # Approximately 3–6 metres here. Only the display geometry is simplified.
        geom = geom.simplify(0.00005, preserve_topology=True)
        routes.append({"type": "Feature", "geometry": mapping(geom), "properties": {
            "shape_id": str(item.shape_id), "route_id": str(item.route_id),
            "route_name": str(route_names.get(item.route_id, item.route_id))}})
    with gzip.open(output / "transit.json.gz", "wt", encoding="utf-8") as dst:
        json.dump({"stops": stop_rows, "routes": routes}, dst, ensure_ascii=False, allow_nan=False)
    metadata = json.loads((transit / "metadata.json").read_text(encoding="utf-8"))
    metadata.update({"delivery_bounds": BOUNDS, "stops": len(stop_rows), "route_shapes": len(routes),
        "stops_excluded": len(stops) - len(stop_rows),
        "stop_selection": "Boarding stops (location_type=0 or empty) within delivery bounds; parent stations excluded.",
        "route_note": "GTFS shapes, not straight links. Variants may have no service in the reference week.",
        "simplification_degrees": 0.00005})
    write_json(output / "transit_metadata.json", metadata)
    print(json.dumps({"worldpop_shape": values.shape, "stops": len(stop_rows),
                      "route_shapes": len(routes), "output": str(output)}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worldpop", type=Path, default=Path(
        r"C:\gislab\projekt\sv_handelskammaren\data\worldpop\swe_pop_2026_CN_100m_R2025A_v1.tif"))
    parser.add_argument("--transit", type=Path, default=Path(
        r"C:\gislab\projekt\kollektivtrafik\data\processed\dalarna"))
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "regional")
    args = parser.parse_args()
    prepare(args.worldpop, args.transit, args.output)
