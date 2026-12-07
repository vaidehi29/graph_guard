"""
COMPONENT : Tests — Demand-pair selection and validation
PURPOSE   : Check the three selection modes, canonical pairs, duplicate and
            self-pair rejection, the connected-pairs policy on disconnected
            graphs, and demand-pair seed reproducibility (Day 5).
INPUTS    : demand_pairs.selection, demand_pairs.validation, graph.generators.
OUTPUTS   : pytest results.
DEPENDS ON: pytest, networkx, numpy, config.
WHY       : README Day 5 acceptance checks and CLAUDE.md section 5.3.
"""

from __future__ import annotations

import random

import networkx as nx
import numpy as np
import pytest

import config
from demand_pairs.selection import (
    ALL_VALID,
    MANUAL,
    RANDOM,
    add_manual_pair,
    all_connected_pairs,
    all_unordered_pairs,
    count_connected_pairs,
    count_possible_pairs,
    remove_manual_pairs,
    select_all_valid_pairs,
    select_manual_pairs,
    select_random_pairs,
)
from demand_pairs.validation import canonical_pair, validate_pair
from graph.generators import (
    generate_complete,
    generate_erdos_renyi,
    generate_grid,
    generate_random_regular,
)


def disconnected_toy() -> nx.Graph:
    """Triangle {0,1,2}, edge {3,4}, isolated vertex 5.

    Possible pairs: 6*5/2 = 15. Connected pairs: 3 (triangle) + 1 (edge) = 4.
    """
    G = nx.Graph([(0, 1), (1, 2), (0, 2), (3, 4)])
    G.add_node(5)
    return G


def assert_well_formed(pairs) -> None:
    assert all(u < v for u, v in pairs)  # canonical, never a self-pair
    assert len(set(pairs)) == len(pairs)  # no duplicates
    assert list(pairs) == sorted(pairs)


def graph_snapshot(G: nx.Graph):
    return (list(G.nodes(data=True)), sorted(G.edges))


# ---------------------------------------------------------------------------
# Canonical form and validation
# ---------------------------------------------------------------------------
def test_canonical_pair_orders_vertices() -> None:
    assert canonical_pair(3, 1) == (1, 3)
    assert canonical_pair(1, 3) == (1, 3)


def test_validate_returns_canonical_pair() -> None:
    assert validate_pair(nx.path_graph(5), 4, 2) == (2, 4)


def test_self_pair_rejected() -> None:
    with pytest.raises(ValueError, match="two different vertices"):
        validate_pair(nx.path_graph(3), 1, 1)


@pytest.mark.parametrize("u", [7, -1, 1.0, "1", None, True])
def test_invalid_vertex_rejected(u) -> None:
    with pytest.raises(ValueError, match="(not in the graph|not a whole-number)"):
        validate_pair(nx.path_graph(3), u, 0)


def test_duplicate_and_reversed_duplicate_rejected() -> None:
    G = nx.path_graph(4)
    for u, v in [(1, 3), (3, 1)]:
        with pytest.raises(ValueError, match="already selected"):
            validate_pair(G, u, v, existing=[(1, 3)])


def test_unreachable_pair_rejected() -> None:
    with pytest.raises(ValueError, match="different components"):
        validate_pair(disconnected_toy(), 0, 3)


# ---------------------------------------------------------------------------
# Counting
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "G", [nx.Graph(), nx.path_graph(1), nx.path_graph(2), generate_complete(7).graph,
          generate_grid(3, 4).graph, disconnected_toy()]
)
def test_all_unordered_pairs_is_n_choose_2(G) -> None:
    n = G.number_of_nodes()
    pairs = all_unordered_pairs(G)
    assert len(pairs) == count_possible_pairs(G) == n * (n - 1) // 2
    assert_well_formed(pairs)


def test_connected_pair_count_on_disconnected_graph() -> None:
    G = disconnected_toy()
    assert count_possible_pairs(G) == 15
    assert count_connected_pairs(G) == 4
    assert all_connected_pairs(G) == [(0, 1), (0, 2), (1, 2), (3, 4)]


# ---------------------------------------------------------------------------
# All valid pairs
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("n", [2, 5, 20])
def test_all_pairs_on_connected_graph(n: int) -> None:
    sel = select_all_valid_pairs(generate_complete(n).graph)
    assert sel.mode == ALL_VALID
    assert len(sel) == n * (n - 1) // 2
    assert sel.unreachable_pairs == 0
    assert_well_formed(sel.pairs)


def test_all_pairs_on_connected_grid() -> None:
    sel = select_all_valid_pairs(generate_grid(3, 4).graph)
    assert len(sel) == 12 * 11 // 2


def test_all_pairs_on_disconnected_graph_reports_exclusions() -> None:
    sel = select_all_valid_pairs(disconnected_toy())
    assert sel.pairs == ((0, 1), (0, 2), (1, 2), (3, 4))
    assert sel.total_possible_pairs == 15
    assert sel.connected_pairs == 4
    assert sel.unreachable_pairs == 11
    assert sel.policy == config.DEMAND_PAIR_POLICY
    assert sel.seed is None


def test_all_pairs_on_edgeless_graph_is_empty() -> None:
    G = nx.Graph()
    G.add_nodes_from(range(4))
    sel = select_all_valid_pairs(G)
    assert len(sel) == 0 and sel.unreachable_pairs == 6


# ---------------------------------------------------------------------------
# Random selection
# ---------------------------------------------------------------------------
def test_random_returns_requested_count_without_duplicates() -> None:
    G = generate_erdos_renyi(30, 0.3, seed=1).graph
    sel = select_random_pairs(G, 25, seed=7)
    assert sel.mode == RANDOM and sel.seed == 7
    assert len(sel) == 25
    assert_well_formed(sel.pairs)


def test_random_is_reproducible() -> None:
    G = generate_erdos_renyi(30, 0.3, seed=1).graph
    assert select_random_pairs(G, 25, 7).pairs == select_random_pairs(G, 25, 7).pairs


def test_random_different_seed_changes_pairs() -> None:
    G = generate_erdos_renyi(30, 0.3, seed=1).graph
    assert select_random_pairs(G, 25, 7).pairs != select_random_pairs(G, 25, 8).pairs


def test_random_only_samples_connected_pairs() -> None:
    G = disconnected_toy()
    sel = select_random_pairs(G, 4, seed=3)  # exactly all 4 valid pairs
    assert set(sel.pairs) == set(all_connected_pairs(G))
    assert sel.unreachable_pairs == 11


def test_random_k_equal_to_all_valid_pairs() -> None:
    G = generate_complete(6).graph
    assert len(select_random_pairs(G, 15, seed=1)) == 15


@pytest.mark.parametrize(
    "k, message",
    [(0, "at least 1"), (-3, "at least 1"), (5, "only 4 valid"), (2.0, "whole number"), (True, "whole number")],
)
def test_random_rejects_invalid_k(k, message) -> None:
    with pytest.raises(ValueError, match=message):
        select_random_pairs(disconnected_toy(), k, seed=1)


@pytest.mark.parametrize("seed", [1.5, "2", True])
def test_random_rejects_invalid_seed(seed) -> None:
    with pytest.raises(ValueError, match="seed"):
        select_random_pairs(generate_complete(5).graph, 2, seed)


def test_random_does_not_touch_global_rng_or_graph() -> None:
    G = generate_random_regular(30, 4, seed=2).graph
    before = graph_snapshot(G)
    random.seed(5)
    np.random.seed(5)
    py_state, np_state = random.getstate(), np.random.get_state()
    select_random_pairs(G, 10, seed=9)
    assert random.getstate() == py_state
    assert all(
        np.array_equal(a, b) if isinstance(a, np.ndarray) else a == b
        for a, b in zip(np.random.get_state(), np_state)
    )
    assert graph_snapshot(G) == before


def test_global_rng_does_not_affect_random_pairs() -> None:
    G = generate_complete(12).graph
    random.seed(1)
    a = select_random_pairs(G, 8, seed=4).pairs
    random.seed(999)
    assert select_random_pairs(G, 8, seed=4).pairs == a


def test_demand_seed_does_not_change_graph() -> None:
    # Seed independence: generating pairs with different demand seeds leaves
    # the graph built from the graph seed identical.
    gen = generate_erdos_renyi(25, 0.3, seed=11)
    before = graph_snapshot(gen.graph)
    for seed in (1, 2, 3):
        select_random_pairs(gen.graph, 5, seed)
    assert graph_snapshot(gen.graph) == before
    assert graph_snapshot(generate_erdos_renyi(25, 0.3, seed=11).graph) == before


# ---------------------------------------------------------------------------
# Manual selection
# ---------------------------------------------------------------------------
def test_manual_add_and_remove() -> None:
    G = nx.path_graph(5)
    draft = add_manual_pair(G, (), 3, 1)
    draft = add_manual_pair(G, draft, 0, 4)
    assert draft == ((0, 4), (1, 3))
    assert remove_manual_pairs(draft, [(1, 3)]) == ((0, 4),)


def test_manual_add_rejects_reversed_duplicate() -> None:
    G = nx.path_graph(5)
    draft = add_manual_pair(G, (), 1, 3)
    with pytest.raises(ValueError, match="already selected"):
        add_manual_pair(G, draft, 3, 1)


def test_manual_selection_record() -> None:
    sel = select_manual_pairs(nx.path_graph(5), [(4, 0), (2, 1)])
    assert sel.mode == MANUAL and sel.seed is None
    assert sel.pairs == ((0, 4), (1, 2))
    assert sel.total_possible_pairs == 10


@pytest.mark.parametrize(
    "pairs, message",
    [
        ([], "at least one"),
        ([(0, 1), (1, 0)], "already selected"),
        ([(2, 2)], "two different"),
        ([(0, 9)], "not in the graph"),
        ([(0, 5)], "different components"),
    ],
)
def test_manual_selection_rejects_invalid_lists(pairs, message) -> None:
    with pytest.raises(ValueError, match=message):
        select_manual_pairs(disconnected_toy(), pairs)


def test_selection_never_mutates_graph() -> None:
    G = disconnected_toy()
    before = graph_snapshot(G)
    select_all_valid_pairs(G)
    select_random_pairs(G, 3, 1)
    select_manual_pairs(G, [(0, 1)])
    assert graph_snapshot(G) == before
