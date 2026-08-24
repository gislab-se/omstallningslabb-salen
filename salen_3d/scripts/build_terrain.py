"""Skapa ett litet webbläsargrid från en eller flera Lantmäteriet-COG-filer.

Exempel (pilotområdet, koordinater i SWEREF 99 TM):
  python scripts/build_terrain.py --input data/raw/*.tif --bbox 660000 6770000 671000 6780000 --resolution 25
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, nargs="+", required=True, help="Lokala GeoTIFF/COG-filer")
    parser.add_argument("--bbox", type=float, nargs=4, metavar=("WEST", "SOUTH", "EAST", "NORTH"), required=True)
    parser.add_argument("--resolution", type=float, default=25, help="Cellstorlek i meter för webbgridet")
    parser.add_argument("--output", type=Path, default=Path("public/data/terrain"))
    parser.add_argument("--name", default="salen-pilot")
    return parser.parse_args()


def main() -> None:
    args = arguments()
    try:
        import numpy as np
        import rasterio
        from rasterio.merge import merge
        from rasterio.vrt import WarpedVRT
        from rasterio.enums import Resampling
        from pyproj import Transformer
    except ImportError as error:
        raise SystemExit("Installera rasterio, numpy och pyproj: pip install rasterio numpy pyproj") from error

    missing = [str(path) for path in args.input if not path.exists()]
    if missing:
        raise SystemExit(f"Saknade källfiler: {', '.join(missing)}")

    west, south, east, north = args.bbox
    if not west < east or not south < north or args.resolution <= 0:
        raise SystemExit("bbox ska anges west south east north och upplösningen ska vara positiv.")

    datasets = [rasterio.open(path) for path in args.input]
    vrts = [WarpedVRT(dataset, crs="EPSG:3006", resampling=Resampling.average, nodata=np.nan) for dataset in datasets]
    try:
        grid, transform = merge(vrts, bounds=(west, south, east, north), res=args.resolution, nodata=np.nan, dtype="float32")
    finally:
        for vrt in vrts:
            vrt.close()
        for dataset in datasets:
            dataset.close()

    values = grid[0]
    valid = np.isfinite(values)
    if not valid.any():
        raise SystemExit("Inga giltiga höjdvärden hittades i den valda rutan.")

    # Fyll enstaka tomma celler med median. Större NoData-områden ska granskas före publicering.
    # Keep a validity mask so the browser can leave larger NoData areas out
    # of the terrain mesh instead of presenting them as invented flat ground.
    valid_mask = valid.astype("uint8", copy=True)
    # Fill values only to keep the Float32 grid finite for labels and other
    # overlays. The companion mask controls which terrain faces are rendered.
    values[~valid] = float(np.nanmedian(values))
    output = args.output
    output.mkdir(parents=True, exist_ok=True)
    binary_path = output / f"{args.name}.bin"
    mask_path = output / f"{args.name}-valid.bin"
    values.astype("<f4", copy=False).tofile(binary_path)
    valid_mask.tofile(mask_path)

    to_wgs84 = Transformer.from_crs("EPSG:3006", "EPSG:4326", always_xy=True)
    center_lon, center_lat = to_wgs84.transform((west + east) / 2, (south + north) / 2)
    metadata = {
        "width": int(values.shape[1]),
        "height": int(values.shape[0]),
        "cellSize": args.resolution,
        "minElevation": round(float(np.min(values)), 2),
        "maxElevation": round(float(np.max(values)), 2),
        "center": {"lat": center_lat, "lon": center_lon},
        "heightFile": binary_path.name,
        "maskFile": mask_path.name,
        "source": "Lantmäteriet, Markhöjdmodell Nedladdning. Plan: SWEREF 99 TM. Höjd: RH 2000.",
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "processing": {"targetCrs": "EPSG:3006", "bbox": args.bbox, "resolutionMetres": args.resolution, "inputs": [path.name for path in args.input]},
    }
    (output / f"{args.name}.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Skrev {binary_path} ({values.shape[1]} × {values.shape[0]} celler)")


if __name__ == "__main__":
    main()
