"""
COMPONENT : Tests — Dashboard state
PURPOSE   : Check that the stored graph, version counter, and cached
            positions behave as documented, using a plain dict as state.
INPUTS    : dashboard.state, graph.generators.
OUTPUTS   : pytest results.
DEPENDS ON: pytest.
WHY       : README Day 4: the graph must survive reruns and positions must
            stay stable for the same graph.
"""

from __future__ import annotations

import pytest

from dashboard import state as app_state
from graph.generators import generate_complete, generate_grid
from graph.visualization import CIRCULAR, SPRING


def test_empty_state() -> None:
    s: dict = {}
    assert app_state.get_current_graph(s) is None
    assert app_state.get_graph_version(s) == 0
    with pytest.raises(ValueError, match="No graph"):
        app_state.get_positions(s, SPRING)


def test_set_graph_increments_version() -> None:
    s: dict = {}
    g1, g2 = generate_complete(4), generate_complete(5)
    assert app_state.set_current_graph(s, g1) == 1
    assert app_state.get_current_graph(s) is g1
    assert app_state.set_current_graph(s, g2) == 2
    assert app_state.get_current_graph(s) is g2


def test_positions_cached_per_layout() -> None:
    s: dict = {}
    app_state.set_current_graph(s, generate_complete(6))
    first = app_state.get_positions(s, SPRING)
    assert app_state.get_positions(s, SPRING) is first  # reused, not recomputed
    assert app_state.get_positions(s, CIRCULAR) is not first


def test_new_graph_discards_old_positions() -> None:
    s: dict = {}
    app_state.set_current_graph(s, generate_complete(6))
    app_state.get_positions(s, SPRING)
    app_state.set_current_graph(s, generate_grid(2, 2))
    pos = app_state.get_positions(s, SPRING)
    assert set(pos) == {0, 1, 2, 3}
    assert all(key[0] == 2 for key in s[app_state.POSITIONS])
