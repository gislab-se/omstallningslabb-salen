from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
import sys

from shapely.geometry import shape


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from prototype.scenario_metrics import (
    boundary_to_local,
    calculate_metrics,
    scenario_feature_collection,
)
from prototype.gis_reference import build_gis_map, editor_gis_payload
from prototype.scenario_goals import DEFAULT_TARGETS, evaluate_targets
from prototype.user_testing import create_test_record


BOUNDARY = {
    "type": "Polygon",
    "coordinates": [
        [
            [12.940, 61.180],
            [12.944, 61.180],
            [12.944, 61.183],
            [12.940, 61.183],
            [12.940, 61.180],
        ]
    ],
}


def validate() -> None:
    local = boundary_to_local(BOUNDARY)
    assert local["area_m2"] > 50_000
    buildings = [
        {
            "id": "house-1",
            "type": "small_house",
            "x": 0,
            "y": 0,
            "width_m": 12,
            "depth_m": 8,
            "rotation": 30,
            "dwellings": 1,
        },
        {
            "id": "house-2",
            "type": "apartment",
            "x": 40,
            "y": 30,
            "width_m": 30,
            "depth_m": 14,
            "rotation": 0,
            "dwellings": 8,
        },
    ]
    metrics = calculate_metrics(BOUNDARY, buildings)
    assert metrics["building_count"] == 2
    assert metrics["dwellings"] == 9
    assert metrics["footprint_area_m2"] == 516
    assert metrics["coverage_percent"] > 0
    assert metrics["largest_unbuilt_area_m2"] > 0
    assert metrics["outside_count"] == 0

    outside = [{**buildings[0], "id": "outside", "x": 100_000}]
    assert calculate_metrics(BOUNDARY, outside)["outside_count"] == 1

    targets = {**DEFAULT_TARGETS, "min_dwellings": 9, "min_contiguous_unbuilt_percent": 50}
    assessment = evaluate_targets(metrics, targets)
    assert assessment["all_passed"]
    assert assessment["passed_count"] == 3
    assert assessment["contiguous_unbuilt_percent"] > 50
    failed_assessment = evaluate_targets(
        calculate_metrics(BOUNDARY, outside),
        targets,
    )
    assert not failed_assessment["all_passed"]
    assert next(
        check for check in failed_assessment["checks"] if check["id"] == "inside_boundary"
    )["passed"] is False

    collection = scenario_feature_collection(BOUNDARY, buildings)
    assert collection["type"] == "FeatureCollection"
    assert len(collection["features"]) == 3
    assert shape(collection["features"][0]["geometry"]).is_valid
    assert all(shape(feature["geometry"]).is_valid for feature in collection["features"])
    json.dumps(collection)

    gis_context = {
        "focused": {
            "id": "pilot",
            "name": "Pilot",
            "lat": 61.181,
            "lon": 12.941,
            "kind": "Möjligt pilotområde",
        },
        "radius": 15,
        "visible_places": [],
        "package_points": [],
        "third_places": [],
        "holiday_areas": [],
        "holiday_polygons": [],
        "buildings": [],
        "context_layers": {},
        "boreal": {"available": False},
        "warnings": [],
        "show_study_area": True,
        "show_connections": False,
        "satellite": True,
    }
    gis_map = build_gis_map(
        gis_context,
        boundary=BOUNDARY,
        scenario_geojson=collection,
        fit_to_boundary=True,
    )
    child_types = {type(child).__name__ for child in gis_map._children.values()}
    assert "FitBounds" in child_types
    assert "GeoJson" in child_types

    editor_payload = editor_gis_payload(gis_context)
    assert editor_payload["basemap"] == "satellite"
    assert editor_payload["features"]["type"] == "FeatureCollection"
    assert any(
        feature["properties"]["label"].startswith("Arbetsområde")
        for feature in editor_payload["features"]["features"]
    )
    json.dumps(editor_payload)

    scenarios = {
        name: {
            "metrics": metrics,
            "targets": targets,
            "target_assessment": assessment,
        }
        for name in ("Rutnät", "Ringar", "Kluster")
    }
    test_record = create_test_record(
        test_code="T3-01",
        role="Kommun",
        task_completed="Ja, utan hjälp",
        feedback_score=4,
        preferred_scenario="Kluster",
        comparison_effect="Förtydligade valet",
        unclear="Skillnaden mellan obebyggd yta och naturvärde.",
        scenario_change="Färre hus nära västra gränsen.",
        missing="Verifierade naturvärden.",
        scenarios=scenarios,
        recorded_at=datetime(2026, 8, 13, 12, 0, tzinfo=timezone.utc),
    )
    assert test_record["test_cycle"] == "T3"
    assert test_record["feedback_score_1_5"] == 4
    assert len(test_record["scenarios"]) == 3
    assert test_record["scenarios"][2]["name"] == "Kluster"
    assert test_record["scenarios"][0]["target_assessment"]["all_passed"]
    json.dumps(test_record, ensure_ascii=False)


if __name__ == "__main__":
    validate()
    print("Scenario-MVP: validering OK")
