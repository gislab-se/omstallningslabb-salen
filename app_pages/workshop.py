from __future__ import annotations

from copy import deepcopy

import folium
from folium.plugins import Draw
import streamlit as st
from streamlit_folium import st_folium

from salen_app.catalog import PLACES, SYSTEM_CHALLENGES
from salen_app.project_card import build_project_card
from salen_app.workshop_geography import (
    feature_collection_json,
    geometry_label,
    make_feature,
)


st.session_state.setdefault("workshop_geographic_features", [])
st.session_state.setdefault("workshop_pending_geometry", None)
st.session_state.setdefault("workshop_map_nonce", 0)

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
status_options = ["Idé", "Behöver verifieras", "Prioriterad", "Planerad", "Pågår"]

prefill = st.session_state.get("workshop_prefill", {})
selected_place_id = prefill.get("place_id", st.session_state.selected_place_id)
selected_place_name = next(
    place["name"] for place in PLACES if place["id"] == selected_place_id
)
st.subheader("Geografiskt case")
place = st.selectbox(
    "Geografiskt case",
    place_names,
    index=place_names.index(selected_place_name),
    key="workshop_place",
    help="Kartan centreras automatiskt på valt case.",
)
selected_place = next(item for item in PLACES if item["name"] == place)
st.session_state.selected_place_id = selected_place["id"]

st.markdown("#### Rita projektets geografi")
st.caption(
    "Välj punkt, linje eller polygon i kartans verktygsrad. Rita ett objekt och komplettera "
    "sedan med information under kartan."
)

workshop_map = folium.Map(
    location=[selected_place["lat"], selected_place["lon"]],
    zoom_start=13,
    tiles=None,
    control_scale=True,
)
folium.TileLayer("OpenStreetMap", name="Karta", control=True).add_to(workshop_map)
folium.TileLayer(
    tiles=(
        "https://server.arcgisonline.com/ArcGIS/rest/services/"
        "World_Imagery/MapServer/tile/{z}/{y}/{x}"
    ),
    attr="Esri, Maxar, Earthstar Geographics",
    name="Satellit",
    control=True,
).add_to(workshop_map)
folium.CircleMarker(
    location=[selected_place["lat"], selected_place["lon"]],
    radius=8,
    color="#ffffff",
    weight=2,
    fill=True,
    fill_color="#D94F55",
    fill_opacity=1,
    tooltip=f"Geografiskt case: {selected_place['name']}",
).add_to(workshop_map)

saved_features = st.session_state.workshop_geographic_features
if saved_features:
    folium.GeoJson(
        {"type": "FeatureCollection", "features": saved_features},
        name="Sparade projektobjekt",
        style_function=lambda _: {
            "color": "#D94F55",
            "weight": 4,
            "fillColor": "#D94F55",
            "fillOpacity": 0.22,
        },
        marker=folium.CircleMarker(
            radius=7,
            color="#ffffff",
            weight=2,
            fill=True,
            fill_color="#D94F55",
            fill_opacity=1,
        ),
        tooltip=folium.GeoJsonTooltip(
            fields=["title", "geometry_label", "status"],
            aliases=["Namn", "Typ", "Status"],
            localize=True,
        ),
    ).add_to(workshop_map)

Draw(
    export=False,
    position="topleft",
    draw_options={
        "polyline": {"shapeOptions": {"color": "#D94F55", "weight": 4}},
        "polygon": {
            "allowIntersection": False,
            "showArea": True,
            "shapeOptions": {"color": "#D94F55", "fillOpacity": 0.22},
        },
        "marker": True,
        "rectangle": False,
        "circle": False,
        "circlemarker": False,
    },
    edit_options={"edit": True, "remove": True},
).add_to(workshop_map)
folium.LayerControl(collapsed=True).add_to(workshop_map)

map_result = st_folium(
    workshop_map,
    height=520,
    use_container_width=True,
    returned_objects=["last_active_drawing"],
    key=f"workshop-map-{selected_place['id']}-{st.session_state.workshop_map_nonce}",
)
latest_drawing = map_result.get("last_active_drawing") if map_result else None
if latest_drawing and latest_drawing.get("geometry"):
    st.session_state.workshop_pending_geometry = deepcopy(latest_drawing["geometry"])

pending_geometry = st.session_state.workshop_pending_geometry
if pending_geometry:
    st.info(f"Ritat objekt klart för metadata: **{geometry_label(pending_geometry)}**")
else:
    st.info("Rita en punkt, linje eller polygon i kartan för att lägga till ett objekt.")

with st.form("workshop_object_metadata", border=True, clear_on_submit=True):
    st.markdown("##### Information om det ritade objektet")
    metadata_columns = st.columns(2)
    with metadata_columns[0]:
        object_title = st.text_input("Namn", placeholder="Exempel: Föreslagen mobilitetshubb")
        object_description = st.text_area(
            "Beskrivning", placeholder="Vad representerar platsen, sträckan eller området?"
        )
        object_actors = st.text_input("Berörda aktörer", placeholder="Kommun, företag, förening …")
    with metadata_columns[1]:
        object_target_group = st.selectbox("Målgrupp", target_groups)
        object_status = st.selectbox("Status", status_options)
        object_notes = st.text_area("Egna anteckningar")
    add_object = st.form_submit_button(
        "Lägg till kartobjekt",
        type="primary",
        icon=":material/add_location_alt:",
        disabled=pending_geometry is None,
    )

if add_object and pending_geometry:
    st.session_state.workshop_geographic_features.append(
        make_feature(
            pending_geometry,
            {
                "title": object_title,
                "description": object_description,
                "actors": object_actors,
                "target_group": object_target_group,
                "status": object_status,
                "notes": object_notes,
            },
        )
    )
    st.session_state.workshop_pending_geometry = None
    st.session_state.workshop_map_nonce += 1
    st.toast("Kartobjektet har lagts till", icon=":material/check_circle:")
    st.rerun()

if saved_features:
    st.markdown("#### Sparade kartobjekt")
    st.caption("Ändra informationen eller ta bort ett objekt. Geometrin följer med i GeoJSON-exporten.")
    for index, feature in enumerate(list(saved_features)):
        properties = feature["properties"]
        label = properties.get("geometry_label") or geometry_label(feature.get("geometry"))
        with st.expander(f"{label}: {properties.get('title') or 'Namnlöst objekt'}"):
            with st.form(f"edit-map-object-{feature['id']}", border=False):
                edit_columns = st.columns(2)
                with edit_columns[0]:
                    edited_title = st.text_input("Namn", value=properties.get("title", ""))
                    edited_description = st.text_area(
                        "Beskrivning", value=properties.get("description", "")
                    )
                    edited_actors = st.text_input(
                        "Berörda aktörer", value=properties.get("actors", "")
                    )
                with edit_columns[1]:
                    current_target = properties.get("target_group", target_groups[0])
                    edited_target = st.selectbox(
                        "Målgrupp",
                        target_groups,
                        index=target_groups.index(current_target) if current_target in target_groups else 0,
                    )
                    current_status = properties.get("status", status_options[0])
                    edited_status = st.selectbox(
                        "Status",
                        status_options,
                        index=status_options.index(current_status) if current_status in status_options else 0,
                    )
                    edited_notes = st.text_area("Egna anteckningar", value=properties.get("notes", ""))
                action_columns = st.columns([1, 1, 3])
                update_object = action_columns[0].form_submit_button(
                    "Spara", icon=":material/save:"
                )
                remove_object = action_columns[1].form_submit_button(
                    "Ta bort", icon=":material/delete:"
                )
            if update_object:
                feature["properties"].update(
                    {
                        "title": edited_title.strip() or "Namnlöst objekt",
                        "description": edited_description.strip(),
                        "actors": edited_actors.strip(),
                        "target_group": edited_target,
                        "status": edited_status,
                        "notes": edited_notes.strip(),
                    }
                )
                st.session_state.workshop_map_nonce += 1
                st.rerun()
            if remove_object:
                del st.session_state.workshop_geographic_features[index]
                st.session_state.workshop_map_nonce += 1
                st.rerun()

    export_columns = st.columns([1, 1, 3])
    export_columns[0].download_button(
        "Ladda ned GeoJSON",
        data=feature_collection_json(saved_features),
        file_name="projektgeografi_salenfjallen.geojson",
        mime="application/geo+json",
        icon=":material/download:",
    )
    if export_columns[1].button("Rensa kartan", icon=":material/delete_sweep:"):
        st.session_state.workshop_geographic_features = []
        st.session_state.workshop_pending_geometry = None
        st.session_state.workshop_map_nonce += 1
        st.rerun()

st.divider()

with st.form("project_canvas", border=True):
    st.subheader("Gemensam projektcanvas")
    st.caption(f"Geografiskt case: **{place}** · Kartobjekt: **{len(saved_features)}**")
    title = st.text_input("Arbetsnamn", placeholder="Exempel: Från turistbäddar till åretruntliv")
    form_columns = st.columns(2)
    with form_columns[0]:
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
            "geographic_features": saved_features,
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
