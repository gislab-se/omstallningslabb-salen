from __future__ import annotations

import streamlit as st


st.set_page_config(
    page_title="Projektverkstad Sälenfjällen",
    page_icon=":material/landscape:",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.session_state.setdefault("selected_place_id", "vastra_trollbacken")
st.session_state.setdefault("project_card_markdown", "")
st.session_state.setdefault("workshop_prefill", {})
st.session_state.setdefault("workshop_geographic_features", [])
st.session_state.setdefault("workshop_pending_geometry", None)
st.session_state.setdefault("workshop_map_context", {})

page = st.navigation(
    [
        st.Page("app_pages/overview.py", title="Lägesbild", icon=":material/overview:"),
        st.Page("app_pages/places.py", title="Platser och samband", icon=":material/map:"),
        st.Page("app_pages/relations.py", title="Sambandskarta", icon=":material/hub:"),
        st.Page("app_pages/tracks.py", title="Projektspår", icon=":material/route:"),
        st.Page("app_pages/workshop.py", title="Projektverkstad", icon=":material/edit_note:"),
        st.Page("app_pages/consortium.py", title="Konsortiet", icon=":material/groups:"),
    ],
    position="top",
)

shared_tool_pages = {"Platser och samband", "Sambandskarta", "Projektverkstad"}

if page.title not in shared_tool_pages:
    with st.sidebar:
        st.subheader("Inför den 10 augusti")
        st.badge("Version 0.1 – arbetsmaterial", color="green", icon=":material/construction:")
        st.caption(
            "Appen ger en gemensam lägesbild och hjälper Kia, Lablab och GISlab "
            "att formulera ett möjligt innovationsprojekt."
        )
        with st.expander("Mötets önskade resultat", icon=":material/checklist:"):
            st.markdown(
                "- valt problem och geografiskt case\n"
                "- identifierad behovsägare\n"
                "- testbar projekthypotes\n"
                "- preliminära partnerroller"
            )
        st.caption("Koordinater och projektspår är diskussionsunderlag och ska verifieras med projektparterna.")

if page.title != "Platser och samband":
    st.title(f"{page.icon} {page.title}")
page.run()
