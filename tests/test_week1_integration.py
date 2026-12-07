"""
COMPONENT : Tests — Week 1 integration
PURPOSE   : Drive the real app through every graph type x every demand-pair
            mode, plus a disconnected graph, and check that graph, pairs,
            summary, and state stay consistent. Also covers the Day 6 reset
            actions and the widget-persistence fix.
INPUTS    : app.py.
OUTPUTS   : pytest results.
DEPENDS ON: pytest, networkx, streamlit.testing, demand_pairs, graph.
WHY       : README Day 6: test each graph type with each demand-pair mode and
            fix state issues before analysis features are added.
"""

from __future__ import annotations

from pathlib import Path

import networkx as nx
import pytest
from streamlit.testing.v1 import AppTest

import config
from dashboard import state as app_state
from demand_pairs.selection import (
    ALL_VALID,
    MANUAL,
    RANDOM,
    all_connected_pairs,
    count_connected_pairs,
    select_random_pairs,
)
from graph.generators import COMPLETE, ERDOS_RENYI, GRID, RANDOM_REGULAR

APP = str(Path(__file__).resolve().parents[1] / "app.py")

GRAPHS = {
    "er": (ERDOS_RENYI, {"n": 15, "p": 0.3, "seed": 3}),
    "regular": (RANDOM_REGULAR, {"n": 12, "d": 3, "seed": 3}),
    "grid": (GRID, {"rows": 3, "cols": 4}),
    "complete": (COMPLETE, {"n": 6}),
    # Measured: 6 components, 17 of 105 possible pairs connected.
    "er-disconnected": (ERDOS_RENYI, {"n": 15, "p": 0.12, "seed": 2}),
}
RANDOM_SEED = 11


def edge_set(G) -> set[tuple[int, int]]:
    return {(min(u, v), max(u, v)) for u, v in G.edges}


def section(at: AppTest, name: str) -> None:
    next(r for r in at.radio if r.label == "Section").set_value(name).run()
    assert not at.exception, at.exception


def generate(at: AppTest, graph_type: str, values: dict) -> None:
    at.selectbox[0].set_value(graph_type).run()
    for name, value in values.items():
        at.number_input(key=f"gen-{graph_type}-{name}").set_value(value)
    at.button[0].click().run()
    assert not at.exception, at.exception


def choose_pairs(at: AppTest, mode: str, G: nx.Graph) -> None:
    at.radio(key="dp-mode").set_value(mode).run()
    if mode == MANUAL:
        valid = all_connected_pairs(G)
        for u, v in {valid[0], valid[-1]}:
            at.selectbox(key="dp-u").set_value(v)  # reversed on purpose
            at.selectbox(key="dp-v").set_value(u)
            at.button(key="dp-add").click().run()
        at.button(key="dp-use-manual").click().run()
    elif mode == RANDOM:
        at.number_input(key="dp-k").set_value(min(5, count_connected_pairs(G)))
        at.number_input(key="dp-seed").set_value(RANDOM_SEED)
        at.button(key="dp-random-go").click().run()
    else:
        at.button(key="dp-all").click().run()
    assert not at.exception, at.exception
    assert not at.error, [e.value for e in at.error]


@pytest.mark.parametrize("mode", [MANUAL, RANDOM, ALL_VALID])
@pytest.mark.parametrize("graph_name", list(GRAPHS))
def test_every_graph_type_with_every_mode(graph_name: str, mode: str) -> None:
    graph_type, values = GRAPHS[graph_name]
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    generate(at, graph_type, values)
    generated = at.session_state[app_state.CURRENT_GRAPH]
    G = generated.graph
    edges_before = edge_set(G)
    version = at.session_state[app_state.GRAPH_VERSION]

    section(at, "Demand Pairs")
    choose_pairs(at, mode, G)
    sel = app_state.get_demand_pairs(at.session_state)
    assert sel is not None and sel.mode == mode

    # Every pair is canonical, in the graph, and connected in the original graph.
    n = G.number_of_nodes()
    for u, v in sel.pairs:
        assert u < v and u in G and v in G
        assert nx.has_path(G, u, v)
    assert len(set(sel.pairs)) == len(sel.pairs)
    assert sel.total_possible_pairs == n * (n - 1) // 2
    assert sel.connected_pairs == count_connected_pairs(G)
    assert sel.policy == config.DEMAND_PAIR_POLICY

    if mode == ALL_VALID:
        assert len(sel) == count_connected_pairs(G)
    elif mode == RANDOM:
        k = min(5, count_connected_pairs(G))
        assert sel.seed == RANDOM_SEED
        assert sel.pairs == select_random_pairs(G, k, RANDOM_SEED).pairs
    else:
        valid = all_connected_pairs(G)
        assert set(sel.pairs) == {valid[0], valid[-1]}

    # Choosing pairs never changes the graph.
    current = at.session_state[app_state.CURRENT_GRAPH]
    assert edge_set(current.graph) == edges_before
    assert at.session_state[app_state.GRAPH_VERSION] == version

    # The sidebar summary reports this exact configuration.
    summary = " ".join(m.value for m in at.sidebar.markdown)
    assert f"**Demand-pair mode:** {mode}" in summary
    assert f"**Selected pairs:** {len(sel)}" in summary
    assert f"**Unreachable pairs excluded:** {sel.unreachable_pairs}" in summary
    assert f"**Vertices / edges:** {n} / {G.number_of_edges()}" in summary

    # Every section still renders with this state.
    for name in config.APP_SECTIONS:
        section(at, name)
    assert app_state.get_demand_pairs(at.session_state) is sel


def test_disconnected_graph_reports_exclusions_everywhere() -> None:
    graph_type, values = GRAPHS["er-disconnected"]
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    generate(at, graph_type, values)
    assert {m.label: m.value for m in at.metric}["Components"] == "6"
    section(at, "Demand Pairs")
    assert any("88 of the 105 possible pairs are unreachable" in w.value for w in at.warning)
    choose_pairs(at, ALL_VALID, at.session_state[app_state.CURRENT_GRAPH].graph)
    sel = app_state.get_demand_pairs(at.session_state)
    assert (len(sel), sel.unreachable_pairs) == (17, 88)


# ---------------------------------------------------------------------------
# Day 6 additions: summary, resets, persistence
# ---------------------------------------------------------------------------
def test_summary_before_any_graph() -> None:
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    assert "none generated yet" in " ".join(m.value for m in at.sidebar.markdown)
    assert at.button(key="reset-graph").disabled
    assert at.button(key="reset-pairs").disabled


def test_summary_shows_graph_seed_and_parameters() -> None:
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    generate(at, RANDOM_REGULAR, {"n": 10, "d": 3, "seed": 21})
    summary = " ".join(m.value for m in at.sidebar.markdown)
    assert "**Graph:** Random regular (n = 10, d = 3)" in summary
    assert "**Graph seed:** 21" in summary
    assert "**Demand pairs:** none selected" in summary


def test_reset_demand_pairs_keeps_graph() -> None:
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    generate(at, COMPLETE, {"n": 5})
    version = at.session_state[app_state.GRAPH_VERSION]
    section(at, "Demand Pairs")
    choose_pairs(at, ALL_VALID, at.session_state[app_state.CURRENT_GRAPH].graph)
    at.button(key="reset-pairs").click().run()
    assert app_state.get_demand_pairs(at.session_state) is None
    assert at.session_state[app_state.GRAPH_VERSION] == version
    assert app_state.get_current_graph(at.session_state) is not None


def test_reset_demand_pairs_clears_manual_list() -> None:
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    generate(at, COMPLETE, {"n": 5})
    section(at, "Demand Pairs")
    at.selectbox(key="dp-u").set_value(0)
    at.selectbox(key="dp-v").set_value(1)
    at.button(key="dp-add").click().run()
    assert not at.button(key="reset-pairs").disabled  # a draft alone enables it
    at.button(key="reset-pairs").click().run()
    assert app_state.get_manual_draft(at.session_state) == ()


def test_reset_graph_clears_everything_and_next_graph_gets_new_version() -> None:
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    generate(at, COMPLETE, {"n": 5})
    section(at, "Demand Pairs")
    choose_pairs(at, ALL_VALID, at.session_state[app_state.CURRENT_GRAPH].graph)
    old_version = at.session_state[app_state.GRAPH_VERSION]
    at.button(key="reset-graph").click().run()
    assert not at.exception
    assert app_state.get_current_graph(at.session_state) is None
    assert app_state.get_demand_pairs(at.session_state) is None
    assert any("Generate a graph" in i.value for i in at.info)
    section(at, "Graph Generation")
    generate(at, COMPLETE, {"n": 5})
    assert at.session_state[app_state.GRAPH_VERSION] == old_version + 1
    assert app_state.get_demand_pairs(at.session_state) is None


def test_mode_and_random_inputs_survive_switching_sections() -> None:
    # Regression: before Day 6, returning to Demand Pairs reset the mode to
    # Manual and the random inputs to defaults, contradicting the stored pairs.
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    generate(at, ERDOS_RENYI, {"n": 20, "p": 0.3, "seed": 1})
    section(at, "Demand Pairs")
    at.radio(key="dp-mode").set_value(RANDOM).run()
    at.number_input(key="dp-k").set_value(4)
    at.number_input(key="dp-seed").set_value(99)
    at.button(key="dp-random-go").click().run()
    section(at, "Graph Generation")
    section(at, "Demand Pairs")
    assert at.radio(key="dp-mode").value == RANDOM
    assert at.number_input(key="dp-k").value == 4
    assert at.number_input(key="dp-seed").value == 99


def test_pair_endpoints_highlighted_on_demand_pairs_page() -> None:
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    generate(at, COMPLETE, {"n": 6})
    section(at, "Demand Pairs")
    at.selectbox(key="dp-u").set_value(0)
    at.selectbox(key="dp-v").set_value(4)
    at.button(key="dp-add").click().run()
    # The drawing reflects the pair added in this same run.
    assert any("Diamonds mark the 2 vertices" in c.value for c in at.caption)


def test_demand_page_reuses_graph_page_positions() -> None:
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    generate(at, GRID, {"rows": 3, "cols": 3})
    next(r for r in at.radio if r.label == "Layout").set_value("Grid").run()
    cached = dict(at.session_state[app_state.POSITIONS])
    section(at, "Demand Pairs")
    assert dict(at.session_state[app_state.POSITIONS]) == cached
    assert any("Layout: Grid" in c.value for c in at.caption)
