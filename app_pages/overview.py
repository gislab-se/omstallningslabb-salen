from __future__ import annotations

from pathlib import Path

import streamlit as st

from salen_app.catalog import (
    CALL_FRAME,
    FACTS,
    LAB_METHOD,
    PLACE_CONTEXT,
    SOURCE_LINKS,
    SOURCE_NOTES,
    SYSTEM_CHALLENGES,
    VISION_2050,
)


# One readable source for the app and agents working directly in the repository.
overview_path = Path(__file__).resolve().parents[1] / "PROJECT_OVERVIEW.md"
overview_text = overview_path.read_text(encoding="utf-8")
st.markdown(overview_text)
st.download_button(
    "Ladda ned projektöversikten",
    data=overview_text,
    file_name="projektoversikt_salenfjallen.md",
    mime="text/markdown",
    icon=":material/download:",
)

with st.expander("Labbets bakgrund: utmaningar, plats och vision", icon=":material/landscape:"):
    st.caption(
        "Sammanfattning av labb- och platsbeskrivningen. Årtal och mätperioder varierar; "
        "nyckeltalen beskriver underlagets uppgifter."
    )
    fact_columns = st.columns(3)
    for index, fact in enumerate(FACTS):
        with fact_columns[index % 3]:
            st.metric(fact["label"], fact["value"])
            st.caption(fact["note"])
    st.subheader("Tre systemutmaningar")
    for challenge in SYSTEM_CHALLENGES:
        st.markdown(f"**{challenge['title']}**")
        st.write(challenge["question"])
    st.subheader("Platsens förutsättningar")
    for item in PLACE_CONTEXT:
        st.markdown(f"**{item['title']}**")
        st.write(item["text"])
    st.subheader("Visionen för Sälenfjällen 2050")
    st.markdown("\n".join(f"- {statement}" for statement in VISION_2050))
    st.subheader("Labbets arbetssätt")
    st.markdown("\n".join(f"{index}. {step}" for index, step in enumerate(LAB_METHOD, 1)))

with st.expander("Tidigare utlysningsram och dokumentkällor", icon=":material/source:"):
    st.caption(
        "Bevarad bakgrund från den tidigare projektformuleringen. "
        "Kontrollera aktuell utlysning innan uppgifterna används i en ny ansökan."
    )
    for item in CALL_FRAME:
        st.markdown(f"**{item['title']}**")
        st.write(item["text"])
    for source in SOURCE_NOTES:
        st.markdown(f"- {source}")
    for source in SOURCE_LINKS:
        st.markdown(f"- [{source['label']}]({source['url']})")
