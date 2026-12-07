"""
COMPONENT : Streamlit app (entry point)
PURPOSE   : Top-level navigation between the five GraphGuard sections.
INPUTS    : User interaction via Streamlit.
OUTPUTS   : The rendered application.
DEPENDS ON: streamlit, config, dashboard.* page modules.
WHY       : Single entry point: `streamlit run app.py`. Keeps navigation and
            error handling here so page modules contain only their own UI.
"""

from __future__ import annotations

import streamlit as st

import config
from dashboard import (
    comparison_page,
    criticality_page,
    deletion_page,
    demand_pairs_page,
    graph_page,
)

PAGES = {
    "Graph Generation": graph_page.render,
    "Demand Pairs": demand_pairs_page.render,
    "Edge Criticality": criticality_page.render,
    "Failure Simulation": deletion_page.render,
    "Experiment Comparison": comparison_page.render,
}


def main() -> None:
    """Configure the page, validate configuration, and render the chosen section."""
    st.set_page_config(page_title="GraphGuard", layout="wide")
    st.title("GraphGuard")
    st.caption(
        "Critical edge analytics and failure simulation for undirected, "
        "unweighted, simple graphs."
    )

    # Fail early with a readable message if the configuration is inconsistent.
    try:
        config.validate_config()
    except ValueError as exc:
        st.error(f"Configuration error: {exc}")
        st.stop()

    section = st.sidebar.radio("Section", list(PAGES))

    # DECISION: catch errors at the page boundary so a user never sees a bare
    # traceback (CLAUDE.md section 9). The details stay available for debugging;
    # the error is shown, not hidden.
    try:
        PAGES[section]()
    except ValueError as exc:
        st.error(f"Invalid input: {exc}")
    except Exception as exc:  # noqa: BLE001 — reported to the user, not swallowed
        st.error(f"Unexpected error in '{section}': {exc}")
        with st.expander("Technical details"):
            st.exception(exc)


if __name__ == "__main__":
    main()
