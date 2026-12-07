"""
COMPONENT : Dashboard — Graph Generation page
PURPOSE   : Streamlit UI for generating and inspecting a graph.
INPUTS    : Streamlit session state (none used yet).
OUTPUTS   : Rendered Streamlit widgets.
DEPENDS ON: streamlit, networkx, graph.visualization.
WHY       : First step of the GraphGuard workflow. On Day 1 it only shows a
            hand-built preview graph to prove rendering works; generator
            controls arrive on Days 2-4.
"""

from __future__ import annotations

import networkx as nx
import streamlit as st

from graph.visualization import make_graph_figure


def build_preview_graph() -> nx.Graph:
    """Return the hand-built 'diamond' used as a rendering check.

    DECISION: this is a fixed test fixture (reference graph C in the plan),
    not a fifth graph family. Two equal-length routes join 0 and 3.
    """
    G = nx.Graph()
    G.add_edges_from([(0, 1), (0, 2), (1, 3), (2, 3)])
    return G


def render() -> None:
    """Draw the Graph Generation section."""
    st.header("Graph Generation")
    st.info(
        "Generators for Erdős–Rényi, random regular, grid, and complete graphs "
        "are planned for Days 2–4. Below is a fixed, hand-built preview graph "
        "used only to confirm that graph rendering works."
    )
    G = build_preview_graph()
    st.plotly_chart(
        make_graph_figure(G, title="Preview: hand-built diamond graph"),
        width="stretch",
    )
    st.caption(f"{G.number_of_nodes()} nodes, {G.number_of_edges()} edges.")
