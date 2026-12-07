"""
COMPONENT : Dashboard — Failure Simulation page
PURPOSE   : Streamlit UI for the Failure Simulation section. Delete edges manually or with a seed and measure the combined impact.
INPUTS    : Streamlit session state (none used yet).
OUTPUTS   : Rendered Streamlit widgets.
DEPENDS ON: streamlit.
WHY       : Day 1 skeleton placeholder so the full workflow is visible; real
            content arrives on Days 11–13.
"""

from __future__ import annotations

import streamlit as st


def render() -> None:
    """Draw the Failure Simulation section (placeholder)."""
    st.header("Failure Simulation")
    st.info("Delete edges manually or with a seed and measure the combined impact. Planned for Days 11–13.")
