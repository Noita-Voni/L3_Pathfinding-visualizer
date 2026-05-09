"""
Search algorithms for Version 1 (terminal).

Each function returns a SearchResult namedtuple.
None path means no path found.
"""
from collections import deque
import heapq
import math
import time
from dataclasses import dataclass
from typing import Optional

from grid import Grid


@dataclass
class SearchResult:
    algorithm:      str
    path:           Optional[list]   # list of (r,c) or None
    path_cost:      float
    nodes_expanded: int
    max_frontier:   int
    elapsed_ms:     float
    optimal:        str              # "Yes", "No", "Yes (equal costs)"

    def found(self) -> bool:
        return self.path is not None


# ------------------------------------------------------------------ helpers
def _reconstruct(came_from: dict, goal: tuple) -> list:
    path = []
    node = goal
    while node is not None:
        path.append(node)
        node = came_from[node]
    path.reverse()
    return path


def _path_cost(grid: Grid, path: list) -> float:
    return sum(grid.step_cost(r, c) for r, c in path[1:])


# ------------------------------------------------------------------ BFS
def bfs(grid: Grid) -> SearchResult:
    t0 = time.perf_counter()
    start, goal = grid.start, grid.goal

    frontier = deque([start])
    came_from = {start: None}
    expanded = 0
    max_frontier = 1

    while frontier:
        max_frontier = max(max_frontier, len(frontier))
        node = frontier.popleft()
        expanded += 1

        if node == goal:
            path = _reconstruct(came_from, goal)
            return SearchResult(
                "BFS", path, _path_cost(grid, path),
                expanded, max_frontier,
                (time.perf_counter() - t0) * 1000,
                "Yes (unit costs)"
            )

        for nb in grid.neighbours(*node):
            if nb not in came_from:
                came_from[nb] = node
                frontier.append(nb)

    return SearchResult("BFS", None, float('inf'), expanded, max_frontier,
                        (time.perf_counter() - t0) * 1000, "N/A")


# ------------------------------------------------------------------ DFS
def dfs(grid: Grid) -> SearchResult:
    t0 = time.perf_counter()
    start, goal = grid.start, grid.goal

    frontier = [start]
    came_from = {start: None}
    expanded = 0
    max_frontier = 1

    while frontier:
        max_frontier = max(max_frontier, len(frontier))
        node = frontier.pop()
        expanded += 1

        if node == goal:
            path = _reconstruct(came_from, goal)
            return SearchResult(
                "DFS", path, _path_cost(grid, path),
                expanded, max_frontier,
                (time.perf_counter() - t0) * 1000,
                "Not guaranteed"
            )

        for nb in grid.neighbours(*node):
            if nb not in came_from:
                came_from[nb] = node
                frontier.append(nb)

    return SearchResult("DFS", None, float('inf'), expanded, max_frontier,
                        (time.perf_counter() - t0) * 1000, "N/A")


# ------------------------------------------------------------------ UCS
def ucs(grid: Grid) -> SearchResult:
    t0 = time.perf_counter()
    start, goal = grid.start, grid.goal

    # (cost, counter, node)
    counter = 0
    frontier = [(0, counter, start)]
    came_from = {start: None}
    cost_so_far = {start: 0}
    expanded = 0
    max_frontier = 1

    while frontier:
        max_frontier = max(max_frontier, len(frontier))
        cost, _, node = heapq.heappop(frontier)
        expanded += 1

        if node == goal:
            path = _reconstruct(came_from, goal)
            return SearchResult(
                "UCS", path, cost,
                expanded, max_frontier,
                (time.perf_counter() - t0) * 1000,
                "Yes"
            )

        for nb in grid.neighbours(*node):
            new_cost = cost + grid.step_cost(*nb)
            if nb not in cost_so_far or new_cost < cost_so_far[nb]:
                cost_so_far[nb] = new_cost
                came_from[nb] = node
                counter += 1
                heapq.heappush(frontier, (new_cost, counter, nb))

    return SearchResult("UCS", None, float('inf'), expanded, max_frontier,
                        (time.perf_counter() - t0) * 1000, "N/A")


# ------------------------------------------------------------------ heuristics
def manhattan(a: tuple, b: tuple) -> float:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def euclidean(a: tuple, b: tuple) -> float:
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2)


# ------------------------------------------------------------------ Greedy Best-First
def greedy(grid: Grid, h=manhattan) -> SearchResult:
    t0 = time.perf_counter()
    start, goal = grid.start, grid.goal

    counter = 0
    frontier = [(h(start, goal), counter, start)]
    came_from = {start: None}
    expanded = 0
    max_frontier = 1

    while frontier:
        max_frontier = max(max_frontier, len(frontier))
        _, _, node = heapq.heappop(frontier)

        if node in came_from and node != start:
            pass  # already processed via came_from check below

        expanded += 1

        if node == goal:
            path = _reconstruct(came_from, goal)
            return SearchResult(
                "Greedy", path, _path_cost(grid, path),
                expanded, max_frontier,
                (time.perf_counter() - t0) * 1000,
                "Not guaranteed"
            )

        for nb in grid.neighbours(*node):
            if nb not in came_from:
                came_from[nb] = node
                counter += 1
                heapq.heappush(frontier, (h(nb, goal), counter, nb))

    return SearchResult("Greedy", None, float('inf'), expanded, max_frontier,
                        (time.perf_counter() - t0) * 1000, "N/A")


# ------------------------------------------------------------------ A*
def astar(grid: Grid, h=manhattan, weight: float = 1.0) -> SearchResult:
    t0 = time.perf_counter()
    start, goal = grid.start, grid.goal
    label = "A*" if weight == 1.0 else f"Weighted A*(w={weight})"

    counter = 0
    g = {start: 0}
    came_from = {start: None}
    frontier = [(h(start, goal) * weight, counter, start)]
    expanded = 0
    max_frontier = 1

    while frontier:
        max_frontier = max(max_frontier, len(frontier))
        f, _, node = heapq.heappop(frontier)
        expanded += 1

        if node == goal:
            path = _reconstruct(came_from, goal)
            optimal = "Yes (admissible h)" if weight == 1.0 else f"Bounded suboptimal (w={weight})"
            return SearchResult(
                label, path, g[goal],
                expanded, max_frontier,
                (time.perf_counter() - t0) * 1000,
                optimal
            )

        for nb in grid.neighbours(*node):
            new_g = g[node] + grid.step_cost(*nb)
            if nb not in g or new_g < g[nb]:
                g[nb] = new_g
                came_from[nb] = node
                f_val = new_g + h(nb, goal) * weight
                counter += 1
                heapq.heappush(frontier, (f_val, counter, nb))

    return SearchResult(label, None, float('inf'), expanded, max_frontier,
                        (time.perf_counter() - t0) * 1000, "N/A")
