"""
COMPONENT : Tests — Visualization
PURPOSE   : Check layouts (spring, circular, shell, grid), label hiding, and
            that drawing never changes the graph (Day 4).
INPUTS    : graph.visualization, graph.generators.
OUTPUTS   : pytest results.
DEPENDS ON: pytest, networkx, config.
WHY       : README Day 4 acceptance checks.
"""

from __future__ import annotations

import networkx as nx
import pytest

import config
from graph.generators import generate_complete, generate_erdos_renyi, generate_grid
from graph.visualization import (
    CIRCULAR,
    GRID_LAYOUT,
    LAYOUTS,
    SHELL,
    SPRING,
    available_layouts,
    bfs_shells,
    compute_layout,
    make_graph_figure,
)


@pytest.mark.parametrize("layout", [SPRING, CIRCULAR, SHELL])
def test_general_layouts_position_every_node_deterministically(layout: str) -> None:
    G = generate_erdos_renyi(30, 0.2, seed=1).graph
    pos = compute_layout(G, layout)
    assert set(pos) == set(G.nodes)
    assert pos == compute_layout(G, layout)


def test_grid_layout_uses_coordinates() -> None:
    G = generate_grid(2, 3).graph
    pos = compute_layout(G, GRID_LAYOUT)
    # Vertex r*cols + c sits at x = c, y = -r (row 0 on top).
    assert pos[0] == (0.0, 0.0)
    assert pos[2] == (2.0, 0.0)
    assert pos[3] == (0.0, -1.0)
    assert pos[5] == (2.0, -1.0)


def test_grid_layout_rejected_for_non_grid() -> None:
    with pytest.raises(ValueError, match="only available for grid"):
        compute_layout(nx.path_graph(3), GRID_LAYOUT)


def test_unknown_layout_rejected() -> None:
    with pytest.raises(ValueError, match="Unknown layout"):
        compute_layout(nx.path_graph(3), "Hexagonal")


def test_available_layouts() -> None:
    assert available_layouts(generate_grid(3, 3).graph) == LAYOUTS
    assert GRID_LAYOUT not in available_layouts(generate_complete(5).graph)
    assert GRID_LAYOUT not in available_layouts(nx.Graph())


def test_empty_graph_layouts() -> None:
    for layout in (SPRING, CIRCULAR, SHELL):
        assert compute_layout(nx.Graph(), layout) == {}


def test_bfs_shells_by_distance_from_lowest_vertex() -> None:
    # Path 0-1-2-3 plus isolated 9: rings {0}, {1}, {2}, {3}, then unreachable {9}.
    G = nx.path_graph(4)
    G.add_node(9)
    assert bfs_shells(G) == [[0], [1], [2], [3], [9]]


def test_bfs_shells_cover_each_vertex_once() -> None:
    G = generate_erdos_renyi(40, 0.05, seed=3).graph
    flat = [v for shell in bfs_shells(G) for v in shell]
    assert sorted(flat) == sorted(G.nodes)


def test_labels_shown_for_small_graphs() -> None:
    fig = make_graph_figure(generate_complete(5).graph)
    assert fig.data[1].mode == "markers+text"


def test_labels_hidden_above_threshold_but_hover_kept() -> None:
    n = config.MAX_LABELLED_NODES + 1
    G = generate_erdos_renyi(n, 0.05, seed=1).graph
    node_trace = make_graph_figure(G).data[1]
    assert node_trace.mode == "markers"
    assert len(node_trace.hovertext) == n


def test_label_override() -> None:
    G = generate_complete(4).graph
    assert make_graph_figure(G, show_labels=False).data[1].mode == "markers"


@pytest.mark.parametrize("layout", LAYOUTS)
def test_drawing_does_not_mutate_grid_graph(layout: str) -> None:
    G = generate_grid(3, 4).graph
    before = (list(G.nodes(data=True)), sorted(G.edges))
    make_graph_figure(G, compute_layout(G, layout))
    assert (list(G.nodes(data=True)), sorted(G.edges)) == before


# ---------------------------------------------------------------------------
# Highlighting (Day 6)
# ---------------------------------------------------------------------------
def test_highlighted_vertices_drawn_as_separate_diamond_trace() -> None:
    G = generate_complete(6).graph
    fig = make_graph_figure(G, highlight_nodes={1, 4}, highlight_name="pair endpoint")
    edge_trace, plain, marked = fig.data
    assert sorted(plain.text) == ["0", "2", "3", "5"]
    assert sorted(marked.text) == ["1", "4"]
    assert marked.marker.symbol == "diamond"  # shape cue, not colour alone
    assert marked.name == "pair endpoint"
    assert fig.layout.showlegend


def test_no_highlight_means_no_extra_trace_or_legend() -> None:
    fig = make_graph_figure(generate_complete(4).graph)
    assert len(fig.data) == 2
    assert not fig.layout.showlegend


def test_highlighting_unknown_vertex_rejected() -> None:
    with pytest.raises(ValueError, match="not in the graph"):
        make_graph_figure(generate_complete(3).graph, highlight_nodes={7})
