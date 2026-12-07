"""
COMPONENT : Dashboard — Graph Generation page
PURPOSE   : Streamlit UI to choose a graph family and parameters, generate the
            graph on request, draw it, and show its configuration and
            properties.
INPUTS    : User input; Streamlit session state (via dashboard.state).
OUTPUTS   : Rendered widgets; the generated graph stored in session state.
DEPENDS ON: streamlit, plotly, config, graph.generators,
            graph.graph_properties, graph.visualization, dashboard.state.
WHY       : First step of the GraphGuard workflow. The graph must stay fixed
            across reruns and change only when the user explicitly generates a
            new one, because every later analysis refers to it.
"""

from __future__ import annotations

from typing import Any

import plotly.graph_objects as go
import streamlit as st

import config
from dashboard import state as app_state
from graph.generators import (
    COMPLETE,
    ERDOS_RENYI,
    GRID,
    RANDOM_REGULAR,
    SEEDED_FAMILIES,
    GeneratedGraph,
    generate_graph,
)
from graph.graph_properties import GraphProperties, compute_graph_properties
from graph.visualization import available_layouts, make_graph_figure

SELECTED_TYPE = "selected_graph_type"

PARAM_LABELS = {
    "n": "Vertices n",
    "p": "Edge probability p",
    "d": "Degree d",
    "rows": "Rows",
    "cols": "Columns",
}

DEFAULT_PARAMS: dict[str, dict[str, Any]] = {
    ERDOS_RENYI: {"n": config.DEFAULT_NODES, "p": config.DEFAULT_ER_PROBABILITY},
    RANDOM_REGULAR: {"n": config.DEFAULT_NODES, "d": config.DEFAULT_REGULAR_DEGREE},
    GRID: {"rows": config.DEFAULT_GRID_ROWS, "cols": config.DEFAULT_GRID_COLS},
    COMPLETE: {"n": config.DEFAULT_NODES},
}


def format_optional(value: float | int | None, digits: int = 3) -> str:
    """Format a possibly-undefined metric; None is shown as 'N/A'."""
    if value is None:
        return "N/A"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def describe_params(generated: GeneratedGraph) -> str:
    """One-line human-readable parameter summary, e.g. 'n = 20, p = 0.2'."""
    return ", ".join(f"{k} = {v}" for k, v in generated.params.items())


def _parameter_inputs(graph_type: str, defaults: dict[str, Any]) -> dict[str, Any]:
    """Draw the inputs for one family inside the form and return their values."""
    params: dict[str, Any] = {}
    key = f"gen-{graph_type}"
    if "n" in defaults:
        params["n"] = st.number_input(
            PARAM_LABELS["n"],
            min_value=config.MIN_NODES,
            max_value=config.MAX_NODES,
            value=int(defaults["n"]),
            step=1,
            key=f"{key}-n",
            help=f"Application limit: {config.MIN_NODES}–{config.MAX_NODES} vertices.",
        )
    if graph_type == ERDOS_RENYI:
        params["p"] = st.number_input(
            PARAM_LABELS["p"],
            min_value=0.0,
            max_value=1.0,
            value=float(defaults["p"]),
            step=0.01,
            format="%.3f",
            key=f"{key}-p",
            help="Each possible edge is included independently with probability p.",
        )
    elif graph_type == RANDOM_REGULAR:
        params["d"] = st.number_input(
            PARAM_LABELS["d"],
            min_value=0,
            max_value=config.MAX_NODES - 1,
            value=int(defaults["d"]),
            step=1,
            key=f"{key}-d",
            help="Every vertex gets exactly d neighbours. Requires d < n and n·d even.",
        )
    elif graph_type == GRID:
        for name in ("rows", "cols"):
            params[name] = st.number_input(
                PARAM_LABELS[name],
                min_value=1,
                max_value=config.MAX_GRID_DIMENSION,
                value=int(defaults[name]),
                step=1,
                key=f"{key}-{name}",
            )
        st.caption(
            f"Each side 1–{config.MAX_GRID_DIMENSION}; rows × columns must not "
            f"exceed {config.MAX_NODES} vertices."
        )
    return params


def render_generation_controls() -> None:
    """Graph-type choice plus a form that generates a graph only on submit."""
    current = app_state.get_current_graph(st.session_state)
    stored_type = st.session_state.get(
        SELECTED_TYPE, current.graph_type if current else config.GRAPH_TYPES[0]
    )
    graph_type = st.selectbox(
        "Graph type",
        config.GRAPH_TYPES,
        index=config.GRAPH_TYPES.index(stored_type),
    )
    st.session_state[SELECTED_TYPE] = graph_type

    # Prefill with the current graph's settings when the type matches, so
    # returning to this page shows the inputs that produced the graph.
    same_type = current is not None and current.graph_type == graph_type
    defaults = current.params if same_type else DEFAULT_PARAMS[graph_type]
    default_seed = (
        current.seed
        if same_type and current.seed is not None
        else config.DEFAULT_GRAPH_SEED
    )

    # DECISION: a form, so editing a parameter never regenerates the graph by
    # itself; only the Generate button does (README Day 4).
    with st.form(f"generate-{graph_type}"):
        params = _parameter_inputs(graph_type, defaults)
        seed = None
        if graph_type in SEEDED_FAMILIES:
            # DECISION: the UI always uses a fixed integer seed so every graph
            # generated here can be reproduced.
            seed = st.number_input(
                "Graph seed",
                min_value=0,
                max_value=2**31 - 1,
                value=int(default_seed),
                step=1,
                key=f"gen-{graph_type}-seed",
                help="Controls graph generation only. Same seed and parameters "
                "give the same graph.",
            )
        else:
            st.caption("This graph type is deterministic, so it uses no seed.")
        submitted = st.form_submit_button("Generate graph", type="primary")

    if submitted:
        try:
            generated = generate_graph(graph_type, params, seed)
        except ValueError as exc:
            st.error(f"Could not generate the graph: {exc} The previous graph is unchanged.")
        else:
            app_state.set_current_graph(st.session_state, generated)
            st.success(f"Generated graph: {graph_type} ({describe_params(generated)}).")


def render_configuration(generated: GeneratedGraph) -> None:
    """Show everything needed to reproduce the displayed graph."""
    st.subheader("Configuration")
    st.markdown(f"**Graph type:** {generated.graph_type}")
    for name, value in generated.params.items():
        st.markdown(f"**{PARAM_LABELS[name]}:** {value}")
    if generated.graph_type in SEEDED_FAMILIES:
        st.markdown(f"**Graph seed:** {generated.seed}")
    else:
        st.markdown("**Graph seed:** not used (deterministic)")
    st.caption(f"Graph version {app_state.get_graph_version(st.session_state)} in this session.")


def render_graph_view(generated: GeneratedGraph) -> None:
    """Layout selector and the graph drawing."""
    G = generated.graph
    options = available_layouts(G)
    stored = st.session_state.get(app_state.LAYOUT, config.DEFAULT_LAYOUT)
    layout = st.radio(
        "Layout",
        options,
        index=options.index(stored) if stored in options else 0,
        horizontal=True,
    )
    st.session_state[app_state.LAYOUT] = layout

    pos = app_state.get_positions(st.session_state, layout)
    st.plotly_chart(make_graph_figure(G, pos), width="stretch")
    if G.number_of_nodes() > config.MAX_LABELLED_NODES:
        st.caption(
            f"Vertex labels are hidden above {config.MAX_LABELLED_NODES} vertices; "
            "hover over a vertex to see its id and degree."
        )


def render_graph_properties(props: GraphProperties) -> None:
    """Show the properties panel for a graph."""
    st.subheader("Graph properties")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Vertices", props.num_nodes)
    c2.metric("Edges", props.num_edges)
    c3.metric("Density", format_optional(props.density))
    c4.metric("Average degree", format_optional(props.average_degree))

    c5, c6, c7, c8 = st.columns(4)
    c5.metric("Min degree", format_optional(props.min_degree))
    c6.metric("Max degree", format_optional(props.max_degree))
    c7.metric("Components", props.num_components)
    c8.metric("Connected", "Yes" if props.is_connected else "No")

    st.caption(
        "Density = 2|E| / (n(n−1)), defined for n ≥ 2. "
        "Average degree = 2|E| / n. N/A means the value is undefined for this graph."
    )

    if not props.is_connected and props.num_nodes > 0:
        st.warning(
            f"This graph has {props.num_components} connected components "
            f"(sizes: {', '.join(map(str, props.component_sizes))}). "
            "Vertices in different components have no shortest path between them."
        )

    if props.degree_distribution:
        fig = go.Figure(
            go.Bar(
                x=list(props.degree_distribution.keys()),
                y=list(props.degree_distribution.values()),
                hovertemplate="degree %{x}: %{y} vertices<extra></extra>",
            )
        )
        fig.update_layout(
            title="Degree distribution",
            xaxis_title="Degree",
            yaxis_title="Number of vertices",
            height=300,
            margin={"l": 10, "r": 10, "t": 40, "b": 10},
        )
        st.plotly_chart(fig, width="stretch")


def render() -> None:
    """Draw the Graph Generation section."""
    st.header("Graph Generation")
    render_generation_controls()

    generated = app_state.get_current_graph(st.session_state)
    if generated is None:
        st.info("Choose a graph type and parameters, then press **Generate graph**.")
        return

    if st.session_state.get(SELECTED_TYPE) != generated.graph_type:
        st.caption(
            f"Still showing the previously generated {generated.graph_type} graph. "
            "Press **Generate graph** to replace it."
        )

    view_col, config_col = st.columns([3, 1])
    with view_col:
        render_graph_view(generated)
    with config_col:
        render_configuration(generated)
    render_graph_properties(compute_graph_properties(generated.graph))
