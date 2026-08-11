from __future__ import annotations

import streamlit as st

from salen_app.catalog import PLACES, place_by_id
from salen_app.network_view import mermaid_definition, network_for_place, pyvis_html


st.markdown(
    "Utforska hur en vald plats hänger samman med mobilitet, aktörer, målgrupper och "
    "systemutmaningar. Platsvalet delas med kartan och Projektverkstaden."
)

place_names = {place["id"]: place["name"] for place in PLACES}
selected_id = st.selectbox(
    "Fokuserad plats",
    options=list(place_names),
    format_func=place_names.get,
    key="selected_place_id",
    persist_state="session",
)

relations = st.pills(
    "Samband i grafen",
    [
        "Geografiska kopplingar",
        "Mobilitet",
        "Aktörer",
        "Målgrupper",
        "Systemutmaningar",
    ],
    default=["Mobilitet", "Aktörer", "Målgrupper", "Systemutmaningar"],
    selection_mode="multi",
    key="network_relations",
    persist_state="session",
)

place = place_by_id(selected_id)
st.caption(f"{place['kind']} · {place['summary']}")

if not relations:
    st.info("Välj minst en typ av samband för att visa grafen.", icon=":material/hub:")
else:
    nodes, edges = network_for_place(selected_id, relations)
    html = pyvis_html(nodes, edges)
    if html:
        st.iframe(html, height=680)
        st.caption("Dra noder, zooma och hovra för mer information.")
    else:
        st.mermaid_chart(mermaid_definition(nodes, edges), width="stretch")
        st.caption("Förenklad reservvisning. Installera pyvis för den interaktiva grafen.")

