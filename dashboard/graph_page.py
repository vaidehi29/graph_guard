"""
COMPONENT : Dashboard — Graph Generation page
PURPOSE   : Streamlit UI for generating and inspecting a graph.
INPUTS    : Streamlit session state (none used yet).
OUTPUTS   : Rendered Streamlit widgets.
DEPENDS ON: streamlit, networkx, plotly, graph.visualization,
            graph.graph_properties.
WHY       : First step of the GraphGuard workflow. Generators exist
            (graph/generators.py); their controls arrive on Day 4. Until then
            the page shows a hand-built preview graph with its properties
            panel.
"""

from __future__ import annotations

import networkx as nx
import plotly.graph_objects as go
import streamlit as st

from graph.graph_properties import GraphProperties, compute_graph_properties
from graph.visualization import make_graph_figure


def build_preview_graph() -> nx.Graph:
    """Return the hand-built 'diamond' used as a rendering check.

    DECISION: this is a fixed test fixture (reference graph C in the plan),
    not a fifth graph family. Two equal-length routes join 0 and 3.
    """
    G = nx.Graph()
    G.add_edges_from([(0, 1), (0, 2), (1, 3), (2, 3)])
    return G


def format_optional(value: float | int | None, digits: int = 3) -> str:
    """Format a possibly-undefined metric; None is shown as 'N/A'."""
    if value is None:
        return "N/A"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def render_graph_properties(props: GraphProperties) -> None:
    """Show the properties panel for a graph."""
    st.subheader("Graph properties")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Vertices", props.num_nodes)
    c2.metric("Edges", props.num_edges)
    c3.metric("Density", format_optional(props.density))
    c4.metric("Average degree", format_optional(props.average_degree))

    c5, c6, c7, c8 = st.columns(4)
    c5.metric("Min degree", format_optional(props.min_degree))
    c6.metric("Max degree", format_optional(props.max_degree))
    c7.metric("Components", props.num_components)
    c8.metric("Connected", "Yes" if props.is_connected else "No")

    st.caption(
        "Density = 2|E| / (n(n−1)), defined for n ≥ 2. "
        "Average degree = 2|E| / n. N/A means the value is undefined for this graph."
    )

    if not props.is_connected and props.num_nodes > 0:
        st.warning(
            f"This graph has {props.num_components} connected components "
            f"(sizes: {', '.join(map(str, props.component_sizes))}). "
            "Vertices in different components have no shortest path between them."
        )

    if props.degree_distribution:
        fig = go.Figure(
            go.Bar(
                x=list(props.degree_distribution.keys()),
                y=list(props.degree_distribution.values()),
                hovertemplate="degree %{x}: %{y} vertices<extra></extra>",
            )
        )
        fig.update_layout(
            title="Degree distribution",
            xaxis_title="Degree",
            yaxis_title="Number of vertices",
            xaxis={"dtick": 1},
            height=300,
            margin={"l": 10, "r": 10, "t": 40, "b": 10},
        )
        st.plotly_chart(fig, width="stretch")


def render() -> None:
    """Draw the Graph Generation section."""
    st.header("Graph Generation")
    st.info(
        "Generator controls for Erdős–Rényi, random regular, grid, and complete "
        "graphs arrive on Day 4. Below is a fixed, hand-built preview graph."
    )
    G = build_preview_graph()
    st.plotly_chart(
        make_graph_figure(G, title="Preview: hand-built diamond graph"),
        width="stretch",
    )
    render_graph_properties(compute_graph_properties(G))
