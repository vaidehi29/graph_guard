"""
COMPONENT : Tests — Demand Pairs page
PURPOSE   : Drive the real Streamlit app and check the three selection
            modes, validation messages, exclusion reporting, seed behaviour,
            and that a new graph clears the pairs (Day 5).
INPUTS    : app.py.
OUTPUTS   : pytest results.
DEPENDS ON: pytest, streamlit.testing.
WHY       : README Day 5 acceptance checks, exercised through the UI.
"""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

import config
from dashboard import state as app_state
from demand_pairs.selection import ALL_VALID, MANUAL, RANDOM, select_random_pairs
from graph.generators import COMPLETE, ERDOS_RENYI

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def edge_set(G) -> set[tuple[int, int]]:
    return {(min(u, v), max(u, v)) for u, v in G.edges}


def section(at: AppTest, name: str) -> AppTest:
    next(r for r in at.radio if r.label == "Section").set_value(name).run()
    assert not at.exception
    return at


def app_with_graph(graph_type: str = COMPLETE, **values) -> AppTest:
    """Start the app, generate a graph, and open the Demand Pairs page."""
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    at.selectbox[0].set_value(graph_type).run()
    for name, value in (values or {"n": 6}).items():
        at.number_input(key=f"gen-{graph_type}-{name}").set_value(value)
    at.button[0].click().run()
    assert not at.exception
    return section(at, "Demand Pairs")


def add(at: AppTest, u: int, v: int) -> AppTest:
    at.selectbox(key="dp-u").set_value(u)
    at.selectbox(key="dp-v").set_value(v)
    at.button(key="dp-add").click().run()
    assert not at.exception
    return at


def selection(at: AppTest):
    return app_state.get_demand_pairs(at.session_state)


def metrics(at: AppTest) -> dict[str, str]:
    return {m.label: m.value for m in at.metric}


def test_page_asks_for_graph_first() -> None:
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    section(at, "Demand Pairs")
    assert any("Generate a graph" in i.value for i in at.info)


def test_manual_add_review_and_apply() -> None:
    at = app_with_graph(COMPLETE, n=6)
    add(at, 4, 1)
    add(at, 0, 5)
    assert at.session_state[app_state.MANUAL_DRAFT] == ((0, 5), (1, 4))
    assert selection(at) is None  # nothing applied until confirmed
    at.button(key="dp-use-manual").click().run()
    sel = selection(at)
    assert sel.mode == MANUAL and sel.pairs == ((0, 5), (1, 4))
    assert metrics(at)["Pairs"] == "2"
    assert metrics(at)["Demand-pair seed"] == "not used"


def test_manual_rejects_self_pair_and_reversed_duplicate() -> None:
    at = app_with_graph(COMPLETE, n=6)
    add(at, 2, 2)
    assert any("two different vertices" in e.value for e in at.error)
    add(at, 1, 3)
    add(at, 3, 1)
    assert any("already selected" in e.value for e in at.error)
    assert at.session_state[app_state.MANUAL_DRAFT] == ((1, 3),)


def test_manual_remove_pair() -> None:
    at = app_with_graph(COMPLETE, n=6)
    add(at, 0, 1)
    add(at, 2, 3)
    assert at.button(key="dp-remove").disabled  # nothing chosen yet
    at.multiselect[0].set_value([(0, 1)]).run()  # a browser reruns on change
    at.button(key="dp-remove").click().run()
    assert at.session_state[app_state.MANUAL_DRAFT] == ((2, 3),)


def test_random_selection_reproducible_and_seeded() -> None:
    at = app_with_graph(ERDOS_RENYI, n=20, p=0.3, seed=1)
    at.radio(key="dp-mode").set_value(RANDOM).run()
    at.number_input(key="dp-k").set_value(12)
    at.number_input(key="dp-seed").set_value(5)
    at.button(key="dp-random-go").click().run()
    first = selection(at)
    assert first.mode == RANDOM and len(first) == 12 and first.seed == 5
    G = at.session_state[app_state.CURRENT_GRAPH].graph
    assert first.pairs == select_random_pairs(G, 12, 5).pairs

    at.button(key="dp-random-go").click().run()
    assert selection(at).pairs == first.pairs  # same seed, same pairs

    at.number_input(key="dp-seed").set_value(6)
    at.button(key="dp-random-go").click().run()
    assert selection(at).pairs != first.pairs


def test_changing_demand_seed_never_changes_graph() -> None:
    at = app_with_graph(ERDOS_RENYI, n=20, p=0.3, seed=1)
    gen = at.session_state[app_state.CURRENT_GRAPH]
    before, version = edge_set(gen.graph), at.session_state[app_state.GRAPH_VERSION]
    at.radio(key="dp-mode").set_value(RANDOM).run()
    for seed in (1, 2, 3):
        at.number_input(key="dp-seed").set_value(seed)
        at.button(key="dp-random-go").click().run()
    assert edge_set(at.session_state[app_state.CURRENT_GRAPH].graph) == before
    assert at.session_state[app_state.GRAPH_VERSION] == version


def test_all_pairs_count_shown_before_and_after() -> None:
    at = app_with_graph(COMPLETE, n=8)
    at.radio(key="dp-mode").set_value(ALL_VALID).run()
    assert any("selects **28** pairs" in m.value for m in at.markdown)
    at.button(key="dp-all").click().run()
    sel = selection(at)
    assert sel.mode == ALL_VALID and len(sel) == 28
    assert metrics(at)["Unreachable pairs excluded"] == "0"


def test_disconnected_graph_exclusions_reported() -> None:
    # ER with p = 0: 6 isolated vertices, 15 possible pairs, none connected.
    at = app_with_graph(ERDOS_RENYI, n=6, p=0.0, seed=1)
    assert any("15 of the 15 possible pairs are unreachable" in w.value for w in at.warning)
    at.radio(key="dp-mode").set_value(ALL_VALID).run()
    assert at.button(key="dp-all").disabled
    at.radio(key="dp-mode").set_value(RANDOM).run()
    assert any("no connected pairs" in i.value for i in at.info)


def test_new_graph_clears_selected_pairs() -> None:
    at = app_with_graph(COMPLETE, n=6)
    at.radio(key="dp-mode").set_value(ALL_VALID).run()
    at.button(key="dp-all").click().run()
    assert selection(at) is not None
    section(at, "Graph Generation")
    at.button[0].click().run()  # generate a new graph
    section(at, "Demand Pairs")
    assert selection(at) is None
    assert any("No demand pairs selected" in i.value for i in at.info)


def test_selection_survives_switching_sections() -> None:
    at = app_with_graph(COMPLETE, n=6)
    at.radio(key="dp-mode").set_value(ALL_VALID).run()
    at.button(key="dp-all").click().run()
    first = selection(at)
    section(at, "Edge Criticality")
    section(at, "Demand Pairs")
    assert selection(at) is first


def test_clear_demand_pairs() -> None:
    at = app_with_graph(COMPLETE, n=5)
    at.radio(key="dp-mode").set_value(ALL_VALID).run()
    at.button(key="dp-all").click().run()
    at.button(key="dp-clear").click().run()
    assert selection(at) is None


def test_policy_text_shown() -> None:
    at = app_with_graph(COMPLETE, n=5)
    captions = " ".join(c.value for c in at.caption)
    assert config.DEMAND_PAIR_POLICY_TEXT in captions
