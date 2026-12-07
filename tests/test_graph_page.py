"""
COMPONENT : Tests — Graph Generation page
PURPOSE   : Drive the real Streamlit app with AppTest and check the Day 4
            acceptance criteria: all four types render, properties match the
            displayed graph, reruns keep the graph, and seeds behave as
            documented.
INPUTS    : app.py.
OUTPUTS   : pytest results.
DEPENDS ON: pytest, streamlit.testing, graph.graph_properties.
WHY       : README Day 4 acceptance checks.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import config
from dashboard import state as app_state
from graph.generators import COMPLETE, ERDOS_RENYI, GRID, RANDOM_REGULAR
from graph.graph_properties import compute_graph_properties

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def edge_set(G) -> set[tuple[int, int]]:
    return {(min(u, v), max(u, v)) for u, v in G.edges}


def start() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    assert not at.exception
    return at


def generate(at: AppTest, graph_type: str, **values) -> AppTest:
    """Select a type, fill the form inputs, and press Generate graph."""
    at.selectbox[0].set_value(graph_type).run()
    for name, value in values.items():
        at.number_input(key=f"gen-{graph_type}-{name}").set_value(value)
    at.button[0].click().run()
    assert not at.exception
    return at


def current_graph(at: AppTest):
    return at.session_state[app_state.CURRENT_GRAPH]


def shown_metrics(at: AppTest) -> dict[str, str]:
    return {m.label: m.value for m in at.metric}


def test_no_graph_before_generation() -> None:
    at = start()
    assert app_state.CURRENT_GRAPH not in at.session_state
    assert any("Generate graph" in i.value for i in at.info)
    assert not at.metric


@pytest.mark.parametrize(
    "graph_type, values, expected_nodes, expected_edges",
    [
        (ERDOS_RENYI, {"n": 12, "p": 1.0, "seed": 3}, 12, 66),
        (RANDOM_REGULAR, {"n": 10, "d": 4, "seed": 3}, 10, 20),
        (GRID, {"rows": 2, "cols": 3}, 6, 7),
        (COMPLETE, {"n": 5}, 5, 10),
    ],
)
def test_each_type_renders_with_matching_properties(
    graph_type, values, expected_nodes, expected_edges
) -> None:
    at = generate(start(), graph_type, **values)
    generated = current_graph(at)
    assert generated.graph_type == graph_type
    assert len(at.get("plotly_chart")) >= 1  # graph drawing (plus degree chart)

    # The panel must describe the graph that is stored and drawn.
    props = compute_graph_properties(generated.graph)
    metrics = shown_metrics(at)
    assert metrics["Vertices"] == str(props.num_nodes) == str(expected_nodes)
    assert metrics["Edges"] == str(props.num_edges) == str(expected_edges)
    assert metrics["Components"] == str(props.num_components)


def test_default_graph_is_connected() -> None:
    at = start()
    at.button[0].click().run()
    assert current_graph(at).params == {
        "n": config.DEFAULT_NODES,
        "p": config.DEFAULT_ER_PROBABILITY,
    }
    assert shown_metrics(at)["Connected"] == "Yes"


def test_rerun_does_not_change_graph() -> None:
    at = generate(start(), ERDOS_RENYI, n=30, p=0.2, seed=5)
    before = edge_set(current_graph(at).graph)
    version = at.session_state[app_state.GRAPH_VERSION]
    at.run()
    at.run()
    assert edge_set(current_graph(at).graph) == before
    assert at.session_state[app_state.GRAPH_VERSION] == version


def test_editing_inputs_without_submitting_keeps_graph() -> None:
    at = generate(start(), ERDOS_RENYI, n=30, p=0.2, seed=5)
    before = edge_set(current_graph(at).graph)
    at.number_input(key=f"gen-{ERDOS_RENYI}-seed").set_value(6)
    at.run()  # an unrelated rerun, no button press
    assert edge_set(current_graph(at).graph) == before


def test_changing_type_without_submitting_keeps_graph() -> None:
    at = generate(start(), COMPLETE, n=6)
    at.selectbox[0].set_value(GRID).run()
    assert current_graph(at).graph_type == COMPLETE
    assert any("previously generated" in c.value for c in at.caption)


def test_same_seed_reproduces_and_new_seed_changes_graph() -> None:
    at = generate(start(), ERDOS_RENYI, n=30, p=0.2, seed=5)
    first = edge_set(current_graph(at).graph)
    generate(at, ERDOS_RENYI, seed=5)
    assert edge_set(current_graph(at).graph) == first
    generate(at, ERDOS_RENYI, seed=6)
    assert edge_set(current_graph(at).graph) != first


def test_seed_and_parameters_are_displayed() -> None:
    at = generate(start(), RANDOM_REGULAR, n=12, d=3, seed=77)
    text = " ".join(m.value for m in at.markdown)
    assert "Random regular" in text
    assert "Vertices n:** 12" in text and "Degree d:** 3" in text
    assert "Graph seed:** 77" in text


def test_deterministic_type_shows_seed_not_used() -> None:
    at = generate(start(), GRID, rows=3, cols=3)
    text = " ".join(m.value for m in at.markdown)
    assert "not used (deterministic)" in text
    assert current_graph(at).seed is None


def test_invalid_input_shows_error_and_keeps_previous_graph() -> None:
    at = generate(start(), COMPLETE, n=6)
    before = current_graph(at)
    generate(at, RANDOM_REGULAR, n=5, d=3, seed=1)  # n*d odd
    assert any("must be even" in e.value for e in at.error)
    assert current_graph(at) is before


def test_grid_too_large_shows_error() -> None:
    at = generate(start(), GRID, rows=20, cols=20)
    assert any("application limit" in e.value for e in at.error)
    assert app_state.CURRENT_GRAPH not in at.session_state


def test_layout_switch_keeps_graph_and_positions() -> None:
    at = generate(start(), GRID, rows=3, cols=4)
    before = edge_set(current_graph(at).graph)
    layout = next(r for r in at.radio if r.label == "Layout")
    assert GRID in layout.options  # grid layout offered for grids
    layout.set_value("Circular").run()
    assert not at.exception
    assert edge_set(current_graph(at).graph) == before
    positions = at.session_state[app_state.POSITIONS]
    cached = dict(positions)
    at.run()
    assert at.session_state[app_state.POSITIONS] == cached  # stable across reruns


def test_grid_layout_not_offered_for_other_types() -> None:
    at = generate(start(), COMPLETE, n=5)
    layout = next(r for r in at.radio if r.label == "Layout")
    assert "Grid" not in layout.options


def test_large_graph_hides_labels_with_note() -> None:
    at = generate(start(), COMPLETE, n=config.MAX_LABELLED_NODES + 1)
    assert any("labels are hidden" in c.value for c in at.caption)


def test_graph_survives_switching_sections() -> None:
    at = generate(start(), ERDOS_RENYI, n=25, p=0.3, seed=9)
    before = edge_set(current_graph(at).graph)
    section = next(r for r in at.radio if r.label == "Section")
    section.set_value("Demand Pairs").run()
    section = next(r for r in at.radio if r.label == "Section")
    section.set_value("Graph Generation").run()
    assert not at.exception
    assert edge_set(current_graph(at).graph) == before
    assert shown_metrics(at)["Vertices"] == "25"
