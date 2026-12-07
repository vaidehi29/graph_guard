"""
COMPONENT : Demand-pair validation
PURPOSE   : Canonical form for unordered vertex pairs and the checks every
            demand pair must pass.
INPUTS    : A simple undirected networkx.Graph (read only) and candidate pairs.
OUTPUTS   : Canonical pairs ``(min(u, v), max(u, v))``; ValueError with a
            user-readable message for an invalid pair.
DEPENDS ON: networkx.
WHY       : The graph is undirected, so (u, v) and (v, u) are the same demand
            pair. Normalising once here prevents duplicates and reversed
            duplicates in every selection mode.
"""

from __future__ import annotations

from collections.abc import Hashable, Iterable

import networkx as nx

Pair = tuple[int, int]


def canonical_pair(u: int, v: int) -> Pair:
    """Return the unordered pair {u, v} in canonical order (smaller vertex first)."""
    return (u, v) if u <= v else (v, u)


def component_index(G: nx.Graph) -> dict[Hashable, int]:
    """Map every vertex to the index of its connected component."""
    index: dict[Hashable, int] = {}
    for i, component in enumerate(nx.connected_components(G)):
        for node in component:
            index[node] = i
    return index


def _check_vertex(G: nx.Graph, vertex: object) -> int:
    # bool is a subclass of int; True/False are never vertex ids.
    if not isinstance(vertex, int) or isinstance(vertex, bool):
        raise ValueError(f"Vertex {vertex!r} is not a whole-number vertex id.")
    if vertex not in G:
        raise ValueError(
            f"Vertex {vertex} is not in the graph (valid ids: 0 to "
            f"{G.number_of_nodes() - 1})."
        )
    return vertex


def validate_pair(
    G: nx.Graph,
    u: object,
    v: object,
    existing: Iterable[Pair] = (),
    components: dict[Hashable, int] | None = None,
) -> Pair:
    """Check a candidate demand pair and return it in canonical form.

    Args:
        G: The original graph. Read only.
        u, v: Candidate endpoints.
        existing: Pairs already selected (canonical form).
        components: Optional precomputed :func:`component_index` of ``G``.

    Raises:
        ValueError: if a vertex is invalid, the pair is a self-pair, it
            duplicates an existing pair in either order, or its vertices are
            not connected in the original graph.
    """
    u = _check_vertex(G, u)
    v = _check_vertex(G, v)
    if u == v:
        raise ValueError(f"A demand pair needs two different vertices; got ({u}, {v}).")
    pair = canonical_pair(u, v)
    if pair in set(existing):
        raise ValueError(
            f"Pair {pair} is already selected. The graph is undirected, so "
            f"({u}, {v}) and ({v}, {u}) are the same pair."
        )
    if components is None:
        components = component_index(G)
    if components[u] != components[v]:
        raise ValueError(
            f"Vertices {u} and {v} are in different components, so no path "
            "joins them. Only pairs connected in the original graph can be "
            "demand pairs."
        )
    return pair
