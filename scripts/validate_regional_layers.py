"""Check real regional data, raster semantics and shared map integration."""
from __future__ import annotations

import base64
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import Point, Polygon, shape
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from salen_app import regional_data as regional
from salen_app.catalog import PLACES
from salen_app.map_view import build_deck
from salen_app.network_view import network_for_place
from salen_app.spatial_context import geodesic_circle
from prototype.gis_reference import build_gis_map, editor_gis_payload, prepare_gis_context


def check_raster_semantics():
    original_dir = regional.DATA_DIR
    with TemporaryDirectory() as temp:
        regional.DATA_DIR = Path(temp)
        try:
            with rasterio.open(Path(temp) / "worldpop_2026.tif", "w", driver="GTiff",
                    height=2, width=3, count=1, dtype="float32", crs="EPSG:4326",
                    transform=from_origin(13, 61.001, 0.001, 0.001), nodata=-99999) as dst:
                dst.write(np.array([[0, -99999, 1], [2, 3, 4]], dtype="float32"), 1)
            data = regional._population(61, 13.001, 1, (0,))
            assert data["total"] == 10
            assert data["valid_cells"] == 5 and data["zero_cells"] == 1
            assert data["partial"]
            assert not regional._population(50, 0, 1, (0,))["available"]
            rgba = regional.colorize(np.array([[-99999, 0, np.nan, 0.5, 1, 5, 20, 100]]))
            assert (rgba[0, :3, 3] == 0).all()
            assert (rgba[0, 3:, 3] > 0).all()
            assert (rgba[0, 4] == regional.POPULATION_COLORS[1]).all()
        finally:
            regional.DATA_DIR = original_dir
            regional._population.clear()


def check_layers():
    sidebar = {"selected_id": "salen_by", "study_radius_km": 15,
        "show_worldpop": True, "show_transit_stops": True, "show_transit_routes": True,
        "selected_kinds": [], "show_package_service": False, "show_third_places": False,
        "show_holiday_home_areas": False, "show_building_use": False, "selected_layer_labels": [],
        "show_study_area": True, "show_connections": False, "basemap_choice": "Karta"}
    data = regional.load_regional_layers(sidebar)
    pop, transit = data["population"], data["transit"]
    assert pop["available"] and 2000 < pop["total"] < 3000
    image = Image.open(io.BytesIO(base64.b64decode(pop["image"].split(",")[1])))
    assert max(image.size) == 900 and image.mode == "RGBA"
    assert np.array(image)[..., 3].max() > 0
    assert transit["available"] and transit["active_stops"] > 0 and transit["routes"]
    center = next(p for p in PLACES if p["id"] == "salen_by")
    area = Polygon(geodesic_circle(15, center["lat"], center["lon"]))
    assert all(area.covers(Point(f["geometry"]["coordinates"])) for f in transit["stops"])
    assert all(area.buffer(1e-10).covers(shape(f["geometry"])) for f in transit["routes"])
    assert "2026-08-31" in transit["period"]
    for feature in transit["stops"]:
        assert feature["properties"]["color"] == ("#1877b8" if feature["properties"]["departures"] else "#828a91")
    # A change of extent updates totals; layer switches remove the right features.
    small = regional.load_regional_layers({**sidebar, "study_radius_km": 1})
    assert small["population"]["total"] < pop["total"]
    assert len(small["transit"]["stops"]) < len(transit["stops"])
    disabled = regional.load_regional_layers({**sidebar, "show_worldpop": False,
                                             "show_transit_stops": False, "show_transit_routes": False})
    assert not regional.deck_layers(disabled)
    deck = build_deck(PLACES, "salen_by", regional_layers=data)
    assert {"worldpop-2026", "transit-routes", "transit-stops"}.issubset({l.id for l in deck.layers})
    rendered = {layer["id"]: layer for layer in json.loads(deck.to_json())["layers"]}
    assert rendered["transit-routes"]["widthUnits"] == "pixels"
    assert rendered["transit-stops"]["radiusUnits"] == "pixels"
    context = prepare_gis_context(sidebar)
    boundary = {"type": "Polygon", "coordinates": [geodesic_circle(1, center["lat"], center["lon"])]}
    html = build_gis_map(context, boundary=boundary).get_root().render()
    assert "WorldPop" in html and "Dalatrafik" in html
    payload = editor_gis_payload(context)
    assert len(payload["rasters"]) == 1
    assert any(f["properties"].get("stop_id") for f in payload["features"]["features"])
    nodes, _ = network_for_place("salen_by", ["Mobilitet", "Bebyggelse och boende"],
                                {"population": pop, "transit": transit})
    assert {"population:worldpop", "transit:dalatrafik"}.issubset({n["id"] for n in nodes})
    print(f"Real layers OK: population {pop['total']:.2f}, {len(transit['stops'])} stops, {len(transit['routes'])} shapes")


def check_ui():
    app = AppTest.from_file(ROOT / "streamlit_app.py")
    for key, value in {"third_places_osm": False, "holiday_home_areas_scb": False,
        "worldpop_population": True, "transit_stops": True, "transit_routes": True,
        "selected_place_id": "salen_by"}.items():
        app.session_state[key] = value
    app.run(timeout=45)
    for page in ["places", "workshop", "relations"]:
        app.switch_page(f"app_pages/{page}.py").run(timeout=45)
        assert not app.exception, [e.value for e in app.exception]
        for key in ["worldpop_population", "transit_stops", "transit_routes"]:
            assert app.session_state[key]
        assert any("WorldPop 2026: cirka" in m.value for m in app.markdown)
    print("Shared layer controls and all three geographic pages OK")


if __name__ == "__main__":
    check_raster_semantics()
    check_layers()
    check_ui()
