"""Exercise the main app's scenario/project workflow in one Streamlit session."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import sys

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from prototype.scenario_metrics import calculate_metrics, scenario_feature_collection
from salen_app.workshop_geography import make_feature


def widget(elements, label):
    return next(element for element in elements if element.label == label)


def run(app):
    app.run(timeout=45)
    assert not app.exception, [item.value for item in app.exception]
    return app


app = AppTest.from_file(ROOT / "streamlit_app.py")
# The interaction test is deterministic and does not require external map APIs.
app.session_state["third_places_osm"] = False
app.session_state["holiday_home_areas_scb"] = False
run(app)
app.switch_page("app_pages/workshop.py")
run(app)
assert [tab.label for tab in app.tabs][:2] == ["Projektarbete", "Scenarioverkstad"]
assert len([item for item in app.selectbox if item.label == "Fokuserad plats"]) == 1

feature = make_feature(
    {"type": "Point", "coordinates": [12.94, 61.18]},
    {"title": "Gemensam mötesplats", "status": "Idé"},
)
app.session_state["workshop_geographic_features"] = [feature]
boundary = deepcopy(app.session_state["mvp_boundary"])
snapshots = {}
for count in (1, 2, 3):
    buildings = [
        {"id": f"house-{index}", "type": "small_house", "type_label": "Litet hus",
         "x": index * 35, "y": 0, "width_m": 12, "depth_m": 8,
         "rotation": 15 * index, "dwellings": 1}
        for index in range(count)
    ]
    # Simulate the analysis callback's output; browser verification exercises JS.
    app.session_state["mvp_buildings"] = buildings
    app.session_state["mvp_metrics"] = calculate_metrics(boundary, buildings)
    app.session_state["mvp_active_scenario"] = "Arbetsutkast"
    app.session_state["mvp_boundary_version"] += 1
    run(app)
    name = f"Alternativ {count}"
    widget(app.text_input, "Scenarionamn").input(name)
    widget(app.button, "Spara scenario").click()
    run(app)
    snapshots[name] = deepcopy(app.session_state["mvp_scenarios"][name])
assert len(app.session_state["mvp_scenarios"]) == 3
assert any(set(frame.value.index) == set(snapshots) for frame in app.dataframe)

# Both workspaces retain geometry and scenario snapshots when shared controls change.
widget(app.selectbox, "Fokuserad plats").select("salen_by")
run(app)
widget(app.slider, "Radie").set_value(10)
run(app)
widget(app.segmented_control, "Bakgrundskarta").set_value("Karta")
run(app)
assert app.session_state["workshop_geographic_features"] == [feature]
assert app.session_state["mvp_boundary"] == boundary
assert app.session_state["mvp_scenarios"] == snapshots
assert len(app.session_state["mvp_buildings"]) == 3

widget(app.number_input, "Minst bostäder/bäddar").set_value(3)
widget(app.button, "Tillämpa mål").click()
run(app)
assert app.session_state["mvp_targets"]["min_dwellings"] == 3
assert app.session_state["mvp_scenarios"] == snapshots

# Reopening restores the complete snapshot, including its own target values.
widget(app.selectbox, "Sparat scenario").select("Alternativ 1")
widget(app.button, "Öppna i redigeraren").click()
run(app)
assert app.session_state["mvp_buildings"] == snapshots["Alternativ 1"]["buildings"]
assert app.session_state["mvp_targets"] == snapshots["Alternativ 1"]["targets"]
export = scenario_feature_collection(boundary, app.session_state["mvp_buildings"])
assert export["type"] == "FeatureCollection"
assert len(export["features"]) == 2  # boundary plus one building
assert any(item.proto.label == "Ladda ned scenario som GeoJSON" for item in app.get("download_button"))

# The project workflow still exports geography and uses the updated role catalogue.
widget(app.text_input, "Arbetsnamn").input("Gemensamt test")
widget(app.text_area, "Problemhypotes").input("Hur kan vardagsservice samlas?")
widget(app.button, "Skapa projektkort").click()
run(app)
card = app.session_state["project_card_markdown"]
for text in ["Gemensamt test", "Gemensam mötesplats", "Kia", "Alexander", "Christina", "Daniel", "GISlab"]:
    assert text in card, text
assert "Om Daniel medverkar" in card

app.switch_page("app_pages/consortium.py")
run(app)
assert {"GISlab", "Kia", "Alexander", "Christina", "Daniel"}.issubset(
    {item.value for item in app.subheader}
)
app.switch_page("app_pages/workshop.py")
run(app)
assert app.session_state["mvp_scenarios"] == snapshots
assert app.session_state["workshop_geographic_features"] == [feature]
assert app.session_state["project_card_markdown"] == card

# Deleting one saved alternative must leave the other snapshots intact.
widget(app.selectbox, "Sparat scenario").select("Alternativ 2")
widget(app.button, "Ta bort scenario").click()
run(app)
assert app.session_state["mvp_scenarios"] == {
    name: value for name, value in snapshots.items() if name != "Alternativ 2"
}
print("Workshop integration: save, compare, targets, shared controls, reopen, export, project card and page return OK")
