from __future__ import annotations

import base64
import json
from pathlib import Path
import sys

from streamlit.testing.v1 import AppTest


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from salen_app.catalog import PACKAGE_DELIVERY_PROFILE, PACKAGE_SERVICE_POINTS, PLACES
from salen_app.map_view import SATELLITE_MAP_STYLE_URL, SATELLITE_TILE_URL, build_deck
from salen_app.network_view import network_for_place, node_size_for_count, pyvis_html
from salen_app.project_card import build_project_card
from salen_app.spatial_context import (
    DEFAULT_BOREAL_META,
    DEFAULT_GPKG,
    LAYER_CONFIG,
    distance_km,
    geodesic_circle,
    load_boreal_overlay,
    load_context_layers,
)
from salen_app.workshop_geography import feature_collection, geography_summary, make_feature


def validate_core() -> None:
    assert len(PLACES) >= 10
    ids = [place["id"] for place in PLACES]
    assert len(ids) == len(set(ids))
    assert {"vastra_trollbacken", "salfjallstorget", "salen_by"}.issubset(ids)

    deck = build_deck(PLACES, "vastra_trollbacken")
    assert len(deck.layers) >= 2

    package_deck = build_deck(
        PLACES,
        "salen_by",
        package_service_points=PACKAGE_SERVICE_POINTS,
    )
    assert len(PACKAGE_SERVICE_POINTS) == 12
    assert PACKAGE_DELIVERY_PROFILE["service_clusters"] == "12"
    assert "package-service" in {layer.id for layer in package_deck.layers}

    third_place_deck = build_deck(
        PLACES,
        "salen_by",
        third_places=[
            {
                "id": "osm-node-1",
                "name": "Testcafé",
                "lat": 61.15,
                "lon": 13.26,
                "category": "Mat och fika",
                "type_label": "Café",
                "source_status": "OSM – behöver verifieras",
                "color": [198, 100, 38, 230],
            }
        ],
    )
    assert "third-places-osm" in {layer.id for layer in third_place_deck.layers}

    holiday_home_deck = build_deck(
        PLACES,
        "salen_by",
        holiday_home_areas=[
            {
                "name": "Fritidshusområde test",
                "polygon": [[13.2, 61.1], [13.3, 61.1], [13.3, 61.2], [13.2, 61.1]],
                "fill_color": [116, 70, 153, 45],
                "line_color": [116, 70, 153, 230],
                "layer_label": "Fritidshusområden 2020 (SCB)",
                "category": "10 hektar",
                "detail": "Testområde",
            }
        ],
    )
    assert "holiday-home-areas-scb" in {layer.id for layer in holiday_home_deck.layers}

    building_use_deck = build_deck(
        PLACES,
        "salen_by",
        building_use=[
            {
                "id": "osm-way-1",
                "name": "Testbyggnad",
                "lat": 61.15,
                "lon": 13.26,
                "building_type": "House",
                "category": "Småhus",
                "source_status": "OSM – byggnadstyp behöver verifieras",
                "color": [80, 127, 174, 205],
            }
        ],
    )
    assert "building-use-osm" in {layer.id for layer in building_use_deck.layers}

    circle = geodesic_circle(15)
    assert len(circle) == 97
    assert circle[0] == circle[-1]

    focus = next(place for place in PLACES if place["id"] == "vastra_trollbacken")
    focused_circle = geodesic_circle(15, focus["lat"], focus["lon"])
    assert focused_circle != circle
    assert distance_km(focus["lat"], focus["lon"], focus["lat"], focus["lon"]) == 0
    assert len(geodesic_circle(100, focus["lat"], focus["lon"])) == 97

    study_deck = build_deck(PLACES, "tandadalen", study_radius_km=15, context_layers={})
    assert len(study_deck.layers) >= 3

    satellite_deck = build_deck(
        PLACES,
        "vastra_trollbacken",
        study_radius_km=15,
        study_center=focus,
        satellite_basemap=True,
    )
    satellite_json = json.loads(satellite_deck.to_json())
    assert satellite_json["initialViewState"]["latitude"] == focus["lat"]
    assert satellite_json["initialViewState"]["longitude"] == focus["lon"]
    assert satellite_json["mapStyle"] == SATELLITE_MAP_STYLE_URL
    assert satellite_json["mapStyle"].startswith("data:application/json;base64,")
    encoded_style = satellite_json["mapStyle"].split(",", maxsplit=1)[1]
    decoded_style = json.loads(base64.b64decode(encoded_style))
    assert decoded_style["sources"]["esri-world-imagery"]["tiles"] == [SATELLITE_TILE_URL]
    assert "satellite-basemap" not in {layer["id"] for layer in satellite_json["layers"]}

    if DEFAULT_GPKG.exists():
        context = load_context_layers(15, tuple(LAYER_CONFIG), focus["lat"], focus["lon"])
        assert context["available"]
        assert context["layers"]["landskapstyp"]["features"]
        max_radius_context = load_context_layers(100, tuple(LAYER_CONFIG), focus["lat"], focus["lon"])
        assert max_radius_context["available"]

    if DEFAULT_BOREAL_META.exists():
        overlay = load_boreal_overlay(15, focus["lat"], focus["lon"])
        assert overlay["available"]
        assert overlay["image"].startswith("data:image/png;base64,")
        assert len(overlay["bounds"]) == 4
        statistics = overlay["statistics"]
        assert statistics is not None
        assert 1 <= statistics["minimum"] <= statistics["maximum"] <= 94
        assert statistics["minimum"] <= statistics["median"] <= statistics["maximum"]
        assert statistics["minimum"] <= statistics["mean"] <= statistics["maximum"]
        assert statistics["pixel_count"] > 0
        overlay_deck = build_deck(
            PLACES,
            "tandadalen",
            study_radius_km=15,
            show_study_area=True,
            boreal_overlay=overlay,
        )
        layer_ids = {layer.id for layer in overlay_deck.layers}
        assert {"boreal-density", "boreal-density-hover", "study-area"}.issubset(layer_ids)
        serialized_deck = overlay_deck.to_json()
        assert '"image": "data:image/png;base64,' in serialized_deck
        assert '"image": "@@=data:image/png;base64,' not in serialized_deck

    nodes, edges = network_for_place(
        "hundfjallet",
        ["Mobilitet", "Aktörer", "Målgrupper", "Systemutmaningar"],
    )
    assert len(nodes) > 5
    assert len(edges) > 4
    network_html = pyvis_html(nodes, edges)
    if network_html is not None:
        assert "white-space: pre-line" in network_html
        assert "max-width: 430px" in network_html
        assert "<b>Källa:</b>" not in network_html

    enriched_nodes, enriched_edges = network_for_place(
        "hundfjallet",
        [
            "Tredje platser",
            "Bebyggelse och boende",
            "Service",
            "Natur och landskap",
            "Egna kartobjekt",
        ],
        {
            "third_places": [{"category": "Mat och fika", "count": 4}],
            "buildings": [{"category": "Småhus", "count": 20}],
            "holiday_homes": {"count": 2, "area_ha": 50},
            "package_service": {"count": 1},
            "gis_layers": [
                {"id": "test", "label": "Testlager", "count": 3, "source": "Testkälla"}
            ],
            "drawn_objects": [
                {
                    "id": "drawn-1",
                    "label": "Testpolygon",
                    "description": "Användarritat test",
                    "status": "Idé",
                    "geometry_label": "Polygon",
                }
            ],
        },
    )
    assert len(enriched_nodes) == 7
    assert len(enriched_edges) == 6
    assert {node["kind"] for node in enriched_nodes} >= {
        "Tredje plats",
        "Byggnad",
        "Boendeområde",
        "Service",
        "GIS-lager",
        "Kartobjekt",
    }
    assert all(edge.get("data_source") and edge.get("status") for edge in enriched_edges)
    assert node_size_for_count(1) < node_size_for_count(10) < node_size_for_count(1_000)
    assert node_size_for_count(1_000_000) == 40

    landscape_nodes, _ = network_for_place(
        "hundfjallet",
        ["Natur och landskap"],
        {
            "gis_layers": [
                {
                    "id": "landskapstyp",
                    "label": "Landskapstyp",
                    "count": 2,
                    "names": ["Fjällandskap", "Älvdalslandskap"],
                    "source": "Testkälla",
                },
                {
                    "id": "skyddad_natur",
                    "label": "Skyddad natur",
                    "count": 13,
                    "source": "Testkälla",
                },
            ],
            "boreal_statistics": {
                "minimum": 1,
                "maximum": 42,
                "median": 7.0,
                "mean": 9.4,
                "pixel_count": 1_000,
            },
        },
    )
    landscape_labels = {node["label"] for node in landscape_nodes}
    assert {"Fjällandskap", "Älvdalslandskap"}.issubset(landscape_labels)
    assert "Skyddad natur · 13 områden" in landscape_labels
    assert "Skoglig värdekärna · medel 9,4 %" in landscape_labels

    card = build_project_card({"title": "Validering", "place": "Sälenfjällen"})
    assert "# Projektkort: Validering" in card
    assert "GISlab" in card

    map_feature = make_feature(
        {"type": "Point", "coordinates": [13.2, 61.15]},
        {"title": "Testpunkt", "status": "Idé"},
    )
    assert feature_collection([map_feature])["type"] == "FeatureCollection"
    assert "Punkt: Testpunkt" in geography_summary([map_feature])
    geographic_card = build_project_card(
        {"title": "Karttest", "geographic_features": [map_feature]}
    )
    assert "## Geografiska objekt" in geographic_card
    assert "Testpunkt" in geographic_card


def validate_streamlit_pages() -> None:
    root_app = AppTest.from_file(ROOT / "streamlit_app.py")
    root_app.run(timeout=30)
    assert not root_app.exception, [item.value for item in root_app.exception]

    for page in sorted((ROOT / "app_pages").glob("*.py")):
        app = AppTest.from_file(page)
        app.session_state["selected_place_id"] = "vastra_trollbacken"
        app.session_state["project_card_markdown"] = ""
        app.run(timeout=30)
        assert not app.exception, (page.name, [item.value for item in app.exception])


validate_core()
validate_streamlit_pages()
print("Projektverkstad Sälenfjällen: validering godkänd")
