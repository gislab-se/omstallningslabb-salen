from __future__ import annotations

import streamlit as st

from salen_app.catalog import (
    FUNDED_PROJECTS,
    FUNDED_PROJECTS_URL,
    PACKAGE_DELIVERY_PROFILE,
    PACKAGE_DELIVERY_SYNERGIES,
    PACKAGE_DELIVERY_TEST,
    PROJECT_TRACKS,
)


st.markdown(
    "Projektspåren är genomarbetade startpunkter – inte färdiga förslag. "
    "De ska hjälpa konsortiet att välja var det finns gemensam energi och en verklig lucka."
)

st.header("Vad finansieras redan i Sälenfjällen?")
st.link_button(
    "Se alla beviljade projekt hos Formas",
    FUNDED_PROJECTS_URL,
    icon=":material/open_in_new:",
)
project_columns = st.columns(2)
for index, project in enumerate(FUNDED_PROJECTS):
    with project_columns[index % 2]:
        st.badge("Pågående projekt", color="blue")
        st.subheader(project["title"])
        st.caption(f"Diarienummer: {project['reference']} · Projektledare: {project['lead']}")
        st.write(project["focus"])
        st.markdown(f"**Bevaka överlappning:** {project['watch']}")
        st.link_button(
            "Visa i Formas projektlista",
            FUNDED_PROJECTS_URL,
            icon=":material/open_in_new:",
            type="tertiary",
        )

st.header("Paketleveranser som tvärgående synergispår")
st.badge("Internt dataunderlag", color="blue", icon=":material/database:")
st.write(
    "Paketleveransprojektet pekar ut samma vardagsgeografi som omställningslabbet. "
    "Det skapar en konkret koppling mellan service, mobilitet, säsongsvariation och sista milen."
)

profile_columns = st.columns(4)
profile_columns[0].metric("Paket totalt 2024", PACKAGE_DELIVERY_PROFILE["total_packages"])
profile_columns[1].metric("B2C-paket 2024", PACKAGE_DELIVERY_PROFILE["b2c_packages"])
profile_columns[2].metric("Servicerelationer 2026", PACKAGE_DELIVERY_PROFILE["service_records"])
profile_columns[3].metric("Kluster/noder 2026", PACKAGE_DELIVERY_PROFILE["service_clusters"])
st.caption(
    f"Malung-Sälens kommun · {PACKAGE_DELIVERY_PROFILE['actors']} aktörer · "
    f"screeningrank {PACKAGE_DELIVERY_PROFILE['screening_rank']}. "
    f"Källa: {PACKAGE_DELIVERY_PROFILE['source']}"
)

synergy_column, test_column = st.columns(2, gap="large")
with synergy_column:
    with st.container(border=True):
        st.subheader("Möjliga synergieffekter")
        for synergy in PACKAGE_DELIVERY_SYNERGIES:
            st.markdown(f"**{synergy['title']}**")
            st.write(synergy["text"])

with test_column:
    with st.container(border=True):
        st.subheader("Minimum viable test")
        st.markdown("**Hypotes**")
        st.write(PACKAGE_DELIVERY_TEST["hypothesis"])
        st.markdown("**Avgränsning**")
        st.write(PACKAGE_DELIVERY_TEST["scope"])
        st.markdown("**Mätning**")
        st.write(PACKAGE_DELIVERY_TEST["measure"])

st.warning(PACKAGE_DELIVERY_PROFILE["limitation"], icon=":material/warning:")

st.header("Tre öppna projektspår")
for track in PROJECT_TRACKS:
    st.badge("GISlabs projekthypotes", color="green", icon=":material/lightbulb:")
    title_column, fit_column = st.columns([1.35, 0.65], gap="large")
    with title_column:
        st.subheader(track["title"])
        st.caption(f"Möjligt case: {track['case']}")
        st.markdown(f"**Kärnfråga:** {track['question']}")
        st.markdown(f"**Möjligt test:** {track['test']}")
    with fit_column:
        st.markdown("**Varför spåret kan passa**")
        st.write(track["fit"])
        st.markdown("**Tänkbara indikatorer**")
        for indicator in track["indicators"]:
            st.markdown(f"- {indicator}")
    st.space("small")

st.info(
    "Mötets viktigaste val är inte vilket spår som låter mest spännande, utan vilket "
    "problem konsortiet har kompetens att lösa tillsammans med en behovsägare som har rådighet.",
    icon=":material/target:",
)
