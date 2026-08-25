"""Export the published Sälen terrain coverage as QGIS-compatible GeoPackage layers."""
from __future__ import annotations

import json
import sqlite3
import struct
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import rasterio
from rasterio.features import shapes
from rasterio.transform import from_origin

PROJECT = Path(__file__).resolve().parents[1]
METADATA = PROJECT / "public" / "data" / "terrain" / "salen-pilot.json"
MASK = PROJECT / "public" / "data" / "terrain" / "salen-pilot-valid.bin"
RAW_TILES = PROJECT / "data" / "raw" / "dtm-cog"
OUTPUT = PROJECT.parent / "data" / "data_qgis" / "salen_3d_terrain_coverage.gpkg"
SRS_ID = 3006


def gpkg_polygon(coordinates: list[list[tuple[float, float]]]) -> bytes:
    xs = [x for ring in coordinates for x, _ in ring]
    ys = [y for ring in coordinates for _, y in ring]
    envelope = struct.pack("<4d", min(xs), max(xs), min(ys), max(ys))
    wkb = bytearray(struct.pack("<BI", 1, 3))
    wkb.extend(struct.pack("<I", len(coordinates)))
    for ring in coordinates:
        wkb.extend(struct.pack("<I", len(ring)))
        for x, y in ring:
            wkb.extend(struct.pack("<dd", x, y))
    return b"GP" + bytes((0, 3)) + struct.pack("<i", SRS_ID) + envelope + bytes(wkb)


def init_gpkg(connection: sqlite3.Connection) -> None:
    connection.executescript(
        """
        PRAGMA application_id=1196437808;
        PRAGMA user_version=10300;
        CREATE TABLE gpkg_spatial_ref_sys (
          srs_name TEXT NOT NULL, srs_id INTEGER NOT NULL PRIMARY KEY,
          organization TEXT NOT NULL, organization_coordsys_id INTEGER NOT NULL,
          definition TEXT NOT NULL, description TEXT
        );
        INSERT INTO gpkg_spatial_ref_sys VALUES
          ('Undefined Cartesian SRS', -1, 'NONE', -1, 'undefined', 'undefined Cartesian coordinate reference system'),
          ('Undefined geographic SRS', 0, 'NONE', 0, 'undefined', 'undefined geographic coordinate reference system'),
          ('SWEREF99 TM', 3006, 'EPSG', 3006,
           'PROJCS["SWEREF99 TM",GEOGCS["SWEREF99",DATUM["SWEREF99",SPHEROID["GRS 1980",6378137,298.257222101]],PRIMEM["Greenwich",0],UNIT["degree",0.0174532925199433]],PROJECTION["Transverse_Mercator"],PARAMETER["latitude_of_origin",0],PARAMETER["central_meridian",15],PARAMETER["scale_factor",0.9996],PARAMETER["false_easting",500000],PARAMETER["false_northing",0],UNIT["metre",1]]',
           'SWEREF 99 TM');
        CREATE TABLE gpkg_contents (
          table_name TEXT NOT NULL PRIMARY KEY, data_type TEXT NOT NULL,
          identifier TEXT UNIQUE, description TEXT DEFAULT '', last_change DATETIME NOT NULL,
          min_x DOUBLE, min_y DOUBLE, max_x DOUBLE, max_y DOUBLE, srs_id INTEGER
        );
        CREATE TABLE gpkg_geometry_columns (
          table_name TEXT NOT NULL, column_name TEXT NOT NULL, geometry_type_name TEXT NOT NULL,
          srs_id INTEGER NOT NULL, z TINYINT NOT NULL, m TINYINT NOT NULL,
          PRIMARY KEY (table_name, column_name)
        );
        """
    )


def add_layer(connection: sqlite3.Connection, name: str, description: str, bbox: tuple[float, float, float, float], fields: str) -> None:
    west, south, east, north = bbox
    connection.execute(f'CREATE TABLE "{name}" (fid INTEGER PRIMARY KEY AUTOINCREMENT, geom BLOB NOT NULL, {fields})')
    connection.execute(
        "INSERT INTO gpkg_contents VALUES (?, 'features', ?, ?, ?, ?, ?, ?, ?, ?)",
        (name, name, description, datetime.now(timezone.utc).isoformat(), west, south, east, north, SRS_ID),
    )
    connection.execute(
        "INSERT INTO gpkg_geometry_columns VALUES (?, 'geom', 'POLYGON', ?, 0, 0)",
        (name, SRS_ID),
    )


def main() -> None:
    metadata = json.loads(METADATA.read_text(encoding="utf-8"))
    processing = metadata["processing"]
    west, south, east, north = map(float, processing["bbox"])
    width, height = int(metadata["width"]), int(metadata["height"])
    cell_size = float(metadata["cellSize"])
    mask = np.frombuffer(MASK.read_bytes(), dtype=np.uint8).reshape((height, width)).astype(bool)
    if OUTPUT.exists():
        OUTPUT.unlink()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    bbox = (west, south, east, north)
    with sqlite3.connect(OUTPUT) as connection:
        init_gpkg(connection)
        add_layer(connection, "terrain_model_extent", "Hela rektangeln som laddas i 3D-modellen", bbox, "description TEXT")
        ring = [(west, south), (east, south), (east, north), (west, north), (west, south)]
        connection.execute("INSERT INTO terrain_model_extent (geom, description) VALUES (?, ?)", (gpkg_polygon([ring]), "50 m terränggrid, inklusive NoData"))

        add_layer(connection, "valid_terrain_coverage", "Giltiga höjdceller i den publicerade 3D-modellen; använd detta för klippning", bbox, "coverage_pct REAL")
        transform = from_origin(west, north, cell_size, cell_size)
        for geometry, _ in shapes(mask.astype(np.uint8), mask=mask, transform=transform):
            rings = [[(float(x), float(y)) for x, y in ring] for ring in geometry["coordinates"]]
            connection.execute("INSERT INTO valid_terrain_coverage (geom, coverage_pct) VALUES (?, ?)", (gpkg_polygon(rings), 100.0))

        add_layer(connection, "source_tiles", "Lantmäteriets Markhöjdmodell (dtm-cog) som ligger bakom modellen", bbox, "filename TEXT, valid_data_pct REAL")
        for tile in sorted(RAW_TILES.glob("*.tif")):
            with rasterio.open(tile) as dataset:
                bounds = dataset.bounds
                tile_ring = [(bounds.left, bounds.bottom), (bounds.right, bounds.bottom), (bounds.right, bounds.top), (bounds.left, bounds.top), (bounds.left, bounds.bottom)]
                sample = dataset.read(1, out_shape=(1, 250, 250), masked=True)
                valid_pct = float((~sample.mask).mean() * 100) if np.ma.isMaskedArray(sample) else 100.0
            connection.execute("INSERT INTO source_tiles (geom, filename, valid_data_pct) VALUES (?, ?, ?)", (gpkg_polygon([tile_ring]), tile.name, valid_pct))
    valid_pct = float(mask.mean() * 100)
    print(f"Skrev {OUTPUT} ({valid_pct:.2f}% giltiga höjdceller, {len(list(RAW_TILES.glob('*.tif')))} källtiles)")


if __name__ == "__main__":
    main()
