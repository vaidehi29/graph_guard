"""
COMPONENT : Dashboard — application state
PURPOSE   : Store the current graph, its version number, and cached layout
            positions in Streamlit session state.
INPUTS    : A mutable mapping; st.session_state in the app, a plain dict in tests.
OUTPUTS   : Reads and writes to that mapping.
DEPENDS ON: graph.generators, graph.visualization.
WHY       : Streamlit reruns the whole script on every interaction. The graph
            must survive reruns unchanged and be replaced only when the user
            explicitly generates a new one (README Day 4).
"""

from __future__ import annotations

from collections.abc import Hashable, MutableMapping
from typing import Any

from graph.generators import GeneratedGraph
from graph.visualization import Position, compute_layout

CURRENT_GRAPH = "current_graph"
GRAPH_VERSION = "graph_version"
POSITIONS = "layout_positions"
LAYOUT = "layout"

State = MutableMapping[str, Any]


def get_current_graph(state: State) -> GeneratedGraph | None:
    """The graph currently under analysis, or None before the first generation."""
    return state.get(CURRENT_GRAPH)


def get_graph_version(state: State) -> int:
    """A number that increases every time a new graph is stored (0 = none yet)."""
    return state.get(GRAPH_VERSION, 0)


def set_current_graph(state: State, generated: GeneratedGraph) -> int:
    """Store a newly generated graph and return its version number.

    Cached positions belong to the previous graph, so they are discarded.
    TODO: from Day 5, also reset demand pairs and every result derived from the
    previous graph, so no analysis mixes two graphs.
    """
    version = get_graph_version(state) + 1
    state[CURRENT_GRAPH] = generated
    state[GRAPH_VERSION] = version
    state[POSITIONS] = {}
    return version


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
