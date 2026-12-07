"""
COMPONENT : Tests — Graph generators
PURPOSE   : Verify Erdős–Rényi and random regular generators against known
            answers, input validation, and seed reproducibility (Day 2).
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
    ERDOS_RENYI,
    RANDOM_REGULAR,
    generate_erdos_renyi,
    generate_random_regular,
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
