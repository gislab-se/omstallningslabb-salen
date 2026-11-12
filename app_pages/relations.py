from __future__ import annotations

from collections import Counter

import streamlit as st

from salen_app.building_use import load_building_use
from salen_app.catalog import PACKAGE_SERVICE_POINTS, place_by_id
from salen_app.holiday_home_areas import load_holiday_home_areas
from salen_app.network_view import mermaid_definition, network_for_place, pyvis_html
from salen_app.shared_sidebar import render_shared_sidebar
from salen_app.regional_data import load_regional_layers, render_regional_summary
from salen_app.spatial_context import (
    BOREAL_LAYER_LABEL,
    LAYER_CONFIG,
    LAYER_LABEL_TO_ID,
    distance_km,
    load_boreal_overlay,
    load_context_layers,
)
from salen_app.third_places import load_third_places


st.markdown(
    "Utforska manuellt formulerade arbetshypoteser tillsammans med datadrivna samband för "
    "vald plats. Platsvalet delas med kartan och Projektverkstaden."
)

with st.expander("Vad bygger Sambandskartan på?", expanded=False, icon=":material/info:"):
    st.markdown(
        "- **Arbetshypoteser:** geografiska kopplingar, mobilitet, aktörer, målgrupper och "
        "systemutmaningar är manuellt definierade i appens platskatalog.\n"
        "- **Datadrivna samband:** OSM, SCB, paketservice och GIS-lager summeras inom valt "
        "arbetsområde.\n"
        "- **Användarskapat:** sparade geometrier från Projektverkstad hämtas från den aktuella "
        "sessionen.\n\n"
        "Noderna visar närvaro och antal, inte automatiskt bevisade orsakssamband. Källa och "
        "verifieringsstatus visas vid hover och i tabellen under grafen."
    )

sidebar = render_shared_sidebar()
regional_layers = load_regional_layers(sidebar)
selected_id = sidebar["selected_id"]
relations = sidebar["relations"]

active_map_layers: list[str] = []
if sidebar["show_connections"]:
    active_map_layers.append("Geografiska kopplingar")
if sidebar["show_package_service"]:
    active_map_layers.append("Paketservice")
if sidebar["show_third_places"]:
    active_map_layers.append("Tredje platser")
if sidebar["show_holiday_home_areas"]:
    active_map_layers.append("Fritidshusområden")
if sidebar["show_building_use"]:
    active_map_layers.append("Byggnadstyper")
active_map_layers.extend(sidebar["selected_layer_labels"])
if sidebar["show_worldpop"]:
    active_map_layers.append("Befolkning 2026")
if sidebar["show_transit_stops"] or sidebar["show_transit_routes"]:
    active_map_layers.append("Kollektivtrafik")

with st.expander("Gemensamt urval för karta och Sambandskarta", expanded=True, icon=":material/layers:"):
    st.caption(
        "Plats och arbetsområde delas direkt. Här syns både aktiva kartlager och valda "
        "samband; datalager som är aktiva i båda vyerna används i grafen."
    )
    shared_columns = st.columns(2)
    with shared_columns[0]:
        st.markdown("**Aktiva kartlager**")
        if active_map_layers:
            with st.container(horizontal=True, gap="small"):
                for label in active_map_layers:
                    st.badge(label, color="green")
        else:
            st.caption("Inga kartlager är valda.")
    with shared_columns[1]:
        st.markdown("**Aktiva samband**")
        if relations:
            with st.container(horizontal=True, gap="small"):
                for label in relations:
                    st.badge(label, color="blue")
        else:
            st.caption("Inga samband är valda.")

place = place_by_id(selected_id)
study_radius_km = int(sidebar["study_radius_km"])
st.caption(
    f"{place['kind']} · {place['summary']} · datan summeras inom {study_radius_km} km"
)
st.caption(
    "Siffror efter GIS-lagrets namn anger antal unika geografiska objekt som helt eller "
    "delvis överlappar arbetsområdet. Landskapstyper och landskapskaraktärer visas med namn."
)

data_context: dict[str, object] = {}
data_context["population"] = regional_layers["population"]
data_context["transit"] = regional_layers["transit"]
render_regional_summary(regional_layers)
if "Tredje platser" in relations:
    result = load_third_places(float(place["lat"]), float(place["lon"]), study_radius_km)
    counts = Counter(item["category"] for item in result.get("places", []))
    data_context["third_places"] = [
        {"category": category, "count": count} for category, count in sorted(counts.items())
    ]

if "Bebyggelse och boende" in relations:
    building_result = load_building_use(
        float(place["lat"]), float(place["lon"]), study_radius_km
    )
    building_counts = Counter(item["category"] for item in building_result.get("buildings", []))
    data_context["buildings"] = [
        {"category": category, "count": count}
        for category, count in sorted(building_counts.items())
    ]
    holiday_result = load_holiday_home_areas(
        float(place["lat"]), float(place["lon"]), study_radius_km
    )
    areas = holiday_result.get("areas", [])
    if areas:
        data_context["holiday_homes"] = {
            "count": len(areas),
            "area_ha": sum(int(item.get("area_ha", 0)) for item in areas),
        }

if "Service" in relations:
    package_count = sum(
        1
        for point in PACKAGE_SERVICE_POINTS
        if distance_km(
            point["lat"], point["lon"], float(place["lat"]), float(place["lon"])
        )
        <= study_radius_km
    )
    data_context["package_service"] = {"count": package_count}

if "Natur och landskap" in relations:
    selected_labels = sidebar["selected_layer_labels"]
    selected_layer_ids = tuple(
        LAYER_LABEL_TO_ID[label] for label in selected_labels if label in LAYER_LABEL_TO_ID
    )
    context_result = load_context_layers(
        study_radius_km,
        selected_layer_ids,
        float(place["lat"]),
        float(place["lon"]),
    )
    data_context["gis_layers"] = [
        {
            "id": layer_id,
            "label": layer.get("label", layer_id),
            "count": len(layer.get("features", [])),
            "names": [feature["name"] for feature in layer.get("features", [])],
            "source": LAYER_CONFIG[layer_id]["source_caption"],
        }
        for layer_id, layer in context_result.get("layers", {}).items()
        if layer.get("features")
    ]
    if BOREAL_LAYER_LABEL in selected_labels:
        boreal_overlay = load_boreal_overlay(
            study_radius_km,
            float(place["lat"]),
            float(place["lon"]),
        )
        if boreal_overlay.get("statistics"):
            data_context["boreal_statistics"] = boreal_overlay["statistics"]

if "Egna kartobjekt" in relations:
    drawn_features = st.session_state.get("workshop_geographic_features", [])
    data_context["drawn_objects"] = [
        {
            "id": feature.get("id", str(index)),
            "label": feature.get("properties", {}).get("title") or f"Kartobjekt {index + 1}",
            "description": feature.get("properties", {}).get("description", ""),
            "status": feature.get("properties", {}).get("status", "Arbetshypotes"),
            "geometry_label": feature.get("properties", {}).get("geometry_label", "Geometri"),
        }
        for index, feature in enumerate(drawn_features[:12])
    ]

if not relations:
    st.info("Välj minst en typ av samband för att visa grafen.", icon=":material/hub:")
else:
    boreal_statistics = data_context.get("boreal_statistics")
    if isinstance(boreal_statistics, dict):
        with st.container(border=True):
            st.markdown("**Skoglig värdekärna inom arbetsområdet**")
            statistics_columns = st.columns(4)
            statistics_columns[0].metric("Lägsta", f"{boreal_statistics['minimum']} %")
            statistics_columns[1].metric("Högsta", f"{boreal_statistics['maximum']} %")
            statistics_columns[2].metric(
                "Median", f"{str(boreal_statistics['median']).replace('.', ',')} %"
            )
            statistics_columns[3].metric(
                "Medel", f"{str(boreal_statistics['mean']).replace('.', ',')} %"
            )
            st.caption(
                "Statistiken beräknas från giltiga rasterpixlar i den valda cirkeln. "
                "Värdet anger täthet av skogliga värdekärnor i procent."
            )

    nodes, edges = network_for_place(selected_id, relations, data_context)
    metrics = st.columns(3)
    metrics[0].metric("Noder", len(nodes))
    metrics[1].metric("Samband", len(edges))
    metrics[2].metric("Arbetsområde", f"{study_radius_km} km radie")

    legend_items = [
        ("Plats", "#1F6B5C"),
        ("Mobilitet", "#5877A6"),
        ("Geografi", "#5C7C71"),
        ("Aktör", "#B47724"),
        ("Målgrupp", "#8A5C9C"),
        ("Systemutmaning", "#B93D32"),
        ("Tredje plats", "#C66426"),
        ("Byggnad", "#356B91"),
        ("Boendeområde", "#744699"),
        ("Service", "#DA9126"),
        ("Natur och landskap", "#3F7D61"),
        ("Eget kartobjekt", "#D94F55"),
    ]
    legend_html = "".join(
        f"<span style='white-space:nowrap'><i style='display:inline-block;width:11px;height:11px;"
        f"border-radius:50%;background:{color};margin-right:5px'></i>{label}</span>"
        for label, color in legend_items
    )
    st.markdown(
        "<div style='border:1px solid #D9E1DE;border-radius:8px;padding:10px 12px;"
        "margin:4px 0 10px'><strong>Teckenförklaring</strong><div style='display:flex;"
        "flex-wrap:wrap;gap:8px 16px;margin-top:7px'>" + legend_html + "</div>"
        "<div style='margin-top:8px;color:#596970;font-size:0.86rem'>"
        "Cirkelns storlek = antal objekt inom arbetsområdet (logaritmisk skala). "
        "Namngivna enskilda objekt motsvarar ett objekt.</div></div>",
        unsafe_allow_html=True,
    )

    html = pyvis_html(nodes, edges)
    if html:
        st.iframe(html, height=700)
        st.caption(
            "Dra noder, zooma och hovra över noder eller samband för källa och status. "
            "Alla redovisade antal avser objekt inom arbetsområdet."
        )
    else:
        st.mermaid_chart(mermaid_definition(nodes, edges), width="stretch")
        st.caption("Förenklad reservvisning. Installera pyvis för den interaktiva grafen.")

    with st.expander("Källor, förklaringar och verifieringsstatus", icon=":material/fact_check:"):
        st.markdown("**Noder**")
        st.dataframe(
            [
                {
                    "Nod": node["label"],
                    "Typ": node["kind"],
                    "Källa": node.get("source", "Ej angiven"),
                    "Status": node.get("status", "Ej angiven"),
                }
                for node in nodes
            ],
            width="stretch",
            hide_index=True,
        )
        st.markdown("**Samband**")
        node_labels = {node["id"]: node["label"] for node in nodes}
        st.dataframe(
            [
                {
                    "Från": node_labels.get(edge["source"], edge["source"]),
                    "Till": node_labels.get(edge["target"], edge["target"]),
                    "Förklaring": edge.get("explanation", edge["label"]),
                    "Källa": edge.get("data_source", "Ej angiven"),
                    "Status": edge.get("status", "Ej angiven"),
                }
                for edge in edges
            ],
            width="stretch",
            hide_index=True,
        )
