"""
COMPONENT : Tests — Day 1 skeleton
PURPOSE   : Verify the Day 1 acceptance checks: modules import independently,
            configuration is consistent, a small graph renders, and the
            Streamlit app runs every section without an exception.
INPUTS    : Project modules.
OUTPUTS   : pytest results.
DEPENDS ON: pytest, networkx, plotly, streamlit.testing.
WHY       : README Day 1 acceptance checks.
"""

from __future__ import annotations

import importlib
import subprocess
import sys
from pathlib import Path

import networkx as nx
import plotly.graph_objects as go
import pytest

import config
from graph.visualization import compute_layout, make_graph_figure

PROJECT_ROOT = Path(__file__).resolve().parents[1]

MODULES = [
    "config",
    "graph",
    "graph.visualization",
    "graph.generators",
    "graph.graph_properties",
    "demand_pairs",
    "criticality",
    "simulation",
    "experiments",
    "dashboard",
    "dashboard.graph_page",
    "dashboard.demand_pairs_page",
    "dashboard.criticality_page",
    "dashboard.deletion_page",
    "dashboard.comparison_page",
]


@pytest.mark.parametrize("module", MODULES)
def test_module_imports_in_fresh_interpreter(module: str) -> None:
    # A fresh interpreter proves the module imports on its own, not only
    # because another test imported its dependencies first.
    result = subprocess.run(
        [sys.executable, "-c", f"import {module}"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


def test_default_config_is_valid() -> None:
    config.validate_config()


def test_app_sections_match_plan() -> None:
    assert config.APP_SECTIONS == (
        "Graph Generation",
        "Demand Pairs",
        "Edge Criticality",
        "Failure Simulation",
        "Experiment Comparison",
    )


@pytest.mark.parametrize(
    "thresholds, message",
    [
        ((), "At least one"),
        ((("A", 5.0, 100.0),), "start at 0%"),
        ((("A", 0.0, 90.0),), "end at 100%"),
        ((("A", 0.0, 50.0), ("B", 40.0, 100.0)), "must meet exactly"),
        ((("A", 0.0, 0.0), ("B", 0.0, 100.0)), "not below"),
    ],
)
def test_invalid_thresholds_give_clear_message(thresholds, message) -> None:
    with pytest.raises(ValueError, match=message):
        config.validate_thresholds(thresholds)


def test_small_graph_renders_with_all_nodes_and_edges() -> None:
    G = nx.Graph([(0, 1), (0, 2), (1, 3), (2, 3)])
    fig = make_graph_figure(G)
    assert isinstance(fig, go.Figure)
    edge_trace, node_trace = fig.data
    # 4 edges, each drawn as x0, x1, None.
    assert len(edge_trace.x) == 3 * G.number_of_edges()
    assert sorted(node_trace.text) == ["0", "1", "2", "3"]


def test_rendering_does_not_mutate_graph() -> None:
    G = nx.Graph([(0, 1), (1, 2)])
    before = (sorted(G.nodes), sorted(G.edges))
    make_graph_figure(G)
    assert (sorted(G.nodes), sorted(G.edges)) == before


def test_layout_is_deterministic() -> None:
    G = nx.cycle_graph(6)
    assert compute_layout(G) == compute_layout(G)


def test_empty_graph_renders() -> None:
    make_graph_figure(nx.Graph())


def test_missing_position_raises_clear_error() -> None:
    G = nx.Graph([(0, 1)])
    with pytest.raises(ValueError, match="No position"):
        make_graph_figure(G, pos={0: (0.0, 0.0)})


@pytest.mark.parametrize("section", config.APP_SECTIONS)
def test_app_renders_each_section_without_exception(section: str) -> None:
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=30)
    at.run()
    assert not at.exception
    at.sidebar.radio[0].set_value(section).run()
    assert not at.exception
    assert not at.error
    assert at.header[0].value == section


def test_graph_page_shows_properties_panel() -> None:
    # Preview diamond: n=4, m=4, density 8/12, average degree 2, connected.
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=30)
    at.run()
    assert not at.exception
    metrics = {m.label: m.value for m in at.metric}
    assert metrics["Vertices"] == "4"
    assert metrics["Edges"] == "4"
    assert metrics["Density"] == "0.667"
    assert metrics["Average degree"] == "2.000"
    assert metrics["Components"] == "1"
    assert metrics["Connected"] == "Yes"
