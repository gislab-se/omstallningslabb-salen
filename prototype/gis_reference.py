from __future__ import annotations

from typing import Any

import folium
from folium.plugins import Draw

from salen_app.building_use import CATEGORY_COLORS as BUILDING_COLORS, load_building_use
from salen_app.catalog import PACKAGE_SERVICE_POINTS, PLACES
from salen_app.holiday_home_areas import load_holiday_home_areas
from salen_app.map_view import KIND_COLORS, SATELLITE_TILE_URL
from salen_app.spatial_context import (
    BOREAL_LAYER_LABEL,
    LAYER_LABEL_TO_ID,
    distance_km,
    geodesic_circle,
    load_boreal_overlay,
    load_context_layers,
)
from salen_app.third_places import CATEGORY_COLORS as THIRD_PLACE_COLORS, load_third_places
from shapely.geometry import shape
from salen_app.regional_data import add_folium_layers, load_regional_layers, transit_features


def _css_color(color: list[int], opacity: float | None = None) -> tuple[str, float]:
    red, green, blue = color[:3]
    alpha = opacity if opacity is not None else (color[3] / 255 if len(color) > 3 else 1.0)
    return f"#{red:02x}{green:02x}{blue:02x}", float(alpha)


def prepare_gis_context(sidebar: dict[str, Any]) -> dict[str, Any]:
    selected_id = sidebar["selected_id"]
    focused = next(item for item in PLACES if item["id"] == selected_id)
    center_lat = float(focused["lat"])
    center_lon = float(focused["lon"])
    radius = int(sidebar["study_radius_km"])

    visible_places = [
        place
        for place in PLACES
        if place["kind"] in sidebar["selected_kinds"]
        and distance_km(place["lat"], place["lon"], center_lat, center_lon) <= radius
    ]
    if focused not in visible_places:
        visible_places.append(focused)

    package_points = (
        [
            point
            for point in PACKAGE_SERVICE_POINTS
            if distance_km(point["lat"], point["lon"], center_lat, center_lon) <= radius
        ]
        if sidebar["show_package_service"]
        else []
    )
    third_result = (
        load_third_places(center_lat, center_lon, radius)
        if sidebar["show_third_places"]
        else {"available": False, "places": [], "message": ""}
    )
    holiday_result = (
        load_holiday_home_areas(center_lat, center_lon, radius)
        if sidebar["show_holiday_home_areas"]
        else {"available": False, "areas": [], "polygons": [], "message": ""}
    )
    building_result = (
        load_building_use(center_lat, center_lon, radius)
        if sidebar["show_building_use"]
        else {"available": False, "buildings": [], "message": ""}
    )
    selected_layer_ids = tuple(
        LAYER_LABEL_TO_ID[label]
        for label in sidebar["selected_layer_labels"]
        if label in LAYER_LABEL_TO_ID
    )
    context_layers = load_context_layers(
        radius,
        selected_layer_ids,
        center_lat,
        center_lon,
    )
    boreal = (
        load_boreal_overlay(radius, center_lat, center_lon)
        if BOREAL_LAYER_LABEL in sidebar["selected_layer_labels"]
        else {"available": False}
    )
    warnings = [
        result.get("message", "")
        for result in (third_result, holiday_result, building_result, context_layers)
        if result.get("message")
    ]
    return {
        "focused": focused,
        "radius": radius,
        "visible_places": visible_places,
        "package_points": package_points,
        "third_places": third_result.get("places", []),
        "holiday_areas": holiday_result.get("areas", []),
        "holiday_polygons": holiday_result.get("polygons", []),
        "buildings": building_result.get("buildings", []),
        "context_layers": context_layers.get("layers", {}),
        "boreal": boreal,
        "warnings": [message for message in warnings if message],
        "show_study_area": sidebar["show_study_area"],
        "show_connections": sidebar["show_connections"],
        "satellite": sidebar.get("basemap_choice") == "Satellit",
        "regional": load_regional_layers(sidebar),
    }


def _add_polygon_layer(
    map_object: folium.Map,
    *,
    name: str,
    polygons: list[dict[str, Any]],
    show: bool = True,
) -> None:
    group = folium.FeatureGroup(name=name, show=show)
    for item in polygons:
        fill, fill_opacity = _css_color(item.get("fill_color", [31, 107, 92, 40]))
        line, _ = _css_color(item.get("line_color", [31, 107, 92, 220]))
        folium.Polygon(
            locations=[[lat, lon] for lon, lat in item["polygon"]],
            color=line,
            weight=2,
            fill=True,
            fill_color=fill,
            fill_opacity=fill_opacity,
            tooltip=f"{item.get('name', name)} · {item.get('category', '')}",
        ).add_to(group)
    group.add_to(map_object)


def build_gis_map(
    context: dict[str, Any],
    *,
    boundary: dict[str, Any],
    scenario_geojson: dict[str, Any] | None = None,
    draw: bool = False,
    fit_to_boundary: bool = False,
) -> folium.Map:
    focused = context["focused"]
    map_object = folium.Map(
        location=[focused["lat"], focused["lon"]],
        zoom_start=13,
        tiles=None,
        control_scale=True,
    )
    folium.TileLayer(
        tiles="OpenStreetMap",
        name="Karta",
        show=not context["satellite"],
    ).add_to(map_object)
    folium.TileLayer(
        tiles=SATELLITE_TILE_URL,
        attr="Tiles © Esri — Source: Esri, Maxar, Earthstar Geographics",
        name="Satellit",
        show=context["satellite"],
    ).add_to(map_object)

    if context["show_study_area"]:
        folium.Polygon(
            locations=[
                [lat, lon]
                for lon, lat in geodesic_circle(
                    context["radius"],
                    float(focused["lat"]),
                    float(focused["lon"]),
                )
            ],
            color="#1f6b5c",
            weight=2,
            dash_array="7 5",
            fill=True,
            fill_color="#1f6b5c",
            fill_opacity=0.03,
            tooltip=f"Arbetsområde · {context['radius']} km",
        ).add_to(map_object)

    if context["boreal"].get("available"):
        west, south, east, north = context["boreal"]["bounds"]
        folium.raster_layers.ImageOverlay(
            image=context["boreal"]["image"],
            bounds=[[south, west], [north, east]],
            name=BOREAL_LAYER_LABEL,
            opacity=0.72,
            interactive=False,
        ).add_to(map_object)

    for layer in context["context_layers"].values():
        _add_polygon_layer(
            map_object,
            name=layer.get("label", "GIS-lager"),
            polygons=layer.get("polygons", []),
        )
    if context["holiday_polygons"]:
        _add_polygon_layer(
            map_object,
            name="Fritidshusområden 2020 (SCB)",
            polygons=context["holiday_polygons"],
        )

    if context["show_connections"]:
        visible = {item["id"]: item for item in context["visible_places"]}
        seen: set[tuple[str, str]] = set()
        connection_group = folium.FeatureGroup(name="Geografiska kopplingar", show=True)
        for place in visible.values():
            for target_id in place.get("connections", []):
                if target_id not in visible:
                    continue
                key = tuple(sorted((place["id"], target_id)))
                if key in seen:
                    continue
                seen.add(key)
                target = visible[target_id]
                folium.PolyLine(
                    [[place["lat"], place["lon"]], [target["lat"], target["lon"]]],
                    color="#5c7c71",
                    weight=2,
                    opacity=0.55,
                ).add_to(connection_group)
        connection_group.add_to(map_object)

    place_group = folium.FeatureGroup(name="Projektplatser", show=True)
    for place in context["visible_places"]:
        color, _ = _css_color(KIND_COLORS.get(place["kind"], [90, 110, 105, 210]))
        folium.CircleMarker(
            location=[place["lat"], place["lon"]],
            radius=9 if place["id"] == focused["id"] else 6,
            color="white",
            weight=2,
            fill=True,
            fill_color=color,
            fill_opacity=0.95,
            tooltip=f"{place['name']} · {place['kind']}",
        ).add_to(place_group)
    place_group.add_to(map_object)

    point_groups = [
        ("Paketservice 2026", context["package_points"], "#da9126", lambda item: item["name"]),
        (
            "Möjliga tredje platser (OSM)",
            context["third_places"],
            None,
            lambda item: f"{item['name']} · {item['category']}",
        ),
        (
            "Indikativa byggnadstyper (OSM)",
            context["buildings"],
            None,
            lambda item: f"{item['name']} · {item['category']}",
        ),
    ]
    for label, points, fixed_color, tooltip in point_groups:
        if not points:
            continue
        group = folium.FeatureGroup(name=label, show=True)
        for item in points:
            if fixed_color:
                color = fixed_color
            elif label.startswith("Möjliga"):
                color, _ = _css_color(THIRD_PLACE_COLORS[item["category"]])
            else:
                color, _ = _css_color(BUILDING_COLORS[item["category"]])
            folium.CircleMarker(
                location=[item["lat"], item["lon"]],
                radius=4,
                color="white",
                weight=1,
                fill=True,
                fill_color=color,
                fill_opacity=0.9,
                tooltip=tooltip(item),
            ).add_to(group)
        group.add_to(map_object)

    folium.GeoJson(
        {"type": "Feature", "geometry": boundary, "properties": {}},
        name="Aktivt preliminärt planområde",
        style_function=lambda _: {
            "color": "#1F6B5C",
            "weight": 4,
            "fillColor": "#1F6B5C",
            "fillOpacity": 0.12,
        },
        tooltip="Aktivt preliminärt planområde",
    ).add_to(map_object)

    if scenario_geojson:
        buildings = [
            feature
            for feature in scenario_geojson.get("features", [])
            if feature.get("properties", {}).get("feature_type") == "scenario_building"
        ]
        if buildings:
            folium.GeoJson(
                {"type": "FeatureCollection", "features": buildings},
                name="Scenariobyggnader",
                style_function=lambda _: {
                    "color": "#ffffff",
                    "weight": 2,
                    "fillColor": "#d94f55",
                    "fillOpacity": 0.88,
                },
                tooltip=folium.GeoJsonTooltip(
                    fields=["building_type", "dwellings"],
                    aliases=["Hustyp", "Bostäder/bäddar"],
                ),
            ).add_to(map_object)

    if draw:
        Draw(
            export=False,
            draw_options={
                "polyline": False,
                "polygon": {"allowIntersection": False, "showArea": True},
                "rectangle": True,
                "circle": False,
                "marker": False,
                "circlemarker": False,
            },
            edit_options={"edit": False, "remove": True},
        ).add_to(map_object)

    add_folium_layers(map_object, context.get("regional", {}))
    folium.LayerControl(collapsed=True).add_to(map_object)
    if fit_to_boundary:
        min_lon, min_lat, max_lon, max_lat = shape(boundary).bounds
        map_object.fit_bounds(
            [[min_lat, min_lon], [max_lat, max_lon]],
            padding=(35, 35),
        )
    return map_object


def gis_summary(context: dict[str, Any]) -> dict[str, int]:
    return {
        "Projektplatser": len(context["visible_places"]),
        "GIS-objekt": sum(
            len(layer.get("features", [])) for layer in context["context_layers"].values()
        ),
        "Tredje platser": len(context["third_places"]),
        "Fritidshusområden": len(context["holiday_areas"]),
        "Byggnader": len(context["buildings"]),
        "Paketnoder": len(context["package_points"]),
    }


def editor_gis_payload(context: dict[str, Any]) -> dict[str, Any]:
    """Serialize the visible GIS context for the interactive scenario editor."""
    features: list[dict[str, Any]] = []

    def add_feature(
        geometry: dict[str, Any],
        *,
        label: str,
        color: str,
        fill_color: str | None = None,
        fill_opacity: float = 0.12,
        radius: int = 5,
        dash: str | None = None,
    ) -> None:
        features.append(
            {
                "type": "Feature",
                "geometry": geometry,
                "properties": {
                    "label": label,
                    "color": color,
                    "fill_color": fill_color or color,
                    "fill_opacity": fill_opacity,
                    "radius": radius,
                    "dash": dash,
                },
            }
        )

    if context["show_study_area"]:
        add_feature(
            {
                "type": "Polygon",
                "coordinates": [
                    geodesic_circle(
                        context["radius"],
                        float(context["focused"]["lat"]),
                        float(context["focused"]["lon"]),
                    )
                ],
            },
            label=f"Arbetsområde · {context['radius']} km",
            color="#1f6b5c",
            fill_opacity=0.03,
            dash="7 5",
        )

    for layer in context["context_layers"].values():
        layer_label = layer.get("label", "GIS-lager")
        for item in layer.get("polygons", []):
            fill, fill_opacity = _css_color(item.get("fill_color", [31, 107, 92, 40]))
            line, _ = _css_color(item.get("line_color", [31, 107, 92, 220]))
            add_feature(
                {"type": "Polygon", "coordinates": [item["polygon"]]},
                label=f"{item.get('name', layer_label)} · {item.get('category', '')}".strip(" ·"),
                color=line,
                fill_color=fill,
                fill_opacity=fill_opacity,
            )

    for item in context["holiday_polygons"]:
        fill, fill_opacity = _css_color(item.get("fill_color", [117, 72, 141, 55]))
        line, _ = _css_color(item.get("line_color", [117, 72, 141, 220]))
        add_feature(
            {"type": "Polygon", "coordinates": [item["polygon"]]},
            label=f"{item.get('name', 'Fritidshusområde')} · {item.get('category', '')}".strip(" ·"),
            color=line,
            fill_color=fill,
            fill_opacity=fill_opacity,
        )

    if context["show_connections"]:
        visible = {item["id"]: item for item in context["visible_places"]}
        seen: set[tuple[str, str]] = set()
        for place in visible.values():
            for target_id in place.get("connections", []):
                if target_id not in visible:
                    continue
                key = tuple(sorted((place["id"], target_id)))
                if key in seen:
                    continue
                seen.add(key)
                target = visible[target_id]
                add_feature(
                    {
                        "type": "LineString",
                        "coordinates": [
                            [place["lon"], place["lat"]],
                            [target["lon"], target["lat"]],
                        ],
                    },
                    label="Geografisk koppling",
                    color="#5c7c71",
                    fill_opacity=0,
                )

    for place in context["visible_places"]:
        color, _ = _css_color(KIND_COLORS.get(place["kind"], [90, 110, 105, 210]))
        add_feature(
            {"type": "Point", "coordinates": [place["lon"], place["lat"]]},
            label=f"{place['name']} · {place['kind']}",
            color=color,
            fill_opacity=0.95,
            radius=8 if place["id"] == context["focused"]["id"] else 5,
        )

    point_groups = [
        (context["package_points"], "#da9126", lambda item: item["name"]),
        (
            context["third_places"],
            None,
            lambda item: f"{item['name']} · {item['category']}",
        ),
        (
            context["buildings"],
            None,
            lambda item: f"{item['name']} · {item['category']}",
        ),
    ]
    for points, fixed_color, tooltip in point_groups:
        for item in points:
            if fixed_color:
                color = fixed_color
            elif points is context["third_places"]:
                color, _ = _css_color(THIRD_PLACE_COLORS[item["category"]])
            else:
                color, _ = _css_color(BUILDING_COLORS[item["category"]])
            add_feature(
                {"type": "Point", "coordinates": [item["lon"], item["lat"]]},
                label=tooltip(item),
                color=color,
                fill_opacity=0.9,
                radius=4,
            )

    raster = None
    if context["boreal"].get("available"):
        raster = {
            "url": context["boreal"]["image"],
            "bounds": context["boreal"]["bounds"],
            "opacity": 0.72,
            "label": BOREAL_LAYER_LABEL,
        }

    regional = context.get("regional", {})
    features.extend(transit_features(regional))
    rasters = [raster] if raster else []
    population = regional.get("population", {})
    if population.get("available"):
        rasters.append({"url": population["image"], "bounds": population["bounds"],
                        "opacity": 0.8, "label": "WorldPop 2026 · CC BY 4.0"})

    return {
        "basemap": "satellite" if context["satellite"] else "map",
        "features": {"type": "FeatureCollection", "features": features},
        "raster": raster,
        "rasters": rasters,
    }
