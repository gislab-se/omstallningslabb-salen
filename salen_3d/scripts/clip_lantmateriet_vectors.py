"""Clip downloaded Lantmäteriet building and land-cover GeoPackages to the 3D road area."""
from __future__ import annotations

import sqlite3
import struct
from datetime import datetime, timezone
from pathlib import Path

from shapely import from_wkb, to_wkb, union_all


ROOT = Path(__file__).resolve().parents[2]
CLIP_SOURCE = ROOT / "data" / "data_qgis" / "salen_3d_terrain_coverage.gpkg"
RAW = ROOT / "data" / "raw" / "vector"
OUTPUT = ROOT / "data" / "data_qgis" / "salen_3d_context_clipped.gpkg"
SRS_ID = 3006
BUFFER_METRES = 1_000


def gpkg_to_shapely(blob: bytes):
    flags = blob[3]
    envelope_code = (flags >> 1) & 0b111
    envelope_sizes = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}
    return from_wkb(blob[8 + envelope_sizes[envelope_code]:])


def shapely_to_gpkg(geometry) -> bytes:
    min_x, min_y, max_x, max_y = geometry.bounds
    header = b"GP" + bytes((0, 3)) + struct.pack("<i", SRS_ID)
    envelope = struct.pack("<4d", min_x, max_x, min_y, max_y)
    return header + envelope + to_wkb(geometry, byte_order=1)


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


def create_layer(connection: sqlite3.Connection, name: str, attribute_columns: list[tuple[str, str]], area, description: str) -> None:
    fields = ", ".join(f'"{column}" {data_type or "TEXT"}' for column, data_type in attribute_columns)
    connection.execute(f'CREATE TABLE "{name}" (fid INTEGER PRIMARY KEY AUTOINCREMENT, geom BLOB NOT NULL{", " if fields else ""}{fields})')
    min_x, min_y, max_x, max_y = area.bounds
    connection.execute(
        "INSERT INTO gpkg_contents VALUES (?, 'features', ?, ?, ?, ?, ?, ?, ?, ?)",
        (name, name, description, datetime.now(timezone.utc).isoformat(), min_x, min_y, max_x, max_y, SRS_ID),
    )
    connection.execute("INSERT INTO gpkg_geometry_columns VALUES (?, 'geom', 'GEOMETRY', ?, 0, 0)", (name, SRS_ID))


def copy_clipped_layer(output: sqlite3.Connection, source_path: Path, source_layer: str, output_layer: str, clip_area) -> int:
    with sqlite3.connect(source_path) as source:
        geometry_column = source.execute(
            "SELECT column_name FROM gpkg_geometry_columns WHERE table_name = ?",
            (source_layer,),
        ).fetchone()[0]
        info = source.execute(f'PRAGMA table_info("{source_layer}")').fetchall()
        attributes = [(row[1], row[2]) for row in info if row[1] not in {"fid", geometry_column}]
        create_layer(output, output_layer, attributes, clip_area, f"{source_path.name}: {source_layer}, klippt till 3D-vägnätets 1 km-buffer")
        names = [name for name, _ in attributes]
        select_columns = ", ".join([f'"{geometry_column}"'] + [f'"{name}"' for name in names])
        placeholders = ", ".join(["?"] * (1 + len(names)))
        insert_columns = ", ".join(['geom'] + [f'"{name}"' for name in names])
        count = 0
        for row in source.execute(f'SELECT {select_columns} FROM "{source_layer}"'):
            geometry = gpkg_to_shapely(row[0])
            if geometry.is_empty or not geometry.intersects(clip_area):
                continue
            clipped = geometry.intersection(clip_area)
            if clipped.is_empty:
                continue
            output.execute(f'INSERT INTO "{output_layer}" ({insert_columns}) VALUES ({placeholders})', (shapely_to_gpkg(clipped), *row[1:]))
            count += 1
    return count


def main() -> None:
    with sqlite3.connect(CLIP_SOURCE) as source:
        coverage = [gpkg_to_shapely(row[0]) for row in source.execute("SELECT geom FROM valid_terrain_coverage")]
    clip_area = union_all(coverage).buffer(BUFFER_METRES)
    if OUTPUT.exists():
        OUTPUT.unlink()
    with sqlite3.connect(OUTPUT) as output:
        init_gpkg(output)
        create_layer(output, "clip_polygon_1kmbuff", [("buffer_m", "INTEGER")], clip_area, "Samma polygon som används för NVDB-vägarna")
        output.execute('INSERT INTO "clip_polygon_1kmbuff" (geom, buffer_m) VALUES (?, ?)', (shapely_to_gpkg(clip_area), BUFFER_METRES))
        building_count = 0
        for source in sorted((RAW / "byggnader").glob("*/*.gpkg")):
            building_count += copy_clipped_layer(output, source, "byggnad", source.stem, clip_area)
        landcover_counts = {}
        for layer in ("mark", "markkantlinje", "sankmark"):
            total = 0
            for source in sorted((RAW / "marktacke").glob("*/*.gpkg")):
                output_layer = f"{layer}_{source.stem.removeprefix('marktacke_')}"
                total += copy_clipped_layer(output, source, layer, output_layer, clip_area)
            landcover_counts[layer] = total
    print(f"Skrev {OUTPUT}")
    print(f"byggnad: {building_count}")
    for layer, count in landcover_counts.items():
        print(f"{layer}: {count}")


if __name__ == "__main__":
    main()
