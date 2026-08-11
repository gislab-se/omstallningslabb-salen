from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
import json
from typing import Any
from uuid import uuid4


GEOMETRY_LABELS = {
    "Point": "Punkt",
    "LineString": "Linje",
    "Polygon": "Polygon",
}


def geometry_label(geometry: Mapping[str, Any] | None) -> str:
    geometry_type = str((geometry or {}).get("type") or "")
    return GEOMETRY_LABELS.get(geometry_type, geometry_type or "Okänd geometri")


def make_feature(geometry: Mapping[str, Any], properties: Mapping[str, Any]) -> dict[str, Any]:
    """Create a serializable GeoJSON feature with a stable application id."""
    geometry_copy = deepcopy(dict(geometry))
    if geometry_copy.get("type") not in GEOMETRY_LABELS:
        raise ValueError("Endast punkt, linje och polygon stöds.")
    return {
        "type": "Feature",
        "id": uuid4().hex,
        "geometry": geometry_copy,
        "properties": {
            "title": str(properties.get("title") or "Namnlöst objekt").strip(),
            "description": str(properties.get("description") or "").strip(),
            "actors": str(properties.get("actors") or "").strip(),
            "target_group": str(properties.get("target_group") or "").strip(),
            "status": str(properties.get("status") or "Idé").strip(),
            "notes": str(properties.get("notes") or "").strip(),
            "geometry_label": geometry_label(geometry_copy),
        },
    }


def feature_collection(features: list[Mapping[str, Any]]) -> dict[str, Any]:
    return {"type": "FeatureCollection", "features": deepcopy(features)}


def feature_collection_json(features: list[Mapping[str, Any]]) -> str:
    return json.dumps(feature_collection(features), ensure_ascii=False, indent=2)


def geography_summary(features: list[Mapping[str, Any]]) -> str:
    if not features:
        return "Inga kartobjekt har lagts till."
    lines: list[str] = []
    for feature in features:
        properties = feature.get("properties") or {}
        label = properties.get("geometry_label") or geometry_label(feature.get("geometry"))
        title = properties.get("title") or "Namnlöst objekt"
        details = [
            str(value)
            for value in (
                properties.get("status"),
                properties.get("target_group"),
                properties.get("actors"),
            )
            if value
        ]
        suffix = f" — {' · '.join(details)}" if details else ""
        lines.append(f"- **{label}: {title}**{suffix}")
        if properties.get("description"):
            lines.append(f"  - {properties['description']}")
        if properties.get("notes"):
            lines.append(f"  - Anteckning: {properties['notes']}")
    return "\n".join(lines)
