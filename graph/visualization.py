"""
COMPONENT : Visualization
PURPOSE   : Render a NetworkX graph as an interactive Plotly figure.
INPUTS    : An undirected networkx.Graph; optional precomputed node positions.
OUTPUTS   : A plotly.graph_objects.Figure. The input graph is never modified.
DEPENDS ON: networkx, plotly.
WHY       : The Day 1 skeleton must be able to display a small graph. Day 4
            extends this module with layout selection and stable positions;
            Days 10-13 add category colours and deleted-edge highlighting.
"""

from __future__ import annotations

from collections.abc import Hashable, Mapping

import networkx as nx
import plotly.graph_objects as go

Position = tuple[float, float]

# DECISION: a fixed layout seed so the same graph is drawn the same way on
# every Streamlit rerun. This is a drawing seed only; it is unrelated to the
# graph, demand-pair, and edge-deletion seeds.
LAYOUT_SEED: int = 0


def compute_layout(G: nx.Graph) -> dict[Hashable, Position]:
    """Return deterministic 2-D positions for every node of ``G``."""
    if G.number_of_nodes() == 0:
        return {}
    raw = nx.spring_layout(G, seed=LAYOUT_SEED)
    return {node: (float(x), float(y)) for node, (x, y) in raw.items()}


def make_graph_figure(
    G: nx.Graph,
    pos: Mapping[Hashable, Position] | None = None,
    title: str | None = None,
) -> go.Figure:
    """Build a Plotly figure showing the nodes and edges of ``G``.

    Args:
        G: Undirected graph to draw. Read only.
        pos: Optional node -> (x, y) mapping. Computed with
            :func:`compute_layout` when omitted.
        title: Optional figure title.

    Raises:
        ValueError: if ``pos`` is given but lacks a position for some node.
    """
    if pos is None:
        pos = compute_layout(G)
    missing = [node for node in G.nodes if node not in pos]
    if missing:
        raise ValueError(f"No position supplied for node(s): {missing[:10]}")

    # Edges are drawn as one trace; None breaks the line between segments.
    edge_x: list[float | None] = []
    edge_y: list[float | None] = []
    for u, v in G.edges:
        (x0, y0), (x1, y1) = pos[u], pos[v]
        edge_x += [x0, x1, None]
        edge_y += [y0, y1, None]

    nodes = list(G.nodes)
    node_x = [pos[n][0] for n in nodes]
    node_y = [pos[n][1] for n in nodes]

    edge_trace = go.Scatter(
        x=edge_x,
        y=edge_y,
        mode="lines",
        line={"width": 1.5, "color": "#888"},
        hoverinfo="none",
        name="edges",
    )
    node_trace = go.Scatter(
        x=node_x,
        y=node_y,
        mode="markers+text",
        text=[str(n) for n in nodes],
        textposition="middle center",
        marker={"size": 24, "color": "#cfe2ff", "line": {"width": 1, "color": "#336"}},
        hovertext=[f"node {n} — degree {G.degree[n]}" for n in nodes],
        hoverinfo="text",
        name="nodes",
    )

    fig = go.Figure(data=[edge_trace, node_trace])
    fig.update_layout(
        title=title,
        showlegend=False,
        margin={"l": 10, "r": 10, "t": 40 if title else 10, "b": 10},
        xaxis={"visible": False},
        yaxis={"visible": False, "scaleanchor": "x"},
        plot_bgcolor="white",
        height=450,
    )
    return fig
