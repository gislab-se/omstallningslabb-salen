from __future__ import annotations

from html import escape

import streamlit as st

from salen_app.building_use import (
    CATEGORY_COLORS as BUILDING_CATEGORY_COLORS,
    clear_building_use_cache,
    load_building_use,
)
from salen_app.catalog import (
    PACKAGE_DELIVERY_PROFILE,
    PACKAGE_SERVICE_POINTS,
    PLACE_SOURCE_STATUS,
    PLACES,
    SYSTEM_CHALLENGES,
    place_by_id,
)
from salen_app.map_view import KIND_COLORS, build_deck, selected_place_id
from salen_app.holiday_home_areas import (
    FILL_COLOR as HOLIDAY_HOME_FILL_COLOR,
    LINE_COLOR as HOLIDAY_HOME_LINE_COLOR,
    SCB_DATASET_URL,
    clear_holiday_home_cache,
    load_holiday_home_areas,
)
from salen_app.spatial_context import (
    BACKGROUND_LAYER_LABELS,
    BOREAL_LAYER_LABEL,
    BOREAL_LEGEND_ITEMS,
    LAYER_CONFIG,
    LAYER_LABEL_TO_ID,
    distance_km,
    load_boreal_overlay,
    load_context_layers,
)
from salen_app.third_places import (
    CATEGORY_COLORS,
    OSM_ATTRIBUTION_URL,
    clear_third_places_cache,
    load_third_places,
)


st.caption("Sälenfjällen · geografisk projektverkstad")
st.title(":material/map: Platser och samband")
with st.container(horizontal=True, vertical_alignment="center", gap="small"):
    st.badge("BETA", color="red")
    st.caption("Utvecklingsversion · arbetsmaterial inför projektformulering")

with st.container(border=True, horizontal=True, vertical_alignment="center", gap="small"):
    st.markdown(":material/check_circle: **Arbetsytan är klar**")
    st.caption("Välj arbetsområde och lager i verktygspanelen. Kartan och resultatet uppdateras direkt.")

place_names = {place["id"]: place["name"] for place in PLACES}
kind_options = sorted({place["kind"] for place in PLACES})

with st.sidebar:
    st.caption("SÄLENFJÄLLEN · PROJEKTVERKSTAD")
    st.subheader(":material/tune: Kartverktyg")
    st.caption("Öppna eller stäng varje verktygsgrupp med pilen.")
    selected_id = st.selectbox(
        "Fokuserad plats",
        options=list(place_names),
        format_func=place_names.get,
        key="selected_place_id",
        persist_state="session",
    )

    with st.expander("Arbetsområde", expanded=True, icon=":material/radar:"):
        study_radius_km = st.slider(
            "Radie",
            min_value=1,
            max_value=100,
            value=15,
            step=1,
            format="%d km",
            key="study_radius_km",
            persist_state="session",
        )
        show_study_area = st.checkbox(
            "Visa områdets gräns",
            value=True,
            key="show_study_area",
            persist_state="session",
        )
    with st.expander("Projektlager", expanded=False, icon=":material/location_on:"):
        st.caption("Projektplatser")
        selected_kinds = [
            kind
            for index, kind in enumerate(kind_options)
            if st.checkbox(
                kind,
                value=True,
                key=f"place_kind_{index}",
                persist_state="session",
            )
        ]
        st.caption("Övriga projektlager")
        show_connections = st.checkbox(
            "Geografiska kopplingar",
            value=True,
            key="places_connections",
            persist_state="session",
        )
        show_package_service = st.checkbox(
            "Paketservice 2026",
            value=True,
            key="package_service",
            persist_state="session",
        )
        show_third_places = st.checkbox(
            "Möjliga tredje platser (OSM)",
            value=True,
            key="third_places_osm",
            persist_state="session",
            help="Caféer, samlingslokaler, aktivitet, handel och besöksboende. Behöver verifieras.",
        )

    with st.expander("GIS-lager", expanded=False, icon=":material/layers:"):
        st.caption("Natur, kultur och landskap")
        default_context_layers = {
            "Landskapstyp",
            "Landskapskaraktär",
            "Riksintresse kulturmiljövård",
            "Riksintresse rörligt friluftsliv",
            BOREAL_LAYER_LABEL,
        }
        selected_layer_labels = [
            label
            for index, label in enumerate(BACKGROUND_LAYER_LABELS)
            if st.checkbox(
                label,
                value=label in default_context_layers,
                key=f"context_layer_{index}",
                persist_state="session",
            )
        ]
        st.caption("Bebyggelse och boende")
        show_holiday_home_areas = st.checkbox(
            "Fritidshusområden 2020 (SCB)",
            value=True,
            key="holiday_home_areas_scb",
            persist_state="session",
            help="Statistiska områden med minst 50 fritidshus. Områdesindelning, inte enskilda hus.",
        )
        show_building_use = st.checkbox(
            "Indikativa byggnadstyper (OSM)",
            value=False,
            key="building_use_osm",
            persist_state="session",
            help="OSM-klassning av byggnader. Visar indikationer, inte permanent- eller säsongsboende.",
        )

    with st.expander("Om arbetsmaterialet", icon=":material/info:"):
        st.badge("Version 0.1", color="green", icon=":material/construction:")
        st.caption(
            "Projektplatser, koordinater och analyslager är diskussionsunderlag. "
            "Verifiera geometrier, aktualitet och rättigheter före en ansökan."
        )

focused_place = place_by_id(selected_id)
center_lat = float(focused_place["lat"])
center_lon = float(focused_place["lon"])

filtered_places = [
    place
    for place in PLACES
    if place["kind"] in selected_kinds
    and distance_km(place["lat"], place["lon"], center_lat, center_lon) <= study_radius_km
]
if focused_place not in filtered_places:
    filtered_places.append(focused_place)
visible_ids = {place["id"] for place in filtered_places}

visible_package_service = (
    [
        point
        for point in PACKAGE_SERVICE_POINTS
        if distance_km(point["lat"], point["lon"], center_lat, center_lon) <= study_radius_km
    ]
    if show_package_service
    else []
)

third_place_result = (
    load_third_places(center_lat, center_lon, study_radius_km)
    if show_third_places
    else {"available": False, "places": [], "message": "Lagret är avstängt."}
)
visible_third_places = third_place_result.get("places", [])
holiday_home_result = (
    load_holiday_home_areas(center_lat, center_lon, study_radius_km)
    if show_holiday_home_areas
    else {"available": False, "areas": [], "polygons": [], "message": "Lagret är avstängt."}
)
visible_holiday_home_areas = holiday_home_result.get("areas", [])
holiday_home_polygons = holiday_home_result.get("polygons", [])
building_use_result = (
    load_building_use(center_lat, center_lon, study_radius_km)
    if show_building_use
    else {"available": False, "buildings": [], "message": "Lagret är avstängt."}
)
visible_buildings = building_use_result.get("buildings", [])

selected_layer_ids = tuple(
    LAYER_LABEL_TO_ID[label] for label in selected_layer_labels if label in LAYER_LABEL_TO_ID
)
show_boreal_density = BOREAL_LAYER_LABEL in selected_layer_labels
context = load_context_layers(study_radius_km, selected_layer_ids, center_lat, center_lon)
boreal_overlay = (
    load_boreal_overlay(study_radius_km, center_lat, center_lon)
    if show_boreal_density
    else {"available": False}
)

legend_items: list[str] = []
if show_study_area:
    legend_items.append(
        "<span style='display:inline-flex;align-items:center;gap:6px'>"
        "<i style='width:22px;height:10px;border:2px solid rgb(31,107,92);border-radius:2px'></i>"
        "Arbetsområde</span>"
    )
for label in selected_layer_labels:
    if label not in LAYER_LABEL_TO_ID:
        continue
    config = LAYER_CONFIG[LAYER_LABEL_TO_ID[label]]
    red, green, blue, alpha = config["fill_color"]
    line_red, line_green, line_blue, _ = config["line_color"]
    legend_items.append(
        "<span style='display:inline-flex;align-items:center;gap:6px'>"
        f"<i style='width:18px;height:12px;background:rgba({red},{green},{blue},{alpha / 255:.2f});"
        f"border:2px solid rgb({line_red},{line_green},{line_blue});border-radius:2px'></i>"
        f"{escape(label)}</span>"
    )
if show_boreal_density:
    legend_items.append(
        "<span style='display:inline-flex;align-items:center;gap:6px'>"
        "<i style='width:45px;height:11px;background:linear-gradient(90deg,#1b5e20,#8bc34a,#fdd835,#fb8c00,#e53935,#7f0000);border-radius:2px'></i>"
        "Skoglig värdekärna</span>"
    )
if show_holiday_home_areas:
    fill_red, fill_green, fill_blue, fill_alpha = HOLIDAY_HOME_FILL_COLOR
    line_red, line_green, line_blue, _ = HOLIDAY_HOME_LINE_COLOR
    legend_items.append(
        "<span style='display:inline-flex;align-items:center;gap:6px'>"
        f"<i style='width:18px;height:12px;background:rgba({fill_red},{fill_green},{fill_blue},{fill_alpha / 255:.2f});"
        f"border:2px solid rgb({line_red},{line_green},{line_blue});border-radius:2px'></i>"
        "Fritidshusområden 2020 (SCB)</span>"
    )
if show_building_use:
    legend_items.append(
        "<span style='margin-top:2px;font-size:11px;font-weight:700;color:#596970'>"
        "Indikativa byggnadstyper</span>"
    )
    for category in sorted({item["category"] for item in visible_buildings}):
        red, green, blue, alpha = BUILDING_CATEGORY_COLORS[category]
        legend_items.append(
            "<span style='display:inline-flex;align-items:center;gap:6px'>"
            f"<i style='width:8px;height:8px;background:rgba({red},{green},{blue},{alpha / 255:.2f});"
            "border:1px solid white;border-radius:50%;box-shadow:0 0 0 1px rgba(38,52,58,.28)'></i>"
            f"{escape(category)}</span>"
        )
if selected_kinds:
    legend_items.append(
        "<span style='margin-top:2px;font-size:11px;font-weight:700;color:#596970'>Projektplatser</span>"
    )
for kind in selected_kinds:
    red, green, blue, alpha = KIND_COLORS.get(kind, [90, 110, 105, 210])
    legend_items.append(
        "<span style='display:inline-flex;align-items:center;gap:6px'>"
        f"<i style='width:12px;height:12px;background:rgba({red},{green},{blue},{alpha / 255:.2f});"
        "border:1px solid white;border-radius:50%;box-shadow:0 0 0 1px rgba(38,52,58,.35)'></i>"
        f"{escape(kind)}</span>"
    )
if show_package_service:
    legend_items.append(
        "<span style='display:inline-flex;align-items:center;gap:6px'>"
        "<i style='width:11px;height:11px;background:#da9126;border:1px solid #5e3d0e;border-radius:50%'></i>"
        "Paketservice</span>"
    )
if show_third_places:
    legend_items.append(
        "<span style='margin-top:2px;font-size:11px;font-weight:700;color:#596970'>"
        "Möjliga tredje platser</span>"
    )
    visible_third_place_categories = sorted(
        {point["category"] for point in visible_third_places}
    )
    for category in visible_third_place_categories:
        red, green, blue, alpha = CATEGORY_COLORS[category]
        legend_items.append(
            "<span style='display:inline-flex;align-items:center;gap:6px'>"
            f"<i style='width:10px;height:10px;background:rgba({red},{green},{blue},{alpha / 255:.2f});"
            "border:1px solid white;border-radius:50%;box-shadow:0 0 0 1px rgba(38,52,58,.35)'></i>"
            f"{escape(category)}</span>"
        )

map_column, detail_column = st.columns([1.35, 0.85], gap="medium")

with map_column:
    st.html(
        """
        <style>
        .st-key-basemap_choice {
            position: relative;
            z-index: 30;
            width: fit-content;
            margin: 12px 0 -50px 14px;
            padding: 3px;
            border: 1px solid rgba(92, 105, 112, 0.35);
            border-radius: 8px;
            background: rgba(255, 255, 255, 0.95);
            box-shadow: 0 2px 8px rgba(30, 42, 48, 0.14);
        }
        .map-legend-slot {
            position: relative;
            z-index: 20;
            height: 0;
        }
        .map-legend {
            position: absolute;
            left: 14px;
            bottom: 14px;
            display: flex;
            flex-direction: column;
            gap: 6px;
            max-width: 230px;
            padding: 11px 13px;
            border: 1px solid rgba(92, 105, 112, 0.35);
            border-radius: 7px;
            background: rgba(255, 255, 255, 0.94);
            box-shadow: 0 2px 8px rgba(30, 42, 48, 0.14);
            color: #26343A;
            font-size: 12px;
            line-height: 1.25;
            pointer-events: none;
        }
        .map-legend-title {
            margin-bottom: 2px;
            font-size: 12px;
            font-weight: 700;
            letter-spacing: 0.02em;
        }
        </style>
        """
    )
    basemap_choice = st.segmented_control(
        "Bakgrundskarta",
        ["Karta", "Satellit"],
        default="Karta",
        key="basemap_choice",
        label_visibility="collapsed",
        bind="query-params",
        persist_state="session",
    )
    satellite_basemap = basemap_choice == "Satellit"
    with st.container(key="map_workspace"):
        map_event = st.pydeck_chart(
            build_deck(
                filtered_places,
                selected_id,
                package_service_points=visible_package_service,
                third_places=visible_third_places,
                holiday_home_areas=holiday_home_polygons,
                building_use=visible_buildings,
                show_connections=show_connections,
                study_radius_km=study_radius_km,
                show_study_area=show_study_area,
                context_layers=context.get("layers", {}),
                boreal_overlay=boreal_overlay,
                study_center=focused_place,
                satellite_basemap=satellite_basemap,
            ),
            height=640,
            on_select="rerun",
            selection_mode="single-object",
            key=f"salen_places_map_{basemap_choice.lower()}",
        )
        st.html(
            "<div class='map-legend-slot'><div class='map-legend'>"
            "<div class='map-legend-title'>Teckenförklaring</div>"
            + "".join(legend_items)
            + "</div></div>"
        )
    clicked_id = selected_place_id(map_event)
    if clicked_id and clicked_id in visible_ids and clicked_id != st.session_state.selected_place_id:
        st.session_state.selected_place_id = clicked_id
        st.rerun()

with detail_column:
    with st.container(height=640, border=True, key="place_information", autoscroll=False):
        status, source = PLACE_SOURCE_STATUS[selected_id]
        status_color = "orange" if status == "Behöver verifieras" else ("green" if "GISlab" in status else "blue")

        st.caption(":material/location_on: VALD PLATS")
        st.badge(status, color=status_color)
        st.caption(source)
        st.subheader(focused_place["name"])
        st.caption(f"{focused_place['kind']} · koordinatstatus: {focused_place['coordinate_status']}")
        st.write(focused_place["summary"])
        st.markdown(
            f"**Arbetsområde:** {study_radius_km} km  ·  "
            f"**Projektplatser:** {len(filtered_places)}  ·  "
            f"**Paketnoder:** {len(visible_package_service)}"
        )

        with st.expander("Projektmöjlighet", expanded=True, icon=":material/lightbulb:"):
            st.write(focused_place["opportunity"])
            if st.button(
                "Använd platsen i Projektverkstaden",
                icon=":material/edit_note:",
                type="primary",
                width="stretch",
            ):
                challenge_id = focused_place["challenges"][0]
                challenge_title = next(
                    challenge["title"]
                    for challenge in SYSTEM_CHALLENGES
                    if challenge["id"] == challenge_id
                )
                data_needs = ["Service och mötesplatser", "Hållplatser, linjer och tidtabeller"]
                if visible_package_service:
                    data_needs.extend(["Paketservicenoder", "Paketvolymer per nod och period"])
                st.session_state.workshop_prefill = {
                    "place_id": selected_id,
                    "target_group": focused_place["groups"][0],
                    "challenge": challenge_title,
                    "owner": focused_place["actors"][0],
                    "indicators": ["Närhet till vardagsservice", "Tillgänglighet utan egen bil"],
                    "data_needs": data_needs,
                }
                st.session_state.workshop_place = focused_place["name"]
                st.session_state.workshop_map_context = {
                    "source": "Platser och samband",
                    "place_id": selected_id,
                    "study_radius_km": study_radius_km,
                    "show_study_area": show_study_area,
                    "selected_kinds": list(selected_kinds),
                    "show_connections": show_connections,
                    "show_package_service": show_package_service,
                    "show_third_places": show_third_places,
                    "show_holiday_home_areas": show_holiday_home_areas,
                    "show_building_use": show_building_use,
                    "selected_layer_labels": list(selected_layer_labels),
                    "basemap": basemap_choice,
                }
                st.session_state.workshop_map_nonce = (
                    st.session_state.get("workshop_map_nonce", 0) + 1
                )
                st.switch_page("app_pages/workshop.py")

        with st.expander("Aktörer och målgrupper", icon=":material/groups:"):
            st.markdown("**Aktörer och rådighet**")
            st.write(" · ".join(focused_place["actors"]))
            st.markdown("**Berörda grupper**")
            st.write(" · ".join(focused_place["groups"]))

        with st.expander(
            f"Paketservice · {len(visible_package_service)} noder",
            icon=":material/local_shipping:",
        ):
            if not show_package_service:
                st.caption("Aktivera Paketservice 2026 i vänsterpanelen.")
            elif not visible_package_service:
                st.caption("Inga paketservicenoder ligger inom det valda arbetsområdet.")
            else:
                for point in visible_package_service:
                    st.markdown(f"**{point['name']}**")
                    st.caption(f"{point['locality']} · {point['node_type']} · {point['services']}")
            st.caption(PACKAGE_DELIVERY_PROFILE["limitation"])

        with st.expander(
            f"Möjliga tredje platser · {len(visible_third_places)} objekt",
            icon=":material/local_cafe:",
        ):
            if not show_third_places:
                st.caption("Aktivera Möjliga tredje platser (OSM) i vänsterpanelen.")
            elif not third_place_result.get("available"):
                st.warning(third_place_result.get("message", "OSM-lagret kunde inte läsas."))
                if st.button(
                    "Försök hämta OSM igen",
                    icon=":material/refresh:",
                    key="retry_third_places",
                ):
                    clear_third_places_cache()
                    st.rerun()
            elif not visible_third_places:
                st.caption("Inga möjliga tredje platser hittades inom arbetsområdet.")
            else:
                category_counts: dict[str, int] = {}
                for point in visible_third_places:
                    category_counts[point["category"]] = category_counts.get(point["category"], 0) + 1
                for category, count in sorted(category_counts.items()):
                    st.markdown(f"- **{category}:** {count}")
                st.caption(
                    "Automatisk OSM-klassning. Objekten är kandidater och behöver verifieras "
                    "tillsammans med lokalkännedom."
                )
                if third_place_result.get("requested_radius_km", study_radius_km) > third_place_result.get(
                    "query_radius_km", study_radius_km
                ):
                    st.caption(
                        f"OSM-sökningen är begränsad till {third_place_result['query_radius_km']} km "
                        "för att hålla kartan snabb."
                    )
                st.link_button(
                    "Om OpenStreetMap-data",
                    OSM_ATTRIBUTION_URL,
                    icon=":material/open_in_new:",
                )

        with st.expander(
            f"Fritidshusområden 2020 · {len(visible_holiday_home_areas)} områden",
            icon=":material/holiday_village:",
        ):
            if not show_holiday_home_areas:
                st.caption("Aktivera Fritidshusområden 2020 (SCB) i vänsterpanelen.")
            elif not holiday_home_result.get("available"):
                st.warning(
                    holiday_home_result.get(
                        "message", "SCB:s fritidshusområden kunde inte läsas."
                    )
                )
                if st.button(
                    "Försök hämta SCB igen",
                    icon=":material/refresh:",
                    key="retry_holiday_home_areas",
                ):
                    clear_holiday_home_cache()
                    st.rerun()
            elif not visible_holiday_home_areas:
                st.caption("Inga statistiska fritidshusområden berör kartutsnittet.")
            else:
                for area in visible_holiday_home_areas[:12]:
                    st.markdown(
                        f"- **{area['name']}** · {area['area_ha']} ha · {area['municipality']}"
                    )
                if len(visible_holiday_home_areas) > 12:
                    st.caption(
                        f"Ytterligare {len(visible_holiday_home_areas) - 12} områden visas i kartan."
                    )
                st.caption(
                    "SCB 2020. Fritidshus definieras som småhus utan folkbokförd befolkning. "
                    "Lagret visar koncentrationer med minst 50 fritidshus, inte enskilda byggnader."
                )
                st.link_button(
                    "Läs om SCB:s fritidshusområden",
                    SCB_DATASET_URL,
                    icon=":material/open_in_new:",
                )

        with st.expander(
            f"Indikativa byggnadstyper · {len(visible_buildings)} byggnader",
            icon=":material/home_work:",
        ):
            if not show_building_use:
                st.caption("Aktivera Indikativa byggnadstyper (OSM) i vänsterpanelen.")
            elif not building_use_result.get("available"):
                st.warning(
                    building_use_result.get("message", "OSM-byggnader kunde inte läsas.")
                )
                if st.button(
                    "Försök hämta byggnader igen",
                    icon=":material/refresh:",
                    key="retry_building_use",
                ):
                    clear_building_use_cache()
                    st.rerun()
            elif not visible_buildings:
                st.caption("Inga klassade OSM-byggnader hittades inom arbetsområdet.")
            else:
                building_counts: dict[str, int] = {}
                for building in visible_buildings:
                    category = building["category"]
                    building_counts[category] = building_counts.get(category, 0) + 1
                for category, count in sorted(building_counts.items()):
                    st.markdown(f"- **{category}:** {count}")
                st.caption(
                    "Punkterna är byggnadscentroider från OSM. Kategorin beskriver registrerad "
                    "byggnadstyp och visar inte om bostaden används permanent eller säsongsvis."
                )
                if building_use_result.get("requested_radius_km", study_radius_km) > building_use_result.get(
                    "query_radius_km", study_radius_km
                ):
                    st.caption(
                        f"Byggnadslagret är begränsat till {building_use_result['query_radius_km']} km "
                        "för att hålla kartan snabb."
                    )

        with st.expander("Natur, kultur och landskap", icon=":material/landscape:"):
            if not context["available"]:
                st.warning("Bakgrundslagren kunde inte läsas.", icon=":material/database_off:")
            elif not selected_layer_ids and not show_boreal_density:
                st.caption("Välj GIS-lager i vänsterpanelen.")
            else:
                for layer_id in selected_layer_ids:
                    layer = context["layers"].get(layer_id, {})
                    features = layer.get("features", [])
                    st.markdown(f"**{layer.get('label', layer_id)} · {len(features)} träffar**")
                    if not features:
                        st.caption("Inga objekt inom arbetsområdet.")
                        continue
                    for feature in features[:8]:
                        heading = feature["name"]
                        if feature["link"].startswith("http"):
                            heading = f"[{heading}]({feature['link']})"
                        category = f" — {feature['category']}" if feature["category"] else ""
                        st.markdown(f"- {heading}{category}")
                    if len(features) > 8:
                        st.caption(f"Ytterligare {len(features) - 8} objekt visas i kartan.")
                if show_boreal_density:
                    st.markdown("**Skoglig värdekärna**")
                    if boreal_overlay.get("available"):
                        st.caption("Täthetsraster 1–94, maskerat till arbetsområdet.")
                        for value_range, _ in BOREAL_LEGEND_ITEMS:
                            st.markdown(f"- Täthetsklass {value_range}")
                        st.markdown(f"[Läs metodrapporten]({boreal_overlay['report_url']})")
                    else:
                        st.caption("Rasterunderlaget kunde inte läsas.")

        with st.expander("Datakvalitet och källor", icon=":material/source:"):
            st.markdown(
                "- Projektplatser: labb- och platsbeskrivningen samt mötesanteckningar.\n"
                "- Paketservice: Servicepunkter 2026 Dalarna; klustrade noder, inte volym per plats.\n"
                "- Natur, kultur och landskap: bearbetade offentliga lager i energiplaneringsunderlaget.\n"
                "- Satellitbild: Esri World Imagery när lagret är aktiverat."
            )
            st.caption(
                "Planområden och exakta koordinater ska verifieras. Fakta och lager behöver "
                "aktualitetskontrolleras före en projektansökan."
            )
