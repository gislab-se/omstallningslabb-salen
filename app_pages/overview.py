from __future__ import annotations

import streamlit as st

from salen_app.catalog import (
    CALL_FRAME,
    FACTS,
    LAB_METHOD,
    PLACE_CONTEXT,
    PROJECT_DESCRIPTION_URL,
    SOURCE_LINKS,
    SOURCE_NOTES,
    SYSTEM_CHALLENGES,
    VISION_2050,
)


st.markdown(
    "**En gemensam startpunkt för att formulera ett innovationsprojekt inom "
    "Omställningslabb Sälenfjällen.**"
)
st.caption(
    "Målet är inte att presentera en färdig lösning, utan att göra konsortiets "
    "första gemensamma diskussion konkret, informerad och framåtriktad."
)
st.link_button(
    "Läs projektbeskrivningen",
    PROJECT_DESCRIPTION_URL,
    icon=":material/picture_as_pdf:",
)

fact_columns = st.columns(3, vertical_alignment="top")
for index, fact in enumerate(FACTS):
    with fact_columns[index % 3]:
        st.metric(fact["label"], fact["value"])
        st.caption(fact["note"])

st.badge("Officiell källa", color="blue", icon=":material/verified:")
st.caption("Nyckeltalen kommer från labb- och platsbeskrivningen och behöver aktualitetskontrolleras inför en ansökan.")

st.header("Tre systemutmaningar")
challenge_columns = st.columns(3)
for column, challenge in zip(challenge_columns, SYSTEM_CHALLENGES):
    with column:
        st.subheader(challenge["title"])
        st.write(challenge["question"])

st.header("Varför omställningen behövs")
st.badge("Officiell källa", color="blue", icon=":material/verified:")
context_columns = st.columns(2, gap="large")
for index, item in enumerate(PLACE_CONTEXT):
    with context_columns[index % 2]:
        st.markdown(f"**{item['title']}**")
        st.write(item["text"])

st.header("Visionen för Sälenfjällen 2050")
st.badge("Officiell vision, sammanfattad", color="blue", icon=":material/visibility:")
st.markdown("\n".join(f"- {statement}" for statement in VISION_2050))

left, right = st.columns([1.15, 0.85], gap="large")
with left:
    st.header("GISlabs arbetsfilter för en stark projektidé")
    st.badge("GISlabs tolkning", color="green", icon=":material/lightbulb:")
    criteria = [
        ("Behov", "Ett problem som är viktigt för boende, säsongsanställda eller andra användare."),
        ("Rådighet", "En aktör som kan fatta beslut, bidra med data och genomföra ett test."),
        ("Innovation", "Något som kan utforskas eller prövas – inte bara kartläggas."),
        ("Mätbarhet", "En baslinje, ett fåtal indikatorer och ett tydligt minimum viable test."),
        ("Inkludering", "Boende och civilsamhälle behöver påverka både problemformulering och test."),
        ("Skalbarhet", "Lärdomar som kan användas i andra turist- och glesbygdsområden."),
    ]
    for title, text in criteria:
        st.markdown(f"**:material/check_circle: {title}** — {text}")

with right:
    st.header("Arbetshypotes")
    st.badge("GISlabs projekthypotes", color="green", icon=":material/lightbulb:")
    st.markdown(
        "**Hur kan bebyggelse, service och mötesplatser utvecklas så att fler kan "
        "leva ett gott vardagsliv i Sälenfjällen utan att vara beroende av egen bil?**"
    )
    st.markdown(
        "Den geografiska prototypen kan bli konsortiets metod för att koppla samman "
        "fysisk planering, landskap, mobilitet och sociala konsekvenser."
    )
    with st.expander("Begrepp vi använder", icon=":material/dictionary:"):
        st.markdown(
            "- **Utlysning:** möjligheten att söka projektfinansiering.\n"
            "- **Projektansökan:** konsortiets ansökan om finansiering.\n"
            "- **Projektkonsortium:** aktörer som söker och genomför projektet tillsammans.\n"
            "- **Innovationsprojekt:** det projekt vi kan föreslå inom omställningslabbet.\n"
            "- **Behovsägare:** aktör som har nytta av resultatet och rådighet att agera."
        )

st.header("Utlysningens formella ram")
st.caption("Detta är krav och inriktningar från Formas utlysning, inte GISlabs egna urvalskriterier.")
frame_columns = st.columns(2, gap="large")
for index, item in enumerate(CALL_FRAME):
    with frame_columns[index % 2]:
        st.markdown(f"**{item['title']}**")
        st.write(item["text"])

st.header("Så arbetar labbet")
st.badge("Officiell metod, förenklad", color="blue", icon=":material/cycle:")
st.markdown(" → ".join(f"**{index}. {step}**" for index, step in enumerate(LAB_METHOD, start=1)))
st.caption(
    "Arbetssättet följer principen Build–Measure–Learn: testa tidigt, mät, lär och förbättra tillsammans med labbet."
)

with st.expander("Källor och aktualitet", icon=":material/source:"):
    for source in SOURCE_NOTES:
        st.markdown(f"- {source}")
    for source in SOURCE_LINKS:
        st.markdown(f"- [{source['label']}]({source['url']})")
    st.caption(
        "Fakta från labbets ursprungliga beskrivning behöver aktualitetskontrolleras. "
        "Sedan april 2026 finns fyra finansierade innovationsprojekt i Sälenfjällen."
    )
