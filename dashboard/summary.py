"""
COMPONENT : Dashboard — configuration summary
PURPOSE   : A compact sidebar summary of the current graph and demand-pair
            configuration, with Reset graph and Reset demand pairs actions.
INPUTS    : Streamlit session state (via dashboard.state).
OUTPUTS   : Sidebar widgets; resets modify session state.
DEPENDS ON: streamlit, graph.generators, dashboard.state.
WHY       : README Day 6: the user must be able to see, on every page,
            exactly which graph and which demand pairs the analysis uses, and
            everything needed to reproduce them.
"""

from __future__ import annotations

import streamlit as st

from dashboard import state as app_state
from graph.generators import SEEDED_FAMILIES


def summary_lines(state) -> list[str]:
    """The summary as markdown lines, built from state alone (testable)."""
    generated = app_state.get_current_graph(state)
    if generated is None:
        return ["**Graph:** none generated yet"]

    G = generated.graph
    params = ", ".join(f"{k} = {v}" for k, v in generated.params.items())
    seed = generated.seed if generated.graph_type in SEEDED_FAMILIES else "not used"
    lines = [
        f"**Graph:** {generated.graph_type} ({params})",
        f"**Graph seed:** {seed}",
        f"**Vertices / edges:** {G.number_of_nodes()} / {G.number_of_edges()}",
    ]

    selection = app_state.get_demand_pairs(state)
    if selection is None:
        lines.append("**Demand pairs:** none selected")
        return lines
    lines += [
        f"**Demand-pair mode:** {selection.mode}",
        f"**Demand-pair seed:** {selection.seed if selection.seed is not None else 'not used'}",
        f"**Selected pairs:** {len(selection)}",
        f"**Unreachable pairs excluded:** {selection.unreachable_pairs}",
    ]
    return lines


def render_summary() -> None:
    """Draw the summary and the reset actions in the sidebar."""
    with st.sidebar:
        st.divider()
        st.subheader("Current configuration")
        st.markdown("  \n".join(summary_lines(st.session_state)))

        has_graph = app_state.get_current_graph(st.session_state) is not None
        has_pairs = app_state.get_demand_pairs(st.session_state) is not None
        has_draft = bool(app_state.get_manual_draft(st.session_state))
        c1, c2 = st.columns(2)
        if c1.button("Reset graph", key="reset-graph", disabled=not has_graph,
                     help="Remove the graph and its demand pairs."):
            app_state.reset_graph(st.session_state)
            st.rerun()
        if c2.button("Reset demand pairs", key="reset-pairs",
                     disabled=not (has_pairs or has_draft),
                     help="Remove the selected pairs and the manual list; keep the graph."):
            app_state.reset_demand_pairs(st.session_state)
            st.rerun()
