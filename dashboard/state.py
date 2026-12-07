"""
COMPONENT : Dashboard — application state
PURPOSE   : Store the current graph, its version number, cached layout
            positions, and the demand-pair selection in Streamlit session
            state.
INPUTS    : A mutable mapping; st.session_state in the app, a plain dict in tests.
OUTPUTS   : Reads and writes to that mapping.
DEPENDS ON: demand_pairs, graph.generators, graph.visualization.
WHY       : Streamlit reruns the whole script on every interaction. The graph
            must survive reruns unchanged and be replaced only when the user
            explicitly generates a new one (README Day 4).
"""

from __future__ import annotations

from collections.abc import Hashable, MutableMapping
from typing import Any

from demand_pairs.selection import DemandPairSelection
from demand_pairs.validation import Pair
from graph.generators import GeneratedGraph
from graph.visualization import Position, compute_layout

CURRENT_GRAPH = "current_graph"
GRAPH_VERSION = "graph_version"
POSITIONS = "layout_positions"
LAYOUT = "layout"
DEMAND_PAIRS = "demand_pairs"  # (graph version, DemandPairSelection)
MANUAL_DRAFT = "manual_pair_draft"  # pairs being edited in manual mode

State = MutableMapping[str, Any]


def get_current_graph(state: State) -> GeneratedGraph | None:
    """The graph currently under analysis, or None before the first generation."""
    return state.get(CURRENT_GRAPH)


def get_graph_version(state: State) -> int:
    """A number that increases every time a new graph is stored (0 = none yet)."""
    return state.get(GRAPH_VERSION, 0)


def set_current_graph(state: State, generated: GeneratedGraph) -> int:
    """Store a newly generated graph and return its version number.

    Everything derived from the previous graph is discarded (cached positions,
    demand pairs, the manual draft) so no analysis mixes two graphs.
    TODO: later days must also clear criticality and simulation results here.
    """
    version = get_graph_version(state) + 1
    state[CURRENT_GRAPH] = generated
    state[GRAPH_VERSION] = version
    state[POSITIONS] = {}
    state.pop(DEMAND_PAIRS, None)
    state.pop(MANUAL_DRAFT, None)
    return version


def reset_graph(state: State) -> None:
    """Remove the current graph and everything derived from it.

    DECISION: the version counter is kept, not reset, so a graph generated
    after a reset gets a new version number and nothing stored for an earlier
    graph can match it.
    """
    for key in (CURRENT_GRAPH, POSITIONS, DEMAND_PAIRS, MANUAL_DRAFT):
        state.pop(key, None)


def reset_demand_pairs(state: State) -> None:
    """Remove the demand-pair selection and the manual draft; keep the graph."""
    state.pop(DEMAND_PAIRS, None)
    state.pop(MANUAL_DRAFT, None)


def get_demand_pairs(state: State) -> DemandPairSelection | None:
    """The demand-pair selection for the current graph, or None.

    DECISION: the selection is stored with the graph version it was made for
    and is returned only if that version is still current. A selection can
    therefore never be used with a different graph.
    """
    stored = state.get(DEMAND_PAIRS)
    if stored is None:
        return None
    version, selection = stored
    return selection if version == get_graph_version(state) else None


def set_demand_pairs(state: State, selection: DemandPairSelection) -> None:
    """Store ``selection`` as the demand pairs for the current graph.

    Raises:
        ValueError: if no graph has been generated.
    """
    if get_current_graph(state) is None:
        raise ValueError("Generate a graph before selecting demand pairs.")
    state[DEMAND_PAIRS] = (get_graph_version(state), selection)


def clear_demand_pairs(state: State) -> None:
    """Remove the current demand-pair selection."""
    state.pop(DEMAND_PAIRS, None)


def get_manual_draft(state: State) -> tuple[Pair, ...]:
    """Pairs added so far in manual mode (not yet applied as the selection)."""
    return state.get(MANUAL_DRAFT, ())


def set_manual_draft(state: State, pairs: tuple[Pair, ...]) -> None:
    """Replace the manual-mode draft."""
    state[MANUAL_DRAFT] = tuple(pairs)


def get_positions(state: State, layout: str) -> dict[Hashable, Position]:
    """Positions of the current graph for ``layout``, computed once and reused.

    DECISION: positions are cached per (graph version, layout), so every view of
    the same graph (including later pages) draws each vertex in the same place.

    Raises:
        ValueError: if no graph is stored, or the layout is invalid for it.
    """
    generated = get_current_graph(state)
    if generated is None:
        raise ValueError("No graph has been generated yet.")
    cache: dict[tuple[int, str], dict[Hashable, Position]] = state.setdefault(POSITIONS, {})
    key = (get_graph_version(state), layout)
    if key not in cache:
        cache[key] = compute_layout(generated.graph, layout)
    return cache[key]
