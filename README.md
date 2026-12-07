# GraphGuard --- Interactive Graph Failure Simulation & Critical Edge Analytics

A three-week implementation plan for building a standalone graph
analytics application. GraphGuard generates undirected graphs, selects
demand pairs, measures edge criticality, simulates edge failures, and
compares experiments.

The plan is intentionally independent of distance-preserver construction
algorithms. It does **not** implement or compare Naive, Bodwin V2, or
Coppersmith--Elkin algorithms.

## Project goal

Build an interactive application that answers questions such as:

-   Which edges matter most for a chosen set of source--destination
    demand pairs?
-   How much do shortest-path distances change when selected edges fail?
-   Which demand pairs become disconnected?
-   Does removing individually critical edges together have a larger or
    different effect than their individual scores suggest?
-   How do different failure scenarios compare on the same graph?

**Important interpretation:** edge importance is relative to the
selected demand-pair set. An edge can be critical for one demand set and
unimportant for another. Selecting every valid pair provides an
all-pairs (universal-for-this-graph) edge-importance view; it does not
create a graph-independent universal score.

## Scope and fixed design decisions

  -----------------------------------------------------------------------
  Area                                Initial implementation
  ----------------------------------- -----------------------------------
  Graphs                              Erdős--Rényi, random regular, grid,
                                      complete

  Graph model                         Undirected, unweighted, simple; no
                                      loops or parallel edges

  Demand pairs                        Manual, random, all valid unordered
                                      pairs

  Criticality                         Individual edge-removal analysis on
                                      the original graph

  Failure simulation                  Manual edge selection or seeded
                                      random deletion

  Analysis                            Shortest-path changes,
                                      disconnections, component counts

  Experiments                         Save, reload, compare, export CSV

  Interface                           Streamlit

  Core libraries                      NetworkX, NumPy, Pandas, Plotly;
                                      PyVis optional
  -----------------------------------------------------------------------

### Non-goals for the first version

-   Weighted or directed graphs
-   Dynamic/streaming graphs
-   Edge or vertex failure probabilities
-   Implementing distance-preserver algorithms
-   Distributed or large-scale graph processing
-   Graphs with millions of vertices

These can be considered only after the first version is working and
tested.

------------------------------------------------------------------------

# Three-week development roadmap

## Week 1 --- Graph generation, graph inspection, and demand-pair selection

**Week objective:** Build a reliable graph input layer and make it
possible to define exactly which source--destination pairs the analysis
will consider.

**End-of-week deliverable:** A working Streamlit page where a user can
generate one of the four supported graph types, inspect its properties,
choose demand pairs in any of the three modes, and save the graph and
pair configuration in application state.

### Day 1 --- Repository setup and application skeleton

**Tasks**

1.  Create the project directory and Python virtual environment.
2.  Add the initial dependencies:
    -   `networkx`
    -   `numpy`
    -   `pandas`
    -   `streamlit`
    -   `plotly`
    -   `pytest`
    -   `pyvis` (optional; use only if the chosen graph rendering
        approach needs it)
3.  Create the module structure shown in the project layout below.
4.  Create a minimal `app.py` with navigation or clearly separated
    sections:
    -   Graph Generation
    -   Demand Pairs
    -   Edge Criticality
    -   Failure Simulation
    -   Experiment Comparison
5.  Add a small configuration module for defaults and validation limits.
6.  Add a README section describing how to install and run the
    application.

**Implementation notes**

-   Keep graph generation and analysis logic outside the Streamlit UI.
-   Use NetworkX graph objects as the internal graph representation.
-   Use stable integer node labels `0, 1, ..., n-1` for generated
    graphs.
-   Keep the original graph immutable during simulations: always work on
    a copy when removing edges.

**Tests / acceptance checks**

-   The application starts with `streamlit run app.py`.
-   Every module can be imported independently.
-   A small manually created graph can be displayed.
-   Invalid input produces a clear message rather than a traceback.

**Deliverable:** Repository skeleton, environment setup, and a running
empty application.

### Day 2 --- Erdős--Rényi and random regular graph generators

**Tasks**

1.  Implement `generate_erdos_renyi(n, p, seed)`.
2.  Validate:
    -   `n` is positive and within the configured UI limit.
    -   `p` lies in `[0, 1]`.
    -   `seed` is an integer or `None`.
3.  Implement `generate_random_regular(n, d, seed)`.
4.  Validate:
    -   `0 <= d < n`.
    -   `n * d` is even.
    -   The requested degree is feasible.
5.  Ensure the output graph is simple and undirected.
6.  Return the graph together with the parameters used to generate it.

**Implementation notes**

-   Use NetworkX's seeded graph generators.
-   Do not silently change an invalid degree or edge probability.
-   Random regular graphs are not guaranteed to be connected for every
    valid parameter combination. Report connectivity rather than
    silently replacing the generated graph.
-   Keep graph-generation seed separate from demand-pair and deletion
    seeds.

**Tests / acceptance checks**

-   ER with `p=0` has zero edges.
-   ER with `p=1` is complete.
-   Random regular graph has degree `d` at every vertex.
-   Invalid parity and degree inputs are rejected.
-   Repeating a generator call with the same parameters and seed gives
    the same edge set.

**Deliverable:** Tested ER and random-regular generators.

### Day 3 --- Grid and complete graph generators; graph properties

**Tasks**

1.  Implement `generate_grid(rows, cols)`.
2.  Use a deterministic node-label mapping from grid coordinates to
    integer IDs.
3.  Implement `generate_complete(n)`.
4.  Implement `compute_graph_properties(G)`:
    -   Number of vertices
    -   Number of edges
    -   Density
    -   Average degree
    -   Minimum and maximum degree
    -   Degree distribution
    -   Number of connected components
    -   Size of each connected component
    -   Whether the graph is connected
5.  Add a graph-properties panel to the UI.

**Implementation notes**

-   Grid nodes should be connected to their horizontal and vertical
    neighbours only.
-   For a complete graph, verify `|E| = n(n-1)/2`.
-   Define density as `2|E| / (n(n-1))` for `n > 1`; handle graphs with
    fewer than two vertices explicitly.
-   Display component information because shortest paths do not exist
    between vertices in different components.

**Tests / acceptance checks**

-   A `1 × 1` grid has one node and no edges.
-   A `2 × 3` grid has six nodes and seven edges.
-   A complete graph on `n` nodes has exactly `n(n-1)/2` edges.
-   Property calculations match hand-computed values on small graphs.

**Deliverable:** All four graph generators and graph-property summary.

### Day 4 --- Graph visualization and graph configuration state

**Tasks**

1.  Implement a reusable graph visualization function.
2.  Display node labels and edges clearly for small and medium graphs.
3.  Add a layout selector if useful (spring, circular, shell, grid
    layout where applicable).
4.  Add graph generation controls that change based on selected graph
    type.
5.  Display the graph seed and generation parameters beside the graph.
6.  Store the generated graph and configuration in `st.session_state`.

**Implementation notes**

-   Use Plotly for a responsive graph view; use PyVis only if it offers
    a clearly better interactive experience.
-   Avoid drawing labels on every node for large graphs if the display
    becomes unreadable.
-   Use the same node positions when switching between graph views of
    the same graph, where practical.
-   Do not regenerate the graph on every unrelated UI interaction. Store
    it in session state and regenerate only when the user explicitly
    requests it or changes generation parameters and confirms.

**Tests / acceptance checks**

-   All four graph types render.
-   Graph properties correspond to the graph being displayed.
-   Rerunning the Streamlit app does not unexpectedly change the graph.
-   Changing the graph seed changes a random graph; keeping the seed
    reproduces it.

**Deliverable:** Graph generation page with a stable visualization.

### Day 5 --- Demand-pair selection modes

**Tasks**

Implement three demand-pair selection modes.

**A. Manual selection**

-   Let the user select two distinct vertices at a time.
-   Provide a clear selected-pairs list.
-   Allow removal of a pair.
-   Reject self-pairs and duplicates.
-   Since the graph is undirected, treat `(u, v)` and `(v, u)` as the
    same pair.

**B. Random selection**

-   Accept the requested number of pairs `k`.
-   Use a dedicated demand-pair seed.
-   Sample without replacement from valid unordered vertex pairs.
-   Reject requests where `k` exceeds the number of available valid
    pairs.
-   Repeating the same graph and seed should reproduce the same pair
    set.

**C. Select all valid pairs --- all-pairs importance mode**

-   Provide an explicit "Select all valid pairs" option.
-   Generate every unordered pair `{u, v}` with `u != v`.
-   For `n` vertices, the total number of possible unordered pairs is
    `n(n-1)/2`.
-   Show the pair count before starting analysis.
-   If the graph is disconnected, identify pairs that are initially
    unreachable. For the initial criticality analysis, either restrict
    the scored set to pairs connected in the original graph or clearly
    include and report the unreachable pairs separately. Use one
    consistent policy throughout the experiment and store it with the
    experiment.

**Implementation notes**

-   Store pairs in a canonical form, for example
    `(min(u, v), max(u, v))`.
-   Keep the demand-pair seed independent of the graph seed.
-   Do not allow the random-pair selection process to mutate the graph.
-   For large `n`, all-pairs mode can become expensive; show a warning
    or configurable upper limit before creating a very large pair list.

**Tests / acceptance checks**

-   No pair contains the same vertex twice.
-   No duplicate or reversed duplicate pairs exist.
-   Random mode is reproducible for a fixed seed.
-   All-pairs mode returns exactly `n(n-1)/2` pairs before any
    disconnected-pair filtering.
-   Manual mode rejects invalid node IDs and duplicate pairs.

**Deliverable:** Demand-pair selection page with manual, random, and
all-pairs modes.

### Day 6 --- Week 1 integration and validation

**Tasks**

1.  Connect graph generation, properties, visualization, and pair
    selection.
2.  Add a compact configuration summary:
    -   Graph type and parameters
    -   Graph seed
    -   Number of vertices and edges
    -   Demand-pair mode
    -   Demand-pair seed, if applicable
    -   Number of selected pairs
    -   Number of initially unreachable pairs
3.  Add a "Reset graph" and "Reset demand pairs" action.
4.  Test each graph type with each demand-pair mode.
5.  Fix state-management issues before adding analysis features.

**Week 1 completion checklist**

-   [ ] Four graph generators work.
-   [ ] Graph properties are correct.
-   [ ] Graph visualization is usable.
-   [ ] Manual demand-pair selection works.
-   [ ] Random demand-pair selection is reproducible.
-   [ ] All-pairs selection is implemented and labelled clearly.
-   [ ] Disconnected pairs are handled explicitly.
-   [ ] Graph and demand-pair seeds are independent.
-   [ ] The application preserves the selected graph and pairs across
    reruns.

**Week 1 milestone:** The application can produce a reproducible
graph-and-demand-pair input for analysis.

------------------------------------------------------------------------

## Week 2 --- Edge criticality, failure simulation, and impact analysis

**Week objective:** Implement the mathematical analysis. First score
each edge independently against the original graph; then let the user
remove one or more edges and measure the combined effect.

**End-of-week deliverable:** A working analysis pipeline that classifies
edges, supports manual and random failure selection, and reports
shortest-path impact and disconnections.

### Day 7 --- Baseline shortest-path distances

**Tasks**

1.  Implement a function that computes the original shortest-path
    distance for every selected demand pair.
2.  Use BFS because the initial graph model is unweighted.
3.  Store results in a pair-to-distance mapping.
4.  Represent unreachable pairs explicitly (for example, `None`), not as
    a large numeric sentinel.
5.  Record the baseline connected-component count.

**Implementation notes**

-   Avoid running a separate BFS for every pair if a single-source BFS
    can serve multiple pairs with the same source.
-   Group demand pairs by source vertex when computing baseline
    distances.
-   For an undirected pair, choose a consistent source ordering.
-   The baseline must always refer to the original graph before any
    simulated deletions.

**Tests / acceptance checks**

-   Compare distances against `networkx.shortest_path_length` on small
    graphs.
-   Test connected and disconnected graphs.
-   Confirm the original graph is not modified.
-   Confirm every selected pair has exactly one baseline result.

**Deliverable:** Baseline distance computation module.

### Day 8 --- Individual edge-removal analysis

**Tasks**

For every original edge `e = (u, v)`:

1.  Create a temporary graph copy `G-e`.
2.  Remove only edge `e`.
3.  Recompute distances for the selected demand pairs.
4.  Compare each new distance with its baseline distance.
5.  Record which pairs are affected by this single-edge failure.
6.  Store the per-edge results in a structured table.

**Core metric**

For the selected demand-pair set `P`, define:

`A(e) = number of pairs whose distance increases or becomes disconnected after removing e`.

A pair is affected if its post-removal distance is greater than its
original distance, including the case where the pair becomes
disconnected.

**Implementation notes**

-   This is an individual-edge experiment: each edge is removed from the
    original graph independently.
-   Do not remove one edge and then score the next edge on the already
    modified graph.
-   Keep the implementation straightforward and correct before
    attempting performance optimisations.
-   For an initially unreachable pair, do not count it as newly affected
    by an edge failure. Keep it in a separate baseline-unreachable count
    or exclude it from the scored pair set, according to the policy
    selected in Week 1.

**Tests / acceptance checks**

-   A bridge in a connected graph disconnects at least one demand pair
    that uses it as the only connection.
-   Removing an edge not used by any selected shortest route may leave
    all selected distances unchanged.
-   A graph with alternate equal-length shortest paths can have an edge
    with shortest-path usage but zero distance impact when removed.
-   Scores are computed independently from the same original graph.

**Deliverable:** Per-edge individual failure analysis.

### Day 9 --- Criticality metrics

**Tasks**

Calculate and store the following metrics for each edge.

**1. Affected demand-pair count**

`A(e) = |{(s,t) in P : d_(G-e)(s,t) > d_G(s,t)}|`

A pair that becomes disconnected is included in this count.

**2. Affected percentage**

`C(e) = 100 * A(e) / |P_scored|`

Use the number of eligible, originally connected demand pairs as the
denominator if the Week 1 policy excludes initially unreachable pairs.
If no pairs are eligible, display N/A rather than dividing by zero.

**3. Total finite distance increase**

`D(e) = sum of (d_(G-e)(s,t) - d_G(s,t))`

Sum only over pairs that remain connected after removal. Report the
number of newly disconnected pairs separately; do not add infinity to
the sum.

**4. Demand-pair edge betweenness**

`B_P(e) = sum_(s,t in P) sigma_st(e) / sigma_st`

Here `sigma_st` is the number of shortest paths between `s` and `t`, and
`sigma_st(e)` is the number of those shortest paths that contain edge
`e`.

This metric measures shortest-path dependency. It is not the same as
removal impact: an edge can lie on shortest paths while its removal
causes no increase because equal-length alternatives remain.

**Implementation notes**

-   Keep metric definitions in docstrings and the README.
-   Use NetworkX edge betweenness only if its normalization and pair
    weighting match the intended demand-pair definition. Otherwise
    implement the selected-pair calculation explicitly.
-   Store raw values, not just a category label.

**Tests / acceptance checks**

-   Verify all metrics by hand on tiny path, cycle, and diamond graphs.
-   On a path graph, each edge separates the pairs whose unique paths
    cross it.
-   On a diamond graph, removing one of two equal-length alternatives
    does not increase the distance for the pair joining the endpoints.
-   Ensure percentages use the documented denominator.

**Deliverable:** Complete per-edge metric table.

### Day 10 --- Criticality categories and edge inspection

**Tasks**

1.  Implement configurable category thresholds based on affected-pair
    percentage.
2.  Use these initial defaults:
    -   Highly Critical: 75%--100%
    -   Critical: 40%--less than 75%
    -   Important: 10%--less than 40%
    -   Not Important: 0%--less than 10%
3.  Make thresholds editable in the UI.
4.  Validate that thresholds are ordered, non-overlapping, and cover the
    full percentage range.
5.  Colour graph edges by category:
    -   Highly Critical --- red
    -   Critical --- orange
    -   Important --- yellow
    -   Not Important --- green
6.  On edge selection, show:
    -   Edge endpoints
    -   Category
    -   Affected count and percentage
    -   Total finite distance increase
    -   Newly disconnected pair count
    -   Demand-pair edge betweenness

**Implementation notes**

-   These thresholds are application defaults, not universal
    mathematical definitions.
-   Keep the original criticality scores fixed during a deletion
    experiment. Recompute them only when the graph, demand-pair set, or
    threshold configuration is changed and the user starts a new
    analysis.
-   Include a table view as an alternative to inspecting edges visually.

**Tests / acceptance checks**

-   Boundary values (0%, 10%, 40%, 75%, 100%) map to the intended
    category.
-   Changing a threshold updates categories and graph colours.
-   Selecting an edge displays the correct row from the score table.

**Deliverable:** Edge criticality dashboard.

### Day 11 --- Manual and random edge deletion

**Tasks**

Implement two failure-selection modes.

**A. Manual deletion**

-   Let the user click/select any edge, regardless of its category.
-   Show selected edges in a list.
-   Allow deselection and undo before confirmation.
-   Add filters such as "show Highly Critical edges".
-   Add shortcuts to select all edges in a category, while still
    allowing the user to review the selection.
-   Confirm the exact edge set before running the simulation.

**B. Random deletion**

-   Let the user specify either a number of edges or a percentage of the
    original edge set.
-   Sample distinct edges without replacement.
-   Use a dedicated edge-deletion seed.
-   Provide a way to rerun with a new seed or reproduce the same
    selection.

For percentage-based selection, define the deletion count as:

`k = floor((percentage / 100) * |E|)`

Display the resulting integer `k` before running the simulation.

**Independent seed rules**

-   Graph seed controls graph generation only.
-   Demand-pair seed controls random demand-pair selection only.
-   Edge-deletion seed controls random failure selection only.

Changing the deletion seed must not change the graph or demand pairs.

**Tests / acceptance checks**

-   Manual mode can select any edge.
-   Random mode never selects an edge twice.
-   The selected count matches the requested count or documented
    percentage rounding.
-   Same graph, same edge set, and same deletion seed reproduce the same
    deleted edges.
-   Changing only the deletion seed leaves the graph and demand pairs
    unchanged.

**Deliverable:** Failure-selection interface and deletion module.

### Day 12 --- Combined failure impact analysis

**Tasks**

1.  Copy the original graph.
2.  Remove the selected set of edges from the copy.
3.  Recompute shortest-path distances for all selected demand pairs.
4.  Compare each result against the original baseline.
5.  Classify each demand pair:
    -   **Unaffected:** distance remains the same.
    -   **Distance increased:** the pair remains connected but the
        shortest distance is larger.
    -   **Disconnected:** no path remains.
6.  Calculate aggregate impact metrics:
    -   Number and percentage of affected pairs
    -   Number of disconnected pairs
    -   Average finite distance increase among pairs that remain
        connected
    -   Maximum finite distance increase among pairs that remain
        connected
    -   Original and remaining edge counts
    -   Original and modified connected-component counts

**Important calculation rule**

Do not include disconnected pairs in average or maximum finite distance
increase. Report them separately. If no affected pair remains connected,
show N/A for the finite-increase average and maximum.

**Important experiment rule**

The combined effect of several deleted edges must be recomputed
directly. Do not add their individual criticality scores to estimate the
combined impact: failures can interact, share alternate routes, or
jointly disconnect pairs.

**Tests / acceptance checks**

-   Removing no edges produces zero impact.
-   Removing one edge agrees with its individual edge-removal analysis.
-   Removing two edges is computed from the graph with both edges
    removed.
-   Average and maximum finite increases exclude disconnected pairs.
-   The original graph remains unchanged after simulation.

**Deliverable:** Combined failure impact report.

### Day 13 --- Visualising the failure result and Week 2 integration

**Tasks**

1.  Show original and modified graph views.
2.  Highlight deleted edges distinctly.
3.  Add a demand-pair result table with original distance, new distance,
    change, and status.
4.  Allow a user to select a demand pair and inspect:
    -   Original shortest path
    -   Modified shortest path, if one exists
    -   Whether the pair became disconnected
5.  Add summary charts for status counts and distance increases.
6.  Run end-to-end tests using small known graphs.

**Week 2 completion checklist**

-   [ ] Baseline distances are correct.
-   [ ] Every edge is scored independently against the original graph.
-   [ ] All four criticality metrics are calculated and documented.
-   [ ] Category thresholds are configurable.
-   [ ] Edge inspection shows the correct metrics.
-   [ ] Manual edge selection works.
-   [ ] Random edge selection is reproducible.
-   [ ] The three seeds are independent.
-   [ ] Combined deletion impact is recomputed directly.
-   [ ] Disconnected pairs are handled separately from finite distance
    increases.
-   [ ] Original and modified graph views are distinguishable.

**Week 2 milestone:** The application can explain both why an edge is
critical individually and what happens when a chosen set of edges fails
together.

------------------------------------------------------------------------

## Week 3 --- Experiment management, comparison, testing, and polish

**Week objective:** Turn the analysis pipeline into a reproducible tool.
Users should be able to save different failure scenarios on the same
graph, reload them, compare them, and export their results.

**End-of-week deliverable:** A complete GraphGuard prototype with saved
experiments, comparison charts, CSV export, tests, and documentation.

### Day 14 --- Experiment data model

**Tasks**

Define a structured experiment record. Each saved experiment should
include:

-   Experiment ID, name, and timestamp
-   Graph type and generation parameters
-   Graph seed
-   Actual graph nodes and edges (or a stable serialised representation)
-   Demand-pair mode and actual selected pairs
-   Demand-pair seed, if applicable
-   Initially unreachable pair policy and count
-   Criticality thresholds
-   Per-edge metric values and categories
-   Failure-selection mode (manual or random)
-   Actual deleted edge set
-   Edge-deletion seed, if applicable
-   Aggregate impact metrics
-   Per-demand-pair before/after results

**Implementation notes**

-   Save the actual graph, pairs, and deleted edges, not only the seeds.
    A future NetworkX version or generator implementation may not
    reproduce an old result from a seed alone.
-   Use JSON for structured experiment metadata and CSV for tabular
    result exports.
-   Store one experiment per file initially; avoid introducing a
    database unless the project genuinely needs one.
-   Define a schema version so the saved format can be migrated later.

**Tests / acceptance checks**

-   A saved experiment contains enough information to reconstruct its
    graph and simulation.
-   Loading an experiment reproduces its aggregate metrics.
-   Missing or malformed fields produce a clear validation error.
-   Saving one experiment does not overwrite another.

**Deliverable:** Experiment schema and save/load functions.

### Day 15 --- Experiment manager and experiment history

**Tasks**

1.  Implement `save_experiment`.
2.  Implement `load_experiment`.
3.  Implement `list_experiments`.
4.  Implement `delete_experiment` with a confirmation step.
5.  Give each experiment a unique ID.
6.  Allow the user to add a human-readable experiment name.
7.  Show an experiment history table with:
    -   Name
    -   Date/time
    -   Graph type
    -   Number of vertices and edges
    -   Demand-pair count
    -   Number of deleted edges
    -   Affected-pair percentage
    -   Disconnected-pair count
8.  Add a "Load experiment" action.

**Implementation notes**

-   Keep saved experiments under `data/experiments/`.
-   Avoid relying only on Streamlit session state for persistence;
    session state disappears when the session ends.
-   Make the storage path configurable.
-   Keep the raw experiment record separate from presentation-specific
    UI state.

**Tests / acceptance checks**

-   Experiments remain available after restarting the application.
-   Two experiments with the same display name still have different IDs.
-   Loading an experiment restores the correct graph, demand pairs, and
    failure set.
-   Deleting an experiment requires explicit confirmation.

**Deliverable:** Persistent experiment history.

### Day 16 --- Scenario comparison

**Tasks**

Allow the user to select multiple saved experiments for comparison.

Useful scenarios include:

-   Random edge deletion
-   Manual edge deletion
-   Deletion of all Highly Critical edges
-   Deletion of a selected number of Not Important edges
-   Different random deletion seeds on the same graph
-   Different demand-pair sets on the same graph

Compare the following metrics:

-   Number of deleted edges
-   Remaining edges
-   Affected demand-pair percentage
-   Affected demand-pair count
-   Newly disconnected pairs
-   Average finite distance increase
-   Maximum finite distance increase
-   Number of connected components after failure

**Comparison safeguards**

-   Clearly identify when experiments use different graphs.
-   Clearly identify when experiments use different demand-pair sets.
-   Do not imply a direct like-for-like comparison if the graph or
    demand-pair set differs.
-   Prefer comparisons on the same graph and same demand-pair set when
    evaluating deletion strategies.
-   Display N/A where a metric is not comparable or is undefined.

**Deliverable:** Experiment comparison page with a table and grouped
charts.

### Day 17 --- CSV export and result reporting

**Tasks**

Provide CSV export for:

1.  Per-edge criticality metrics.
2.  Per-demand-pair impact results.
3.  Deleted edge list.
4.  Experiment summary.
5.  Cross-experiment comparison table.

Add a compact downloadable experiment report containing the experiment
configuration and key metrics.

**Suggested column names**

Per-edge metrics:

`edge_u, edge_v, affected_pairs, affected_percentage, finite_distance_increase, disconnected_pairs, demand_pair_betweenness, category`

Per-demand-pair impact:

`source, target, original_distance, modified_distance, distance_increase, status`

Experiment summary:

`experiment_id, name, graph_type, nodes, original_edges, remaining_edges, demand_pair_mode, demand_pair_count, deletion_mode, deleted_edge_count, affected_pairs, affected_percentage, disconnected_pairs, average_finite_increase, max_finite_increase, components_after`

**Tests / acceptance checks**

-   CSV files open correctly in spreadsheet software.
-   Column names and units are documented.
-   Exported values match the UI.
-   Empty or undefined values are exported consistently.

**Deliverable:** Exportable results and a reproducible experiment
summary.

### Day 18 --- Correctness testing on small reference graphs

**Tasks**

Create a dedicated test suite using small graphs whose expected answers
can be calculated manually.

**Reference graph A --- Path**

`0 — 1 — 2 — 3`

Use several demand pairs, including `(0,3)`, `(0,2)`, and `(1,3)`. Check
that deleting an edge affects exactly the pairs whose only path uses it.

**Reference graph B --- Cycle**

A cycle with four vertices. Delete one edge and verify that connected
pairs may experience increased distances rather than disconnection.

**Reference graph C --- Diamond**

Two equal-length routes between a pair of endpoints. Delete one route
edge and verify that the endpoint distance can remain unchanged due to
the alternate route.

**Reference graph D --- Disconnected graph**

Use two separate components. Confirm initially unreachable pairs are
reported separately and are not mistakenly counted as newly disconnected
by an edge failure.

**Reference graph E --- Complete graph**

Delete one edge and verify that the endpoints remain connected by a path
of length two when at least three vertices exist.

**Additional tests**

-   Seed reproducibility for graph generation.
-   Seed reproducibility for demand-pair selection.
-   Seed reproducibility for edge deletion.
-   No mutation of the original graph.
-   Correct threshold boundaries.
-   Correct all-pairs count.
-   Correct CSV contents.
-   Save/load round trip.

**Deliverable:** Unit and integration test suite covering core
correctness.

### Day 19 --- Performance checks and safe limits

**Tasks**

1.  Measure graph generation time for representative sizes.
2.  Measure all-pairs demand-pair creation time.
3.  Measure per-edge criticality runtime.
4.  Measure combined deletion simulation runtime.
5.  Identify the practical upper limits for the Streamlit interface.
6.  Add warnings before expensive all-pairs or edge-scoring operations.
7.  Add progress indicators for long-running calculations where
    practical.

**Implementation notes**

-   The straightforward criticality approach may require a graph copy
    and distance recomputation for every edge. This can become
    expensive.
-   First profile the real implementation; do not prematurely replace
    the correct baseline with a complicated optimisation.
-   Reuse BFS results within a single graph version by grouping demand
    pairs by source.
-   Cache results only when the cache key includes the graph,
    demand-pair set, and relevant configuration.
-   Keep all-pairs mode available, but communicate that its cost grows
    quickly with graph size and number of edges.

**Tests / acceptance checks**

-   The application warns before launching a calculation above
    configured limits.
-   The UI remains responsive or displays progress during supported
    workloads.
-   Caching never returns scores for a different graph or demand-pair
    set.
-   Performance limits are documented as measured application limits,
    not mathematical guarantees.

**Deliverable:** Basic performance profile and sensible UI safeguards.

### Day 20 --- UI polish, documentation, and reproducibility review

**Tasks**

1.  Make the application workflow clear:
    -   Generate graph
    -   Inspect graph
    -   Select demand pairs
    -   Run criticality analysis
    -   Explore edge scores
    -   Select failed edges
    -   Run failure simulation
    -   Save experiment
    -   Compare experiments
2.  Add short explanations of each metric directly in the UI.
3.  Add a warning that criticality is demand-set-dependent.
4.  Add a warning that individual scores do not add up to combined
    failure impact.
5.  Add a clear distinction between originally unreachable pairs and
    newly disconnected pairs.
6.  Document installation, execution, features, assumptions, and
    limitations.
7.  Verify that all three random seeds are displayed and stored.
8.  Verify that a saved experiment can be reproduced from its stored
    graph, pairs, and deleted edges.

**Deliverable:** User-facing documentation and a coherent workflow.

### Day 21 --- Final acceptance run and project freeze

**Tasks**

Run a complete demonstration from a clean application start.

**Suggested final demonstration**

1.  Generate a small ER graph with a fixed graph seed.
2.  Display graph properties.
3.  Select a fixed number of random demand pairs using a separate
    demand-pair seed.
4.  Run criticality analysis and inspect the edge-score table.
5.  Switch to all-pairs mode on a small connected graph and verify the
    pair count.
6.  Select the highest-criticality edges manually and run a failure
    simulation.
7.  Save the experiment.
8.  Generate a random deletion scenario using a different deletion seed
    on the same graph and same demand-pair set.
9.  Save the second experiment.
10. Compare the two scenarios.
11. Export the per-edge, per-pair, and summary CSV files.
12. Restart the application and load both saved experiments.

**Final acceptance checklist**

-   [ ] All four graph generators work.
-   [ ] Graph properties are correct.
-   [ ] Manual, random, and all-pairs demand selection work.
-   [ ] Demand-pair handling is correct for undirected graphs.
-   [ ] Individual edge criticality metrics are correct on reference
    graphs.
-   [ ] Category thresholds are configurable.
-   [ ] Manual and random edge deletion work.
-   [ ] Graph, demand-pair, and deletion seeds are independent.
-   [ ] Combined failure impact is recalculated from the modified graph.
-   [ ] Newly disconnected pairs are reported separately.
-   [ ] Original graph data is never mutated by a simulation.
-   [ ] Experiments can be saved, loaded, and compared.
-   [ ] CSV export works.
-   [ ] Tests pass.
-   [ ] README explains setup, workflow, metric definitions, and
    limitations.

**Week 3 milestone:** GraphGuard is a usable, reproducible graph failure
analytics prototype.

------------------------------------------------------------------------

# Suggested project structure

``` text
GraphGuard/
│
├── app.py
├── config.py
├── requirements.txt
├── README.md
│
├── graph/
│   ├── __init__.py
│   ├── generators.py
│   ├── graph_properties.py
│   └── visualization.py
│
├── demand_pairs/
│   ├── __init__.py
│   ├── selection.py
│   └── validation.py
│
├── criticality/
│   ├── __init__.py
│   ├── scoring.py
│   └── classification.py
│
├── simulation/
│   ├── __init__.py
│   ├── edge_deletion.py
│   └── impact_analysis.py
│
├── experiments/
│   ├── __init__.py
│   ├── schema.py
│   ├── manager.py
│   ├── comparison.py
│   └── export.py
│
├── dashboard/
│   ├── graph_page.py
│   ├── demand_pairs_page.py
│   ├── criticality_page.py
│   ├── deletion_page.py
│   ├── impact_page.py
│   └── comparison_page.py
│
├── data/
│   └── experiments/
│
└── tests/
    ├── test_generators.py
    ├── test_graph_properties.py
    ├── test_demand_pairs.py
    ├── test_criticality.py
    ├── test_simulation.py
    ├── test_experiments.py
    └── test_export.py
```

# Recommended implementation order

The week-by-week schedule is the target plan, but dependencies matter.
Follow this order if a task slips:

1.  Correct graph generation and stable graph state.
2.  Correct demand-pair selection, including all-pairs mode.
3.  Correct baseline shortest-path distances.
4.  Correct individual edge-removal scores.
5.  Correct combined failure simulation.
6.  Saving and loading experiments.
7.  Comparison and export.
8.  Visual polish and optional enhancements.

Do not spend too much time perfecting the graph visualization before the
underlying scores and simulations are correct.

# Core mathematical definitions

Let `G = (V, E)` be an undirected, unweighted graph and let `P` be the
selected set of distinct, unordered demand pairs.

For a pair `(s,t)`, let `d_G(s,t)` be its shortest-path distance in the
original graph. For an edge `e`, let `G-e` denote the graph after
removing only that edge.

-   **Affected pair:** a pair whose distance increases or becomes
    disconnected after removing the edge.
-   **Affected-pair count:** number of affected eligible pairs.
-   **Affected percentage:** affected-pair count divided by the number
    of eligible pairs, multiplied by 100.
-   **Finite distance increase:** sum of distance increases only for
    pairs that remain connected.
-   **Newly disconnected count:** pairs that were connected originally
    but become disconnected after failure.
-   **Demand-pair edge betweenness:** sum, over selected pairs, of the
    fraction of their original shortest paths that contain the edge.

For a set of deleted edges `F`, the impact must be measured on `G-F`
directly. It is not generally equal to the sum of the individual edge
scores.

# Randomness and reproducibility

Use three independent seeds:

  -----------------------------------------------------------------------
  Seed                    Controls                Must not change when
                                                  another seed changes
  ----------------------- ----------------------- -----------------------
  Graph seed              Random graph generation Demand pairs and
                                                  deletion selection

  Demand-pair seed        Random demand-pair      Graph and deletion
                          selection               selection

  Edge-deletion seed      Random failed-edge      Graph and demand pairs
                          selection               
  -----------------------------------------------------------------------

For every saved experiment, store the actual graph edge list, actual
demand-pair list, and actual deleted-edge list. Seeds and generator
parameters should also be stored as provenance.

# Initial dependency list

``` text
networkx
numpy
pandas
streamlit
plotly
pytest
```

Optional:

``` text
pyvis
```

Pin tested package versions in `requirements.txt` once the first working
environment is established.

# Definition of done

GraphGuard is complete for its first version when a user can generate a
graph, select demand pairs (including all valid pairs), identify
critical edges, simulate one or more edge failures, understand the
effect on shortest paths and connectivity, save multiple scenarios,
compare them fairly, and export the underlying results.

The emphasis is on correctness, transparent metric definitions, and
reproducibility---not on implementing a novel distance-preserver
algorithm.
