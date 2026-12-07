"""
COMPONENT : Dashboard — Demand Pairs page
PURPOSE   : Streamlit UI to choose demand pairs manually, randomly with a
            demand-pair seed, or as all valid pairs, and to show the current
            selection.
INPUTS    : User input; the current graph and selection from dashboard.state.
OUTPUTS   : Rendered widgets; the selection stored in session state.
DEPENDS ON: streamlit, pandas, config, demand_pairs, dashboard.state.
WHY       : Criticality is defined relative to the selected pairs, so the
            user must see and control exactly which pairs are used, how many
            were excluded as unreachable, and which seed produced them.
"""

from __future__ import annotations

import networkx as nx
import pandas as pd
import streamlit as st

import config
from dashboard import state as app_state
from demand_pairs.selection import (
    ALL_VALID,
    MANUAL,
    RANDOM,
    DemandPairSelection,
    add_manual_pair,
    count_connected_pairs,
    count_possible_pairs,
    remove_manual_pairs,
    select_all_valid_pairs,
    select_manual_pairs,
    select_random_pairs,
)
from demand_pairs.validation import Pair


def pairs_table(pairs: tuple[Pair, ...]) -> pd.DataFrame:
    """Pairs as a two-column table (index from 1 for readability)."""
    df = pd.DataFrame(list(pairs), columns=["source", "target"])
    df.index = range(1, len(df) + 1)
    return df


def _apply(selection: DemandPairSelection) -> None:
    app_state.set_demand_pairs(st.session_state, selection)
    st.success(f"Demand pairs set: {len(selection)} pairs ({selection.mode}).")


def render_graph_summary(G: nx.Graph) -> int:
    """Show pair counts for the current graph; return the number of valid pairs."""
    possible = count_possible_pairs(G)
    valid = count_connected_pairs(G)
    st.markdown(
        f"Current graph: **{G.number_of_nodes()} vertices, {G.number_of_edges()} edges**. "
        f"Possible pairs n(n−1)/2 = **{possible}**; valid (connected) pairs = **{valid}**."
    )
    if valid < possible:
        st.warning(
            f"{possible - valid} of the {possible} possible pairs are unreachable "
            f"in the original graph and are excluded. {config.DEMAND_PAIR_POLICY_TEXT}"
        )
    else:
        st.caption(config.DEMAND_PAIR_POLICY_TEXT)
    return valid


def render_manual(G: nx.Graph) -> None:
    """Add pairs one at a time, review and remove them, then apply."""
    nodes = sorted(G.nodes)
    with st.form("dp-manual-add", clear_on_submit=False):
        c1, c2 = st.columns(2)
        u = c1.selectbox("Vertex u", nodes, index=0, key="dp-u")
        v = c2.selectbox("Vertex v", nodes, index=min(1, len(nodes) - 1), key="dp-v")
        added = st.form_submit_button("Add pair", key="dp-add")
    if added:
        try:
            draft = add_manual_pair(G, app_state.get_manual_draft(st.session_state), u, v)
        except ValueError as exc:
            st.error(str(exc))
        else:
            app_state.set_manual_draft(st.session_state, draft)

    draft = app_state.get_manual_draft(st.session_state)
    if not draft:
        st.caption("No pairs added yet. (u, v) and (v, u) are the same pair.")
        return

    st.markdown(f"**Pairs to use ({len(draft)})**")
    st.dataframe(pairs_table(draft), width="stretch", height=min(35 * len(draft) + 38, 300))

    to_remove = st.multiselect(
        "Select pairs to remove", draft, format_func=lambda p: f"({p[0]}, {p[1]})"
    )
    c1, c2, c3 = st.columns(3)
    if c1.button("Remove selected", key="dp-remove", disabled=not to_remove):
        app_state.set_manual_draft(st.session_state, remove_manual_pairs(draft, to_remove))
        st.rerun()
    if c2.button("Clear list", key="dp-clear-draft"):
        app_state.set_manual_draft(st.session_state, ())
        st.rerun()
    if c3.button(f"Use these {len(draft)} pairs", key="dp-use-manual", type="primary"):
        try:
            _apply(select_manual_pairs(G, draft))
        except ValueError as exc:
            st.error(str(exc))


def render_random(G: nx.Graph, valid: int) -> None:
    """Sample k valid pairs with the demand-pair seed."""
    if valid == 0:
        st.info("This graph has no connected pairs to sample from.")
        return
    with st.form("dp-random"):
        k = st.number_input(
            "Number of pairs k",
            min_value=1,
            max_value=valid,
            value=min(config.DEFAULT_RANDOM_PAIR_COUNT, valid),
            step=1,
            key="dp-k",
            help=f"Between 1 and {valid}, the number of valid pairs in this graph.",
        )
        seed = st.number_input(
            "Demand-pair seed",
            min_value=0,
            max_value=2**31 - 1,
            value=config.DEFAULT_DEMAND_PAIR_SEED,
            step=1,
            key="dp-seed",
            help="Controls pair selection only. It never changes the graph.",
        )
        submitted = st.form_submit_button("Select random pairs", type="primary", key="dp-random-go")
    if submitted:
        try:
            _apply(select_random_pairs(G, int(k), int(seed)))
        except ValueError as exc:
            st.error(str(exc))


def render_all_valid(G: nx.Graph, valid: int) -> None:
    """Select every valid pair, showing the count before applying."""
    possible = count_possible_pairs(G)
    excluded = possible - valid
    st.markdown(
        f"This selects **{valid}** pairs: all {possible} possible pairs"
        + (f", minus {excluded} unreachable." if excluded else ".")
    )
    st.caption(
        "All-pairs mode measures edge importance for every connected pair of "
        "this graph. It is still specific to this graph, not a universal score."
    )
    if valid > config.LARGE_PAIR_WARNING_THRESHOLD:
        st.warning(
            f"{valid} pairs is a large demand set. Later per-edge analysis "
            "recomputes distances for every pair after each edge removal, so it "
            "will take noticeably longer."
        )
    if st.button(
        "Select all valid pairs", key="dp-all", type="primary", disabled=valid == 0
    ):
        _apply(select_all_valid_pairs(G))


def render_current_selection() -> None:
    """Show the stored selection, its provenance, and its pairs."""
    st.subheader("Current demand pairs")
    selection = app_state.get_demand_pairs(st.session_state)
    if selection is None:
        st.info("No demand pairs selected for this graph yet.")
        return

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Mode", selection.mode)
    c2.metric("Pairs", len(selection))
    c3.metric("Demand-pair seed", selection.seed if selection.seed is not None else "not used")
    c4.metric("Unreachable pairs excluded", selection.unreachable_pairs)
    st.caption(f"Policy: {config.DEMAND_PAIR_POLICY_TEXT}")
    st.dataframe(pairs_table(selection.pairs), width="stretch", height=300)
    if st.button("Clear demand pairs", key="dp-clear"):
        app_state.clear_demand_pairs(st.session_state)
        st.rerun()


def render() -> None:
    """Draw the Demand Pairs section."""
    st.header("Demand Pairs")
    generated = app_state.get_current_graph(st.session_state)
    if generated is None:
        st.info("Generate a graph in **Graph Generation** first.")
        return
    G = generated.graph

    valid = render_graph_summary(G)
    mode = st.radio("Selection mode", config.DEMAND_PAIR_MODES, horizontal=True, key="dp-mode")
    if mode == MANUAL:
        render_manual(G)
    elif mode == RANDOM:
        render_random(G, valid)
    elif mode == ALL_VALID:
        render_all_valid(G, valid)

    st.divider()
    render_current_selection()
