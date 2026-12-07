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
from demand_pairs.selection import select_all_valid_pairs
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


# ---------------------------------------------------------------------------
# Demand pairs (Day 5)
# ---------------------------------------------------------------------------
def test_demand_pairs_require_a_graph() -> None:
    with pytest.raises(ValueError, match="Generate a graph"):
        app_state.set_demand_pairs({}, select_all_valid_pairs(generate_complete(3).graph))


def test_demand_pairs_stored_for_current_graph() -> None:
    s: dict = {}
    gen = generate_complete(4)
    app_state.set_current_graph(s, gen)
    sel = select_all_valid_pairs(gen.graph)
    app_state.set_demand_pairs(s, sel)
    assert app_state.get_demand_pairs(s) is sel
    app_state.clear_demand_pairs(s)
    assert app_state.get_demand_pairs(s) is None


def test_new_graph_clears_demand_pairs_and_manual_draft() -> None:
    s: dict = {}
    gen = generate_complete(4)
    app_state.set_current_graph(s, gen)
    app_state.set_demand_pairs(s, select_all_valid_pairs(gen.graph))
    app_state.set_manual_draft(s, ((0, 1),))
    app_state.set_current_graph(s, generate_grid(2, 2))
    assert app_state.get_demand_pairs(s) is None
    assert app_state.get_manual_draft(s) == ()


def test_stale_selection_never_returned() -> None:
    # Even if a stale entry survived, a version mismatch hides it.
    s: dict = {}
    gen = generate_complete(4)
    app_state.set_current_graph(s, gen)
    app_state.set_demand_pairs(s, select_all_valid_pairs(gen.graph))
    stale = s[app_state.DEMAND_PAIRS]
    app_state.set_current_graph(s, generate_complete(5))
    s[app_state.DEMAND_PAIRS] = stale
    assert app_state.get_demand_pairs(s) is None


# ---------------------------------------------------------------------------
# Resets (Day 6)
# ---------------------------------------------------------------------------
def test_reset_graph_removes_graph_and_derived_state() -> None:
    s: dict = {}
    gen = generate_complete(4)
    app_state.set_current_graph(s, gen)
    app_state.get_positions(s, SPRING)
    app_state.set_demand_pairs(s, select_all_valid_pairs(gen.graph))
    app_state.set_manual_draft(s, ((0, 1),))
    app_state.reset_graph(s)
    assert app_state.get_current_graph(s) is None
    assert app_state.get_demand_pairs(s) is None
    assert app_state.get_manual_draft(s) == ()
    assert app_state.POSITIONS not in s
    # The counter is kept, so the next graph cannot match old stored data.
    assert app_state.set_current_graph(s, generate_complete(3)) == 2


def test_reset_demand_pairs_keeps_graph() -> None:
    s: dict = {}
    gen = generate_complete(4)
    app_state.set_current_graph(s, gen)
    app_state.set_demand_pairs(s, select_all_valid_pairs(gen.graph))
    app_state.set_manual_draft(s, ((0, 1),))
    app_state.reset_demand_pairs(s)
    assert app_state.get_current_graph(s) is gen
    assert app_state.get_demand_pairs(s) is None
    assert app_state.get_manual_draft(s) == ()
