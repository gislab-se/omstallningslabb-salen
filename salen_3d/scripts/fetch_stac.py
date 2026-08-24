"""Hämta COG-assets från Lantmäteriets STAC-katalog till en lokal katalog.

Sätt LM_USERNAME och LM_PASSWORD om din Lantmäteriet-behörighet kräver det.
Sälenpilotens bekräftade collection är mhm-67_3 och dess höjdasset heter data.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path


STAC_URL = "https://api.lantmateriet.se/stac-hojd/v1"


def load_local_credentials() -> None:
    """Load simple KEY=VALUE pairs from an ignored local file, without dependencies."""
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
    parser.add_argument("--bbox", type=float, nargs=4, metavar=("WEST", "SOUTH", "EAST", "NORTH"), required=True, help="WGS84")
    parser.add_argument("--collection", default=os.environ.get("LM_STAC_COLLECTION", "dtm-cog"))
    parser.add_argument("--asset", default=os.environ.get("LM_STAC_ASSET", "data"))
    parser.add_argument("--output", type=Path, default=Path("data/raw"))
    args = parser.parse_args()
    load_local_credentials()
    username, password = os.environ.get("LM_USERNAME"), os.environ.get("LM_PASSWORD")
    auth = (username, password) if username and password else None

    import requests
    if not args.collection:
        collections = requests.get(f"{STAC_URL}/collections", auth=auth, timeout=30)
        collections.raise_for_status()
        for collection in collections.json().get("collections", []):
            print(collection.get("id"), "–", collection.get("title", ""))
        raise SystemExit("Ange sedan rätt --collection eller LM_STAC_COLLECTION.")

    response = requests.get(
        f"{STAC_URL}/search",
        auth=auth,
        params={"collections": args.collection, "bbox": ",".join(map(str, args.bbox)), "limit": 100},
        timeout=60,
    )
    response.raise_for_status()
    page = response.json()
    items = page.get("features", [])
    # STAC search results are paginated. Following the ``next`` links is
    # essential for larger areas such as the full Sälenfjällen model.
    while next_link := next((link.get("href") for link in page.get("links", []) if link.get("rel") == "next"), None):
        response = requests.get(next_link, auth=auth, timeout=60)
        response.raise_for_status()
        page = response.json()
        items.extend(page.get("features", []))
    if not items:
        raise SystemExit("STAC-sökningen gav inga träffar.")
    args.output.mkdir(parents=True, exist_ok=True)
    for item in items:
        assets = item.get("assets", {})
        if not args.asset:
            print(item.get("id"), "assets:", ", ".join(assets))
            continue
        asset = assets.get(args.asset)
        if not asset or "href" not in asset:
            raise SystemExit(f"Asset '{args.asset}' saknas i {item.get('id')}. Kör utan --asset för att lista assets.")
        target = args.output / f"{item['id']}.tif"
        if target.exists() and target.stat().st_size > 0:
            print("Finns redan:", target)
            continue
        temporary = target.with_suffix(".tif.part")
        if target.exists():
            target.unlink()
        with requests.get(asset["href"], auth=auth, stream=True, timeout=300) as download:
            download.raise_for_status()
            with temporary.open("wb") as handle:
                for chunk in download.iter_content(chunk_size=1024 * 1024):
                    handle.write(chunk)
        temporary.replace(target)
        print("Hämtade:", target)


if __name__ == "__main__":
    main()
