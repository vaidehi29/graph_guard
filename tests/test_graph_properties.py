"""
COMPONENT : Tests — Graph properties
PURPOSE   : Check compute_graph_properties against hand-computed values on
            small graphs, including disconnected, empty, and single-vertex
            edge cases (Day 3).
INPUTS    : graph.graph_properties, graph.generators.
OUTPUTS   : pytest results.
DEPENDS ON: pytest, networkx.
WHY       : README Day 3 acceptance checks and CLAUDE.md section 5.2.
"""

from __future__ import annotations

import networkx as nx
import pytest

from graph.generators import generate_complete, generate_grid
from graph.graph_properties import compute_graph_properties


def test_path_graph_hand_values() -> None:
    # 0 - 1 - 2 - 3 : n=4, m=3
    p = compute_graph_properties(nx.path_graph(4))
    assert (p.num_nodes, p.num_edges) == (4, 3)
    assert p.density == pytest.approx(6 / 12)  # 2m / (n(n-1))
    assert p.average_degree == pytest.approx(1.5)  # 2m / n
    assert (p.min_degree, p.max_degree) == (1, 2)
    assert p.degree_distribution == {1: 2, 2: 2}
    assert (p.num_components, p.component_sizes, p.is_connected) == (1, (4,), True)


def test_disconnected_toy_graph() -> None:
    # Triangle {0,1,2}, edge {3,4}, isolated vertex 5: n=6, m=4.
    G = nx.Graph([(0, 1), (1, 2), (0, 2), (3, 4)])
    G.add_node(5)
    p = compute_graph_properties(G)
    assert (p.num_nodes, p.num_edges) == (6, 4)
    assert p.density == pytest.approx(8 / 30)
    assert p.average_degree == pytest.approx(8 / 6)
    assert (p.min_degree, p.max_degree) == (0, 2)
    assert p.degree_distribution == {0: 1, 1: 2, 2: 3}
    assert p.num_components == 3
    assert p.component_sizes == (3, 2, 1)
    assert p.is_connected is False


def test_empty_graph_does_not_crash() -> None:
    p = compute_graph_properties(nx.Graph())
    assert (p.num_nodes, p.num_edges) == (0, 0)
    assert p.density is None and p.average_degree is None
    assert p.min_degree is None and p.max_degree is None
    assert p.degree_distribution == {}
    assert (p.num_components, p.component_sizes, p.is_connected) == (0, (), False)


def test_single_vertex_graph() -> None:
    G = nx.Graph()
    G.add_node(0)
    p = compute_graph_properties(G)
    assert p.density is None  # undefined for n < 2, not 0
    assert p.average_degree == 0.0
    assert (p.min_degree, p.max_degree) == (0, 0)
    assert p.degree_distribution == {0: 1}
    assert (p.num_components, p.is_connected) == (1, True)


def test_two_isolated_vertices_density_is_defined_zero() -> None:
    G = nx.Graph()
    G.add_nodes_from([0, 1])
    p = compute_graph_properties(G)
    assert p.density == 0.0
    assert (p.num_components, p.is_connected) == (2, False)


def test_complete_graph_density_is_one() -> None:
    p = compute_graph_properties(generate_complete(5).graph)
    assert p.num_edges == 10
    assert p.density == pytest.approx(1.0)
    assert p.degree_distribution == {4: 5}


def test_grid_2x3_properties() -> None:
    # 0 1 2 / 3 4 5 : corners have degree 2, middle column degree 3.
    p = compute_graph_properties(generate_grid(2, 3).graph)
    assert (p.num_nodes, p.num_edges) == (6, 7)
    assert p.density == pytest.approx(14 / 30)
    assert p.average_degree == pytest.approx(14 / 6)
    assert p.degree_distribution == {2: 4, 3: 2}
    assert p.is_connected


def test_degree_distribution_sums_to_n() -> None:
    G = nx.gnp_random_graph(40, 0.1, seed=3)
    p = compute_graph_properties(G)
    assert sum(p.degree_distribution.values()) == p.num_nodes
    assert sum(p.component_sizes) == p.num_nodes
    assert list(p.degree_distribution) == sorted(p.degree_distribution)


def test_does_not_mutate_graph() -> None:
    G = nx.Graph([(0, 1), (1, 2)])
    G.add_node(7)
    before = (list(G.nodes), sorted(G.edges))
    compute_graph_properties(G)
    assert (list(G.nodes), sorted(G.edges)) == before


@pytest.mark.parametrize(
    "G, message",
    [
        (nx.DiGraph([(0, 1)]), "undirected"),
        (nx.MultiGraph([(0, 1), (0, 1)]), "parallel edges"),
        (nx.Graph([(0, 0), (0, 1)]), "self-loops"),
    ],
)
def test_rejects_graphs_outside_model(G, message) -> None:
    with pytest.raises(ValueError, match=message):
        compute_graph_properties(G)
