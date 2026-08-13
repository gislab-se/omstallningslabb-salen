from __future__ import annotations

from copy import deepcopy
from datetime import datetime
from typing import Any


def scenario_test_snapshot(scenarios: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Return a compact, reproducible snapshot for a user-test response."""
    snapshot = []
    for name, scenario in scenarios.items():
        metrics = scenario["metrics"]
        targets = deepcopy(scenario.get("targets", {}))
        assessment = deepcopy(scenario.get("target_assessment", {}))
        snapshot.append(
            {
                "name": name,
                "building_count": int(metrics["building_count"]),
                "dwellings": int(metrics["dwellings"]),
                "footprint_area_m2": round(float(metrics["footprint_area_m2"]), 2),
                "coverage_percent": round(float(metrics["coverage_percent"]), 3),
                "largest_unbuilt_area_m2": round(
                    float(metrics["largest_unbuilt_area_m2"]), 2
                ),
                "outside_count": int(metrics["outside_count"]),
                "targets": targets,
                "target_assessment": assessment,
            }
        )
    return snapshot


def create_test_record(
    *,
    test_code: str,
    role: str,
    task_completed: str,
    feedback_score: int,
    preferred_scenario: str,
    comparison_effect: str,
    unclear: str,
    scenario_change: str,
    missing: str,
    scenarios: dict[str, dict[str, Any]],
    recorded_at: datetime | None = None,
) -> dict[str, Any]:
    """Create one serializable T3 user-test record without personal data."""
    timestamp = recorded_at or datetime.now().astimezone()
    return {
        "test_cycle": "T3",
        "test_code": test_code.strip(),
        "recorded_at": timestamp.isoformat(timespec="seconds"),
        "role": role,
        "task_completed": task_completed,
        "feedback_score_1_5": int(feedback_score),
        "preferred_scenario": preferred_scenario,
        "comparison_effect": comparison_effect,
        "unclear_or_difficult": unclear.strip(),
        "documented_scenario_change": scenario_change.strip(),
        "most_missing_function_or_data": missing.strip(),
        "scenarios": deepcopy(scenario_test_snapshot(scenarios)),
    }
