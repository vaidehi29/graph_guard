"""
COMPONENT : Configuration
PURPOSE   : Central defaults, validation limits, criticality thresholds, and
            storage paths for GraphGuard.
INPUTS    : None (pure constants plus small validation helpers).
OUTPUTS   : Module-level constants; `validate_config()` raises ValueError on
            an inconsistent configuration.
DEPENDS ON: Python standard library only.
WHY       : CLAUDE.md requires graph parameters, thresholds, and seed
            configuration to live in one configuration layer instead of being
            scattered as literals across UI and algorithm code.
"""

from __future__ import annotations

from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PROJECT_ROOT: Path = Path(__file__).resolve().parent
EXPERIMENTS_DIR: Path = PROJECT_ROOT / "data" / "experiments"

# ---------------------------------------------------------------------------
# Graph families (fixed initial scope: CLAUDE.md section 1.2)
# ---------------------------------------------------------------------------
GRAPH_TYPES: tuple[str, ...] = (
    "Erdős–Rényi",
    "Random regular",
    "Grid",
    "Complete",
)

# DECISION: UI limits are product limits for responsiveness, not mathematical
# limits. They must be shown in the UI wherever they are enforced (CLAUDE.md
# section 9: never silently cap). Values are provisional until Day 19
# profiling. TODO: replace with measured limits after Day 19.
MIN_NODES: int = 1
MAX_NODES: int = 200
MAX_GRID_DIMENSION: int = 30

DEFAULT_NODES: int = 20
# DECISION: 0.25, not 0.2, so the default graph (n=20, seed 42) is connected
# (CLAUDE.md 1.2). Measured 2026-12-07: p=0.2 with seed 42 gave 2 components;
# p=0.25 is connected for seed 42 and for 92 of seeds 0-99.
DEFAULT_ER_PROBABILITY: float = 0.25
DEFAULT_REGULAR_DEGREE: int = 3
DEFAULT_GRID_ROWS: int = 4
DEFAULT_GRID_COLS: int = 5

# ---------------------------------------------------------------------------
# Seeds: three independent seeds (CLAUDE.md section 4.4)
# ---------------------------------------------------------------------------
DEFAULT_GRAPH_SEED: int = 42
DEFAULT_DEMAND_PAIR_SEED: int = 7
DEFAULT_EDGE_DELETION_SEED: int = 123

# ---------------------------------------------------------------------------
# Demand pairs
# ---------------------------------------------------------------------------
DEMAND_PAIR_MODES: tuple[str, ...] = (
    "Manual selection",
    "Random selection",
    "Select all valid pairs",
)
DEFAULT_RANDOM_PAIR_COUNT: int = 10

# DECISION: one policy for every mode (CLAUDE.md 1.3, README Day 5): a demand
# pair is valid only if its two vertices are connected in the original graph.
# All-pairs mode reports how many possible pairs were excluded; random mode
# samples only valid pairs; manual mode rejects an unreachable pair with a
# message. Stored with every selection so saved experiments record it.
DEMAND_PAIR_POLICY: str = "connected-in-original-graph"
DEMAND_PAIR_POLICY_TEXT: str = (
    "Only pairs whose vertices are connected in the original graph are used. "
    "Pairs in different components have no shortest path, so they are "
    "excluded and counted separately."
)

# Pair counts above this show a warning that later per-edge analysis will be
# slower. Not a cap: the selection is still allowed.
# TODO: replace with a measured threshold after Day 19 profiling.
LARGE_PAIR_WARNING_THRESHOLD: int = 5000

# ---------------------------------------------------------------------------
# Criticality categories (CLAUDE.md section 4.3)
# ---------------------------------------------------------------------------
# Each entry is (category, lower bound inclusive, upper bound exclusive) on the
# affected-pair percentage. The top category's upper bound is inclusive of
# 100% -- handled explicitly by the classifier (Day 10), not by this table.
# DECISION: product defaults, not universal mathematical thresholds.
DEFAULT_CATEGORY_THRESHOLDS: tuple[tuple[str, float, float], ...] = (
    ("Not Important", 0.0, 10.0),
    ("Important", 10.0, 40.0),
    ("Critical", 40.0, 75.0),
    ("Highly Critical", 75.0, 100.0),
)

CATEGORY_COLORS: dict[str, str] = {
    "Highly Critical": "red",
    "Critical": "orange",
    "Important": "gold",  # "yellow" is hard to read on a white background
    "Not Important": "green",
}

# ---------------------------------------------------------------------------
# Graph drawing (Day 4)
# ---------------------------------------------------------------------------
# DECISION: above this many vertices, vertex labels are hidden because they
# overlap and become unreadable; every vertex id stays available on hover.
MAX_LABELLED_NODES: int = 60
DEFAULT_LAYOUT: str = "Spring"

# ---------------------------------------------------------------------------
# Application sections (Day 1 skeleton)
# ---------------------------------------------------------------------------
APP_SECTIONS: tuple[str, ...] = (
    "Graph Generation",
    "Demand Pairs",
    "Edge Criticality",
    "Failure Simulation",
    "Experiment Comparison",
)


def validate_thresholds(
    thresholds: tuple[tuple[str, float, float], ...],
) -> None:
    """Check that category thresholds are ordered, contiguous, and cover 0-100.

    Raises:
        ValueError: with a human-readable message describing the first problem.
    """
    if not thresholds:
        raise ValueError("At least one criticality category is required.")
    if thresholds[0][1] != 0.0:
        raise ValueError(
            f"The lowest category must start at 0%, not {thresholds[0][1]}%."
        )
    if thresholds[-1][2] != 100.0:
        raise ValueError(
            f"The highest category must end at 100%, not {thresholds[-1][2]}%."
        )
    for name, low, high in thresholds:
        if not low < high:
            raise ValueError(
                f"Category '{name}' has lower bound {low}% not below "
                f"upper bound {high}%."
            )
    for (prev_name, _, prev_high), (name, low, _) in zip(
        thresholds, thresholds[1:]
    ):
        if prev_high != low:
            raise ValueError(
                f"Categories '{prev_name}' and '{name}' must meet exactly: "
                f"{prev_high}% vs {low}%."
            )


def validate_config() -> None:
    """Validate the module defaults; raise ValueError if they are inconsistent."""
    if not 1 <= MIN_NODES <= DEFAULT_NODES <= MAX_NODES:
        raise ValueError("Node defaults must satisfy 1 <= MIN <= DEFAULT <= MAX.")
    if not 0.0 <= DEFAULT_ER_PROBABILITY <= 1.0:
        raise ValueError("Default ER probability must lie in [0, 1].")
    if not 0 <= DEFAULT_REGULAR_DEGREE < DEFAULT_NODES:
        raise ValueError("Default regular degree must satisfy 0 <= d < n.")
    if (DEFAULT_NODES * DEFAULT_REGULAR_DEGREE) % 2 != 0:
        raise ValueError("Default n * d must be even for a random regular graph.")
    if not (
        1 <= DEFAULT_GRID_ROWS <= MAX_GRID_DIMENSION
        and 1 <= DEFAULT_GRID_COLS <= MAX_GRID_DIMENSION
    ):
        raise ValueError("Default grid dimensions must be positive and within limits.")
    if DEFAULT_GRID_ROWS * DEFAULT_GRID_COLS > MAX_NODES:
        raise ValueError("Default grid must not exceed the node limit.")
    if MAX_LABELLED_NODES < 1:
        raise ValueError("MAX_LABELLED_NODES must be at least 1.")
    validate_thresholds(DEFAULT_CATEGORY_THRESHOLDS)
    if set(CATEGORY_COLORS) != {name for name, _, _ in DEFAULT_CATEGORY_THRESHOLDS}:
        raise ValueError("Every category needs exactly one colour.")
