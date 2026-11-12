from __future__ import annotations

from copy import deepcopy
import json
from typing import Any

import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from prototype.gis_reference import (
    build_gis_map,
    editor_gis_payload,
    gis_summary,
    prepare_gis_context,
)
from prototype.scenario_editor import scenario_editor
from prototype.scenario_metrics import (
    boundary_to_local,
    calculate_metrics,
    scenario_feature_collection,
)
from prototype.scenario_goals import DEFAULT_TARGETS, evaluate_targets
from prototype.user_testing import create_test_record
from salen_app.regional_data import render_regional_summary


DEFAULT_BOUNDARY = {
    "type": "Polygon",
    "coordinates": [
        [
            [12.9360, 61.1832],
            [12.9448, 61.1840],
            [12.9482, 61.1802],
            [12.9441, 61.1768],
            [12.9368, 61.1775],
            [12.9341, 61.1804],
            [12.9360, 61.1832],
        ]
    ],
}
BUILDING_TYPES = [
    {"id": "small_house", "label": "Litet hus", "width_m": 12, "depth_m": 8, "dwellings": 1},
    {"id": "apartment", "label": "Flerbostadshus", "width_m": 30, "depth_m": 14, "dwellings": 8},
    {"id": "shared", "label": "Gemensam byggnad", "width_m": 25, "depth_m": 20, "dwellings": 0},
]
EDITOR_KEY = "scenario_editor_mvp"

def _capture_analysis() -> None:
    component_state = st.session_state.get(EDITOR_KEY)
    payload = getattr(component_state, "analyzed", None)
    if payload is None and isinstance(component_state, dict):
        payload = component_state.get("analyzed")
    if payload is None:
        return
    st.session_state.mvp_buildings = list(payload)
    st.session_state.mvp_metrics = calculate_metrics(
        st.session_state.mvp_boundary,
        st.session_state.mvp_buildings,
    )


def _open_scenario(name: str) -> None:
    scenario = st.session_state.mvp_scenarios[name]
    st.session_state.mvp_boundary = deepcopy(scenario["boundary"])
    st.session_state.mvp_buildings = deepcopy(scenario["buildings"])
    st.session_state.mvp_metrics = deepcopy(scenario["metrics"])
    st.session_state.mvp_targets = deepcopy(scenario.get("targets", DEFAULT_TARGETS))
    st.session_state.mvp_active_scenario = name
    st.session_state.mvp_boundary_version += 1


def _delete_scenario(name: str) -> None:
    del st.session_state.mvp_scenarios[name]
    if st.session_state.mvp_active_scenario == name:
        st.session_state.mvp_active_scenario = "Arbetsutkast"


def render_scenario_workshop(sidebar: dict[str, Any]) -> None:
    """Render the same scenario editor in the main app and standalone entrypoint."""
    st.session_state.setdefault("mvp_boundary", deepcopy(DEFAULT_BOUNDARY))
    st.session_state.setdefault("mvp_boundary_version", 1)
    st.session_state.setdefault("mvp_buildings", [])
    st.session_state.setdefault("mvp_metrics", None)
    st.session_state.setdefault("mvp_latest_drawing", None)
    st.session_state.setdefault("mvp_scenarios", {})
    st.session_state.setdefault("mvp_active_scenario", "Arbetsutkast")
    st.session_state.setdefault("mvp_user_tests", [])
    st.session_state.setdefault("mvp_targets", deepcopy(DEFAULT_TARGETS))
    st.session_state.setdefault("selected_place_id", "vastra_trollbacken")

    gis_context = prepare_gis_context(sidebar)

    st.caption("Sälenstråket · Västra Trollbäcken/Hundfjället")
    with st.container(horizontal=True, vertical_alignment="center"):
        st.subheader(":material/domain_add: Bebyggelsescenarier")
        st.badge("Utvecklingsversion", color="orange", icon=":material/science:")

    st.info(
        "Skapa och jämför bebyggelsealternativ. Planområdet, byggnaderna och resultaten "
        "är preliminära arbetsunderlag. Sparade scenarier finns kvar i den aktuella sessionen.",
        icon=":material/info:",
    )

    render_regional_summary(gis_context["regional"])
    boundary_tab, editor_tab, compare_tab = st.tabs(
        ["1. Avgränsa planområde", "2. Placera och analysera hus", "3. Jämför scenarier"],
        key="scenario_steps",
    )

    with boundary_tab:
        st.subheader("Rita eller behåll pilotens planområde")
        st.write(
            "Den gröna polygonen är en syntetisk startyta kring Västra Trollbäcken. "
            "Rita en ny polygon med verktyget och välj sedan **Använd ritad polygon**."
        )
        boundary_map = build_gis_map(
            gis_context,
            boundary=st.session_state.mvp_boundary,
            draw=True,
            fit_to_boundary=True,
        )
        map_result = st_folium(
            boundary_map,
            height=590,
            width=None,
            key="mvp_boundary_map",
            returned_objects=["all_drawings"],
        )
        drawings = (map_result or {}).get("all_drawings") or []
        polygon_drawings = [
            item
            for item in drawings
            if (item.get("geometry") or {}).get("type") in {"Polygon", "MultiPolygon"}
        ]
        if polygon_drawings:
            latest_geometry = polygon_drawings[-1]["geometry"]
            if latest_geometry.get("type") == "MultiPolygon":
                latest_geometry = {"type": "Polygon", "coordinates": latest_geometry["coordinates"][0]}
            st.session_state.mvp_latest_drawing = latest_geometry

        active_area = boundary_to_local(st.session_state.mvp_boundary)["area_m2"]
        summary = gis_summary(gis_context)
        with st.container(horizontal=True, vertical_alignment="center"):
            if st.button(
                "Använd ritad polygon",
                type="primary",
                icon=":material/check:",
                disabled=st.session_state.mvp_latest_drawing is None,
            ):
                st.session_state.mvp_boundary = st.session_state.mvp_latest_drawing
                st.session_state.mvp_boundary_version += 1
                st.session_state.mvp_buildings = []
                st.session_state.mvp_metrics = None
                st.toast("Planområdet har ersatts", icon=":material/check_circle:")
                st.rerun()
            if st.button("Återställ startyta", icon=":material/restart_alt:"):
                st.session_state.mvp_boundary = deepcopy(DEFAULT_BOUNDARY)
                st.session_state.mvp_boundary_version += 1
                st.session_state.mvp_buildings = []
                st.session_state.mvp_metrics = None
                st.session_state.mvp_latest_drawing = None
                st.rerun()
            st.metric("Aktivt planområde", f"{active_area / 10_000:,.1f} ha", border=True)
            st.metric("Synliga GIS-objekt", sum(summary.values()), border=True)
        if gis_context["warnings"]:
            with st.expander("Datakällor som inte kunde läsas", icon=":material/warning:"):
                for message in gis_context["warnings"]:
                    st.caption(message)

    with editor_tab:
        with st.container(horizontal=True, vertical_alignment="center"):
            st.subheader("Placera byggnader direkt i GIS-kartan")
            st.badge(
                st.session_state.mvp_active_scenario,
                color="blue" if st.session_state.mvp_active_scenario != "Arbetsutkast" else "gray",
                icon=":material/edit:",
            )
        st.caption(
            "Flytta, rotera, skala och duplicera hus ovanpå satellitbild eller karta och valda GIS-lager. "
            "Kartans utsnitt ligger kvar när du ändrar vänsterpanelen."
        )
        with st.container(border=True):
            st.markdown("#### Mål för scenariot")
            st.caption(
                "Målen används för transparent kontroll – inte för en sammanvägd rangordning. "
                "Obebyggd mark är en MVP-proxy och ska inte tolkas som verifierat naturvärde."
            )
            with st.form("mvp_scenario_targets", border=False):
                target_row = st.container(horizontal=True, vertical_alignment="bottom")
                min_dwellings = target_row.number_input(
                    "Minst bostäder/bäddar",
                    min_value=0,
                    max_value=2_000,
                    value=int(st.session_state.mvp_targets["min_dwellings"]),
                    step=1,
                )
                min_unbuilt = target_row.number_input(
                    "Minst sammanhängande obebyggd andel (%)",
                    min_value=0.0,
                    max_value=100.0,
                    value=float(st.session_state.mvp_targets["min_contiguous_unbuilt_percent"]),
                    step=1.0,
                    format="%.0f",
                )
                apply_targets = target_row.form_submit_button(
                    "Tillämpa mål",
                    icon=":material/flag:",
                )
            if apply_targets:
                st.session_state.mvp_targets = {
                    "min_dwellings": int(min_dwellings),
                    "min_contiguous_unbuilt_percent": float(min_unbuilt),
                    "require_all_inside": True,
                }
                st.session_state.mvp_active_scenario = "Arbetsutkast"
                st.rerun()
        local_boundary = boundary_to_local(st.session_state.mvp_boundary)
        editor_result = scenario_editor(
            boundary=local_boundary["polygon"],
            origin=local_boundary["origin"],
            boundary_version=st.session_state.mvp_boundary_version,
            buildings=st.session_state.mvp_buildings,
            building_types=BUILDING_TYPES,
            gis=editor_gis_payload(gis_context),
            key=EDITOR_KEY,
            on_analyzed_change=_capture_analysis,
        )

        metrics = st.session_state.mvp_metrics
        if metrics:
            target_assessment = evaluate_targets(metrics, st.session_state.mvp_targets)
            st.subheader("Scenarioresultat")
            metric_row = st.container(horizontal=True)
            metric_row.metric("Byggnader", metrics["building_count"], border=True)
            metric_row.metric("Bostäder/bäddar", metrics["dwellings"], border=True)
            metric_row.metric("Byggnadsarea", f"{metrics['footprint_area_m2']:,.0f} m²", border=True)
            coverage_decimals = 2 if metrics["coverage_percent"] < 1 else 1
            metric_row.metric(
                "Exploateringsgrad",
                f"{metrics['coverage_percent']:.{coverage_decimals}f} %",
                border=True,
            )
            metric_row.metric(
                "Största sammanhängande obebyggda yta",
                f"{metrics['largest_unbuilt_area_m2'] / 10_000:,.1f} ha",
                border=True,
            )
            if metrics["outside_count"]:
                st.warning(
                    f"{metrics['outside_count']} byggnad(er) ligger helt eller delvis utanför planområdet.",
                    icon=":material/warning:",
                )
            st.caption(
                f"Obebyggd yta beräknas med en förenklad påverkan på {metrics['impact_buffer_m']:.0f} meter "
                "runt varje hus. Resultatet är inte en naturvärdesbedömning."
            )
            st.markdown("#### Målstatus")
            if target_assessment["all_passed"]:
                st.success(
                    f"Alla {target_assessment['total_count']} uttryckliga mål är uppfyllda.",
                    icon=":material/task_alt:",
                )
            else:
                st.warning(
                    f"{target_assessment['passed_count']} av {target_assessment['total_count']} mål är uppfyllda.",
                    icon=":material/flag:",
                )
            for check in target_assessment["checks"]:
                symbol = "✓" if check["passed"] else "–"
                comparison_sign = "≤" if check["id"] == "inside_boundary" else "≥"
                st.markdown(
                    f"{symbol} **{check['label']}:** {check['actual']:g} {check['unit']} "
                    f"(mål {comparison_sign} {check['target']:g} {check['unit']})"
                )
            export = scenario_feature_collection(
                st.session_state.mvp_boundary,
                st.session_state.mvp_buildings,
            )
            export["properties"] = {
                "targets": deepcopy(st.session_state.mvp_targets),
                "target_assessment": deepcopy(target_assessment),
            }
            st.download_button(
                "Ladda ned scenario som GeoJSON",
                data=json.dumps(export, ensure_ascii=False, indent=2),
                file_name="scenario_vastra_trollbacken.geojson",
                mime="application/geo+json",
                icon=":material/download:",
            )
            st.markdown("#### Spara scenariot för jämförelse")
            with st.form("save_mvp_scenario", border=True):
                scenario_name = st.text_input(
                    "Scenarionamn",
                    value=(
                        st.session_state.mvp_active_scenario
                        if st.session_state.mvp_active_scenario != "Arbetsutkast"
                        else ""
                    ),
                    placeholder="Exempel: Kluster 1",
                    key=f"mvp_scenario_name_{st.session_state.mvp_active_scenario}",
                )
                save_scenario = st.form_submit_button(
                    "Spara scenario",
                    type="primary",
                    icon=":material/save:",
                )
            if save_scenario:
                clean_name = scenario_name.strip()
                is_new = clean_name not in st.session_state.mvp_scenarios
                if not clean_name:
                    st.error("Ange ett namn på scenariot.")
                elif is_new and len(st.session_state.mvp_scenarios) >= 3:
                    st.error("MVP:n jämför högst tre scenarier. Ta bort ett scenario eller skriv över ett befintligt.")
                else:
                    st.session_state.mvp_scenarios[clean_name] = {
                        "boundary": deepcopy(st.session_state.mvp_boundary),
                        "buildings": deepcopy(st.session_state.mvp_buildings),
                        "metrics": deepcopy(st.session_state.mvp_metrics),
                        "targets": deepcopy(st.session_state.mvp_targets),
                        "target_assessment": deepcopy(target_assessment),
                    }
                    st.session_state.mvp_active_scenario = clean_name
                    st.toast(f"{clean_name} har sparats", icon=":material/check_circle:")
                    st.rerun()
        else:
            st.info(
                "Placera minst ett hus och välj **Analysera scenario** för att beräkna resultat.",
                icon=":material/analytics:",
            )

    with compare_tab:
        st.subheader("Jämför sparade alternativ")
        scenarios = st.session_state.mvp_scenarios
        if not scenarios:
            st.info(
                "Analysera och spara ett scenario i föregående steg. MVP:n kan jämföra högst tre alternativ.",
                icon=":material/compare_arrows:",
            )
        else:
            st.caption(
                "Varje sparat scenario är en fryst ögonblicksbild av planpolygon, byggnader och mått. "
                "Ingen sammanvägd rangordning görs."
            )
            rows = []
            for name, scenario in scenarios.items():
                values = scenario["metrics"]
                assessment = scenario.get("target_assessment") or evaluate_targets(
                    values,
                    scenario.get("targets", st.session_state.mvp_targets),
                )
                rows.append(
                    {
                        "Scenario": name,
                        "Mål uppfyllda": f"{assessment['passed_count']}/{assessment['total_count']}",
                        "Byggnader": values["building_count"],
                        "Bostäder/bäddar": values["dwellings"],
                        "Byggnadsarea (m²)": round(values["footprint_area_m2"]),
                        "Exploateringsgrad (%)": round(values["coverage_percent"], 2),
                        "Största obebyggda yta (ha)": round(
                            values["largest_unbuilt_area_m2"] / 10_000,
                            1,
                        ),
                        "Sammanhängande obebyggd andel (%)": assessment[
                            "contiguous_unbuilt_percent"
                        ],
                        "Utanför området": values["outside_count"],
                    }
                )
            comparison = pd.DataFrame(rows).set_index("Scenario")
            st.dataframe(
                comparison,
                column_config={
                        "Exploateringsgrad (%)": st.column_config.ProgressColumn(
                            "Exploateringsgrad (%)",
                            min_value=0,
                            max_value=100.0,
                        format="%.1f %%",
                    ),
                    "Största obebyggda yta (ha)": st.column_config.NumberColumn(format="%.1f ha"),
                    "Sammanhängande obebyggd andel (%)": st.column_config.ProgressColumn(
                        "Sammanhängande obebyggd andel (%)",
                        min_value=0,
                        max_value=100.0,
                        format="%.1f %%",
                    ),
                },
            )

            st.markdown("#### Öppna eller ta bort")
            selected_scenario = st.selectbox("Sparat scenario", list(scenarios), key="mvp_selected_scenario")
            scenario_actions = st.container(horizontal=True)
            if scenario_actions.button(
                "Öppna i redigeraren",
                type="primary",
                icon=":material/edit:",
            ):
                _open_scenario(selected_scenario)
                st.rerun()
            if scenario_actions.button(
                "Ta bort scenario",
                icon=":material/delete:",
            ):
                _delete_scenario(selected_scenario)
                st.rerun()

            with st.expander("Scenarioinformation", icon=":material/info:"):
                for name, scenario in scenarios.items():
                    values = scenario["metrics"]
                    st.markdown(
                        f"**{name}** · {values['building_count']} byggnader · "
                        f"{values['dwellings']} bostäder/bäddar · "
                        f"planområde {values['boundary_area_m2'] / 10_000:.1f} ha"
                    )

            st.divider()
            st.subheader("Dokumentera användartest T3")
            st.caption(
                "Jämför tre alternativ tillsammans med en relevant användare. Använd en anonym testkod – "
                "skriv inte namn eller andra personuppgifter. Svaren lagras bara i den här sessionen tills de exporteras."
            )
            scenario_count = len(scenarios)
            if scenario_count < 3:
                st.info(
                    f"Spara {3 - scenario_count} scenario till för att öppna testprotokollet "
                    f"({scenario_count} av 3 klara).",
                    icon=":material/pending_actions:",
                )
            else:
                next_test_number = len(st.session_state.mvp_user_tests) + 1
                with st.form("mvp_t3_user_test", border=True):
                    test_header = st.container(horizontal=True, vertical_alignment="bottom")
                    test_code = test_header.text_input(
                        "Anonym testkod",
                        value=f"T3-{next_test_number:02d}",
                        help="Exempelvis T3-01. Använd inte personens namn.",
                    )
                    role = test_header.selectbox(
                        "Perspektiv/roll",
                        ["Markägare", "Arkitekt", "Kommun", "Exploatör", "Lokal aktör", "Annan"],
                    )
                    task_completed = st.segmented_control(
                        "Kunde testpersonen skapa, analysera och jämföra alternativen?",
                        ["Ja, utan hjälp", "Ja, med hjälp", "Nej"],
                        default="Ja, utan hjälp",
                    )
                    feedback_score = st.segmented_control(
                        "Hur användbart var arbetsflödet? (1–5)",
                        [1, 2, 3, 4, 5],
                        default=3,
                    )
                    preferred_scenario = st.selectbox(
                        "Vilket scenario föredrog testpersonen?",
                        list(scenarios),
                    )
                    comparison_effect = st.segmented_control(
                        "Hur påverkade jämförelsen bedömningen?",
                        ["Ingen förändring", "Förtydligade valet", "Ändrade valet"],
                        default="Förtydligade valet",
                    )
                    unclear = st.text_area(
                        "Vad var svårt eller otydligt?",
                        placeholder="Skriv 'Inget' om uppgiften var tydlig.",
                    )
                    scenario_change = st.text_area(
                        "Vilken scenarioförändring ledde testet till?",
                        placeholder="Exempel: färre hus nära områdets västra gräns. Skriv 'Ingen' om inget ändrades.",
                    )
                    missing = st.text_area(
                        "Vilken funktion eller datakälla saknades mest?",
                        placeholder="Exempel: höjddata, vägkostnad eller naturvärden.",
                    )
                    save_test = st.form_submit_button(
                        "Registrera testrespons",
                        type="primary",
                        icon=":material/assignment_turned_in:",
                    )
                if save_test:
                    missing_fields = []
                    if not test_code.strip():
                        missing_fields.append("testkod")
                    if not unclear.strip():
                        missing_fields.append("vad som var svårt eller otydligt")
                    if not missing.strip():
                        missing_fields.append("saknad funktion eller datakälla")
                    if missing_fields:
                        st.error("Fyll i " + ", ".join(missing_fields) + ".")
                    elif any(
                        item["test_code"].casefold() == test_code.strip().casefold()
                        for item in st.session_state.mvp_user_tests
                    ):
                        st.error("Testkoden finns redan. Ange en unik anonym testkod.")
                    else:
                        record = create_test_record(
                            test_code=test_code,
                            role=role,
                            task_completed=task_completed,
                            feedback_score=feedback_score,
                            preferred_scenario=preferred_scenario,
                            comparison_effect=comparison_effect,
                            unclear=unclear,
                            scenario_change=scenario_change or "Ingen dokumenterad förändring",
                            missing=missing,
                            scenarios=scenarios,
                        )
                        st.session_state.mvp_user_tests.append(record)
                        st.toast(f"{record['test_code']} har registrerats", icon=":material/check_circle:")
                        st.rerun()

            test_records = st.session_state.mvp_user_tests
            if test_records:
                st.markdown("#### Registrerad återkoppling")
                test_rows = [
                    {
                        "Test": item["test_code"],
                        "Roll": item["role"],
                        "Genomförande": item["task_completed"],
                        "Betyg": item["feedback_score_1_5"],
                        "Föredraget scenario": item["preferred_scenario"],
                        "Beslutspåverkan": item["comparison_effect"],
                    }
                    for item in test_records
                ]
                st.dataframe(pd.DataFrame(test_rows), hide_index=True)
                st.download_button(
                    "Exportera testprotokoll som JSON",
                    data=json.dumps(test_records, ensure_ascii=False, indent=2),
                    file_name="scenarioverkstad_t3_anvandartest.json",
                    mime="application/json",
                    icon=":material/download:",
                )

    with st.expander("MVP-status och begränsningar", icon=":material/checklist:"):
        test_status = (
            f"T3 – {len(st.session_state.mvp_user_tests)} dokumenterad(e) testrespons(er)"
            if st.session_state.mvp_user_tests
            else "T3 – testprotokoll redo, första responsen återstår"
        )
        st.markdown(
            "- **MVP definierad:** ja\n"
            f"- **Testcykel:** {test_status}\n"
            "- **Planområde:** preliminärt, inte verifierad plangeometri\n"
            "- **Byggnader:** scenariogeometrier, inte projekterade byggnader\n"
            "- **Natur:** obebyggd yta används som proxy tills naturmodellen är verifierad\n"
            "- **Lagring:** webbläsarsession och GeoJSON-export; ingen permanent databas"
        )
