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

### Day 4 — graph visualization and graph configuration state: complete

The Graph Generation page now works end to end:

1. Choose a **graph type**. The parameter inputs change to match it: n and
   p; n and d; rows and columns; or n.
2. Set parameters (limits shown beside the inputs) and, for Erdős–Rényi and
   random regular graphs, a **graph seed**.
3. Press **Generate graph**. This is the only action that creates a graph.
   Editing inputs, switching type, changing layout, or leaving and returning
   to the page keeps the current graph.
4. The graph is drawn with a **layout selector**: Spring, Circular, Shell,
   and Grid (offered for grid graphs only).
5. Beside the drawing, a **configuration panel** lists the type, every
   parameter, and the seed ("not used (deterministic)" for grid and complete
   graphs).
6. The properties panel below describes the generated graph.

Invalid settings (for example a random regular graph with n·d odd, or a
20 × 20 grid) show a clear error, and the previous graph is kept.

Code added or changed:

- `graph/visualization.py`: `compute_layout(G, layout)` for the four
  layouts, `available_layouts(G)`, `bfs_shells(G)`, and automatic label
  hiding above 60 vertices.
- `graph/generators.py`: `generate_graph(type, params, seed)` calls the
  right generator; `FAMILY_PARAMETERS` and `SEEDED_FAMILIES` describe each
  family.
- `dashboard/state.py`: stores the current graph, a version number that
  rises with each new graph, and layout positions cached per graph version
  and layout.
- `dashboard/graph_page.py`: the controls, drawing, configuration panel, and
  properties panel. The Day 1–3 preview graph is removed.

Acceptance checks (all **measured**, 2026-12-07; the page tests drive the
real app through Streamlit's `AppTest`):

- All four types generate and render: ER n=12, p=1 → 66 edges; regular n=10,
  d=4 → 20 edges; grid 2 × 3 → 7 edges; K5 → 10 edges.
- The properties panel matches `compute_graph_properties` of the stored,
  drawn graph.
- Reruns don't change the graph:
  - two plain reruns, editing the seed without pressing Generate, switching
    graph type, changing layout, and switching to another section and back
    all keep the same edge set and version number.
- Seeds: the same seed and parameters reproduce the same edge set, and a
  different seed changes it.
- Layout positions stay identical across reruns. The grid layout is offered
  only for grids.
- Above 60 vertices, labels are hidden and a note explains that hovering
  shows ids.
- Layout timings at 200 vertices (complete, dense ER, 10 × 20 grid,
  3-regular): spring at most 0.10 s; circular and shell at most 0.002 s.
- `streamlit run app.py`: health `ok`, no warnings in the server log.
- `pytest`: **189 passed** (whole suite).

### Day 5 — demand-pair selection modes: complete

The Demand Pairs page shows the current graph's pair counts: possible pairs
n(n−1)/2 and valid (connected) pairs. It warns when some pairs are
unreachable. Then it offers three modes:

| Mode | How it works |
|---|---|
| Manual selection | Pick vertex u and vertex v, press **Add pair**, review the list, remove pairs or clear it, then press **Use these N pairs**. |
| Random selection | Set k (1 up to the number of valid pairs) and a **demand-pair seed**, then press **Select random pairs**. |
| Select all valid pairs | The page shows how many pairs will be selected (and how many are excluded) **before** you press **Select all valid pairs**. |

The **Current demand pairs** panel shows the mode, the pair count, the
demand-pair seed (or "not used"), the number of unreachable pairs excluded,
the policy, and the full pair table. It also has a **Clear demand pairs**
button.

Code added or changed:

- `demand_pairs/validation.py`: `canonical_pair`, `component_index`, and
  `validate_pair`, which rejects invalid vertex ids, self-pairs, duplicates in
  either order, and unreachable pairs, each with a message.
- `demand_pairs/selection.py`: `select_manual_pairs`, `add_manual_pair`,
  `remove_manual_pairs`, `select_random_pairs`, `select_all_valid_pairs`,
  and counting helpers. Every mode returns a `DemandPairSelection` record:
  mode, sorted canonical pairs, seed, policy, possible pairs, connected
  pairs, and unreachable pairs.
- `dashboard/state.py`: stores the selection with the graph version it was
  made for. Generating a new graph clears the selection and the manual list,
  which resolves the Day 4 TODO.
- `config.py`: `DEMAND_PAIR_POLICY` and its explanation text, and
  `LARGE_PAIR_WARNING_THRESHOLD = 5000`.

Acceptance checks (all **measured**, 2026-12-07):

- No pair contains the same vertex twice, and there are no duplicates or
  reversed duplicates. Every pair is stored as `(min, max)`.
- Random mode:
  - the same graph, k, and seed give the same pairs, and a different seed
    gives different ones;
  - it returns exactly k pairs;
  - it rejects k above the number of valid pairs, k < 1, and non-integer k or
    seed.
- Random selection neither reads nor changes Python's or NumPy's global
  random state and never changes the graph. Changing the demand-pair seed in
  the app leaves the graph's edges and version number unchanged.
- All-pairs mode returns n(n−1)/2 pairs before filtering. On connected
  graphs (K2, K5, K20, a 3 × 4 grid) that is all of them. On the disconnected
  test graph (triangle + edge + isolated vertex) it selects 4 pairs and
  reports 11 of 15 excluded.
- Manual mode rejects invalid vertex ids, self-pairs, duplicates, reversed
  duplicates, and unreachable pairs.
- Generating a new graph clears the selected pairs. A selection stored for an
  old graph version is never returned.
- Largest case, K200 (19,900 pairs): all-pairs selection 0.002 s, a random
  sample of all 19,900 pairs 0.010 s, and the whole page run 0.03 s. The
  large-set warning is shown.
- `pytest`: **256 passed** (whole suite).

### Day 6 — Week 1 integration and validation: complete

What was added:

- **Configuration summary** in the sidebar on every page, built from stored
  state:
  - the graph type and parameters, the graph seed, and the vertex and edge
    counts;
  - the demand-pair mode and seed, the number of selected pairs, and the
    number of unreachable pairs excluded.
- **Reset graph** removes the graph, its demand pairs, the manual list, and
  cached positions. **Reset demand pairs** removes the selection and the
  manual list but keeps the graph. Each button is disabled when there is
  nothing to reset.
- **Graph view on the Demand Pairs page.** It uses the layout and cached
  positions from the Graph Generation page, so vertices stay in the same
  place. The endpoints of the manual list (or of the current selection) are
  drawn as larger dark-blue diamonds with a legend, so the highlight doesn't
  rely on colour alone.

State-management issue found and fixed (**measured**):

- **Bug:** after leaving the Demand Pairs page and returning, the mode reset
  to Manual. The random-mode inputs also showed the defaults (k = 10, seed 7)
  while the stored selection used k = 4, seed 99. The stored pairs were
  correct, but the page contradicted them.
- **Cause:** Streamlit deletes a widget's state when the widget isn't drawn
  in a run.
- **Fix:**
  - `app.py` re-assigns the `dp-mode` key at the start of every run, so it
    survives.
  - The random inputs are prefilled from the current random selection.
  - A regression test covers both.
- A second ordering bug was found while building the graph view: the drawing
  was made before a newly added manual pair was processed. It is now drawn
  after the controls. A test checks that the pair appears in the same run.

Integration matrix (`tests/test_week1_integration.py`): 4 graph types plus
a disconnected ER graph, × 3 demand-pair modes = **15 combinations**, all
driven through the real app. Each combination checks:

- every pair is canonical, inside the graph, and connected in the original
  graph, with no duplicates;
- the possible-pair and connected-pair counts are correct;
- the mode's own result is right:
  - all-pairs gives exactly the connected pairs;
  - random gives exactly `select_random_pairs(G, k, seed)`;
  - manual gives exactly the two pairs entered, in reversed order;
- the graph's edges and version number are unchanged by pair selection;
- the sidebar summary reports this exact configuration;
- all five sections still render without errors.

The disconnected graph (ER n = 15, p = 0.12, seed 2) has 6 components and 17
of 105 pairs connected. The warning reports 88 unreachable pairs, and
all-pairs mode selects 17.

- `streamlit run app.py`: health `ok`, no warnings in the server log.
- `pytest`: **286 passed** (whole suite).

### Week 1 completion checklist (README.md)

| Item | Status | Evidence |
|---|---|---|
| Four graph generators work | Done | `test_generators.py`; integration matrix |
| Graph properties are correct | Done | `test_graph_properties.py` (hand-computed values) |
| Graph visualization is usable | Done (tested in code) | `test_visualization.py`, page tests. **Not yet viewed in a browser.** |
| Manual demand-pair selection works | Done | `test_demand_pairs.py`, page tests, matrix |
| Random demand-pair selection is reproducible | Done | same seed → same pairs, in unit, page, and matrix tests |
| All-pairs selection is implemented and labelled clearly | Done | count shown before selecting; label "Select all valid pairs" |
| Disconnected pairs are handled explicitly | Done | excluded count stored, warned, and shown in the summary; disconnected graph in the matrix |
| Graph and demand-pair seeds are independent | Done | demand seed never changes edges or version; neither uses the global random state |
| Graph and pairs are preserved across reruns | Done | rerun, section-switch, and widget-persistence regression tests |

**Week 1 milestone reached:** the application produces a reproducible
graph-and-demand-pair input for analysis.

### Day 7 — baseline shortest-path distances: complete

`criticality/distances.py` provides:

- `compute_pair_distances(G, pairs)`: the hop distance for every pair, using
  BFS because the graph is unweighted. Pairs are grouped by source (the
  smaller vertex of each canonical pair), so one BFS serves every pair with
  that source. The result is a **read-only** mapping from canonical pair to
  distance, plus the number of BFS runs. An **unreachable pair maps to
  `None`**, never to a large number or infinity.
- `compute_baseline_distances(G, pairs)`: the same on the original graph, plus
  the original **connected-component count**.

Invalid input is rejected with a message: a vertex not in the graph, a
self-pair, a duplicate or reversed duplicate, a directed graph, or a
multigraph. The graph is never modified.

Nothing is shown in the app yet, as the plan schedules. The analysis page
will use this module from Day 8, and a per-pair distance table is planned for
Day 13.

Acceptance checks (all **measured**, 2026-12-07; `tests/test_distances.py`):

- Hand-computed distances are correct on:
  - a path (0→3 = 3);
  - a 6-cycle (opposite vertices = 3, never the long way round);
  - the diamond (0→3 = 2 by either route);
  - a 2 × 3 grid (Manhattan distance);
  - K7 (all 1).
- On 6 generated graphs (ER, sparse disconnected ER, random regular, grid,
  path, cycle), every unordered pair matches `networkx.shortest_path_length`,
  including `None` for unreachable pairs.
- Every selected pair has exactly one result; reversed input is normalised.
- One BFS runs per distinct source. All pairs of K30 take 29 BFS runs, not
  435.
- The original graph is unchanged after the computation. The result cannot be
  edited (writing to it raises `TypeError`).
- The component count is recorded correctly for empty, connected, 2-component,
  and random disconnected graphs.
- `pytest`: **318 passed** (whole suite).

Speed at the largest supported size (median of 5 runs):

| Case | Pairs | BFS runs | Edges | Baseline time |
|---|---|---|---|---|
| K200, all pairs | 19,900 | 199 | 19,900 | 16.5 ms |
| ER n=200, p=0.5, all pairs | 19,900 | 199 | 9,915 | 18.5 ms |
| ER n=200, p=0.05, all pairs | 19,900 | 199 | 1,025 | 21.2 ms |
| Grid 10 × 20, all pairs | 19,900 | 199 | 370 | 20.6 ms |
| Random regular n=200, d=3, all pairs | 19,900 | 199 | 300 | 20.3 ms |
| ER n=200, p=0.05, 50 random pairs | 50 | 42 | 1,025 | 2.2 ms |

**Risk for Day 8 (estimated, not measured).** The plan scores each edge by
removing it and recomputing every pair's distance. Multiplying the baseline
time by the number of edges gives:

| Case | Estimated per-edge analysis time |
|---|---|
| K200, all pairs | about 330 s |
| ER n=200, p=0.5, all pairs | about 180 s |
| ER n=200, p=0.05, all pairs | about 22 s |
| Sparse graphs (grid, d=3), all pairs | 6–8 s |
| 50 random pairs | about 2 s |

Dense graphs with all pairs would be too slow for an interactive page. The
plan says to build the straightforward, correct version first and profile on
Day 19. Day 8 should therefore keep the straightforward method as the
reference and measure its real cost. If a faster method is added, it must be
tested against that reference, never used in its place untested.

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
- **Preview graph (Days 1–3 only).** A hand-built diamond graph was used as
  a rendering check until the Day 4 controls existed; it has been removed.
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
- **Default edge probability is 0.25, not 0.2.** CLAUDE.md asks for
  connected defaults where practical. With n = 20 and seed 42, p = 0.2 gave
  a graph with 2 components (measured). p = 0.25 is connected for seed 42 and
  for 92 of seeds 0–99, against 77 at p = 0.2.
- **Generate only on button press.** All parameters sit in a Streamlit form,
  so editing them never regenerates the graph by itself. The graph-type
  choice sits outside the form so the inputs can change with it.
- **The UI always uses a fixed seed.** The generators accept `seed = None`,
  but the page always passes an integer, so every graph made in the app can
  be reproduced.
- **Shell layout uses distance rings.** NetworkX's default shell layout puts
  all vertices on one circle, which is the same as the circular layout.
  Instead, vertices are placed in rings by hop distance from the
  lowest-labelled vertex. Vertices in other components form the outer ring.
- **Labels hidden above 60 vertices.** Labels overlap and become unreadable
  on larger graphs. Hover still shows each vertex's id and degree.
- **Positions cached per graph version and layout.** Each vertex stays in the
  same place on every rerun and, later, on every page that draws the same
  graph. A new graph discards the old positions.
- **One demand-pair policy for all modes: connected pairs only.** CLAUDE.md
  requires all-pairs mode to keep only pairs connected in the original graph
  and to use one policy throughout. So random mode samples only connected
  pairs, and manual mode rejects an unreachable pair with an explanation.
  Each selection records the policy and the count of excluded pairs, so later
  metrics never mix unreachable pairs into finite-distance results.
- **Every mode needs an explicit confirm.** Changing mode, editing the manual
  list, or changing k or the seed doesn't replace the current selection. Only
  **Use these N pairs**, **Select random pairs**, or **Select all valid
  pairs** does.
- **Selections are tied to a graph version.** A selection is stored with the
  graph version it was made for and is ignored if the graph changes, so pairs
  can never be applied to the wrong graph.
- **Random sampling uses a private random generator.** It is seeded only by
  the demand-pair seed and samples from the sorted list of valid pairs. The
  result depends only on (graph, k, seed), and graph generation and edge
  deletion are unaffected.
- **Large demand sets warn but are not capped.** Above 5,000 pairs the page
  warns that later per-edge analysis will be slower. Selection is still
  allowed. TODO: replace the threshold with a measured value after Day 19.
- **The configuration summary lives in the sidebar.** It is visible on every
  page and drawn after the page, so it reflects changes made in the same run.
- **Reset keeps the version counter.** After **Reset graph**, the next graph
  gets a new version number, so nothing stored for an earlier graph can match
  it.
- **Widget values that must survive page switches** are listed in
  `PERSISTENT_WIDGET_KEYS` in `app.py`. Inputs that come from a stored
  result, such as the random k and seed, are prefilled from that result
  instead.
- **Distances live in `criticality/distances.py`, not `scoring.py`.** The
  same routine is used for the baseline (Day 7), each single-edge removal
  (Day 8), and combined failures (Day 12, in `simulation/`). A separate
  module lets all three share one implementation, so they are measured
  identically, and `simulation` doesn't have to depend on the scoring code.
- **Source of a pair = its smaller vertex.** This is a consistent ordering
  for undirected pairs and makes BFS grouping deterministic.
- **Unreachable = `None`.** No numeric sentinel is ever stored, so no later
  sum or average can silently include an infinite distance.
- **Baseline results are read-only** (`MappingProxyType`), so the reference
  every failure is compared against cannot be changed by a later step.

## Next step

Day 8 is individual edge-removal analysis, in `criticality/scoring.py`. For
every original edge e:

1. Remove e from a **copy** of the original graph (or an equivalent read-only
   view). Each edge is scored against the original graph, never cumulatively.
2. Recompute the selected pairs' distances with `compute_pair_distances`.
3. Compare them with the baseline and record which pairs are affected: the
   distance increased, or the pair became disconnected.
4. Store the per-edge results in a structured table.

Tests:

- A bridge disconnects the pairs that cross it.
- An edge off every selected route leaves all distances unchanged.
- An edge with an equal-length alternative route has zero impact.
- Every score is computed from the same original graph.

Also **measure** the real cost against the Day 7 estimates above before
deciding whether any optimisation is needed.
