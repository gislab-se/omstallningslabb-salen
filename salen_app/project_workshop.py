from __future__ import annotations

from copy import deepcopy
from html import escape
import math
from typing import Any

import folium
from folium.plugins import Draw
import streamlit as st
from streamlit_folium import st_folium

from salen_app.building_use import CATEGORY_COLORS as BUILDING_CATEGORY_COLORS, load_building_use
from salen_app.catalog import PACKAGE_SERVICE_POINTS, PLACES, SYSTEM_CHALLENGES
from salen_app.holiday_home_areas import (
    FILL_COLOR as HOLIDAY_HOME_FILL_COLOR,
    LINE_COLOR as HOLIDAY_HOME_LINE_COLOR,
    load_holiday_home_areas,
)
from salen_app.map_view import KIND_COLORS
from salen_app.project_card import build_project_card
from salen_app.regional_data import add_folium_layers, load_regional_layers, render_regional_summary
from salen_app.spatial_context import (
    BOREAL_LAYER_LABEL,
    LAYER_CONFIG,
    LAYER_LABEL_TO_ID,
    distance_km,
    load_boreal_overlay,
    load_context_layers,
)
from salen_app.third_places import CATEGORY_COLORS, load_third_places
from salen_app.workshop_geography import (
    feature_collection_json,
    geometry_label,
    make_feature,
)


def render_project_workshop(sidebar: dict[str, Any]) -> None:
    """Render the geographic project canvas using the page's shared controls."""
    st.session_state.setdefault("project_card_markdown", "")
    st.session_state.setdefault("workshop_prefill", {})
    st.session_state.setdefault("workshop_geographic_features", [])
    st.session_state.setdefault("workshop_pending_geometry", None)
    st.session_state.setdefault("workshop_map_nonce", 0)
    st.session_state.setdefault("workshop_map_context", {})

    st.markdown(
        "Rita projektets geografi och formulera problem, önskad förändring och möjliga test. "
        "Samla arbetet i ett projektkort som kan laddas ned och bearbetas vidare."
    )

    challenge_names = [challenge["title"] for challenge in SYSTEM_CHALLENGES]
    target_groups = [
        "Fastboende",
        "Säsongsanställda",
        "Unga",
        "Besökare",
        "Företag",
        "Flera grupper tillsammans",
    ]
    indicator_options = [
        "Närhet till vardagsservice",
        "Tillgänglighet utan egen bil",
        "Åretruntöppna funktioner",
        "Blandning av målgrupper",
        "Upplevd delaktighet",
        "Påverkan på natur- och landskapsvärden",
        "Genomförbarhet och rådighet",
    ]
    data_need_options = [
        "Planområden och planerad bebyggelse",
        "Befolkning och bostadstyper",
        "Säsongsanställda och personalboenden",
        "Service och mötesplatser",
        "Paketservicenoder",
        "Paketvolymer per nod och period",
        "Hållplatser, linjer och tidtabeller",
        "Gång-, cykel- och vägnät",
        "Natur-, kultur- och friluftsvärden",
        "Dialog- och enkätdata",
    ]
    status_options = ["Idé", "Behöver verifieras", "Prioriterad", "Planerad", "Pågår"]

    prefill = st.session_state.get("workshop_prefill", {})
    selected_place_id = sidebar["selected_id"]
    selected_place = next(item for item in PLACES if item["id"] == selected_place_id)
    place = selected_place["name"]
    st.subheader("Geografiskt case")
    st.markdown(f"**{selected_place['name']}** · styrs av den gemensamma vänsterpanelen")

    map_context = st.session_state.workshop_map_context
    selected_kinds = sidebar["selected_kinds"]
    study_radius_km = int(sidebar["study_radius_km"])
    show_study_area = sidebar["show_study_area"]
    show_connections = sidebar["show_connections"]
    show_package_service = sidebar["show_package_service"]
    show_third_places = sidebar["show_third_places"]
    show_holiday_home_areas = sidebar["show_holiday_home_areas"]
    show_building_use = sidebar["show_building_use"]
    selected_layer_labels = sidebar["selected_layer_labels"]
    selected_layer_ids = tuple(
        LAYER_LABEL_TO_ID[label] for label in selected_layer_labels if label in LAYER_LABEL_TO_ID
    )
    show_boreal_density = BOREAL_LAYER_LABEL in selected_layer_labels

    if map_context.get("source"):
        active_layer_count = (
            len(selected_kinds)
            + len(selected_layer_labels)
            + int(show_connections)
            + int(show_package_service)
            + int(show_third_places)
            + int(show_holiday_home_areas)
            + int(show_building_use)
            + int(show_study_area)
        )
        st.success(
            f"Kartläget är synkat från **{map_context['source']}**: {study_radius_km} km arbetsområde "
            f"och {active_layer_count} valda lager/objekttyper.",
            icon=":material/sync:",
        )

    st.markdown("#### Rita projektets geografi")
    st.caption(
        "Välj punkt, linje eller polygon i kartans verktygsrad. Rita ett objekt och komplettera "
        "sedan med information under kartan. Håll pekaren över ett objekt för en snabbtext eller "
        "klicka på ett sparat objekt för att läsa all information."
    )

    workshop_map = folium.Map(
        location=[selected_place["lat"], selected_place["lon"]],
        zoom_start=max(7, min(13, round(12 - math.log2(max(study_radius_km, 1) / 5)))),
        tiles=None,
        control_scale=True,
    )
    satellite_selected = sidebar["basemap_choice"] == "Satellit"
    folium.TileLayer(
        "OpenStreetMap", name="Karta", control=True, show=not satellite_selected
    ).add_to(workshop_map)
    folium.TileLayer(
        tiles=(
            "https://server.arcgisonline.com/ArcGIS/rest/services/"
            "World_Imagery/MapServer/tile/{z}/{y}/{x}"
        ),
        attr="Esri, Maxar, Earthstar Geographics",
        name="Satellit",
        control=True,
        show=satellite_selected,
    ).add_to(workshop_map)

    if show_study_area:
        folium.Circle(
            location=[selected_place["lat"], selected_place["lon"]],
            radius=study_radius_km * 1_000,
            color="#1F6B5C",
            weight=3,
            fill=True,
            fill_color="#1F6B5C",
            fill_opacity=0.04,
            tooltip=f"Arbetsområde · {study_radius_km} km",
            name="Arbetsområde",
        ).add_to(workshop_map)

    visible_places = [
        item
        for item in PLACES
        if item["kind"] in selected_kinds
        and distance_km(
            item["lat"], item["lon"], selected_place["lat"], selected_place["lon"]
        )
        <= study_radius_km
    ]
    if selected_place not in visible_places:
        visible_places.append(selected_place)
    visible_place_ids = {item["id"] for item in visible_places}

    if show_connections:
        connection_group = folium.FeatureGroup(name="Geografiska kopplingar", show=True)
        seen_connections: set[tuple[str, str]] = set()
        places_by_id = {item["id"]: item for item in PLACES}
        for source in visible_places:
            for target_id in source.get("connections", []):
                if target_id not in visible_place_ids:
                    continue
                connection_key = tuple(sorted((source["id"], target_id)))
                if connection_key in seen_connections:
                    continue
                seen_connections.add(connection_key)
                target = places_by_id[target_id]
                folium.PolyLine(
                    [[source["lat"], source["lon"]], [target["lat"], target["lon"]]],
                    color="#5C7C71",
                    weight=2,
                    opacity=0.65,
                    tooltip=f"{source['name']} – {target['name']}",
                ).add_to(connection_group)
        connection_group.add_to(workshop_map)

    place_group = folium.FeatureGroup(name="Projektplatser", show=True)
    for item in visible_places:
        red, green, blue, alpha = KIND_COLORS.get(item["kind"], [90, 110, 105, 210])
        color = f"#{red:02x}{green:02x}{blue:02x}"
        is_selected = item["id"] == selected_place["id"]
        folium.CircleMarker(
            location=[item["lat"], item["lon"]],
            radius=10 if is_selected else 7,
            color="#ffffff" if is_selected else "#26343A",
            weight=3 if is_selected else 1,
            fill=True,
            fill_color=color,
            fill_opacity=alpha / 255,
            tooltip=f"{item['name']} · {item['kind']}",
        ).add_to(place_group)
    place_group.add_to(workshop_map)

    if show_package_service:
        package_group = folium.FeatureGroup(name="Paketservice 2026", show=True)
        for point in PACKAGE_SERVICE_POINTS:
            if distance_km(
                point["lat"], point["lon"], selected_place["lat"], selected_place["lon"]
            ) > study_radius_km:
                continue
            folium.CircleMarker(
                location=[point["lat"], point["lon"]],
                radius=6,
                color="#5E3D0E",
                weight=1,
                fill=True,
                fill_color="#DA9126",
                fill_opacity=0.95,
                tooltip=f"{point['name']} · {point['node_type']}",
            ).add_to(package_group)
        package_group.add_to(workshop_map)

    third_place_result = (
        load_third_places(
            float(selected_place["lat"]),
            float(selected_place["lon"]),
            study_radius_km,
        )
        if show_third_places
        else {"available": False, "places": []}
    )
    visible_third_places = third_place_result.get("places", [])
    if show_third_places and visible_third_places:
        third_place_group = folium.FeatureGroup(name="Möjliga tredje platser (OSM)", show=True)
        for point in visible_third_places:
            red, green, blue, alpha = point["color"]
            folium.CircleMarker(
                location=[point["lat"], point["lon"]],
                radius=6,
                color="#ffffff",
                weight=1,
                fill=True,
                fill_color=f"#{red:02x}{green:02x}{blue:02x}",
                fill_opacity=alpha / 255,
                tooltip=f"{point['name']} · {point['category']}",
                popup=folium.Popup(
                    (
                        f"<strong>{escape(point['name'])}</strong><br>"
                        f"{escape(point['category'])} · {escape(point['type_label'])}<br>"
                        f"Öppettider: {escape(point['opening_hours'])}<br>"
                        "<em>OSM – behöver verifieras</em><br>"
                        f"<a href='{escape(point['osm_url'])}' target='_blank'>Öppna i OSM</a>"
                    ),
                    max_width=320,
                ),
            ).add_to(third_place_group)
        third_place_group.add_to(workshop_map)

    holiday_home_result = (
        load_holiday_home_areas(
            float(selected_place["lat"]),
            float(selected_place["lon"]),
            study_radius_km,
        )
        if show_holiday_home_areas
        else {"available": False, "areas": [], "polygons": []}
    )
    holiday_home_polygons = holiday_home_result.get("polygons", [])
    if show_holiday_home_areas and holiday_home_polygons:
        holiday_home_group = folium.FeatureGroup(
            name="Fritidshusområden 2020 (SCB)", show=True
        )
        for polygon in holiday_home_polygons:
            fill_red, fill_green, fill_blue, fill_alpha = polygon["fill_color"]
            line_red, line_green, line_blue, _ = polygon["line_color"]
            folium.Polygon(
                locations=[
                    [latitude, longitude] for longitude, latitude in polygon["polygon"]
                ],
                color=f"#{line_red:02x}{line_green:02x}{line_blue:02x}",
                weight=2,
                fill=True,
                fill_color=f"#{fill_red:02x}{fill_green:02x}{fill_blue:02x}",
                fill_opacity=fill_alpha / 255,
                tooltip=f"{polygon['name']} · {polygon['area_ha']} ha",
                popup=folium.Popup(
                    (
                        f"<strong>{escape(polygon['name'])}</strong><br>"
                        f"Kommun: {escape(polygon['municipality'])}<br>"
                        f"Areal: {polygon['area_ha']} hektar<br>"
                        f"Referensår: {escape(polygon['reference_year'])}<br>"
                        "<em>Statistisk avgränsning från SCB</em>"
                    ),
                    max_width=320,
                ),
            ).add_to(holiday_home_group)
        holiday_home_group.add_to(workshop_map)

    building_use_result = (
        load_building_use(
            float(selected_place["lat"]),
            float(selected_place["lon"]),
            study_radius_km,
        )
        if show_building_use
        else {"available": False, "buildings": []}
    )
    visible_buildings = building_use_result.get("buildings", [])
    if show_building_use and visible_buildings:
        building_group = folium.FeatureGroup(name="Indikativa byggnadstyper (OSM)", show=True)
        for building in visible_buildings:
            red, green, blue, alpha = building["color"]
            folium.CircleMarker(
                location=[building["lat"], building["lon"]],
                radius=3,
                color="#ffffff",
                weight=1,
                fill=True,
                fill_color=f"#{red:02x}{green:02x}{blue:02x}",
                fill_opacity=alpha / 255,
                tooltip=f"{building['category']} · {building['building_type']}",
                popup=folium.Popup(
                    (
                        f"<strong>{escape(building['name'])}</strong><br>"
                        f"Kategori: {escape(building['category'])}<br>"
                        f"OSM-typ: {escape(building['building_type'])}<br>"
                        "<em>Indikativ klassning – behöver verifieras</em><br>"
                        f"<a href='{escape(building['osm_url'])}' target='_blank'>Öppna i OSM</a>"
                    ),
                    max_width=320,
                ),
            ).add_to(building_group)
        building_group.add_to(workshop_map)

    context_layers = load_context_layers(
        study_radius_km,
        selected_layer_ids,
        float(selected_place["lat"]),
        float(selected_place["lon"]),
    )
    for layer_id in selected_layer_ids:
        layer_data = context_layers.get("layers", {}).get(layer_id, {})
        config = LAYER_CONFIG[layer_id]
        layer_group = folium.FeatureGroup(name=config["label"], show=True)
        for polygon in layer_data.get("polygons", []):
            fill_red, fill_green, fill_blue, fill_alpha = polygon["fill_color"]
            line_red, line_green, line_blue, _ = polygon["line_color"]
            folium.Polygon(
                locations=[[latitude, longitude] for longitude, latitude in polygon["polygon"]],
                color=f"#{line_red:02x}{line_green:02x}{line_blue:02x}",
                weight=2,
                fill=True,
                fill_color=f"#{fill_red:02x}{fill_green:02x}{fill_blue:02x}",
                fill_opacity=fill_alpha / 255,
                tooltip=f"{polygon['name']} · {polygon['layer_label']}",
            ).add_to(layer_group)
        layer_group.add_to(workshop_map)

    if show_boreal_density:
        boreal_overlay = load_boreal_overlay(
            study_radius_km,
            float(selected_place["lat"]),
            float(selected_place["lon"]),
        )
        if boreal_overlay.get("available"):
            west, south, east, north = boreal_overlay["bounds"]
            folium.raster_layers.ImageOverlay(
                image=boreal_overlay["image"],
                bounds=[[south, west], [north, east]],
                opacity=0.78,
                name=BOREAL_LAYER_LABEL,
                show=True,
            ).add_to(workshop_map)

    saved_features = st.session_state.workshop_geographic_features
    if saved_features:
        folium.GeoJson(
            {"type": "FeatureCollection", "features": saved_features},
            name="Sparade projektobjekt",
            style_function=lambda _: {
                "color": "#D94F55",
                "weight": 4,
                "fillColor": "#D94F55",
                "fillOpacity": 0.22,
            },
            marker=folium.CircleMarker(
                radius=7,
                color="#ffffff",
                weight=2,
                fill=True,
                fill_color="#D94F55",
                fill_opacity=1,
            ),
            tooltip=folium.GeoJsonTooltip(
                fields=["title", "geometry_label", "status"],
                aliases=["Namn", "Typ", "Status"],
                localize=True,
            ),
            popup=folium.GeoJsonPopup(
                fields=[
                    "title",
                    "geometry_label",
                    "description",
                    "actors",
                    "target_group",
                    "status",
                    "notes",
                ],
                aliases=[
                    "Namn",
                    "Typ",
                    "Beskrivning",
                    "Berörda aktörer",
                    "Målgrupp",
                    "Status",
                    "Anteckningar",
                ],
                localize=True,
                labels=True,
                style="font-size: 13px; min-width: 260px;",
            ),
        ).add_to(workshop_map)

    legend_items: list[str] = []
    if show_study_area:
        legend_items.append(
            "<span><i class='legend-area' style='border-color:#1F6B5C'></i>Arbetsområde</span>"
        )
    if show_connections:
        legend_items.append(
            "<span><i class='legend-line' style='background:#5C7C71'></i>Geografisk koppling</span>"
        )
    visible_kinds = sorted({item["kind"] for item in visible_places})
    if visible_kinds:
        legend_items.append("<strong>Projektplatser</strong>")
    for kind in visible_kinds:
        red, green, blue, alpha = KIND_COLORS.get(kind, [90, 110, 105, 210])
        legend_items.append(
            "<span><i class='legend-dot' "
            f"style='background:rgba({red},{green},{blue},{alpha / 255:.2f})'></i>"
            f"{escape(kind)}</span>"
        )
    if show_package_service:
        legend_items.append(
            "<span><i class='legend-dot' style='background:#DA9126'></i>Paketservice</span>"
        )
    if show_third_places:
        third_place_categories = sorted(
            {point["category"] for point in visible_third_places}
        )
        if third_place_categories:
            legend_items.append("<strong>Möjliga tredje platser</strong>")
        for category in third_place_categories:
            red, green, blue, alpha = CATEGORY_COLORS[category]
            legend_items.append(
                "<span><i class='legend-dot' "
                f"style='background:rgba({red},{green},{blue},{alpha / 255:.2f})'></i>"
                f"{escape(category)}</span>"
            )
    for layer_id in selected_layer_ids:
        config = LAYER_CONFIG[layer_id]
        fill_red, fill_green, fill_blue, fill_alpha = config["fill_color"]
        line_red, line_green, line_blue, _ = config["line_color"]
        legend_items.append(
            "<span><i class='legend-area' "
            f"style='background:rgba({fill_red},{fill_green},{fill_blue},{fill_alpha / 255:.2f});"
            f"border-color:rgb({line_red},{line_green},{line_blue})'></i>"
            f"{escape(config['label'])}</span>"
        )
    if show_boreal_density:
        legend_items.append(
            "<span><i class='legend-gradient'></i>Skoglig värdekärna</span>"
        )
    if show_holiday_home_areas:
        fill_red, fill_green, fill_blue, fill_alpha = HOLIDAY_HOME_FILL_COLOR
        line_red, line_green, line_blue, _ = HOLIDAY_HOME_LINE_COLOR
        legend_items.append(
            "<span><i class='legend-area' "
            f"style='background:rgba({fill_red},{fill_green},{fill_blue},{fill_alpha / 255:.2f});"
            f"border-color:rgb({line_red},{line_green},{line_blue})'></i>"
            "Fritidshusområden 2020 (SCB)</span>"
        )
    if show_building_use:
        building_categories = sorted({item["category"] for item in visible_buildings})
        if building_categories:
            legend_items.append("<strong>Indikativa byggnadstyper</strong>")
        for category in building_categories:
            red, green, blue, alpha = BUILDING_CATEGORY_COLORS[category]
            legend_items.append(
                "<span><i class='legend-dot' "
                f"style='background:rgba({red},{green},{blue},{alpha / 255:.2f})'></i>"
                f"{escape(category)}</span>"
            )
    if saved_features:
        legend_items.append("<strong>Egna objekt</strong>")
        for label in sorted(
            {
                str(feature.get("properties", {}).get("geometry_label") or "Kartobjekt")
                for feature in saved_features
            }
        ):
            legend_items.append(
                "<span><i class='legend-dot own-object'></i>" f"{escape(label)}</span>"
            )

    legend_html = """
    <style>
    .workshop-map-legend {
      position: fixed;
      left: 12px;
      bottom: 28px;
      z-index: 9999;
      display: flex;
      flex-direction: column;
      gap: 5px;
      max-height: 330px;
      overflow-y: auto;
      min-width: 175px;
      padding: 10px 12px;
      border: 1px solid rgba(92,105,112,.38);
      border-radius: 7px;
      background: rgba(255,255,255,.94);
      box-shadow: 0 2px 8px rgba(30,42,48,.16);
      color: #26343A;
      font: 12px/1.25 Arial, sans-serif;
    }
    .workshop-map-legend .legend-title { font-weight: 700; margin-bottom: 2px; }
    .workshop-map-legend strong { color: #596970; font-size: 11px; margin-top: 2px; }
    .workshop-map-legend span { display: flex; align-items: center; gap: 7px; }
    .workshop-map-legend i { display: inline-block; flex: 0 0 auto; }
    .workshop-map-legend .legend-dot {
      width: 11px; height: 11px; border: 1px solid #26343A; border-radius: 50%;
    }
    .workshop-map-legend .legend-area {
      width: 17px; height: 10px; border: 2px solid; border-radius: 2px;
    }
    .workshop-map-legend .legend-line { width: 19px; height: 3px; border-radius: 2px; }
    .workshop-map-legend .legend-gradient {
      width: 36px; height: 10px; border-radius: 2px;
      background: linear-gradient(90deg,#1b5e20,#8bc34a,#fdd835,#fb8c00,#e53935,#7f0000);
    }
    .workshop-map-legend .own-object { background: #D94F55; border: 2px solid white; box-shadow: 0 0 0 1px #26343A; }
    </style>
    <div class="workshop-map-legend">
      <div class="legend-title">Teckenförklaring</div>
      __LEGEND_ITEMS__
    </div>
    """.replace("__LEGEND_ITEMS__", "".join(legend_items))
    workshop_map.get_root().html.add_child(folium.Element(legend_html))

    Draw(
        export=False,
        position="topleft",
        draw_options={
            "polyline": {"shapeOptions": {"color": "#D94F55", "weight": 4}},
            "polygon": {
                "allowIntersection": False,
                "showArea": True,
                "shapeOptions": {"color": "#D94F55", "fillOpacity": 0.22},
            },
            "marker": True,
            "rectangle": False,
            "circle": False,
            "circlemarker": False,
        },
        edit_options={"edit": True, "remove": True},
    ).add_to(workshop_map)
    regional_layers = load_regional_layers(sidebar)
    add_folium_layers(workshop_map, regional_layers)
    folium.LayerControl(collapsed=True).add_to(workshop_map)

    map_result = st_folium(
        workshop_map,
        height=520,
        use_container_width=True,
        returned_objects=["last_active_drawing"],
        key=f"workshop-map-{selected_place['id']}-{st.session_state.workshop_map_nonce}",
    )
    render_regional_summary(regional_layers)
    latest_drawing = map_result.get("last_active_drawing") if map_result else None
    if latest_drawing and latest_drawing.get("geometry"):
        st.session_state.workshop_pending_geometry = deepcopy(latest_drawing["geometry"])

    pending_geometry = st.session_state.workshop_pending_geometry
    if pending_geometry:
        st.info(f"Ritat objekt klart för metadata: **{geometry_label(pending_geometry)}**")
    else:
        st.info("Rita en punkt, linje eller polygon i kartan för att lägga till ett objekt.")

    with st.form("workshop_object_metadata", border=True, clear_on_submit=True):
        st.markdown("##### Information om det ritade objektet")
        metadata_columns = st.columns(2)
        with metadata_columns[0]:
            object_title = st.text_input("Namn", placeholder="Exempel: Föreslagen mobilitetshubb")
            object_description = st.text_area(
                "Beskrivning", placeholder="Vad representerar platsen, sträckan eller området?"
            )
            object_actors = st.text_input("Berörda aktörer", placeholder="Kommun, företag, förening …")
        with metadata_columns[1]:
            object_target_group = st.selectbox("Målgrupp", target_groups)
            object_status = st.selectbox("Status", status_options)
            object_notes = st.text_area("Egna anteckningar")
        add_object = st.form_submit_button(
            "Lägg till kartobjekt",
            type="primary",
            icon=":material/add_location_alt:",
            disabled=pending_geometry is None,
        )

    if add_object and pending_geometry:
        st.session_state.workshop_geographic_features.append(
            make_feature(
                pending_geometry,
                {
                    "title": object_title,
                    "description": object_description,
                    "actors": object_actors,
                    "target_group": object_target_group,
                    "status": object_status,
                    "notes": object_notes,
                },
            )
        )
        st.session_state.workshop_pending_geometry = None
        st.session_state.workshop_map_nonce += 1
        st.toast("Kartobjektet har lagts till", icon=":material/check_circle:")
        st.rerun()

    if saved_features:
        st.markdown("#### Sparade kartobjekt")
        st.caption("Ändra informationen eller ta bort ett objekt. Geometrin följer med i GeoJSON-exporten.")
        for index, feature in enumerate(list(saved_features)):
            properties = feature["properties"]
            label = properties.get("geometry_label") or geometry_label(feature.get("geometry"))
            with st.expander(f"{label}: {properties.get('title') or 'Namnlöst objekt'}"):
                with st.form(f"edit-map-object-{feature['id']}", border=False):
                    edit_columns = st.columns(2)
                    with edit_columns[0]:
                        edited_title = st.text_input("Namn", value=properties.get("title", ""))
                        edited_description = st.text_area(
                            "Beskrivning", value=properties.get("description", "")
                        )
                        edited_actors = st.text_input(
                            "Berörda aktörer", value=properties.get("actors", "")
                        )
                    with edit_columns[1]:
                        current_target = properties.get("target_group", target_groups[0])
                        edited_target = st.selectbox(
                            "Målgrupp",
                            target_groups,
                            index=target_groups.index(current_target) if current_target in target_groups else 0,
                        )
                        current_status = properties.get("status", status_options[0])
                        edited_status = st.selectbox(
                            "Status",
                            status_options,
                            index=status_options.index(current_status) if current_status in status_options else 0,
                        )
                        edited_notes = st.text_area("Egna anteckningar", value=properties.get("notes", ""))
                    action_columns = st.columns([1, 1, 3])
                    update_object = action_columns[0].form_submit_button(
                        "Spara", icon=":material/save:"
                    )
                    remove_object = action_columns[1].form_submit_button(
                        "Ta bort", icon=":material/delete:"
                    )
                if update_object:
                    feature["properties"].update(
                        {
                            "title": edited_title.strip() or "Namnlöst objekt",
                            "description": edited_description.strip(),
                            "actors": edited_actors.strip(),
                            "target_group": edited_target,
                            "status": edited_status,
                            "notes": edited_notes.strip(),
                        }
                    )
                    st.session_state.workshop_map_nonce += 1
                    st.rerun()
                if remove_object:
                    del st.session_state.workshop_geographic_features[index]
                    st.session_state.workshop_map_nonce += 1
                    st.rerun()

        export_columns = st.columns([1, 1, 3])
        export_columns[0].download_button(
            "Ladda ned GeoJSON",
            data=feature_collection_json(saved_features),
            file_name="projektgeografi_salenfjallen.geojson",
            mime="application/geo+json",
            icon=":material/download:",
        )
        if export_columns[1].button("Rensa kartan", icon=":material/delete_sweep:"):
            st.session_state.workshop_geographic_features = []
            st.session_state.workshop_pending_geometry = None
            st.session_state.workshop_map_nonce += 1
            st.rerun()

    st.divider()

    with st.form("project_canvas", border=True):
        st.subheader("Gemensam projektcanvas")
        st.caption(f"Geografiskt case: **{place}** · Kartobjekt: **{len(saved_features)}**")
        title = st.text_input("Arbetsnamn", placeholder="Exempel: Från turistbäddar till åretruntliv")
        form_columns = st.columns(2)
        with form_columns[0]:
            target_group = st.selectbox(
                "Primär målgrupp",
                target_groups,
                index=target_groups.index(prefill.get("target_group", target_groups[0])),
            )
            default_challenge = prefill.get("challenge", challenge_names[0])
            challenge = st.selectbox(
                "Primär systemutmaning",
                challenge_names,
                index=challenge_names.index(default_challenge),
            )
            owner = st.text_input(
                "Behovsägare eller aktör med rådighet",
                value=prefill.get("owner", ""),
                placeholder="Kommun, markägare eller verksamhetsaktör",
            )
        with form_columns[1]:
            indicators = st.multiselect(
                "Tänkbara indikatorer",
                indicator_options,
                default=[item for item in prefill.get("indicators", []) if item in indicator_options],
            )
            data_needs = st.multiselect(
                "Data som kan behövas",
                data_need_options,
                default=[item for item in prefill.get("data_needs", []) if item in data_need_options],
            )
        problem = st.text_area("Problemhypotes", placeholder="Vilket problem ser vi, för vem och var?")
        change = st.text_area("Önskad förändring", placeholder="Vad ska vara annorlunda om projektet lyckas?")
        test = st.text_area("Test eller experiment", placeholder="Vad kan vi faktiskt pröva tillsammans i Sälenfjällen?")
        open_questions = st.text_area("Öppna frågor", placeholder="Vad behöver vi undersöka eller förankra i nästa steg?")
        submitted = st.form_submit_button("Skapa projektkort", type="primary", icon=":material/description:")

    if submitted:
        st.session_state.project_card_markdown = build_project_card(
            {
                "title": title,
                "place": place,
                "target_group": target_group,
                "challenge": challenge,
                "owner": owner,
                "problem": problem,
                "change": change,
                "test": test,
                "indicators": indicators,
                "data_needs": data_needs,
                "open_questions": open_questions,
                "geographic_features": saved_features,
            }
        )
        st.session_state.workshop_prefill = {}
        st.toast("Projektkortet är skapat", icon=":material/check_circle:")

    if st.session_state.project_card_markdown:
        st.header("Projektkort")
        st.markdown(st.session_state.project_card_markdown)
        st.download_button(
            "Ladda ned projektkort",
            data=st.session_state.project_card_markdown,
            file_name="projektkort_salenfjallen.md",
            mime="text/markdown",
            icon=":material/download:",
        )
