from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from salen_app.catalog import CONCEPT_NODES, PLACES, place_by_id


NODE_COLORS = {
    "Plats": "#1F6B5C",
    "Mobilitet": "#5877A6",
    "Geografi": "#5C7C71",
    "Aktör": "#B47724",
    "Målgrupp": "#8A5C9C",
    "Systemutmaning": "#B93D32",
}


RELATION_LABELS = {
    "Geografiska kopplingar": "kopplar till",
    "Mobilitet": "nås via",
    "Aktörer": "rådighet/samverkan",
    "Målgrupper": "berör",
    "Systemutmaningar": "möter",
}


def network_for_place(place_id: str, relation_types: Iterable[str]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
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
        }
    }
    edges: list[dict[str, Any]] = []

    def add_node(node_id: str, label: str, kind: str, title: str = "", size: int = 19) -> None:
        nodes.setdefault(
            node_id,
            {"id": node_id, "label": label, "kind": kind, "title": title, "size": size},
        )

    def add_edge(target_id: str, relation: str) -> None:
        edges.append(
            {
                "source": place_id,
                "target": target_id,
                "label": RELATION_LABELS[relation],
                "relation": relation,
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
        network.add_node(
            node["id"],
            label=node["label"],
            title=node.get("title") or node["kind"],
            color=NODE_COLORS.get(node["kind"], "#64748B"),
            size=node.get("size", 19),
            shape="dot",
        )
    for edge in edges:
        network.add_edge(
            edge["source"],
            edge["target"],
            title=edge["relation"],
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
    return network.generate_html(notebook=False)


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

