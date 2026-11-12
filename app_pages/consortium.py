from __future__ import annotations

import streamlit as st

from salen_app.catalog import (
    COLLABORATION_OPPORTUNITY,
    CONSORTIUM_ROLES,
    CONSORTIUM_STRENGTH,
)


st.markdown(f"**{CONSORTIUM_STRENGTH}**")
st.caption(
    "Rollerna beskriver kompetenser och möjliga bidrag enligt konsortiets diskussion. "
    "Ansvar, mandat och resurser i ett gemensamt uppdrag förankras med berörda parter."
)

role_columns = st.columns(2, gap="large")
for index, role in enumerate(CONSORTIUM_ROLES):
    with role_columns[index % 2]:
        with st.container(border=True):
            st.subheader(role["name"])
            st.markdown(f"**{role['role']}**")
            st.write(role["contribution"])
            st.caption(role["status"])

st.header("Möjlig samverkan med Trivector")
st.write(COLLABORATION_OPPORTUNITY)
st.markdown(
    "Ett gemensamt fall kan börja i en vardagssituation och koppla samman **behov, "
    "platser, tider och aktörer**. Gruppen kan gestalta alternativ, undersöka "
    "konsekvenser och identifiera vilka beslut och samarbeten som behövs."
)

st.subheader("Aktörer som behöver knytas till det valda fallet")
st.markdown(
    "- **Behovsägare:** kommun, markägare eller verksamhet med behov, rådighet och testmiljö.\n"
    "- **Berörda människor:** boende, säsongsanställda, besökare och andra användare "
    "som bidrar till problemformulering och prövning.\n"
    "- **Labb och följeforskning:** möjliga kontakter för samordning, lärande och "
    "utvärdering, exempelvis via Högskolan Dalarna."
)

st.header("Frågor att förankra tillsammans")
for question in [
    "Vilken vardagssituation eller planeringsfråga är viktigast att undersöka?",
    "Vilket underlag och vilka erfarenheter finns redan i Trivectors arbete?",
    "Vilka människor behöver medverka och vilka aktörer kan genomföra förändringar?",
    "Hur kan geografisk analys, gestaltning och dialog bidra till planeringsmodellen?",
    "Vad ska ett första gemensamt test visa, och hur dokumenterar vi lärandet?",
    "Hur fördelar vi ansvar, resurser och nästa steg om vi går vidare?",
]:
    st.markdown(f"- {question}")
