from __future__ import annotations

from typing import Any

import streamlit as st

from salen_app.catalog import PLACES
from salen_app.regional_data import transit_reference_period
from salen_app.spatial_context import BACKGROUND_LAYER_LABELS, BOREAL_LAYER_LABEL


RELATION_OPTIONS = [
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

DEFAULT_RELATIONS = [
    "Mobilitet",
    "Aktörer",
    "Målgrupper",
    "Systemutmaningar",
    "Service",
    "Natur och landskap",
]

DEFAULT_CONTEXT_LAYERS = {
    "Landskapstyp",
    "Landskapskaraktär",
    "Riksintresse kulturmiljövård",
    "Riksintresse rörligt friluftsliv",
    BOREAL_LAYER_LABEL,
}


def render_shared_sidebar(
    *,
    include_basemap: bool = False,
    workspace_caption: str | None = None,
) -> dict[str, Any]:
    """Render the same synchronized controls on all three geographic work pages."""
    place_names = {place["id"]: place["name"] for place in PLACES}
    kind_options = sorted({place["kind"] for place in PLACES})

    with st.sidebar:
        st.caption("SÄLENFJÄLLEN · GEMENSAM ARBETSYTA")
        st.subheader(":material/tune: Kart- och grafverktyg")
        st.caption(
            workspace_caption
            or "Valen delas mellan kartan, Sambandskartan och Projektverkstaden."
        )
        basemap_choice = "Karta"
        if include_basemap:
            basemap_choice = st.segmented_control(
                "Bakgrundskarta",
                ["Karta", "Satellit"],
                default="Satellit",
                key="shared_basemap_choice",
                persist_state="session",
            )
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
                help="Kandidater som behöver lokal verifiering.",
            )

        with st.expander("GIS-lager", expanded=False, icon=":material/layers:"):
            st.caption("Natur, kultur och landskap")
            selected_layer_labels = [
                label
                for index, label in enumerate(BACKGROUND_LAYER_LABELS)
                if st.checkbox(
                    label,
                    value=label in DEFAULT_CONTEXT_LAYERS,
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
                help="Statistiska områden med minst 50 fritidshus.",
            )
            show_building_use = st.checkbox(
                "Indikativa byggnadstyper (OSM)",
                value=False,
                key="building_use_osm",
                persist_state="session",
                help="OSM-klassning, inte faktisk permanent- eller säsongsboendeform.",
            )
            show_worldpop = st.checkbox(
                "Befolkning 2026 (WorldPop)", value=False, key="worldpop_population",
                persist_state="session", help="Modellerad befolkning per originalruta. Visar inte besöksbeläggning.",
            )
            st.caption("Kollektivtrafik · Dalatrafik")
            show_transit_stops = st.checkbox(
                "Hållplatslägen", value=False, key="transit_stops", persist_state="session",
                help="Blå: avgångar under referensveckan. Grå: inga avgångar.",
            )
            show_transit_routes = st.checkbox(
                "Linjesträckningar", value=False, key="transit_routes", persist_state="session",
                help="GTFS-sträckningar, inklusive linjevarianter. Ingen realtid.",
            )
            st.caption(f"Avgångsmått: {transit_reference_period()}.")

        with st.expander("Samband i grafen", expanded=False, icon=":material/hub:"):
            relations = st.pills(
                "Visade samband",
                RELATION_OPTIONS,
                default=DEFAULT_RELATIONS,
                selection_mode="multi",
                key="network_relations_v2",
                persist_state="session",
                label_visibility="collapsed",
            )

        with st.expander("Om arbetsmaterialet", icon=":material/info:"):
            st.badge("Version 0.1", color="green", icon=":material/construction:")
            st.caption(
                "Projektplatser, koordinater och analyslager är diskussionsunderlag. "
                "Källor, täckning och antaganden beskrivs på sidan Lägesbild."
            )

    return {
        "selected_id": selected_id,
        "study_radius_km": study_radius_km,
        "show_study_area": show_study_area,
        "selected_kinds": selected_kinds,
        "show_connections": show_connections,
        "show_package_service": show_package_service,
        "show_third_places": show_third_places,
        "selected_layer_labels": selected_layer_labels,
        "show_holiday_home_areas": show_holiday_home_areas,
        "show_building_use": show_building_use,
        "show_worldpop": show_worldpop,
        "show_transit_stops": show_transit_stops,
        "show_transit_routes": show_transit_routes,
        "relations": relations or [],
        "basemap_choice": basemap_choice or "Karta",
    }
