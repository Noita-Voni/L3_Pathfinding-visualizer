"""
Version 3 search algorithms — generator versions.
Grid.step_cost now takes (from_r, from_c, to_r, to_c) to support diagonal costs.
"""
from dataclasses import dataclass, field
import heapq
import time
from typing import Callable, Optional

from grid import Grid
from heuristic import manhattan


@dataclass
class SearchStep:
    expanded:       set   = field(default_factory=set)
    frontier:       set   = field(default_factory=set)
    path:           list  = field(default_factory=list)
    done:           bool  = False
    found:          bool  = False
    cost:           float = 0.0
    nodes_expanded: int   = 0
    algorithm:      str   = ""
    heuristic:      str   = ""
    weight:         float = 1.0


def _reconstruct(came_from, goal):
    path, node = [], goal
    while node is not None:
        path.append(node)
        node = came_from[node]
    path.reverse()
    return path


# ---- A* / Weighted A* (generator) -----------------------------------
def astar_gen(grid: Grid,
              h: Callable = manhattan,
              weight: float = 1.0,
              h_name: str = "Manhattan"):
    start, goal = grid.start, grid.goal
    label = "A*" if weight == 1.0 else f"wA*(w={weight:.1f})"

    counter   = 0
    g_cost    = {start: 0.0}
    came_from = {start: None}
    prev_node = {start: None}   # for step_cost from->to
    heap      = [(h(start, goal) * weight, counter, start)]
    expanded  = set()
    frontier_s = {start}

    while heap:
        f, _, node = heapq.heappop(heap)
        frontier_s.discard(node)
        if node in expanded:
            continue
        expanded.add(node)

        yield SearchStep(
            expanded=set(expanded),
            frontier=set(frontier_s),
            nodes_expanded=len(expanded),
            algorithm=label,
            heuristic=h_name,
            weight=weight
        )

        if node == goal:
            path = _reconstruct(came_from, goal)
            yield SearchStep(
                expanded=set(expanded), frontier=set(frontier_s),
                path=path, done=True, found=True, cost=g_cost[goal],
                nodes_expanded=len(expanded),
                algorithm=label, heuristic=h_name, weight=weight
            )
            return

        pr = prev_node[node]
        for nb in grid.neighbours(*node):
            pr_r, pr_c = node
            move_cost = grid.step_cost(pr_r, pr_c, *nb)
            new_g = g_cost[node] + move_cost
            if nb not in g_cost or new_g < g_cost[nb]:
                g_cost[nb]    = new_g
                came_from[nb] = node
                prev_node[nb] = node
                f_val = new_g + h(nb, goal) * weight
                counter += 1
                heapq.heappush(heap, (f_val, counter, nb))
                frontier_s.add(nb)

    yield SearchStep(
        expanded=set(expanded), frontier=set(),
        done=True, found=False,
        nodes_expanded=len(expanded),
        algorithm=label, heuristic=h_name, weight=weight
    )


# ---- Batch comparison (non-generator, for the lab table) ------------
@dataclass
class LabResult:
    algorithm:      str
    heuristic:      str
    weight:         float
    found:          bool
    path_cost:      float
    nodes_expanded: int
    path_length:    int
    elapsed_ms:     float


def run_lab(grid: Grid, h: Callable, h_name: str, weights=(1.0, 1.5, 2.0, 3.0)):
    """Run A* with multiple weights and collect results."""
    results = []
    for w in weights:
        t0 = time.perf_counter()
        gen = astar_gen(grid, h=h, weight=w, h_name=h_name)
        step = None
        for step in gen:
            pass
        elapsed = (time.perf_counter() - t0) * 1000
        if step and step.found:
            results.append(LabResult(
                algorithm=step.algorithm,
                heuristic=h_name,
                weight=w,
                found=True,
                path_cost=step.cost,
                nodes_expanded=step.nodes_expanded,
                path_length=len(step.path),
                elapsed_ms=elapsed,
            ))
        else:
            results.append(LabResult(
                algorithm=f"wA*(w={w:.1f})",
                heuristic=h_name,
                weight=w,
                found=False,
                path_cost=float('inf'),
                nodes_expanded=step.nodes_expanded if step else 0,
                path_length=0,
                elapsed_ms=elapsed,
            ))
    return results
