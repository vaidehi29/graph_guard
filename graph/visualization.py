"""
COMPONENT : Visualization
PURPOSE   : Compute deterministic graph layouts and render a NetworkX graph
            as an interactive Plotly figure.
INPUTS    : An undirected networkx.Graph; a layout name or precomputed node
            positions.
OUTPUTS   : Position mappings and plotly.graph_objects.Figure objects. The
            input graph is never modified.
DEPENDS ON: networkx, plotly, config.
WHY       : Users need to see the graph they are analysing. Days 10-13 will
            add category colours, deleted-edge highlighting, and path overlays
            on top of these positions.
"""

from __future__ import annotations

from collections.abc import Collection, Hashable, Mapping

import networkx as nx
import plotly.graph_objects as go

import config

Position = tuple[float, float]

SPRING = "Spring"
CIRCULAR = "Circular"
SHELL = "Shell"
GRID_LAYOUT = "Grid"
LAYOUTS: tuple[str, ...] = (SPRING, CIRCULAR, SHELL, GRID_LAYOUT)

# DECISION: a fixed layout seed so the same graph is drawn the same way on
# every Streamlit rerun. This is a drawing seed only; it is unrelated to the
# graph, demand-pair, and edge-deletion seeds.
LAYOUT_SEED: int = 0


def has_grid_coordinates(G: nx.Graph) -> bool:
    """True if every node carries a ``coord = (row, col)`` attribute (grid graphs)."""
    return G.number_of_nodes() > 0 and all("coord" in d for _, d in G.nodes(data=True))


def available_layouts(G: nx.Graph) -> tuple[str, ...]:
    """Layouts that make sense for ``G``; the grid layout needs grid coordinates."""
    if has_grid_coordinates(G):
        return LAYOUTS
    return tuple(name for name in LAYOUTS if name != GRID_LAYOUT)


def bfs_shells(G: nx.Graph) -> list[list[Hashable]]:
    """Group vertices into rings by hop distance from the lowest-labelled vertex.

    DECISION: NetworkX's default shell layout puts every vertex on one circle,
    which is identical to the circular layout. Rings by BFS distance from the
    first vertex make the shell view show graph distance instead. Vertices
    that cannot be reached (other components) form the outermost ring.
    """
    if G.number_of_nodes() == 0:
        return []
    root = min(G.nodes)
    dist = nx.single_source_shortest_path_length(G, root)
    depth = max(dist.values())
    shells: list[list[Hashable]] = [[] for _ in range(depth + 1)]
    for node, d in dist.items():
        shells[d].append(node)
    unreachable = [n for n in G.nodes if n not in dist]
    if unreachable:
        shells.append(unreachable)
    return [sorted(s) for s in shells]


def compute_layout(G: nx.Graph, layout: str = SPRING) -> dict[Hashable, Position]:
    """Return deterministic 2-D positions for every node of ``G``.

    Args:
        G: Graph to lay out. Read only.
        layout: One of :data:`LAYOUTS`.

    Raises:
        ValueError: for an unknown layout, or the grid layout on a graph
            without grid coordinates.
    """
    if layout not in LAYOUTS:
        raise ValueError(f"Unknown layout {layout!r}; choose one of {LAYOUTS}.")
    if G.number_of_nodes() == 0:
        return {}

    if layout == SPRING:
        raw = nx.spring_layout(G, seed=LAYOUT_SEED)
    elif layout == CIRCULAR:
        raw = nx.circular_layout(G)
    elif layout == SHELL:
        raw = nx.shell_layout(G, nlist=bfs_shells(G))
    else:
        if not has_grid_coordinates(G):
            raise ValueError("The grid layout is only available for grid graphs.")
        # Row 0 at the top, matching the row-major vertex labels.
        raw = {n: (d["coord"][1], -d["coord"][0]) for n, d in G.nodes(data=True)}
    return {node: (float(x), float(y)) for node, (x, y) in raw.items()}


def make_graph_figure(
    G: nx.Graph,
    pos: Mapping[Hashable, Position] | None = None,
    title: str | None = None,
    show_labels: bool | None = None,
    highlight_nodes: Collection[Hashable] = (),
    highlight_name: str = "highlighted",
) -> go.Figure:
    """Build a Plotly figure showing the nodes and edges of ``G``.

    Args:
        G: Undirected graph to draw. Read only.
        pos: Optional node -> (x, y) mapping. Computed with the spring layout
            when omitted.
        title: Optional figure title.
        show_labels: Draw vertex ids on the vertices. Defaults to True only
            when the graph has at most ``config.MAX_LABELLED_NODES`` vertices.
            Hovering always shows the vertex id and degree.
        highlight_nodes: Vertices to emphasise. They are drawn as larger
            diamonds in a different colour, so the highlight does not rely on
            colour alone, and a legend entry named ``highlight_name`` appears.
        highlight_name: Legend text for the highlighted vertices.

    Raises:
        ValueError: if ``pos`` is given but lacks a position for some node,
            or ``highlight_nodes`` contains a vertex not in ``G``.
    """
    unknown = [n for n in highlight_nodes if n not in G]
    if unknown:
        raise ValueError(f"Cannot highlight vertices not in the graph: {unknown[:10]}")
    if pos is None:
        pos = compute_layout(G)
    missing = [node for node in G.nodes if node not in pos]
    if missing:
        raise ValueError(f"No position supplied for node(s): {missing[:10]}")
    if show_labels is None:
        show_labels = G.number_of_nodes() <= config.MAX_LABELLED_NODES

    # Edges are drawn as one trace; None breaks the line between segments.
    edge_x: list[float | None] = []
    edge_y: list[float | None] = []
    for u, v in G.edges:
        (x0, y0), (x1, y1) = pos[u], pos[v]
        edge_x += [x0, x1, None]
        edge_y += [y0, y1, None]

    highlighted = set(highlight_nodes)
    nodes = [n for n in G.nodes if n not in highlighted]
    # Thinner edges keep dense graphs readable.
    edge_width = 1.5 if G.number_of_edges() <= 300 else 0.5

    edge_trace = go.Scatter(
        x=edge_x,
        y=edge_y,
        mode="lines",
        line={"width": edge_width, "color": "#888"},
        hoverinfo="none",
        name="edges",
    )
    node_trace = go.Scatter(
        x=[pos[n][0] for n in nodes],
        y=[pos[n][1] for n in nodes],
        mode="markers+text" if show_labels else "markers",
        text=[str(n) for n in nodes],
        textposition="middle center",
        marker={
            "size": 24 if show_labels else 9,
            "color": "#cfe2ff",
            "line": {"width": 1, "color": "#336"},
        },
        hovertext=[f"vertex {n} — degree {G.degree[n]}" for n in nodes],
        hoverinfo="text",
        name="vertices",
    )

    traces = [edge_trace, node_trace]
    if highlighted:
        marked = [n for n in G.nodes if n in highlighted]
        traces.append(
            go.Scatter(
                x=[pos[n][0] for n in marked],
                y=[pos[n][1] for n in marked],
                mode="markers+text" if show_labels else "markers",
                text=[str(n) for n in marked],
                textposition="middle center",
                textfont={"color": "white"},
                marker={
                    "size": 30 if show_labels else 13,
                    "symbol": "diamond",
                    "color": "#1f4e9c",
                    "line": {"width": 1, "color": "#0b2350"},
                },
                hovertext=[f"vertex {n} — degree {G.degree[n]} ({highlight_name})" for n in marked],
                hoverinfo="text",
                name=highlight_name,
            )
        )

    fig = go.Figure(data=traces)
    fig.update_layout(
        title=title,
        showlegend=bool(highlighted),
        legend={"orientation": "h", "y": -0.02},
        margin={"l": 10, "r": 10, "t": 40 if title else 10, "b": 10},
        xaxis={"visible": False},
        yaxis={"visible": False, "scaleanchor": "x"},
        plot_bgcolor="white",
        height=520,
    )
    return fig
