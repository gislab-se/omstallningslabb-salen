from __future__ import annotations

import streamlit as st

from salen_app.catalog import CONSORTIUM_ROLES


st.markdown(
    "Ett starkt projektkonsortium behöver både en gemensam idé och tydligt avgränsade bidrag. "
    "Rollerna nedan är ett diskussionsunderlag inför mötet."
)

role_columns = st.columns(2)
for index, role in enumerate(CONSORTIUM_ROLES):
    with role_columns[index % 2]:
        color = "green" if role["name"] == "GISlab" else "orange"
        st.badge(role["status"], color=color)
        st.subheader(role["name"])
        st.markdown(f"**{role['role']}**")
        st.write(role["contribution"])

st.header("Tre möten – tre beslut")
timeline = [
    {
        "date": "10 augusti",
        "goal": "Gemensam orientering",
        "decision": "Välj problem, case, målgrupp och vilken behovsägare som behöver bjudas in.",
    },
    {
        "date": "18 augusti",
        "goal": "Gemensam projekthypotes",
        "decision": "Enas om test, indikatorer, partnerroller och GISlabs preliminära arbetspaket.",
    },
    {
        "date": "26 augusti",
        "goal": "Go/no-go för ansökan",
        "decision": "Fastställ kärnberättelse, ansvar, tid, budget och nästa steg mot projektansökan.",
    },
]
timeline_columns = st.columns(3)
for column, item in zip(timeline_columns, timeline):
    with column:
        st.badge(item["date"], color="blue")
        st.subheader(item["goal"])
        st.write(item["decision"])

st.header("Frågor vi behöver få svar på")
questions = [
    "Vilket beslut eller arbetssätt ska projektet förändra?",
    "Vem äger problemet och har rådighet att genomföra ett test?",
    "Vilka boende eller användare ska vara med och formulera problemet?",
    "Hur kompletterar vi de fyra redan finansierade Sälenprojekten?",
    "Vilket eget arbetspaket och vilken budget ska GISlab ansvara för?",
    "Vad kan testas i Sälen och sedan skalas till andra turistorter?",
]
for question in questions:
    st.markdown(f"- {question}")

st.info(
    "GISlab bör beskrivas som projektpart med ansvar för geodata, analys, indikatorer "
    "och den digitala prototypen – inte enbart som teknisk stödfunktion.",
    icon=":material/business_center:",
)
