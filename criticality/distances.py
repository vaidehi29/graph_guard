"""
COMPONENT : Baseline distances
PURPOSE   : Compute shortest-path (hop) distances for a set of demand pairs,
            and the baseline distances on the original graph.
INPUTS    : A simple undirected, unweighted networkx.Graph (read only) and
            demand pairs.
OUTPUTS   : A pair -> distance mapping in which an unreachable pair maps to
            None, never to a numeric sentinel; BaselineDistances records
            that also hold the original component count.
DEPENDS ON: networkx, demand_pairs.validation.
WHY       : Every later metric compares distances after edge failures with
            these original distances. The same routine is reused for the
            single-edge (Day 8) and combined-failure (Day 12) graphs, so all
            three are measured identically.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from types import MappingProxyType

import networkx as nx

from demand_pairs.validation import Pair, canonical_pair


@dataclass(frozen=True)
class PairDistances:
    """Distances for a set of pairs on one graph.

    Attributes:
        distances: Canonical pair -> hop distance, or None if no path exists.
            Read-only, so a stored result cannot be edited by later steps.
        bfs_runs: Number of breadth-first searches performed (one per distinct
            source vertex); recorded so the grouping can be verified.
    """

    distances: Mapping[Pair, int | None]
    bfs_runs: int

    @property
    def unreachable(self) -> tuple[Pair, ...]:
        """Pairs with no path, in sorted order."""
        return tuple(sorted(p for p, d in self.distances.items() if d is None))

    @property
    def reachable_count(self) -> int:
        """Number of pairs that have a path."""
        return len(self.distances) - len(self.unreachable)


@dataclass(frozen=True)
class BaselineDistances(PairDistances):
    """Pair distances on the original graph, plus its component count.

    Attributes:
        num_components: Connected components of the original graph (0 for the
            empty graph).
    """

    num_components: int = 0


def _check_graph(G: nx.Graph) -> None:
    if G.is_directed():
        raise ValueError("Distances require an undirected graph.")
    if G.is_multigraph():
        raise ValueError("Distances require a simple graph (no parallel edges).")


def _normalise_pairs(G: nx.Graph, pairs: Iterable[tuple[int, int]]) -> list[Pair]:
    """Validate pairs and return them in canonical form, rejecting duplicates."""
    seen: set[Pair] = set()
    ordered: list[Pair] = []
    for u, v in pairs:
        for vertex in (u, v):
            if vertex not in G:
                raise ValueError(f"Vertex {vertex!r} of pair ({u}, {v}) is not in the graph.")
        if u == v:
            raise ValueError(f"Pair ({u}, {v}) is a self-pair; a demand pair needs two vertices.")
        pair = canonical_pair(u, v)
        if pair in seen:
            raise ValueError(
                f"Pair {pair} appears more than once (possibly reversed); each "
                "demand pair must have exactly one distance."
            )
        seen.add(pair)
        ordered.append(pair)
    return ordered


def compute_pair_distances(G: nx.Graph, pairs: Iterable[tuple[int, int]]) -> PairDistances:
    """Hop distance in ``G`` for every pair, using one BFS per distinct source.

    The graph is unweighted, so breadth-first search gives exact shortest-path
    distances. ``G`` is read, never modified.

    DECISION: pairs are grouped by source vertex, and the source of a pair is
    its smaller vertex (the canonical form), a consistent ordering for
    undirected pairs. One BFS then serves every pair sharing that source, so
    the number of BFS runs equals the number of distinct sources, not the
    number of pairs.

    Args:
        G: Simple undirected graph. Read only.
        pairs: Vertex pairs in either order.

    Returns:
        PairDistances keyed by canonical pair; an unreachable pair maps to None.

    Raises:
        ValueError: for a directed graph or multigraph, a vertex not in ``G``, a
            self-pair, or a duplicate pair (in either order).
    """
    _check_graph(G)
    canonical = _normalise_pairs(G, pairs)

    targets_by_source: dict[int, list[int]] = defaultdict(list)
    for s, t in canonical:
        targets_by_source[s].append(t)

    result: dict[Pair, int | None] = {}
    for source, targets in targets_by_source.items():
        reached = nx.single_source_shortest_path_length(G, source)
        for t in targets:
            # Unreachable pairs are absent from the BFS result: record None
            # explicitly instead of a large number, so no later sum or average
            # can silently include an infinite distance.
            result[(source, t)] = reached.get(t)

    # Keep the caller's pair order for readability; values are what matter.
    ordered = {p: result[p] for p in canonical}
    return PairDistances(MappingProxyType(ordered), bfs_runs=len(targets_by_source))


def compute_baseline_distances(
    G: nx.Graph, pairs: Iterable[tuple[int, int]]
) -> BaselineDistances:
    """Original-graph distances for the demand pairs, plus the component count.

    This is the reference every failure scenario is compared against. It must
    be computed on the original, unmodified graph.
    """
    pd = compute_pair_distances(G, pairs)
    return BaselineDistances(
        distances=pd.distances,
        bfs_runs=pd.bfs_runs,
        num_components=nx.number_connected_components(G),
    )
