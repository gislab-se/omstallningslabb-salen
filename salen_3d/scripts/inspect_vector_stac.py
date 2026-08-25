"""List Lantmäteriet vector-STAC collections available to this project's account."""
from __future__ import annotations

import os
import argparse
import sqlite3
from pathlib import Path

import requests


STAC_URL = "https://api.lantmateriet.se/stac-vektor/v1"


def load_local_credentials() -> None:
    credential_file = Path(__file__).resolve().parents[1] / ".env.local"
    if not credential_file.exists():
        return
    for raw_line in credential_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key in {"LM_USERNAME", "LM_PASSWORD"}:
            os.environ.setdefault(key, value.strip().strip('"').strip("'"))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--list-gpkg", type=Path, help="Skriv ut lager i en GeoPackage och avsluta")
    args = parser.parse_args()
    if args.list_gpkg:
        with sqlite3.connect(args.list_gpkg) as connection:
            for name, description in connection.execute("SELECT table_name, description FROM gpkg_contents ORDER BY table_name"):
                print(f"{name}\t{description or ''}")
        return
    load_local_credentials()
    username, password = os.environ.get("LM_USERNAME"), os.environ.get("LM_PASSWORD")
    auth = (username, password) if username and password else None
    response = requests.get(f"{STAC_URL}/collections", auth=auth, timeout=60)
    response.raise_for_status()
    for collection in response.json().get("collections", []):
        print(f"{collection.get('id')}\t{collection.get('title', '')}")


if __name__ == "__main__":
    main()
