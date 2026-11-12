from __future__ import annotations

from collections.abc import Iterable
import math
from typing import Any

from salen_app.catalog import CONCEPT_NODES, PLACES, place_by_id


NODE_COLORS = {
    "Plats": "#1F6B5C",
    "Mobilitet": "#5877A6",
    "Geografi": "#5C7C71",
    "Aktör": "#B47724",
    "Målgrupp": "#8A5C9C",
    "Systemutmaning": "#B93D32",
    "Tredje plats": "#C66426",
    "Byggnad": "#356B91",
    "Boendeområde": "#744699",
    "Service": "#DA9126",
    "GIS-lager": "#3F7D61",
    "Kartobjekt": "#D94F55",
    "Befolkning": "#F08A37",
}


RELATION_LABELS = {
    "Geografiska kopplingar": "kopplar till",
    "Mobilitet": "nås via",
    "Aktörer": "rådighet/samverkan",
    "Målgrupper": "berör",
    "Systemutmaningar": "möter",
    "Tredje platser": "har kandidater",
    "Bebyggelse och boende": "har struktur",
    "Service": "har service",
    "Natur och landskap": "berörs av",
    "Egna kartobjekt": "har ritats som",
}


def node_size_for_count(count: int) -> int:
    """Scale counts visibly without letting large OSM totals dominate the graph."""
    return min(40, 16 + round(math.log2(max(1, int(count)) + 1) * 3))


def network_for_place(
    place_id: str,
    relation_types: Iterable[str],
    data_context: dict[str, Any] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    place = place_by_id(place_id)
    place_ids = {item["id"] for item in PLACES}
    selected_relations = set(relation_types)
    nodes: dict[str, dict[str, Any]] = {
        place_id: {
            "id": place_id,
            "label": place["name"],
            "kind": "Plats",
            "title": place["summary"],
            "size": 30,
            "source": "Appens platskatalog",
            "status": "Arbetshypotes – behöver verifieras",
        }
    }
    edges: list[dict[str, Any]] = []

    def add_node(
        node_id: str,
        label: str,
        kind: str,
        title: str = "",
        size: int = 19,
        source: str = "Appens platskatalog",
        status: str = "Arbetshypotes – behöver verifieras",
    ) -> None:
        nodes.setdefault(
            node_id,
            {
                "id": node_id,
                "label": label,
                "kind": kind,
                "title": title,
                "size": size,
                "source": source,
                "status": status,
            },
        )

    def add_edge(
        target_id: str,
        relation: str,
        explanation: str = "",
        data_source: str = "Appens platskatalog",
        status: str = "Arbetshypotes – behöver verifieras",
    ) -> None:
        edges.append(
            {
                "source": place_id,
                "target": target_id,
                "label": RELATION_LABELS[relation],
                "relation": relation,
                "explanation": explanation or RELATION_LABELS[relation],
                "data_source": data_source,
                "status": status,
            }
        )

    if "Geografiska kopplingar" in selected_relations or "Mobilitet" in selected_relations:
        place_lookup = {item["id"]: item for item in PLACES}
        for target_id in place.get("connections", []):
            if target_id in place_ids and "Geografiska kopplingar" in selected_relations:
                target = place_lookup[target_id]
                add_node(target_id, target["name"], "Plats", target["summary"])
                add_edge(target_id, "Geografiska kopplingar")
            elif target_id in CONCEPT_NODES:
                node = CONCEPT_NODES[target_id]
                relation = "Mobilitet" if node["kind"] == "Mobilitet" else "Geografiska kopplingar"
                if relation not in selected_relations:
                    continue
                add_node(target_id, node["name"], node["kind"])
                add_edge(target_id, relation)

    if "Aktörer" in selected_relations:
        for actor in place["actors"]:
            node_id = f"actor:{actor}"
            add_node(node_id, actor, "Aktör")
            add_edge(node_id, "Aktörer")

    if "Målgrupper" in selected_relations:
        for group in place["groups"]:
            node_id = f"group:{group}"
            add_node(node_id, group, "Målgrupp")
            add_edge(node_id, "Målgrupper")

    if "Systemutmaningar" in selected_relations:
        challenge_names = {
            "bilberoende": "Minska bilberoendet",
            "aret_runt": "Vardagsliv året runt",
            "inkludering": "Inkluderande omställning",
        }
        for challenge in place["challenges"]:
            node_id = f"challenge:{challenge}"
            add_node(node_id, challenge_names[challenge], "Systemutmaning")
            add_edge(node_id, "Systemutmaningar")

    context = data_context or {}
    population = context.get("population", {})
    if "Bebyggelse och boende" in selected_relations and population.get("available"):
        count = round(population["total"])
        status = "Modellerad befolkning; tillgänglig rastertäckning, inte besöksbeläggning"
        add_node("population:worldpop", f"Befolkning 2026 · cirka {count:,}".replace(",", " "),
                 "Befolkning", status, source="WorldPop R2025A/v1", status=status)
        add_edge("population:worldpop", "Bebyggelse och boende", "Summa av originalrutor inom arbetsområdet.",
                 "WorldPop R2025A/v1", status)
    transit = context.get("transit", {})
    if "Mobilitet" in selected_relations and transit.get("available"):
        count = transit["active_stops"]
        status = f"Tidtabellsunderlag {transit['period']}; Dalatrafik, inte realtid"
        add_node("transit:dalatrafik", f"Hållplatslägen med avgångar · {count}", "Mobilitet", status,
                 size=node_size_for_count(count), source="Trafiklab GTFS Regional", status=status)
        add_edge("transit:dalatrafik", "Mobilitet", "Antal hållplatslägen med avgångar inom arbetsområdet.",
                 "Trafiklab GTFS Regional", status)
    for item in context.get("third_places", []) if "Tredje platser" in selected_relations else []:
        node_id = f"third-place:{item['category']}"
        add_node(
            node_id,
            f"{item['category']} · {item['count']}",
            "Tredje plats",
            f"{item['count']} OSM-objekt inom arbetsområdet.",
            size=node_size_for_count(item["count"]),
            source="OpenStreetMap via Overpass",
            status="Datadriven kandidat – behöver lokal verifiering",
        )
        add_edge(
            node_id,
            "Tredje platser",
            f"{item['count']} möjliga tredje platser i kategorin.",
            "OpenStreetMap via Overpass",
            "Datadriven kandidat – behöver lokal verifiering",
        )

    for item in context.get("buildings", []) if "Bebyggelse och boende" in selected_relations else []:
        node_id = f"building:{item['category']}"
        add_node(
            node_id,
            f"{item['category']} · {item['count']}",
            "Byggnad",
            f"{item['count']} byggnader med denna OSM-klassning.",
            size=node_size_for_count(item["count"]),
            source="OpenStreetMap via Overpass",
            status="Indikativ byggnadstyp – behöver verifieras",
        )
        add_edge(
            node_id,
            "Bebyggelse och boende",
            f"{item['count']} byggnadscentroider inom arbetsområdet.",
            "OpenStreetMap via Overpass",
            "Indikativ klassning – inte faktisk boendeform",
        )

    if "Bebyggelse och boende" in selected_relations and context.get("holiday_homes"):
        item = context["holiday_homes"]
        node_id = "holiday-home-areas:scb"
        add_node(
            node_id,
            f"Fritidshusområden · {item['count']}",
            "Boendeområde",
            f"{item['count']} områden, sammanlagt {item['area_ha']} hektar i WFS-utsnittet.",
            size=node_size_for_count(item["count"]),
            source="SCB Fritidshusområden 2020",
            status="Verifierad myndighetskälla – referensår 2020",
        )
        add_edge(
            node_id,
            "Bebyggelse och boende",
            "Statistiska koncentrationer med minst 50 fritidshus.",
            "SCB Fritidshusområden 2020",
            "Verifierad myndighetskälla – äldre referensår",
        )

    if "Service" in selected_relations and context.get("package_service"):
        item = context["package_service"]
        node_id = "service:package"
        add_node(
            node_id,
            f"Paketservice · {item['count']}",
            "Service",
            f"{item['count']} paketservicenoder inom arbetsområdet.",
            size=node_size_for_count(item["count"]),
            source="Servicepunkter 2026 Dalarna",
            status="Datakälla – nod och innehåll behöver verifieras",
        )
        add_edge(
            node_id,
            "Service",
            "Möjliga vardagsnoder och målpunkter.",
            "Servicepunkter 2026 Dalarna",
            "Datadrivet samband – behöver verifieras",
        )

    for item in context.get("gis_layers", []) if "Natur och landskap" in selected_relations else []:
        if item["id"] in {"landskapstyp", "landskapskaraktar"}:
            for index, name in enumerate(item.get("names", [])):
                node_id = f"gis:{item['id']}:{index}"
                kind_label = "Landskapstyp" if item["id"] == "landskapstyp" else "Landskapskaraktär"
                add_node(
                    node_id,
                    str(name),
                    "GIS-lager",
                    f"{kind_label} som helt eller delvis överlappar arbetsområdet.",
                    size=node_size_for_count(1),
                    source=item.get("source", "Publikt GIS-underlag"),
                    status="Datadrivet geografiskt överlapp",
                )
                add_edge(
                    node_id,
                    "Natur och landskap",
                    f"Överlappande {kind_label.lower()} inom arbetsområdet.",
                    item.get("source", "Publikt GIS-underlag"),
                    "Beräknat överlapp – aktualitet ska kontrolleras",
                )
            continue

        node_id = f"gis:{item['id']}"
        unit = "område" if int(item["count"]) == 1 else "områden"
        add_node(
            node_id,
            f"{item['label']} · {item['count']} {unit}",
            "GIS-lager",
            f"{item['count']} unika geografiska objekt som helt eller delvis överlappar arbetsområdet.",
            size=node_size_for_count(item["count"]),
            source=item.get("source", "Publikt GIS-underlag"),
            status="Datadrivet geografiskt överlapp",
        )
        add_edge(
            node_id,
            "Natur och landskap",
            "Geometriskt överlapp med valt arbetsområde.",
            item.get("source", "Publikt GIS-underlag"),
            "Beräknat överlapp – aktualitet ska kontrolleras",
        )

    if "Natur och landskap" in selected_relations and context.get("boreal_statistics"):
        item = context["boreal_statistics"]
        node_id = "gis:skoglig-vardekarna"
        median_label = str(item["median"]).replace(".", ",")
        mean_label = str(item["mean"]).replace(".", ",")
        add_node(
            node_id,
            f"Skoglig värdekärna · medel {mean_label} %",
            "GIS-lager",
            f"Täthet inom arbetsområdet: lägsta {item['minimum']} %, högsta "
            f"{item['maximum']} %, median {median_label} % och medel {mean_label} %.",
            size=23,
            source="Naturvårdsverkets landskapsanalys av skogliga värdekärnor",
            status="Rasterstatistik beräknad inom valt arbetsområde",
        )
        add_edge(
            node_id,
            "Natur och landskap",
            "Täthet av skogliga värdekärnor inom arbetsområdet.",
            "Naturvårdsverkets landskapsanalys av skogliga värdekärnor",
            "Beräknad rasterstatistik – aktualitet ska kontrolleras",
        )

    for item in context.get("drawn_objects", []) if "Egna kartobjekt" in selected_relations else []:
        node_id = f"drawing:{item['id']}"
        add_node(
            node_id,
            item["label"],
            "Kartobjekt",
            item.get("description", "Användarritat objekt i Projektverkstad."),
            source="Projektverkstadens session",
            status=item.get("status", "Arbetshypotes"),
        )
        add_edge(
            node_id,
            "Egna kartobjekt",
            item.get("geometry_label", "Geografiskt objekt"),
            "Projektverkstadens session",
            item.get("status", "Arbetshypotes"),
        )

    return list(nodes.values()), edges


def pyvis_html(nodes: list[dict[str, Any]], edges: list[dict[str, Any]]) -> str | None:
    try:
        from pyvis.network import Network
    except ImportError:
        return None

    network = Network(
        height="520px",
        width="100%",
        bgcolor="#FCFCF8",
        font_color="#18332D",
        directed=False,
        cdn_resources="remote",
    )
    for node in nodes:
        tooltip = (
            f"{node['label']}\n\n"
            f"{node.get('title') or node['kind']}\n\n"
            f"Källa: {node.get('source', 'Ej angiven')}\n"
            f"Status: {node.get('status', 'Ej angiven')}"
        )
        network.add_node(
            node["id"],
            label=node["label"],
            title=tooltip,
            color=NODE_COLORS.get(node["kind"], "#64748B"),
            size=node.get("size", 19),
            shape="dot",
        )
    for edge in edges:
        edge_tooltip = (
            f"{edge['relation']}\n\n"
            f"{edge.get('explanation', '')}\n\n"
            f"Källa: {edge.get('data_source', 'Ej angiven')}\n"
            f"Status: {edge.get('status', 'Ej angiven')}"
        )
        network.add_edge(
            edge["source"],
            edge["target"],
            title=edge_tooltip,
            label=edge["label"],
            color="#8AA399",
        )
    network.set_options(
        """
        {
          "nodes": {"font": {"size": 15, "face": "Arial"}, "borderWidth": 1},
          "edges": {"font": {"size": 10, "align": "middle"}, "smooth": {"type": "continuous"}},
          "interaction": {"hover": true, "navigationButtons": true, "keyboard": true},
          "physics": {"barnesHut": {"gravitationalConstant": -4200, "springLength": 145}, "stabilization": {"iterations": 180}}
        }
        """
    )
    html = network.generate_html(notebook=False)
    tooltip_style = """
    <style>
      div.vis-tooltip {
        max-width: 430px !important;
        white-space: pre-line !important;
        overflow-wrap: anywhere;
        padding: 12px 14px !important;
        border: 1px solid #A9B8B3 !important;
        border-radius: 8px !important;
        background: rgba(255, 255, 252, 0.98) !important;
        color: #18332D !important;
        font: 14px/1.4 Arial, sans-serif !important;
        box-shadow: 0 4px 14px rgba(24, 51, 45, 0.16) !important;
      }
    </style>
    """
    return html.replace("</head>", f"{tooltip_style}</head>")


def mermaid_definition(nodes: list[dict[str, Any]], edges: list[dict[str, Any]]) -> str:
    safe_ids = {node["id"]: f"N{index}" for index, node in enumerate(nodes)}
    lines = ["graph LR"]
    for node in nodes:
        label = str(node["label"]).replace('"', "'")
        lines.append(f'  {safe_ids[node["id"]]}["{label}"]')
    for edge in edges:
        relation = str(edge["label"]).replace('"', "'")
        lines.append(f'  {safe_ids[edge["source"]]} -- "{relation}" --> {safe_ids[edge["target"]]}')
    return "\n".join(lines)
