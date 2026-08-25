"""Query and download GeoPackage assets from Lantmäteriet's vector STAC API."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
from urllib.parse import urlparse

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
    parser.add_argument("--collection", required=True, choices=("byggnader", "marktacke"))
    parser.add_argument("--bbox", type=float, nargs=4, required=True, metavar=("WEST", "SOUTH", "EAST", "NORTH"), help="WGS 84")
    parser.add_argument("--output", type=Path, default=Path("data/raw/vector"))
    parser.add_argument("--download", action="store_true", help="Hämta data-assets; annars listas bara träffar")
    args = parser.parse_args()
    load_local_credentials()
    username, password = os.environ.get("LM_USERNAME"), os.environ.get("LM_PASSWORD")
    auth = (username, password) if username and password else None
    response = requests.get(
        f"{STAC_URL}/search",
        auth=auth,
        params={"collections": args.collection, "bbox": ",".join(map(str, args.bbox)), "limit": 100},
        timeout=60,
    )
    response.raise_for_status()
    page = response.json()
    items = page.get("features", [])
    while next_link := next((link.get("href") for link in page.get("links", []) if link.get("rel") == "next"), None):
        response = requests.get(next_link, auth=auth, timeout=60)
        response.raise_for_status()
        page = response.json()
        items.extend(page.get("features", []))
    if not items:
        raise SystemExit("STAC-sökningen gav inga träffar.")
    for item in items:
        assets = item.get("assets", {})
        print(item["id"], "assets:", ", ".join(assets))
        if not args.download:
            continue
        asset = assets.get("data")
        if not asset or "href" not in asset:
            raise SystemExit(f"Asset 'data' saknas i {item['id']}.")
        filename = Path(urlparse(asset["href"]).path).name or f"{item['id']}.gpkg"
        target = args.output / args.collection / filename
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and target.stat().st_size:
            print("Finns redan:", target)
            continue
        temporary = target.with_suffix(target.suffix + ".part")
        with requests.get(asset["href"], auth=auth, stream=True, timeout=300) as download:
            download.raise_for_status()
            with temporary.open("wb") as handle:
                for chunk in download.iter_content(chunk_size=1024 * 1024):
                    handle.write(chunk)
        temporary.replace(target)
        print("Hämtade:", target)


if __name__ == "__main__":
    main()
