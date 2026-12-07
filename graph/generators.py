"""
COMPONENT : Graph generators
PURPOSE   : Create validated, simple undirected graphs for the four
            supported families: Erdős–Rényi and random regular (seeded),
            grid and complete (deterministic).
INPUTS    : Family parameters (n, p, d, rows, cols) and, for the random
            families, an optional integer graph seed.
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
GRID = "Grid"
COMPLETE = "Complete"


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


def grid_node_id(row: int, col: int, cols: int) -> int:
    """Map grid coordinates to the integer node label (row-major order).

    DECISION: node ``(r, c)`` gets label ``r * cols + c``, so labels run
    0..rows*cols-1 left to right, top to bottom. The mapping is fixed so the
    same grid always has the same labels.
    """
    return row * cols + col


def generate_grid(rows: int, cols: int) -> GeneratedGraph:
    """Generate a rows x cols grid graph with integer node labels.

    Each vertex is joined to its horizontal and vertical neighbours only (no
    diagonals, no wrap-around). Each node carries a ``coord`` attribute,
    ``(row, col)``, so a grid can later be drawn in its natural layout.
    The grid is deterministic, so it takes no seed.

    Raises:
        ValueError: if a dimension is not a positive whole number, exceeds
            the grid dimension limit, or rows*cols exceeds the node limit.
    """
    for name, value in (("rows", rows), ("columns", cols)):
        if not _is_int(value):
            raise ValueError(f"Grid {name} must be a whole number, got {value!r}.")
        if not 1 <= value <= config.MAX_GRID_DIMENSION:
            raise ValueError(
                f"Grid {name} must be between 1 and {config.MAX_GRID_DIMENSION} "
                f"(application limit), got {value}."
            )
    # DECISION: a grid is subject to the same node limit as the other families,
    # because analysis cost depends on the node count, not on the family.
    if rows * cols > config.MAX_NODES:
        raise ValueError(
            f"A {rows} x {cols} grid has {rows * cols} vertices, above the "
            f"application limit of {config.MAX_NODES}."
        )

    G = nx.Graph()
    for r in range(rows):
        for c in range(cols):
            G.add_node(grid_node_id(r, c, cols), coord=(r, c))
    for r in range(rows):
        for c in range(cols):
            here = grid_node_id(r, c, cols)
            if c + 1 < cols:
                G.add_edge(here, grid_node_id(r, c + 1, cols))  # horizontal
            if r + 1 < rows:
                G.add_edge(here, grid_node_id(r + 1, c, cols))  # vertical
    return GeneratedGraph(G, GRID, {"rows": rows, "cols": cols}, None)


def generate_complete(n: int) -> GeneratedGraph:
    """Generate the complete graph K_n: every pair of distinct vertices is joined.

    The graph is deterministic, so it takes no seed. It has n(n-1)/2 edges.

    Raises:
        ValueError: if n is not a whole number within the application limit.
    """
    n = _validate_n(n)
    H = nx.Graph()
    H.add_nodes_from(range(n))
    H.add_edges_from(nx.complete_graph(n).edges)
    return GeneratedGraph(H, COMPLETE, {"n": n}, None)


# Which parameters each family takes, and whether it uses the graph seed.
FAMILY_PARAMETERS: dict[str, tuple[str, ...]] = {
    ERDOS_RENYI: ("n", "p"),
    RANDOM_REGULAR: ("n", "d"),
    GRID: ("rows", "cols"),
    COMPLETE: ("n",),
}
SEEDED_FAMILIES: frozenset[str] = frozenset({ERDOS_RENYI, RANDOM_REGULAR})


def generate_graph(
    graph_type: str, params: dict[str, Any], seed: int | None = None
) -> GeneratedGraph:
    """Dispatch to the generator for ``graph_type``.

    Args:
        graph_type: One of ``config.GRAPH_TYPES``.
        params: Exactly the parameters listed in :data:`FAMILY_PARAMETERS`.
        seed: Graph seed; ignored (recorded as None) for deterministic families.

    Raises:
        ValueError: for an unknown type, missing or unexpected parameters, or
            any invalid parameter value.
    """
    if graph_type not in FAMILY_PARAMETERS:
        raise ValueError(
            f"Unknown graph type {graph_type!r}; choose one of {config.GRAPH_TYPES}."
        )
    expected = set(FAMILY_PARAMETERS[graph_type])
    if set(params) != expected:
        raise ValueError(
            f"{graph_type} graphs take parameters {sorted(expected)}, "
            f"got {sorted(params)}."
        )
    if graph_type == ERDOS_RENYI:
        return generate_erdos_renyi(params["n"], params["p"], seed)
    if graph_type == RANDOM_REGULAR:
        return generate_random_regular(params["n"], params["d"], seed)
    if graph_type == GRID:
        return generate_grid(params["rows"], params["cols"])
    return generate_complete(params["n"])
