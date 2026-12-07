"""
COMPONENT : Dashboard — Edge Criticality page
PURPOSE   : Streamlit UI for the Edge Criticality section. Score each edge by removing it alone from the original graph and classify it.
INPUTS    : Streamlit session state (none used yet).
OUTPUTS   : Rendered Streamlit widgets.
DEPENDS ON: streamlit.
WHY       : Day 1 skeleton placeholder so the full workflow is visible; real
            content arrives on Days 7–10.
"""

from __future__ import annotations

import streamlit as st


def render() -> None:
    """Draw the Edge Criticality section (placeholder)."""
    st.header("Edge Criticality")
    st.info("Score each edge by removing it alone from the original graph and classify it. Planned for Days 7–10.")
