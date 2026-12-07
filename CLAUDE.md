# GraphGuard --- Agent Operating Rules

These instructions apply to every AI coding agent working on the
GraphGuard project, including Claude Code, Cursor, Codex, and other
assistants.

The goal is to keep the project understandable, reproducible, correct,
and easy to continue across sessions. GraphGuard answers one central
question: **which edges are most important to preserving shortest-path
connectivity for a selected set of demand pairs, and how does the graph
respond when edges fail?** Every score, chart, and finding must come
from code that was actually run, not from assumptions or
plausible-sounding numbers.

**Project context:** GraphGuard is a standalone portfolio project
related to graph analytics and the user's research interests in distance
preservers. It is intended to be developed in approximately three weeks.
It does **not** implement or depend on the Naive, Bodwin V2, or
Coppersmith--Elkin distance preserver algorithms. Treat this file as the
intended design, not proof of the current state of the repository.
Inspect the actual files and Git history before changing anything.

------------------------------------------------------------------------

## 0. Start-of-session checklist

Before writing or editing code:

1.  Read this file and the project README / development plan.
2.  Inspect the repository structure and identify which components
    actually exist: graph generation, graph properties, demand-pair
    selection, criticality scoring, edge deletion, impact analysis,
    visualization, experiment storage/comparison, Streamlit interface,
    and tests.
3.  Read relevant tests, configuration, and saved experiment results.
4.  Run `git status` and `git log --oneline -10`.
5.  Tell the user in 3--5 lines:
    -   what currently exists and what was verified;
    -   the component you propose to work on;
    -   why it is the best next step;
    -   any important risk or missing information.
6.  Work on one component at a time.

Do not assume that a file, function, graph, experiment, chart, or test
exists just because it is mentioned in a previous conversation or in
this document.

------------------------------------------------------------------------

## 1. Project goal and scope

### 1.1 Goal

Build a reproducible graph analytics and interactive failure-simulation
application that:

-   generates undirected, unweighted, simple graphs;
-   supports Erdős--Rényi, random regular, grid, and complete graph
    families;
-   lets users define demand pairs manually, randomly, or by selecting
    all valid unordered pairs;
-   evaluates the importance of each edge relative to the selected
    demand pairs by removing that edge individually from the original
    graph;
-   reports affected demand pairs, affected percentage, finite distance
    increase, and demand-pair edge betweenness;
-   classifies edges into configurable criticality categories;
-   lets users manually or randomly delete multiple edges in a separate
    failure-simulation playground;
-   measures the combined impact of those deletions on the selected
    demand pairs and graph connectivity;
-   saves experiments, compares scenarios, and exports results;
-   presents the workflow through an interactive Streamlit application.

### 1.2 Fixed graph model

The initial application uses:

-   **Undirected graphs** --- `(u, v)` and `(v, u)` represent the same
    edge.
-   **Unweighted graphs** --- shortest-path distance is the number of
    edges (hops).
-   **Simple graphs** --- no self-loops and no parallel edges.

Initial graph generators:

  Graph family     Parameters                  Required validation
  ---------------- --------------------------- --------------------------------------
  Erdős--Rényi     `n`, edge probability `p`   `n` valid; `0 <= p <= 1`
  Random regular   `n`, degree `d`             `0 <= d < n`; `n*d` must be even
  Grid             rows, columns               both dimensions positive
  Complete         `n`                         `n` valid; expected edges `n(n-1)/2`

Use an independent graph-generation seed where the generator is random.
Record the actual graph as part of a saved experiment; do not rely on a
seed alone as a permanent record of the graph.

Prefer connected graphs for the default user experience where practical.
Do not silently regenerate a graph until it happens to be connected. If
a generated graph is disconnected, report that fact and handle
unreachable demand pairs explicitly.

### 1.3 Demand-pair modes

The application must support exactly these initial modes:

1.  **Manual selection** --- user chooses two distinct vertices per
    pair.
2.  **Random selection** --- user specifies the number of pairs and a
    demand-pair seed.
3.  **Select all valid pairs** --- select every unordered pair of
    distinct vertices that is connected in the original graph.

For undirected graphs, pairs are unordered: `(u, v)` is equivalent to
`(v, u)`. Do not include self-pairs or duplicate/reversed duplicates.

For a connected graph with `n` vertices, all-pairs mode contains
`n(n-1)/2` pairs. For a disconnected graph, the initial implementation
should include only pairs that are connected in the original graph and
report how many possible pairs were excluded as initially unreachable.
Document this policy in the UI and saved experiment.

Random pair selection must be reproducible. Changing only the
demand-pair seed must not change the graph.

### 1.4 Out of scope unless explicitly approved

-   Implementing or benchmarking Naive, Bodwin V2, or Coppersmith--Elkin
    distance-preserver algorithms.
-   Claiming that GraphGuard constructs a distance preserver or achieves
    a theoretical distance-preserver bound.
-   Directed, weighted, temporal, or multilayer graphs.
-   Additional graph families beyond the four initial generators.
-   External APIs, paid data services, or unrelated datasets.
-   Treating edge scores as graph-independent or universally valid.
-   Reporting runtimes, scores, or findings without running the code.
-   Adding advanced centrality measures or optimization features that
    are not required by the current project plan.

------------------------------------------------------------------------

## 2. Non-negotiable rules

### Honesty and evidence

-   Never claim a test passed unless it was run. Include the command and
    relevant output.
-   Clearly label every number or claim as one of:
    -   **Measured** --- produced by running project code;
    -   **Defined** --- part of the documented mathematical or software
        design;
    -   **Estimated** --- a reasoned approximation;
    -   **Hypothesized** --- an explanation that still needs testing.
-   Never invent graph sizes, edge counts, criticality rankings, impact
    percentages, runtimes, or findings.
-   Placeholder values in drafts must be marked
    `TODO: replace with measured value`.
-   A graph visualization that looks plausible is not proof that the
    graph or metric is correct.
-   Every figure and table in the README or app must be reproducible
    from project code or a saved experiment.

### Scope and change control

-   Work on one component at a time.
-   Read a file before changing or deleting it.
-   Do not overwrite user changes or reset unrelated work.
-   Do not add a dependency without explaining the reason and impact.
-   Never commit secrets, tokens, virtual environments, caches, or large
    generated files unless explicitly required.

### Debugging discipline

-   Reproduce the issue and capture the exact error before changing
    code.
-   Make the smallest change that fixes the root cause.
-   Add a regression test for every correctness bug where practical.
-   After two unsuccessful attempts at the same issue, stop and report
    what was tried, what happened, and what information is needed.
-   Do not silence exceptions or warnings that affect correctness.

------------------------------------------------------------------------

## 3. Component map

The repository layout is the source of truth. The following is the
intended conceptual map, not a claim that each module already exists.

  -----------------------------------------------------------------------
  Component               Responsibility          Main checks
  ----------------------- ----------------------- -----------------------
  Graph generators        Create ER, random       Valid parameters,
                          regular, grid, and      expected graph
                          complete graphs         properties, seeded
                                                  reproducibility

  Graph properties        Compute nodes, edges,   Correct formulas and
                          density, average        disconnected-graph
                          degree, components,     handling
                          degree distribution     

  Visualization           Render graph and edge   Stable vertex labels,
                          states                  visible deleted edges,
                                                  readable legend

  Demand-pair selection   Manual, random, and     No self-pairs or
                          all-valid-pairs modes   duplicates; correct
                                                  seed behavior

  Baseline distances      Compute original        Correct values on toy
                          shortest-path distances graphs; unreachable
                                                  pairs represented
                                                  explicitly

  Criticality scoring     Evaluate each edge's    Correct per-edge
                          individual removal      affected counts and
                          impact                  distance changes

  Classification          Map affected percentage Configurable,
                          to categories           non-overlapping
                                                  thresholds

  Edge deletion           Manual or seeded random Distinct edges;
                          edge selection          reproducibility; graph
                                                  remains unchanged

  Impact analysis         Evaluate a set of       Recompute combined
                          simultaneous edge       impact; handle
                          failures                disconnected pairs

  Experiment manager      Save and load complete  Round-trip integrity;
                          experiment state        no dependence on seeds
                                                  alone

  Comparison and export   Compare scenarios and   Consistent metric
                          export CSV              definitions and column
                                                  names

  Streamlit app           Present the end-to-end  Clear state
                          workflow                transitions, useful
                                                  validation messages

  Tests                   Verify algorithms and   Known answers on
                          edge cases              hand-built graphs
  -----------------------------------------------------------------------

Do not refactor across multiple components unless the task requires it.
If a function's interface changes, update its callers and tests.

------------------------------------------------------------------------

## 4. Analysis and metric rules

### 4.1 Baseline shortest-path distances

-   Compute and retain the original shortest-path distance for every
    selected demand pair before any failure simulation.
-   Use hop count because the initial graph model is unweighted.
-   Represent an initially disconnected pair explicitly; do not silently
    omit it from counts or treat it as an ordinary finite distance.
-   The graph used for baseline calculations must remain unchanged
    throughout the analysis.
-   Make copies for edge-removal experiments.

### 4.2 Individual edge criticality

Criticality is evaluated **one edge at a time against the original
graph**. For each edge `e`, remove only `e` and compare the selected
demand-pair distances in `G` and `G-e`.

For selected demand-pair set `P`, define:

-   **Affected demand-pair count**

    `A(e) = |{(s,t) in P : d_(G-e)(s,t) > d_G(s,t)}|`

    A pair that becomes disconnected after removing `e` is affected.

-   **Affected percentage**

    `C(e) = 100 * A(e) / |P|`

    If `P` is empty, report the metric as `N/A`; do not divide by zero.

-   **Total finite distance increase**

    Sum `d_(G-e)(s,t) - d_G(s,t)` only for pairs that remain connected
    after the removal and whose distance increased. Report newly
    disconnected pairs separately. Never add infinity to this metric.

-   **Demand-pair edge betweenness**

    `B_P(e) = sum_(s,t in P) sigma_st(e) / sigma_st`

    where `sigma_st` is the number of original shortest paths between
    `s` and `t`, and `sigma_st(e)` is the number of those paths
    containing `e`. This is a shortest-path dependency measure. It is
    not the same as actual removal impact: an edge may lie on many
    shortest paths while an equal alternative keeps all distances
    unchanged after its removal.

The implementation must state exactly how disconnected baseline pairs
are handled in each metric. Do not mix them into finite-distance
calculations.

### 4.3 Criticality categories

Initial default categories, based on affected-pair percentage:

  Category            Affected-pair percentage
  ----------------- --------------------------
  Highly Critical                    75%--100%
  Critical                  40%--less than 75%
  Important                 10%--less than 40%
  Not Important              0%--less than 10%

These are configurable product defaults, not universal mathematical
thresholds. Keep boundaries non-overlapping and test values exactly at
0%, 10%, 40%, 75%, and 100%.

Default visualization palette:

-   Highly Critical --- red
-   Critical --- orange
-   Important --- yellow
-   Not Important --- green

Do not rely on color alone; include category names, labels, or another
visual cue. Show the thresholds in the UI.

Criticality scores and categories are computed against the original
graph and current demand-pair set. They remain fixed during the deletion
playground. Recompute them only when the user starts a new analysis or
changes the graph or demand-pair set.

### 4.4 Edge deletion playground

Support two deletion methods:

-   **Manual:** user selects any edge(s), regardless of criticality
    category. Show the selected edge list and allow deselection/undo
    before confirmation. Category filters and "select all in category"
    may be provided.
-   **Random:** user specifies a count or percentage and an independent
    edge-deletion seed. Sample distinct edges without replacement.

If percentage `r` is used, define the number of deleted edges as
`k = floor(r * |E| / 100)` and display the resulting integer count
before the user confirms.

Keep three independent seeds:

  -----------------------------------------------------------------------
  Seed                    Controls                Must not change when
                                                  another seed changes
  ----------------------- ----------------------- -----------------------
  Graph seed              Random graph generation Demand pairs and
                                                  deletion selection

  Demand-pair seed        Random demand-pair      Graph structure and
                          selection               deletion selection

  Edge-deletion seed      Random edge selection   Graph structure and
                                                  demand pairs
  -----------------------------------------------------------------------

The same graph, pair set, deletion configuration, and seed must
reproduce the same selection. Save the actual selected pairs and deleted
edges, not just seeds; library versions and generator implementations
can change.

Do not mutate the original graph. Apply deletions to a copy.

### 4.5 Combined failure impact

The impact of several deleted edges must be recalculated directly on the
resulting graph. **Do not sum individual edge criticality scores** to
estimate combined impact: failures can interact, share alternate paths,
and create new disconnections.

For each demand pair, classify its status after deletion:

-   **Unaffected:** new distance equals original distance.
-   **Distance Increased:** pair remains connected but the new distance
    is larger.
-   **Disconnected:** no path remains.

Report at least:

-   number and percentage of affected demand pairs;
-   number of disconnected demand pairs;
-   average finite distance increase among affected pairs that remain
    connected;
-   maximum finite distance increase among pairs that remain connected;
-   original and remaining edge counts;
-   original and modified connected-component counts.

Do not include disconnected pairs in finite-distance averages or maxima.
If no affected pair remains connected, show `N/A` for those
finite-distance statistics. State the denominator used for every
percentage.

The UI should preserve the original graph and make the modified graph,
deleted edges, affected pairs, and selected pair's original/new shortest
paths distinguishable.

### 4.6 Experiment comparison

Compare scenarios using consistent definitions. Useful scenarios
include:

-   random edge deletion;
-   manually selected edge deletion;
-   deletion of the most critical edges;
-   deletion of edges in a selected category;
-   deletion of low-criticality edges as a comparison baseline.

Compare at least affected-pair percentage, disconnected-pair count,
average/max finite distance increase, number of deleted edges, remaining
edges, and connected components.

A comparison is valid only when the underlying graph and demand-pair set
are the same. If they differ, label the comparison clearly and do not
imply that the deletion strategy alone caused the difference.

------------------------------------------------------------------------

## 5. Testing

Run tests with `pytest` before reporting a component as complete. Check
computed values against known answers, not merely whether code executes.

Required tests:

1.  **Graph generators**
    -   Complete graph has `n(n-1)/2` edges.
    -   Grid graph has the expected vertices and horizontal/vertical
        edges.
    -   Random regular graph has degree `d` at every vertex and
        validates impossible `n,d` combinations.
    -   ER graph respects the requested vertex count and edge
        probability bounds; same seed reproduces the same graph.
2.  **Graph properties**
    -   Density and average degree match hand calculations.
    -   Connected-component count is correct on a disconnected toy
        graph.
    -   Empty/single-vertex edge cases do not crash.
3.  **Demand pairs**
    -   Manual pairs reject self-pairs and invalid vertices.
    -   Reversed duplicates are treated as duplicates.
    -   Random selection is reproducible and returns the requested
        number when enough valid pairs exist.
    -   All-pairs mode returns `n(n-1)/2` pairs on a connected graph.
    -   On a disconnected graph, only originally connected pairs are
        included and excluded pairs are reported.
4.  **Baseline distances**
    -   Distances match known paths on a small hand-built graph.
    -   Initially unreachable pairs are handled explicitly.
5.  **Criticality**
    -   On a path graph, removing a bridge affects every demand pair
        that crosses that bridge.
    -   On a cycle, removing one edge does not disconnect the graph and
        distance changes are computed correctly.
    -   An edge with an equal-length alternative shortest path can have
        positive edge betweenness but zero affected-pair count.
    -   Category boundaries at 0%, 10%, 40%, 75%, and 100% are correct.
    -   Empty demand-pair input returns `N/A`, not an exception.
6.  **Deletion**
    -   Manual deletion removes exactly the selected edges from a copy.
    -   Random deletion selects distinct edges.
    -   Same seed and same inputs reproduce the same edge set.
    -   Changing only the deletion seed does not alter graph or demand
        pairs.
    -   The original graph remains unchanged.
7.  **Combined impact**
    -   Removing a bridge disconnects the expected pairs.
    -   Removing no edges leaves all distances and graph metrics
        unchanged.
    -   Multiple-edge impact is computed on the combined modified graph.
    -   No `inf` or `NaN` leaks into reported finite-distance
        statistics.
8.  **Experiment persistence**
    -   Save/load round trip preserves graph, demand pairs, deleted
        edges, configuration, and metrics.
    -   Saved experiments remain interpretable without relying only on
        seeds.
9.  **Comparison and export**
    -   CSV includes documented column names and units.
    -   Comparisons reject or clearly flag mismatched graph/pair
        configurations.
10. **Determinism**
    -   Each random component is independently reproducible from its own
        seed.

------------------------------------------------------------------------

## 6. Code quality and explainability

Every new source file starts with a short header:

``` python
"""
COMPONENT : <component name>
PURPOSE   : <what this file does>
INPUTS    : <input files, arguments, or data shape>
OUTPUTS   : <files, return values, or side effects>
DEPENDS ON: <modules or data files>
WHY       : <why this component is needed in the project>
"""
```

-   Use type hints and docstrings on public functions.
-   Comment non-obvious decisions, especially pair normalization,
    disconnected-pair treatment, criticality definitions, seed
    separation, and graph-copy behavior. Comments should explain why,
    not restate code.
-   Keep graph parameters, thresholds, and seed configuration in a clear
    configuration layer rather than scattering literals.
-   Keep UI code separate from graph algorithms and experiment logic.
-   Prefer small functions with explicit inputs and outputs.
-   Use searchable tags where helpful:
    -   `APPROX:` --- an approximation that must be disclosed;
    -   `TODO:` --- a known gap or future improvement;
    -   `DECISION:` --- a deliberate design choice and its rationale.

------------------------------------------------------------------------

## 7. Git rules

-   Keep commits small and grouped by component.
-   Do not force-push or rewrite history.
-   Do not push or merge unless the user explicitly asks.
-   Never commit `.env` files, credentials, virtual environments,
    caches, or large generated artifacts.
-   Before finishing, review `git diff` and make sure unrelated changes
    remain untouched.

Suggested commit format:

``` text
<component>: <short description>
```

Examples:

``` text
graph: add seeded random regular generator
demand-pairs: implement all-valid-pairs selection
criticality: calculate per-edge demand impact
simulation: add reproducible random edge deletion
experiments: save and compare failure scenarios
app: add interactive criticality dashboard
```

------------------------------------------------------------------------

## 8. Dependency decisions

Before adding or replacing a dependency, record:

-   **Decision:** what is being added.
-   **Reason:** the problem it solves.
-   **Alternatives:** simpler options considered.
-   **Impact:** install size, deployment memory, maintenance.
-   **Verification:** how it will be tested.

The approved initial stack is:

-   Python
-   NetworkX --- graph representation, generators, and graph algorithms
-   NumPy --- numerical operations and seeded sampling where appropriate
-   pandas --- experiment tables and CSV export
-   Streamlit --- interactive application
-   Plotly --- interactive charts and graph-related visualizations
-   PyVis --- optional graph visualization, only if it materially
    improves the interface beyond the existing stack
-   pytest --- automated tests

Prefer the approved stack. Do not add a package merely because it is
convenient for one small operation.

------------------------------------------------------------------------

## 9. Application and performance

-   The target interface is a Streamlit application.
-   Keep core graph logic independent of Streamlit so it can be tested
    and reused.
-   Use caching only when cache keys include all inputs that affect
    results, including graph identity, demand pairs, thresholds, and
    relevant seeds.
-   Be explicit about computational cost. All-pairs demand selection and
    per-edge removal analysis can become expensive as graph size grows.
-   Do not silently cap the number of vertices, pairs, or edges. If a
    limit is needed for responsiveness, show the limit and explain its
    effect.
-   Avoid recomputing unchanged analysis after unrelated UI
    interactions.
-   Show a clear validation or error message for invalid parameters and
    missing experiment files; never leave a blank page or unexplained
    traceback.
-   Preserve the separation between original graph, criticality
    analysis, and deletion simulation.
-   Display enough configuration information that a user can reproduce
    the analysis.

------------------------------------------------------------------------

## 10. Timeline

The intended development plan is three weeks:

-   **Week 1:** project setup, graph generators and properties, graph
    visualization, manual/random/all-pairs demand-pair selection,
    baseline distances.
-   **Week 2:** individual edge criticality metrics and classification,
    manual/random edge deletion, combined impact analysis, graph and
    path visualization.
-   **Week 3:** experiment save/load, scenario comparison, CSV export,
    testing, Streamlit integration and polish, README and final
    demonstration.

Use the detailed day-by-day development plan as the implementation
roadmap. If work slips, report it and propose what to cut rather than
quietly reducing correctness checks.

------------------------------------------------------------------------

## 11. End-of-task checklist

Before reporting a task as complete, verify and report:

-   [ ] Files changed and the reason for each change.
-   [ ] Tests or commands actually run, with relevant output.
-   [ ] Tests not run, and why.
-   [ ] Any new dependency and its justification.
-   [ ] Whether the original graph remains unchanged where required.
-   [ ] Whether seeds and saved experiment state reproduce the result.
-   [ ] Evidence the change works from execution, not code inspection
    alone.
-   [ ] Known limitations, approximations, or unresolved errors.
-   [ ] README or development plan updated where appropriate.
-   [ ] `git diff` reviewed and unrelated changes preserved.
-   [ ] Next step written clearly enough for a new session to continue.

Do not say "done" if a critical correctness test has not run. State the
limitation plainly.

------------------------------------------------------------------------

## 12. Resuming in a new session

1.  Follow the start-of-session checklist.
2.  Establish the current state from repository files, tests, saved
    experiments, and Git---not from this document alone.
3.  Identify the smallest useful next task.
4.  Explain the proposed task and risks before changing anything.
5.  Implement and test one component at a time.
6.  Update documentation and handoff notes.
7.  Report measured results separately from design definitions and
    plans.

**Guiding principle:** edge importance is relative to the graph and
selected demand pairs; individual edge scores are not additive under
simultaneous failures; every reported number should be measured,
reproducible, and explainable in an interview.
