"""
COMPONENT : Graph generators
PURPOSE   : Create seeded, validated, simple undirected graphs for the four
            supported families. Day 2: Erdős–Rényi and random regular.
            Day 3 adds grid and complete.
INPUTS    : Family parameters (n, p, d, ...) and an optional integer graph seed.
OUTPUTS   : GeneratedGraph records holding the graph plus the exact
            parameters and seed used. Invalid parameters raise ValueError
            with a user-readable message; nothing is silently corrected.
DEPENDS ON: networkx, config.
WHY       : Every analysis starts from a graph. Generation must be
            reproducible from the graph seed alone and independent of the
            demand-pair and edge-deletion seeds.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import networkx as nx

import config

ERDOS_RENYI = "Erdős–Rényi"
RANDOM_REGULAR = "Random regular"


@dataclass(frozen=True)
class GeneratedGraph:
    """A generated graph together with the inputs that produced it.

    Attributes:
        graph: The generated simple undirected graph, nodes labelled 0..n-1.
        graph_type: One of ``config.GRAPH_TYPES``.
        params: The family parameters exactly as requested (e.g. n, p).
        seed: The graph seed used, or None for an unseeded run.
    """

    graph: nx.Graph
    graph_type: str
    params: dict[str, Any] = field(default_factory=dict)
    seed: int | None = None

    @property
    def is_connected(self) -> bool:
        """Whether the graph is connected. The empty graph is reported as not connected.

        DECISION: generators report connectivity and never regenerate a graph
        until it happens to be connected (CLAUDE.md section 1.2).
        """
        n = self.graph.number_of_nodes()
        return n > 0 and nx.is_connected(self.graph)


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------
def _is_int(value: Any) -> bool:
    # bool is a subclass of int; True/False are never valid counts or seeds.
    return isinstance(value, int) and not isinstance(value, bool)


def _validate_n(n: Any) -> int:
    if not _is_int(n):
        raise ValueError(f"Number of vertices n must be a whole number, got {n!r}.")
    if not config.MIN_NODES <= n <= config.MAX_NODES:
        raise ValueError(
            f"Number of vertices n must be between {config.MIN_NODES} and "
            f"{config.MAX_NODES} (application limit), got {n}."
        )
    return n


def _validate_seed(seed: Any) -> int | None:
    if seed is not None and not _is_int(seed):
        raise ValueError(f"Graph seed must be a whole number or empty, got {seed!r}.")
    return seed


# ---------------------------------------------------------------------------
# Generators
# ---------------------------------------------------------------------------
def generate_erdos_renyi(n: int, p: float, seed: int | None = None) -> GeneratedGraph:
    """Generate a G(n, p) Erdős–Rényi graph.

    Each of the n(n-1)/2 possible edges is included independently with
    probability p.

    Args:
        n: Number of vertices, within the configured application limit.
        p: Edge probability in [0, 1].
        seed: Graph seed; the same (n, p, seed) always gives the same graph.

    Raises:
        ValueError: if any argument is invalid.
    """
    n = _validate_n(n)
    if not isinstance(p, (int, float)) or isinstance(p, bool) or math.isnan(p):
        raise ValueError(f"Edge probability p must be a number, got {p!r}.")
    if not 0.0 <= p <= 1.0:
        raise ValueError(f"Edge probability p must lie in [0, 1], got {p}.")
    seed = _validate_seed(seed)

    # DECISION: gnp_random_graph (not fast_gnp_random_graph) so one algorithm,
    # and therefore one seed -> graph mapping, is used for every p.
    # An integer seed gives NetworkX its own private RNG, so the global random
    # state (which other components might use) is neither read nor changed.
    G = nx.gnp_random_graph(n, float(p), seed=seed)
    return GeneratedGraph(G, ERDOS_RENYI, {"n": n, "p": float(p)}, seed)


def generate_random_regular(n: int, d: int, seed: int | None = None) -> GeneratedGraph:
    """Generate a random d-regular graph on n vertices.

    Args:
        n: Number of vertices, within the configured application limit.
        d: Degree of every vertex; requires 0 <= d < n and n*d even.
        seed: Graph seed; the same (n, d, seed) always gives the same graph.

    Raises:
        ValueError: if any argument is invalid or the degree is infeasible.
    """
    n = _validate_n(n)
    if not _is_int(d):
        raise ValueError(f"Degree d must be a whole number, got {d!r}.")
    if not 0 <= d < n:
        raise ValueError(
            f"Degree d must satisfy 0 <= d < n; got d={d}, n={n}. "
            "A simple graph cannot give a vertex more than n-1 neighbours."
        )
    if (n * d) % 2 != 0:
        raise ValueError(
            f"n * d must be even (every edge adds 2 to the total degree); "
            f"got n={n}, d={d}, n*d={n * d}."
        )
    # With 0 <= d < n and n*d even, a simple d-regular graph always exists,
    # so no further feasibility check is needed.
    seed = _validate_seed(seed)

    # DECISION: NetworkX's pairing generator stalls for dense degrees (measured
    # 2026-12-07: n=200, d=190 and d=198 each ran > 20 s without finishing,
    # while d=100 took 0.05 s). The complement of an (n-1-d)-regular graph is
    # exactly d-regular, and n*(n-1-d) has the same parity as n*d, so for
    # d > (n-1)/2 we generate the sparse complement instead. The result is
    # still a seeded, exact d-regular graph.
    # APPROX: NetworkX's generator is only asymptotically uniform over
    # d-regular graphs; complementing is a bijection, so it does not change
    # that property.
    if 2 * d > n - 1:
        sparse = nx.random_regular_graph(n - 1 - d, n, seed=seed)
        G = nx.complement(sparse)
    else:
        G = nx.random_regular_graph(d, n, seed=seed)

    # Normalise to a plain nx.Graph with nodes in label order 0..n-1.
    H = nx.Graph()
    H.add_nodes_from(range(n))
    H.add_edges_from(G.edges)
    return GeneratedGraph(H, RANDOM_REGULAR, {"n": n, "d": d}, seed)
