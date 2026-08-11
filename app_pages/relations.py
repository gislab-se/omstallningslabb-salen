from __future__ import annotations

from collections import Counter

import streamlit as st

from salen_app.building_use import load_building_use
from salen_app.catalog import PACKAGE_SERVICE_POINTS, PLACES, place_by_id
from salen_app.holiday_home_areas import load_holiday_home_areas
from salen_app.network_view import mermaid_definition, network_for_place, pyvis_html
from salen_app.spatial_context import (
    LAYER_CONFIG,
    LAYER_LABEL_TO_ID,
    distance_km,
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

place_names = {place["id"]: place["name"] for place in PLACES}
selected_id = st.selectbox(
    "Fokuserad plats",
    options=list(place_names),
    format_func=place_names.get,
    key="selected_place_id",
    persist_state="session",
)

relation_options = [
    "Geografiska kopplingar",
    "Mobilitet",
    "Aktörer",
    "Målgrupper",
    "Systemutmaningar",
    "Tredje platser",
    "Bebyggelse och boende",
    "Service",
    "Natur och landskap",
    "Egna kartobjekt",
]
relations = st.pills(
    "Samband i grafen",
    relation_options,
    default=[
        "Mobilitet",
        "Aktörer",
        "Målgrupper",
        "Systemutmaningar",
        "Service",
        "Natur och landskap",
    ],
    selection_mode="multi",
    key="network_relations_v2",
    persist_state="session",
)

place = place_by_id(selected_id)
map_context = st.session_state.get("workshop_map_context", {})
study_radius_km = int(map_context.get("study_radius_km", st.session_state.get("study_radius_km", 15)))
st.caption(
    f"{place['kind']} · {place['summary']} · datan summeras inom {study_radius_km} km"
)
st.caption(
    "Siffror efter GIS-lagrets namn anger antal unika geografiska objekt som helt eller "
    "delvis överlappar arbetsområdet. Landskapstyper och landskapskaraktärer visas med namn."
)

data_context: dict[str, object] = {}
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
    selected_labels = map_context.get("selected_layer_labels") or [
        config["label"] for config in LAYER_CONFIG.values()
    ]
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
    nodes, edges = network_for_place(selected_id, relations, data_context)
    metrics = st.columns(3)
    metrics[0].metric("Noder", len(nodes))
    metrics[1].metric("Samband", len(edges))
    metrics[2].metric("Arbetsområde", f"{study_radius_km} km")

    html = pyvis_html(nodes, edges)
    if html:
        st.iframe(html, height=700)
        st.caption("Dra noder, zooma och hovra över noder eller samband för källa och status.")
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
