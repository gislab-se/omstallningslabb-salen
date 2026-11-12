from __future__ import annotations

from pathlib import Path
import sys

# Also support deployment with this nested file as the Streamlit entrypoint.
REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

import streamlit as st

from prototype.scenario_workshop import render_scenario_workshop
from salen_app.shared_sidebar import render_shared_sidebar


st.set_page_config(
    page_title="Scenarioverkstad – Sälenfjällen",
    page_icon=":material/domain_add:",
    layout="wide",
    initial_sidebar_state="expanded",
)
st.session_state.setdefault("selected_place_id", "vastra_trollbacken")
st.title(":material/domain_add: Scenarioverkstad")
sidebar = render_shared_sidebar(
    include_basemap=True,
    workspace_caption="Valen styr avgränsningskartan och GIS- och scenariovyn.",
)
render_scenario_workshop(sidebar)
