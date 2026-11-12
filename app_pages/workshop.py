from __future__ import annotations

import streamlit as st

from prototype.scenario_workshop import render_scenario_workshop
from salen_app.project_workshop import render_project_workshop
from salen_app.shared_sidebar import render_shared_sidebar


sidebar = render_shared_sidebar(
    include_basemap=True,
    workspace_caption="Plats, arbetsområde, bakgrund och GIS-lager delas mellan båda flikarna.",
)

# Keep both tabs mounted: switching tabs must not discard in-browser drawings,
# scenario edits or unsubmitted form fields. Data loaders share their caches.
project_tab, scenario_tab = st.tabs(
    ["Projektarbete", "Scenarioverkstad"], key="project_workshop_tabs"
)
with project_tab:
    render_project_workshop(sidebar)
with scenario_tab:
    render_scenario_workshop(sidebar)
