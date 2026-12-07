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

### Day 2 — Erdős–Rényi and random regular generators: complete

`graph/generators.py` provides:

- `generate_erdos_renyi(n, p, seed)`: G(n, p); each possible edge is kept
  independently with probability p.
- `generate_random_regular(n, d, seed)`: a random graph where every vertex
  has degree d.

Both return a `GeneratedGraph` record: the graph (simple, undirected, nodes
`0..n-1`), the graph type, the exact parameters, the seed, and
`is_connected`. Invalid input raises `ValueError` with a readable message;
nothing is silently corrected.

| Input | Accepted |
|---|---|
| `n` | whole number, 1 ≤ n ≤ 200 (application limit) |
| `p` | number in [0, 1] |
| `d` | whole number, 0 ≤ d < n, with n·d even |
| `seed` | whole number, or `None` for an unseeded run |

Acceptance checks (all **measured**, 2026-12-07; `tests/test_generators.py`):

- ER with p = 0 has 0 edges and with p = 1 is complete (n = 1, 2, 10, 50).
- Random regular graphs have degree d at every vertex, including dense
  degrees (n = 200, d = 190, 198, 199).
- Odd n·d, d ≥ n, negative d, and non-integer d are rejected.
- The same parameters and seed give the same edge set; a different seed gives
  a different one.
- Disconnected output is reported (`is_connected = False`), not regenerated.
- Generators neither read nor change Python's or NumPy's global random state,
  so the graph seed stays independent of the other two seeds.
- Speed: every degree d at n = 200 with seeds 1–3 (600 graphs), slowest
  single graph 0.51 s and median 0.08 s.
- `pytest`: **95 passed** (whole suite).

### Day 3 — grid and complete generators, graph properties: complete

`graph/generators.py` adds:

- `generate_grid(rows, cols)`: each vertex joins its horizontal and
  vertical neighbours only. Node `(r, c)` gets label `r·cols + c`, and each
  node keeps a `coord = (r, c)` attribute for drawing.
- `generate_complete(n)`: K_n with n(n−1)/2 edges.

Both are deterministic, so they take no seed (recorded as `seed = None`).

| Input | Accepted |
|---|---|
| `rows`, `cols` | whole numbers from 1 to 30, with rows·cols ≤ 200 |
| `n` (complete) | whole number, 1 ≤ n ≤ 200 |

`graph/graph_properties.py` adds `compute_graph_properties(G)`. It returns
the vertex and edge counts, density, average, minimum and maximum degree,
degree distribution, number of components, their sizes (largest first),
and whether the graph is connected.

| Metric | Definition | Undefined case |
|---|---|---|
| Density | 2\|E\| / (n(n−1)) | n < 2 → N/A |
| Average degree | 2\|E\| / n | n = 0 → N/A |
| Min / max degree | — | n = 0 → N/A |
| Connected | exactly one component | empty graph → No; one vertex → Yes |

It rejects directed graphs, multigraphs, and graphs with self-loops,
because they are outside the project's graph model.

The Graph Generation page now has a **properties panel**: eight metrics, a
warning listing component sizes when the graph is disconnected, and a
degree-distribution bar chart. The formulas are shown under the metrics.
It displays the preview graph until the Day 4 controls exist.

Acceptance checks (all **measured**, 2026-12-07):

- A 1 × 1 grid has 1 node and 0 edges.
- A 2 × 3 grid has 6 nodes and exactly the edges
  {0-1, 1-2, 3-4, 4-5, 0-3, 1-4, 2-5}.
- Grid edge counts match rows·(cols−1) + cols·(rows−1) for 7 sizes; no
  diagonal edges; labels are row-major.
- Complete graphs have n(n−1)/2 edges and degree n−1 everywhere
  (n = 1, 2, 3, 10, 200).
- Properties match hand calculations on:
  - a path P4;
  - a disconnected graph (triangle + edge + isolated vertex: 3 components of
    sizes 3, 2, 1);
  - K5 (density 1);
  - a 2 × 3 grid;
  - empty, single-vertex, and two-isolated-vertex graphs.
- Computing properties leaves the graph unchanged.
- The app's properties panel shows the preview graph's values: 4 vertices,
  4 edges, density 0.667, average degree 2.000, 1 component, connected.
- `pytest`: **140 passed** (whole suite).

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
- **ER algorithm.** `nx.gnp_random_graph` is used for every p, not
  `fast_gnp_random_graph`, so a single algorithm defines what each seed
  produces.
- **Dense random regular graphs use the complement.** NetworkX's random
  regular generator stalled on dense degrees (measured: n = 200 with
  d = 190 or 198 ran over 20 s without finishing, while d = 100 took
  0.05 s). The complement of an (n−1−d)-regular graph is exactly d-regular,
  and the parity condition is unchanged. So for d > (n−1)/2 the generator
  builds the sparse graph and complements it. The result is still an exact,
  seeded d-regular graph. For dense d, the graph a seed produces differs from
  what NetworkX's function would give for that seed directly.
  APPROX: NetworkX's generator is only approximately uniform over
  d-regular graphs. Complementing is one-to-one, so it does not change that.
- **Feasibility.** With 0 ≤ d < n and n·d even, a simple d-regular graph
  always exists, so these two checks are the complete feasibility test.

- **Grids share the node limit.** A grid is limited to 30 per side and to
  200 vertices in total, the same node limit as the other families, because
  analysis cost depends on the vertex count rather than the family. For
  example, a 20 × 20 grid (400 vertices) is rejected with a message.
- **Density for n < 2 is N/A.** `nx.density` returns 0 there, which would
  present an undefined ratio as a measured zero.

## Next step

Day 4 is graph visualization and graph configuration state:

- generation controls that change with the selected graph type;
- a layout selector (spring, circular, shell, and grid layout for grids,
  using the `coord` attribute);
- the graph seed and parameters displayed beside the graph;
- the generated graph stored in `st.session_state`, so reruns don't change
  it;
- the preview graph replaced by the generated graph in the properties panel.
