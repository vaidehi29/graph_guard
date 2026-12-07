"""
COMPONENT : Graph properties
PURPOSE   : Summarise a graph: size, density, degrees, and connected
            components.
INPUTS    : A simple undirected networkx.Graph (read only).
OUTPUTS   : A GraphProperties record. Undefined values are None and are
            shown as "N/A"; nothing is divided by zero.
DEPENDS ON: networkx.
WHY       : Users must see whether a graph is connected before choosing demand
            pairs, because no shortest path exists between components.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

import networkx as nx


@dataclass(frozen=True)
class GraphProperties:
    """Summary statistics of an undirected simple graph.

    Attributes:
        num_nodes: |V|.
        num_edges: |E|.
        density: 2|E| / (n(n-1)) for n >= 2; None (N/A) for n < 2.
        average_degree: 2|E| / n for n >= 1; None (N/A) for the empty graph.
        min_degree, max_degree: None (N/A) for the empty graph.
        degree_distribution: degree -> number of vertices, in increasing
            degree order. Only degrees that occur are listed.
        num_components: number of connected components (0 for the empty graph).
        component_sizes: vertex count of each component, largest first.
        is_connected: True iff exactly one component exists. The empty graph
            counts as not connected; a single vertex counts as connected.
    """

    num_nodes: int
    num_edges: int
    density: float | None
    average_degree: float | None
    min_degree: int | None
    max_degree: int | None
    degree_distribution: dict[int, int]
    num_components: int
    component_sizes: tuple[int, ...]
    is_connected: bool


def compute_graph_properties(G: nx.Graph) -> GraphProperties:
    """Compute :class:`GraphProperties` for ``G`` without modifying it.

    Raises:
        ValueError: if ``G`` is directed, a multigraph, or has self-loops.
            These are outside the project's simple undirected graph model, and
            the density formula below would be wrong for them.
    """
    if G.is_directed():
        raise ValueError("Graph properties require an undirected graph.")
    if G.is_multigraph():
        raise ValueError("Graph properties require a simple graph (no parallel edges).")
    if nx.number_of_selfloops(G) > 0:
        raise ValueError("Graph properties require a simple graph (no self-loops).")

    n = G.number_of_nodes()
    m = G.number_of_edges()
    degrees = [deg for _, deg in G.degree]

    # DECISION: nx.density returns 0 for n < 2, which would present an
    # undefined ratio as a measured zero. Report None (N/A) instead.
    density = 2 * m / (n * (n - 1)) if n >= 2 else None
    average_degree = 2 * m / n if n >= 1 else None

    component_sizes = tuple(
        sorted((len(c) for c in nx.connected_components(G)), reverse=True)
    )

    return GraphProperties(
        num_nodes=n,
        num_edges=m,
        density=density,
        average_degree=average_degree,
        min_degree=min(degrees) if degrees else None,
        max_degree=max(degrees) if degrees else None,
        degree_distribution=dict(sorted(Counter(degrees).items())),
        num_components=len(component_sizes),
        component_sizes=component_sizes,
        # nx.is_connected raises on the empty graph; count components instead.
        is_connected=len(component_sizes) == 1,
    )
