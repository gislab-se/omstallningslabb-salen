from __future__ import annotations

import streamlit as st

from salen_app.catalog import PLACES, SYSTEM_CHALLENGES
from salen_app.project_card import build_project_card


st.markdown(
    "Använd formuläret under mötet. Resultatet blir ett gemensamt projektkort som kan "
    "laddas ned och bearbetas vidare – inte en automatiskt färdig ansökan."
)

place_names = [place["name"] for place in PLACES]
challenge_names = [challenge["title"] for challenge in SYSTEM_CHALLENGES]
target_groups = [
    "Fastboende",
    "Säsongsanställda",
    "Unga",
    "Besökare",
    "Företag",
    "Flera grupper tillsammans",
]
indicator_options = [
    "Närhet till vardagsservice",
    "Tillgänglighet utan egen bil",
    "Åretruntöppna funktioner",
    "Blandning av målgrupper",
    "Upplevd delaktighet",
    "Påverkan på natur- och landskapsvärden",
    "Genomförbarhet och rådighet",
]
data_need_options = [
    "Planområden och planerad bebyggelse",
    "Befolkning och bostadstyper",
    "Säsongsanställda och personalboenden",
    "Service och mötesplatser",
    "Paketservicenoder",
    "Paketvolymer per nod och period",
    "Hållplatser, linjer och tidtabeller",
    "Gång-, cykel- och vägnät",
    "Natur-, kultur- och friluftsvärden",
    "Dialog- och enkätdata",
]
prefill = st.session_state.get("workshop_prefill", {})
selected_place_id = prefill.get("place_id", st.session_state.selected_place_id)
selected_place_name = next(
    place["name"] for place in PLACES if place["id"] == selected_place_id
)

with st.form("project_canvas", border=True):
    st.subheader("Gemensam projektcanvas")
    title = st.text_input("Arbetsnamn", placeholder="Exempel: Från turistbäddar till åretruntliv")
    form_columns = st.columns(2)
    with form_columns[0]:
        place = st.selectbox(
            "Geografiskt case",
            place_names,
            index=place_names.index(selected_place_name),
        )
        target_group = st.selectbox(
            "Primär målgrupp",
            target_groups,
            index=target_groups.index(prefill.get("target_group", target_groups[0])),
        )
        default_challenge = prefill.get("challenge", challenge_names[0])
        challenge = st.selectbox(
            "Primär systemutmaning",
            challenge_names,
            index=challenge_names.index(default_challenge),
        )
        owner = st.text_input(
            "Behovsägare eller aktör med rådighet",
            value=prefill.get("owner", ""),
            placeholder="Kommun, markägare eller verksamhetsaktör",
        )
    with form_columns[1]:
        indicators = st.multiselect(
            "Tänkbara indikatorer",
            indicator_options,
            default=[item for item in prefill.get("indicators", []) if item in indicator_options],
        )
        data_needs = st.multiselect(
            "Data som kan behövas",
            data_need_options,
            default=[item for item in prefill.get("data_needs", []) if item in data_need_options],
        )
    problem = st.text_area("Problemhypotes", placeholder="Vilket problem ser vi, för vem och var?")
    change = st.text_area("Önskad förändring", placeholder="Vad ska vara annorlunda om projektet lyckas?")
    test = st.text_area("Test eller experiment", placeholder="Vad kan vi faktiskt pröva tillsammans i Sälenfjällen?")
    open_questions = st.text_area("Öppna frågor", placeholder="Vad behöver vi få svar på den 10 eller 18 augusti?")
    submitted = st.form_submit_button("Skapa projektkort", type="primary", icon=":material/description:")

if submitted:
    st.session_state.selected_place_id = next(
        item["id"] for item in PLACES if item["name"] == place
    )
    st.session_state.project_card_markdown = build_project_card(
        {
            "title": title,
            "place": place,
            "target_group": target_group,
            "challenge": challenge,
            "owner": owner,
            "problem": problem,
            "change": change,
            "test": test,
            "indicators": indicators,
            "data_needs": data_needs,
            "open_questions": open_questions,
        }
    )
    st.session_state.workshop_prefill = {}
    st.toast("Projektkortet är skapat", icon=":material/check_circle:")

if st.session_state.project_card_markdown:
    st.header("Projektkort")
    st.markdown(st.session_state.project_card_markdown)
    st.download_button(
        "Ladda ned projektkort",
        data=st.session_state.project_card_markdown,
        file_name="projektkort_salenfjallen.md",
        mime="text/markdown",
        icon=":material/download:",
    )
