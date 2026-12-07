"""
COMPONENT : Tests — Baseline distances
PURPOSE   : Check pair and baseline distances against hand-computed values and
            networkx.shortest_path_length, explicit handling of unreachable
            pairs, BFS grouping by source, and that the graph is not modified
            (Day 7).
INPUTS    : criticality.distances, graph.generators, demand_pairs.selection.
OUTPUTS   : pytest results.
DEPENDS ON: pytest, networkx.
WHY       : README Day 7 acceptance checks and CLAUDE.md sections 4.1 and 5.4.
"""

from __future__ import annotations

import networkx as nx
import pytest

from criticality.distances import compute_baseline_distances, compute_pair_distances
from demand_pairs.selection import all_unordered_pairs, select_all_valid_pairs
from graph.generators import (
    generate_complete,
    generate_erdos_renyi,
    generate_grid,
    generate_random_regular,
)


def snapshot(G: nx.Graph):
    return (list(G.nodes(data=True)), sorted(G.edges))


def reference_distance(G: nx.Graph, u: int, v: int) -> int | None:
    try:
        return nx.shortest_path_length(G, u, v)
    except nx.NetworkXNoPath:
        return None


# ---------------------------------------------------------------------------
# Hand-computed values
# ---------------------------------------------------------------------------
def test_path_graph_hand_values() -> None:
    # 0 - 1 - 2 - 3
    result = compute_pair_distances(nx.path_graph(4), [(0, 3), (0, 2), (1, 3), (2, 1)])
    assert dict(result.distances) == {(0, 3): 3, (0, 2): 2, (1, 3): 2, (1, 2): 1}


def test_cycle_hand_values() -> None:
    # C6: opposite vertices are 3 apart; neighbours 1; the long way is never used.
    result = compute_pair_distances(nx.cycle_graph(6), [(0, 3), (0, 5), (1, 4), (2, 4)])
    assert dict(result.distances) == {(0, 3): 3, (0, 5): 1, (1, 4): 3, (2, 4): 2}


def test_diamond_hand_values() -> None:
    # 0-1, 0-2, 1-3, 2-3: two equal routes of length 2 from 0 to 3.
    G = nx.Graph([(0, 1), (0, 2), (1, 3), (2, 3)])
    result = compute_pair_distances(G, [(0, 3), (1, 2)])
    assert dict(result.distances) == {(0, 3): 2, (1, 2): 2}


def test_grid_hand_values() -> None:
    # 2 x 3 grid: 0 1 2 / 3 4 5. Hop distance = Manhattan distance.
    G = generate_grid(2, 3).graph
    result = compute_pair_distances(G, [(0, 5), (2, 3), (1, 4)])
    assert dict(result.distances) == {(0, 5): 3, (2, 3): 3, (1, 4): 1}


def test_complete_graph_all_distances_one() -> None:
    G = generate_complete(7).graph
    result = compute_pair_distances(G, all_unordered_pairs(G))
    assert set(result.distances.values()) == {1}


# ---------------------------------------------------------------------------
# Unreachable pairs are explicit
# ---------------------------------------------------------------------------
def test_unreachable_pairs_are_none() -> None:
    # Triangle {0,1,2}, edge {3,4}, isolated 5.
    G = nx.Graph([(0, 1), (1, 2), (0, 2), (3, 4)])
    G.add_node(5)
    result = compute_pair_distances(G, [(0, 2), (3, 4), (0, 3), (5, 1), (4, 5)])
    assert dict(result.distances) == {
        (0, 2): 1, (3, 4): 1, (0, 3): None, (1, 5): None, (4, 5): None,
    }
    assert result.unreachable == ((0, 3), (1, 5), (4, 5))
    assert result.reachable_count == 2


def test_no_numeric_sentinel_for_unreachable() -> None:
    G = nx.Graph()
    G.add_nodes_from([0, 1])
    d = compute_pair_distances(G, [(0, 1)]).distances[(0, 1)]
    assert d is None  # not inf, not -1, not n


# ---------------------------------------------------------------------------
# Agreement with NetworkX on generated graphs
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "G",
    [
        generate_erdos_renyi(25, 0.15, seed=1).graph,
        generate_erdos_renyi(30, 0.06, seed=4).graph,  # disconnected
        generate_random_regular(20, 3, seed=2).graph,
        generate_grid(4, 5).graph,
        nx.path_graph(9),
        nx.cycle_graph(10),
    ],
)
def test_all_pairs_match_networkx(G: nx.Graph) -> None:
    pairs = all_unordered_pairs(G)
    result = compute_pair_distances(G, pairs)
    for u, v in pairs:
        assert result.distances[(u, v)] == reference_distance(G, u, v), (u, v)


def test_disconnected_fixture_really_is_disconnected() -> None:
    # Guards the parametrised case above: it must exercise None results.
    G = generate_erdos_renyi(30, 0.06, seed=4).graph
    assert not nx.is_connected(G)
    assert compute_pair_distances(G, all_unordered_pairs(G)).unreachable


# ---------------------------------------------------------------------------
# Pair handling
# ---------------------------------------------------------------------------
def test_every_pair_has_exactly_one_result() -> None:
    G = generate_erdos_renyi(20, 0.2, seed=3).graph
    sel = select_all_valid_pairs(G)
    result = compute_pair_distances(G, sel.pairs)
    assert set(result.distances) == set(sel.pairs)
    assert len(result.distances) == len(sel)


def test_reversed_input_is_normalised() -> None:
    result = compute_pair_distances(nx.path_graph(5), [(4, 1)])
    assert dict(result.distances) == {(1, 4): 3}


@pytest.mark.parametrize(
    "pairs, message",
    [
        ([(0, 9)], "not in the graph"),
        ([(2, 2)], "self-pair"),
        ([(0, 1), (1, 0)], "more than once"),
        ([(0, 1), (0, 1)], "more than once"),
    ],
)
def test_invalid_pairs_rejected(pairs, message) -> None:
    with pytest.raises(ValueError, match=message):
        compute_pair_distances(nx.path_graph(4), pairs)


@pytest.mark.parametrize(
    "G, message",
    [(nx.DiGraph([(0, 1)]), "undirected"), (nx.MultiGraph([(0, 1)]), "simple graph")],
)
def test_graph_outside_model_rejected(G, message) -> None:
    with pytest.raises(ValueError, match=message):
        compute_pair_distances(G, [(0, 1)])


def test_empty_pair_set() -> None:
    result = compute_baseline_distances(nx.path_graph(3), [])
    assert dict(result.distances) == {}
    assert result.bfs_runs == 0
    assert result.num_components == 1


# ---------------------------------------------------------------------------
# BFS grouping, immutability, baseline record
# ---------------------------------------------------------------------------
def test_one_bfs_per_distinct_source() -> None:
    # Sources are the smaller vertices: 0, 0, 0, 2, 2 -> two BFS runs.
    pairs = [(0, 1), (3, 0), (0, 4), (2, 3), (4, 2)]
    assert compute_pair_distances(nx.path_graph(5), pairs).bfs_runs == 2


def test_all_pairs_bfs_runs_is_n_minus_1() -> None:
    G = generate_complete(30).graph
    assert compute_pair_distances(G, all_unordered_pairs(G)).bfs_runs == 29


def test_graph_not_modified() -> None:
    G = generate_erdos_renyi(30, 0.1, seed=5).graph
    before = snapshot(G)
    compute_baseline_distances(G, all_unordered_pairs(G))
    assert snapshot(G) == before


def test_result_is_read_only() -> None:
    result = compute_baseline_distances(nx.path_graph(3), [(0, 2)])
    with pytest.raises(TypeError):
        result.distances[(0, 2)] = 99  # type: ignore[index]


@pytest.mark.parametrize(
    "G, components",
    [
        (nx.Graph(), 0),
        (nx.path_graph(4), 1),
        (nx.Graph([(0, 1), (2, 3)]), 2),
        (generate_erdos_renyi(30, 0.06, seed=4).graph, None),
    ],
)
def test_baseline_records_component_count(G, components) -> None:
    expected = nx.number_connected_components(G) if components is None else components
    assert compute_baseline_distances(G, []).num_components == expected
