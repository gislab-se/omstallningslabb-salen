from __future__ import annotations

from copy import deepcopy
from typing import Any


DEFAULT_TARGETS: dict[str, Any] = {
    "min_dwellings": 80,
    "min_contiguous_unbuilt_percent": 55.0,
    "require_all_inside": True,
}


def evaluate_targets(
    metrics: dict[str, Any],
    targets: dict[str, Any],
) -> dict[str, Any]:
    """Evaluate explicit MVP targets without creating a weighted score."""
    boundary_area = float(metrics.get("boundary_area_m2", 0))
    contiguous_percent = (
        100 * float(metrics.get("largest_unbuilt_area_m2", 0)) / boundary_area
        if boundary_area
        else 0.0
    )
    min_dwellings = int(targets.get("min_dwellings", 0))
    min_contiguous = float(targets.get("min_contiguous_unbuilt_percent", 0))
    require_all_inside = bool(targets.get("require_all_inside", True))
    outside_count = int(metrics.get("outside_count", 0))

    checks = [
        {
            "id": "capacity",
            "label": "Bostäder/bäddar",
            "actual": int(metrics.get("dwellings", 0)),
            "target": min_dwellings,
            "unit": "st",
            "passed": int(metrics.get("dwellings", 0)) >= min_dwellings,
        },
        {
            "id": "contiguous_unbuilt",
            "label": "Sammanhängande obebyggd andel",
            "actual": round(contiguous_percent, 2),
            "target": min_contiguous,
            "unit": "%",
            "passed": contiguous_percent >= min_contiguous,
        },
    ]
    if require_all_inside:
        checks.append(
            {
                "id": "inside_boundary",
                "label": "Byggnader utanför planområdet",
                "actual": outside_count,
                "target": 0,
                "unit": "st",
                "passed": outside_count == 0,
            }
        )

    passed_count = sum(bool(check["passed"]) for check in checks)
    return {
        "targets": deepcopy(targets),
        "checks": checks,
        "passed_count": passed_count,
        "total_count": len(checks),
        "all_passed": passed_count == len(checks),
        "contiguous_unbuilt_percent": round(contiguous_percent, 2),
    }
