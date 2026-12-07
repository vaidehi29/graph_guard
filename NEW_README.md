# GraphGuard — Setup, Status, and Notes

`README.md` is the fixed three-week development plan and is not edited.
This file records everything the plan says to add to the README:
installation, how to run, current status, and decisions.

## Requirements

- Python 3.10 (tested with 3.10.11 on Windows 11)
- Packages pinned in `requirements.txt`: NetworkX, NumPy, pandas, Plotly,
  Streamlit, pytest

## Installation

Create a virtual environment and install the pinned packages.

**Windows (PowerShell)**

```powershell
python -m venv $HOME\.venvs\graphguard
& $HOME\.venvs\graphguard\Scripts\Activate.ps1
pip install -r requirements.txt
```

**macOS / Linux**

```bash
python3 -m venv ~/.venvs/graphguard
source ~/.venvs/graphguard/bin/activate
pip install -r requirements.txt
```

> The environment lives outside the project folder because the project sits
> inside OneDrive, which would otherwise try to sync thousands of package
> files. A `.venv/` inside the project also works and is git-ignored.

## Running the application

From the project root, with the environment activated:

```bash
streamlit run app.py
```

Then open the local URL Streamlit prints (by default http://localhost:8501).

## Running the tests

```bash
pytest
```

`pytest.ini` puts the project root on the import path and points pytest at
`tests/`.

## Project layout (current)

```text
app.py                 Streamlit entry point and section navigation
config.py              Defaults, UI limits, seeds, category thresholds
requirements.txt       Pinned dependencies
pytest.ini             Test configuration
graph/                 Graph generators, properties, visualization
demand_pairs/          Demand-pair selection (Day 5)
criticality/           Per-edge scoring and classification (Days 7–10)
simulation/            Edge deletion and impact analysis (Days 11–13)
experiments/           Save/load, comparison, export (Days 14–17)
dashboard/             One Streamlit page module per section
data/experiments/      Saved experiments (contents git-ignored)
tests/                 pytest suite
```

## Status

### Day 1 — repository setup and application skeleton: complete

| Plan item | Result |
|---|---|
| Virtual environment and dependencies | Created; versions pinned in `requirements.txt` |
| Module structure | Packages created for all six components; algorithm modules arrive on their scheduled days |
| `app.py` with five sections | Graph Generation, Demand Pairs, Edge Criticality, Failure Simulation, Experiment Comparison |
| Configuration module | `config.py` with defaults, provisional UI limits, three independent seeds, category thresholds, and validation |
| Install / run documentation | This file |

Acceptance checks (all **measured**, 2026-12-07):

- `streamlit run app.py` starts; the health endpoint returned `ok` and the
  page returned HTTP 200.
- Every package and module imports on its own in a fresh interpreter
  (13 import tests).
- A small hand-built diamond graph renders on the Graph Generation page.
- Every section renders with no exception or error (Streamlit `AppTest`).
- Invalid configuration produces a clear message: inconsistent thresholds
  raise a descriptive `ValueError`, and `app.py` shows errors with
  `st.error` instead of a bare traceback. Real user inputs arrive with the
  Day 2 generators.
- `pytest`: **30 passed**.

## Design decisions so far

- **Configuration layer.** All defaults, limits, seeds, and thresholds live
  in `config.py`. `MAX_NODES = 200` and `MAX_GRID_DIMENSION = 30` are
  provisional responsiveness limits, not mathematical ones.
  TODO: replace with measured limits after the Day 19 profiling.
- **Three independent seeds.** Graph seed (42), demand-pair seed (7), and
  edge-deletion seed (123) are separate defaults, as the plan requires.
- **Category thresholds.** Stored as `[lower, upper)` bands. The top band
  also includes exactly 100%; the Day 10 classifier will handle that.
  "Important" is drawn in gold rather than pure yellow so it stays readable
  on a white background. It is still the yellow category of the plan.
- **Drawing layout seed.** `graph/visualization.py` uses a fixed spring
  layout seed so the same graph is drawn identically on every rerun. It is a
  drawing setting only and is independent of the three analysis seeds.
- **Preview graph.** The diamond graph on the Graph Generation page is a
  rendering check (reference graph C from the plan), not a fifth graph
  family.
- **Error boundary.** `app.py` catches errors at the page level. A
  `ValueError` is shown as "Invalid input"; anything else is shown with its
  technical details in an expander. Errors are reported, never hidden.

## Next step

Day 2: `graph/generators.py` with `generate_erdos_renyi(n, p, seed)` and
`generate_random_regular(n, d, seed)`, their input validation, and tests:

- ER with p = 0 has no edges, and with p = 1 it is complete.
- Every vertex of a regular graph has degree d.
- Impossible (n, d) combinations are rejected.
- The same seed reproduces the same edge set.
