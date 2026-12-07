"""
COMPONENT : Demand-pair selection
PURPOSE   : Build the demand-pair set in one of three modes: manual, seeded
            random, or all valid pairs.
INPUTS    : A simple undirected networkx.Graph (read only); mode-specific
            arguments (pairs, count k, demand-pair seed).
OUTPUTS   : DemandPairSelection records holding the canonical pairs plus the
            mode, seed, policy, and pair counts needed to reproduce and
            explain them.
DEPENDS ON: networkx, config, demand_pairs.validation.
WHY       : Edge importance is measured relative to the selected pairs, so the
            exact pair set must be explicit, duplicate-free, reproducible, and
            independent of the graph and edge-deletion seeds.
"""

from __future__ import annotations

import random
from collections.abc import Iterable
from dataclasses import dataclass
from itertools import combinations

import networkx as nx

import config
from demand_pairs.validation import Pair, component_index, validate_pair

MANUAL = config.DEMAND_PAIR_MODES[0]
RANDOM = config.DEMAND_PAIR_MODES[1]
ALL_VALID = config.DEMAND_PAIR_MODES[2]


@dataclass(frozen=True)
class DemandPairSelection:
    """A demand-pair set and the information needed to reproduce it.

    Attributes:
        mode: One of ``config.DEMAND_PAIR_MODES``.
        pairs: Canonical pairs ``(u, v)`` with ``u < v``, sorted, no duplicates.
        seed: Demand-pair seed (random mode only; otherwise None).
        policy: ``config.DEMAND_PAIR_POLICY`` at selection time.
        total_possible_pairs: n(n-1)/2, every unordered pair of distinct vertices.
        connected_pairs: How many of those are connected in the original graph.
    """

    mode: str
    pairs: tuple[Pair, ...]
    seed: int | None
    policy: str
    total_possible_pairs: int
    connected_pairs: int

    @property
    def unreachable_pairs(self) -> int:
        """Possible pairs excluded because their vertices are in different components."""
        return self.total_possible_pairs - self.connected_pairs

    def __len__(self) -> int:
        return len(self.pairs)


# ---------------------------------------------------------------------------
# Counting helpers
# ---------------------------------------------------------------------------
def count_possible_pairs(G: nx.Graph) -> int:
    """n(n-1)/2: the number of unordered pairs of distinct vertices."""
    n = G.number_of_nodes()
    return n * (n - 1) // 2


def count_connected_pairs(G: nx.Graph) -> int:
    """Number of unordered pairs whose vertices share a connected component."""
    return sum(len(c) * (len(c) - 1) // 2 for c in nx.connected_components(G))


def all_unordered_pairs(G: nx.Graph) -> list[Pair]:
    """Every unordered pair of distinct vertices, before any filtering (n(n-1)/2)."""
    return list(combinations(sorted(G.nodes), 2))


def all_connected_pairs(G: nx.Graph) -> list[Pair]:
    """Every unordered pair of distinct vertices connected in ``G``, sorted."""
    pairs: list[Pair] = []
    for component in nx.connected_components(G):
        pairs.extend(combinations(sorted(component), 2))
    return sorted(pairs)


def _record(G: nx.Graph, mode: str, pairs: Iterable[Pair], seed: int | None) -> DemandPairSelection:
    return DemandPairSelection(
        mode=mode,
        pairs=tuple(sorted(pairs)),
        seed=seed,
        policy=config.DEMAND_PAIR_POLICY,
        total_possible_pairs=count_possible_pairs(G),
        connected_pairs=count_connected_pairs(G),
    )


# ---------------------------------------------------------------------------
# The three modes
# ---------------------------------------------------------------------------
def add_manual_pair(G: nx.Graph, existing: Iterable[Pair], u: object, v: object) -> tuple[Pair, ...]:
    """Return ``existing`` plus the validated pair {u, v}, sorted.

    Raises:
        ValueError: for invalid vertices, a self-pair, a duplicate (in either
            order), or an unreachable pair.
    """
    existing = tuple(existing)
    pair = validate_pair(G, u, v, existing)
    return tuple(sorted(existing + (pair,)))


def remove_manual_pairs(existing: Iterable[Pair], to_remove: Iterable[Pair]) -> tuple[Pair, ...]:
    """Return ``existing`` without the pairs in ``to_remove``."""
    drop = set(to_remove)
    return tuple(p for p in existing if p not in drop)


def select_manual_pairs(G: nx.Graph, pairs: Iterable[tuple[object, object]]) -> DemandPairSelection:
    """Validate a complete list of manual pairs and build a selection.

    Each pair is checked against the ones before it, so duplicates and
    reversed duplicates inside ``pairs`` are rejected too.

    Raises:
        ValueError: on the first invalid pair, naming it; or if the list is empty.
    """
    components = component_index(G)
    accepted: list[Pair] = []
    for u, v in pairs:
        accepted.append(validate_pair(G, u, v, accepted, components))
    if not accepted:
        raise ValueError("Add at least one demand pair.")
    return _record(G, MANUAL, accepted, None)


def select_random_pairs(G: nx.Graph, k: int, seed: int | None) -> DemandPairSelection:
    """Sample ``k`` distinct valid pairs uniformly without replacement.

    The same graph, ``k``, and seed always give the same pairs.

    Raises:
        ValueError: if ``k`` is not a positive whole number, exceeds the
            number of valid pairs, or the seed is invalid.
    """
    if not isinstance(k, int) or isinstance(k, bool):
        raise ValueError(f"Number of pairs k must be a whole number, got {k!r}.")
    if seed is not None and (not isinstance(seed, int) or isinstance(seed, bool)):
        raise ValueError(f"Demand-pair seed must be a whole number or empty, got {seed!r}.")
    candidates = all_connected_pairs(G)
    if k < 1:
        raise ValueError(f"Number of pairs k must be at least 1, got {k}.")
    if k > len(candidates):
        raise ValueError(
            f"Requested {k} pairs, but this graph has only {len(candidates)} "
            "valid (connected) pairs."
        )
    # DECISION: a private Random instance seeded by the demand-pair seed only.
    # It never reads or changes the global RNG, so graph generation and edge
    # deletion are unaffected. Sampling from the sorted candidate list makes the
    # result depend only on (graph, k, seed).
    rng = random.Random(seed)
    return _record(G, RANDOM, rng.sample(candidates, k), seed)


def select_all_valid_pairs(G: nx.Graph) -> DemandPairSelection:
    """Select every pair connected in the original graph.

    On a connected graph this is all n(n-1)/2 pairs. On a disconnected graph,
    pairs in different components are excluded and counted in
    ``unreachable_pairs``.
    """
    return _record(G, ALL_VALID, all_connected_pairs(G), None)
