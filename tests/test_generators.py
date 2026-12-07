"""
COMPONENT : Tests — Graph generators
PURPOSE   : Verify Erdős–Rényi and random regular (Day 2), grid and complete
            (Day 3) generators against known answers, input validation, and
            seed reproducibility.
INPUTS    : graph.generators.
OUTPUTS   : pytest results.
DEPENDS ON: pytest, networkx, config.
WHY       : README Day 2 acceptance checks and CLAUDE.md section 5.1.
"""

from __future__ import annotations

import random
import time

import networkx as nx
import numpy as np
import pytest

import config
from graph.generators import (
    COMPLETE,
    FAMILY_PARAMETERS,
    SEEDED_FAMILIES,
    ERDOS_RENYI,
    GRID,
    RANDOM_REGULAR,
    generate_complete,
    generate_erdos_renyi,
    generate_graph,
    generate_grid,
    generate_random_regular,
    grid_node_id,
)


def edge_set(G: nx.Graph) -> set[tuple[int, int]]:
    """Canonical undirected edge set, so (u, v) and (v, u) compare equal."""
    return {(min(u, v), max(u, v)) for u, v in G.edges}


def assert_simple_undirected(G: nx.Graph, n: int) -> None:
    assert type(G) is nx.Graph  # undirected, no parallel edges
    assert list(G.nodes) == list(range(n))  # stable labels 0..n-1
    assert nx.number_of_selfloops(G) == 0


def test_type_names_match_config() -> None:
    assert ERDOS_RENYI in config.GRAPH_TYPES
    assert RANDOM_REGULAR in config.GRAPH_TYPES


# ---------------------------------------------------------------------------
# Erdős–Rényi
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("n", [1, 2, 10, 50])
def test_er_p0_has_no_edges(n: int) -> None:
    result = generate_erdos_renyi(n, 0.0, seed=1)
    assert_simple_undirected(result.graph, n)
    assert result.graph.number_of_edges() == 0


@pytest.mark.parametrize("n", [1, 2, 10, 50])
def test_er_p1_is_complete(n: int) -> None:
    G = generate_erdos_renyi(n, 1.0, seed=1).graph
    assert_simple_undirected(G, n)
    assert G.number_of_edges() == n * (n - 1) // 2


def test_er_same_seed_same_edges() -> None:
    a = generate_erdos_renyi(40, 0.3, seed=11).graph
    b = generate_erdos_renyi(40, 0.3, seed=11).graph
    assert edge_set(a) == edge_set(b)


def test_er_different_seed_changes_graph() -> None:
    # Fixed seeds make this deterministic; it is not a probabilistic test.
    a = generate_erdos_renyi(40, 0.3, seed=11).graph
    b = generate_erdos_renyi(40, 0.3, seed=12).graph
    assert edge_set(a) != edge_set(b)


def test_er_edge_count_within_bounds() -> None:
    n = 30
    G = generate_erdos_renyi(n, 0.5, seed=3).graph
    assert 0 <= G.number_of_edges() <= n * (n - 1) // 2


def test_er_records_parameters() -> None:
    result = generate_erdos_renyi(12, 0.25, seed=5)
    assert result.graph_type == ERDOS_RENYI
    assert result.params == {"n": 12, "p": 0.25}
    assert result.seed == 5


def test_er_integer_probability_accepted() -> None:
    # p=1 written as an int is still a valid probability.
    assert generate_erdos_renyi(4, 1, seed=0).params["p"] == 1.0


@pytest.mark.parametrize("p", [-0.01, 1.01, float("nan"), "0.5", None, True])
def test_er_rejects_invalid_probability(p) -> None:
    with pytest.raises(ValueError, match="probability"):
        generate_erdos_renyi(10, p, seed=1)


# ---------------------------------------------------------------------------
# Random regular
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("n, d", [(1, 0), (4, 0), (4, 1), (10, 3), (20, 3), (50, 10)])
def test_regular_every_vertex_has_degree_d(n: int, d: int) -> None:
    G = generate_random_regular(n, d, seed=2).graph
    assert_simple_undirected(G, n)
    assert all(deg == d for _, deg in G.degree)
    assert G.number_of_edges() == n * d // 2


@pytest.mark.parametrize("n, d", [(10, 9), (20, 15), (200, 190), (200, 198), (200, 199)])
def test_regular_dense_degrees_exact(n: int, d: int) -> None:
    # Dense degrees use the complement construction; they must still be exact.
    G = generate_random_regular(n, d, seed=4).graph
    assert_simple_undirected(G, n)
    assert all(deg == d for _, deg in G.degree)


def test_regular_every_degree_at_max_n_is_fast() -> None:
    # Regression test: NetworkX alone took > 20 s for n=200, d=190.
    n = config.MAX_NODES
    start = time.perf_counter()
    for d in range(0, n, 2 if n % 2 else 1):
        if (n * d) % 2 == 0:
            G = generate_random_regular(n, d, seed=1).graph
            assert G.number_of_edges() == n * d // 2
    elapsed = time.perf_counter() - start
    assert elapsed < 30, f"all-degree sweep took {elapsed:.1f} s"


@pytest.mark.parametrize("d", [3, 150])  # sparse path and complement path
def test_regular_same_seed_same_edges(d: int) -> None:
    a = generate_random_regular(200, d, seed=9).graph
    b = generate_random_regular(200, d, seed=9).graph
    assert edge_set(a) == edge_set(b)


@pytest.mark.parametrize("d", [3, 150])
def test_regular_different_seed_changes_graph(d: int) -> None:
    a = generate_random_regular(200, d, seed=9).graph
    b = generate_random_regular(200, d, seed=10).graph
    assert edge_set(a) != edge_set(b)


def test_regular_records_parameters() -> None:
    result = generate_random_regular(10, 4, seed=8)
    assert result.graph_type == RANDOM_REGULAR
    assert result.params == {"n": 10, "d": 4}
    assert result.seed == 8


@pytest.mark.parametrize(
    "n, d, message",
    [
        (5, 3, "must be even"),  # odd n*d
        (7, 1, "must be even"),
        (4, 4, "0 <= d < n"),  # d == n
        (4, 5, "0 <= d < n"),
        (4, -1, "0 <= d < n"),
        (4, 2.0, "whole number"),
        (4, True, "whole number"),
    ],
)
def test_regular_rejects_invalid_degree(n, d, message) -> None:
    with pytest.raises(ValueError, match=message):
        generate_random_regular(n, d, seed=1)


def test_regular_disconnection_is_reported_not_hidden() -> None:
    # A 1-regular graph on 4 vertices is a perfect matching: 2 components.
    result = generate_random_regular(4, 1, seed=1)
    assert result.graph.number_of_edges() == 2
    assert result.is_connected is False


# ---------------------------------------------------------------------------
# Shared validation and seed independence
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("n", [0, -1, config.MAX_NODES + 1, 5.0, "5", None, True])
@pytest.mark.parametrize(
    "make", [lambda n: generate_erdos_renyi(n, 0.5), lambda n: generate_random_regular(n, 0)]
)
def test_rejects_invalid_n(make, n) -> None:
    with pytest.raises(ValueError, match="vertices n"):
        make(n)


@pytest.mark.parametrize("seed", [1.5, "3", True])
def test_rejects_invalid_seed(seed) -> None:
    with pytest.raises(ValueError, match="seed"):
        generate_erdos_renyi(5, 0.5, seed=seed)
    with pytest.raises(ValueError, match="seed"):
        generate_random_regular(6, 2, seed=seed)


def test_seed_none_is_allowed() -> None:
    assert generate_erdos_renyi(5, 0.5, seed=None).seed is None
    assert generate_random_regular(6, 2, seed=None).seed is None


def test_generators_do_not_touch_global_random_state() -> None:
    # Seed independence: graph generation must neither consume nor reset the
    # global RNGs that demand-pair or deletion code could otherwise share.
    random.seed(123)
    np.random.seed(123)
    py_state, np_state = random.getstate(), np.random.get_state()
    generate_erdos_renyi(30, 0.4, seed=1)
    generate_random_regular(30, 4, seed=1)
    generate_random_regular(30, 25, seed=1)
    assert random.getstate() == py_state
    assert all(
        np.array_equal(a, b) if isinstance(a, np.ndarray) else a == b
        for a, b in zip(np.random.get_state(), np_state)
    )


def test_global_random_state_does_not_affect_seeded_graph() -> None:
    random.seed(1)
    a = generate_erdos_renyi(30, 0.4, seed=7).graph
    random.seed(999)
    b = generate_erdos_renyi(30, 0.4, seed=7).graph
    assert edge_set(a) == edge_set(b)


# ---------------------------------------------------------------------------
# Grid (Day 3)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "rows, cols, edges",
    [(1, 1, 0), (1, 5, 4), (5, 1, 4), (2, 3, 7), (3, 2, 7), (4, 5, 31), (10, 20, 370)],
)
def test_grid_node_and_edge_counts(rows: int, cols: int, edges: int) -> None:
    # Hand count: rows*(cols-1) horizontal + cols*(rows-1) vertical edges.
    result = generate_grid(rows, cols)
    assert_simple_undirected(result.graph, rows * cols)
    assert result.graph.number_of_edges() == edges


def test_grid_2x3_exact_edges() -> None:
    # 0 1 2
    # 3 4 5
    expected = {(0, 1), (1, 2), (3, 4), (4, 5), (0, 3), (1, 4), (2, 5)}
    assert edge_set(generate_grid(2, 3).graph) == expected


def test_grid_only_horizontal_and_vertical_neighbours() -> None:
    rows, cols = 6, 7
    G = generate_grid(rows, cols).graph
    for u, v in G.edges:
        (r1, c1), (r2, c2) = G.nodes[u]["coord"], G.nodes[v]["coord"]
        assert abs(r1 - r2) + abs(c1 - c2) == 1  # adjacent, never diagonal


def test_grid_labels_are_row_major() -> None:
    G = generate_grid(3, 4).graph
    for node, data in G.nodes(data=True):
        r, c = data["coord"]
        assert node == grid_node_id(r, c, 4) == r * 4 + c


def test_grid_is_deterministic_and_records_parameters() -> None:
    a, b = generate_grid(4, 5), generate_grid(4, 5)
    assert edge_set(a.graph) == edge_set(b.graph)
    assert a.graph_type == GRID and a.params == {"rows": 4, "cols": 5}
    assert a.seed is None
    assert a.is_connected


@pytest.mark.parametrize(
    "rows, cols, message",
    [
        (0, 3, "between 1 and"),
        (3, 0, "between 1 and"),
        (-2, 3, "between 1 and"),
        (config.MAX_GRID_DIMENSION + 1, 1, "between 1 and"),
        (2.0, 3, "whole number"),
        (2, "3", "whole number"),
        (True, 3, "whole number"),
        (20, 20, "above the application limit"),  # 400 > MAX_NODES
    ],
)
def test_grid_rejects_invalid_dimensions(rows, cols, message) -> None:
    with pytest.raises(ValueError, match=message):
        generate_grid(rows, cols)


# ---------------------------------------------------------------------------
# Complete (Day 3)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("n", [1, 2, 3, 10, config.MAX_NODES])
def test_complete_has_n_choose_2_edges(n: int) -> None:
    result = generate_complete(n)
    assert_simple_undirected(result.graph, n)
    assert result.graph.number_of_edges() == n * (n - 1) // 2
    assert all(deg == n - 1 for _, deg in result.graph.degree)


def test_complete_records_parameters() -> None:
    result = generate_complete(6)
    assert result.graph_type == COMPLETE
    assert result.params == {"n": 6}
    assert result.seed is None


@pytest.mark.parametrize("n", [0, config.MAX_NODES + 1, 4.0, None])
def test_complete_rejects_invalid_n(n) -> None:
    with pytest.raises(ValueError, match="vertices n"):
        generate_complete(n)


def test_all_four_type_names_match_config() -> None:
    assert (ERDOS_RENYI, RANDOM_REGULAR, GRID, COMPLETE) == config.GRAPH_TYPES


# ---------------------------------------------------------------------------
# Dispatcher (Day 4)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "graph_type, params, seed, direct",
    [
        (ERDOS_RENYI, {"n": 15, "p": 0.3}, 4, lambda: generate_erdos_renyi(15, 0.3, 4)),
        (RANDOM_REGULAR, {"n": 12, "d": 4}, 4, lambda: generate_random_regular(12, 4, 4)),
        (GRID, {"rows": 3, "cols": 4}, None, lambda: generate_grid(3, 4)),
        (COMPLETE, {"n": 7}, None, lambda: generate_complete(7)),
    ],
)
def test_generate_graph_matches_direct_call(graph_type, params, seed, direct) -> None:
    via_dispatch = generate_graph(graph_type, params, seed)
    expected = direct()
    assert via_dispatch.graph_type == expected.graph_type == graph_type
    assert via_dispatch.params == expected.params
    assert edge_set(via_dispatch.graph) == edge_set(expected.graph)


def test_generate_graph_ignores_seed_for_deterministic_types() -> None:
    assert generate_graph(GRID, {"rows": 2, "cols": 2}, seed=5).seed is None


@pytest.mark.parametrize(
    "graph_type, params, message",
    [
        ("Hypercube", {"n": 3}, "Unknown graph type"),
        (ERDOS_RENYI, {"n": 5}, "take parameters"),
        (COMPLETE, {"n": 5, "p": 0.1}, "take parameters"),
        (RANDOM_REGULAR, {"n": 5, "d": 3}, "must be even"),
    ],
)
def test_generate_graph_rejects_bad_requests(graph_type, params, message) -> None:
    with pytest.raises(ValueError, match=message):
        generate_graph(graph_type, params, 1)


def test_family_parameters_cover_every_type() -> None:
    assert set(FAMILY_PARAMETERS) == set(config.GRAPH_TYPES)
    assert SEEDED_FAMILIES == {ERDOS_RENYI, RANDOM_REGULAR}
