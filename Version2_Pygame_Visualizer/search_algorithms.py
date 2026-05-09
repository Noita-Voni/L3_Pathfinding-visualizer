"""
Search algorithms — generator versions for step-by-step visualisation.

Each function is a generator that yields SearchStep objects so the
visualiser can animate one expansion at a time.

Yielded SearchStep fields:
  expanded  : set of (r,c) already popped from frontier
  frontier  : set of (r,c) currently in frontier
  path      : list[(r,c)] once goal reached, else []
  done      : bool
  found     : bool
  cost      : float
"""
from collections import deque
from dataclasses import dataclass, field
import heapq
import math
from typing import Optional

from grid import Grid


@dataclass
class SearchStep:
    expanded:  set   = field(default_factory=set)
    frontier:  set   = field(default_factory=set)
    path:      list  = field(default_factory=list)
    done:      bool  = False
    found:     bool  = False
    cost:      float = 0.0
    nodes_expanded: int = 0
    algorithm: str   = ""


# ---- helpers ---------------------------------------------------------
def _reconstruct(came_from, goal):
    path, node = [], goal
    while node is not None:
        path.append(node)
        node = came_from[node]
    path.reverse()
    return path


def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def euclidean(a, b):
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2)


# ---- BFS -------------------------------------------------------------
def bfs_gen(grid: Grid):
    start, goal = grid.start, grid.goal
    frontier_q  = deque([start])
    came_from   = {start: None}
    expanded    = set()
    frontier_s  = {start}

    while frontier_q:
        node = frontier_q.popleft()
        frontier_s.discard(node)
        expanded.add(node)

        yield SearchStep(
            expanded=set(expanded),
            frontier=set(frontier_s),
            nodes_expanded=len(expanded),
            algorithm="BFS"
        )

        if node == goal:
            path = _reconstruct(came_from, goal)
            cost = sum(grid.step_cost(r, c) for r, c in path[1:])
            yield SearchStep(expanded=set(expanded), frontier=set(frontier_s),
                             path=path, done=True, found=True, cost=cost,
                             nodes_expanded=len(expanded), algorithm="BFS")
            return

        for nb in grid.neighbours(*node):
            if nb not in came_from:
                came_from[nb] = node
                frontier_q.append(nb)
                frontier_s.add(nb)

    yield SearchStep(expanded=set(expanded), frontier=set(),
                     done=True, found=False, nodes_expanded=len(expanded),
                     algorithm="BFS")


# ---- DFS -------------------------------------------------------------
def dfs_gen(grid: Grid):
    start, goal = grid.start, grid.goal
    frontier_stk = [start]
    came_from    = {start: None}
    expanded     = set()
    frontier_s   = {start}

    while frontier_stk:
        node = frontier_stk.pop()
        frontier_s.discard(node)
        expanded.add(node)

        yield SearchStep(
            expanded=set(expanded),
            frontier=set(frontier_s),
            nodes_expanded=len(expanded),
            algorithm="DFS"
        )

        if node == goal:
            path = _reconstruct(came_from, goal)
            cost = sum(grid.step_cost(r, c) for r, c in path[1:])
            yield SearchStep(expanded=set(expanded), frontier=set(frontier_s),
                             path=path, done=True, found=True, cost=cost,
                             nodes_expanded=len(expanded), algorithm="DFS")
            return

        for nb in grid.neighbours(*node):
            if nb not in came_from:
                came_from[nb] = node
                frontier_stk.append(nb)
                frontier_s.add(nb)

    yield SearchStep(expanded=set(expanded), frontier=set(),
                     done=True, found=False, nodes_expanded=len(expanded),
                     algorithm="DFS")


# ---- UCS -------------------------------------------------------------
def ucs_gen(grid: Grid):
    start, goal = grid.start, grid.goal
    counter      = 0
    heap         = [(0, counter, start)]
    came_from    = {start: None}
    cost_so_far  = {start: 0}
    expanded     = set()
    frontier_s   = {start}

    while heap:
        cost, _, node = heapq.heappop(heap)
        frontier_s.discard(node)
        if node in expanded:
            continue
        expanded.add(node)

        yield SearchStep(
            expanded=set(expanded),
            frontier=set(frontier_s),
            nodes_expanded=len(expanded),
            algorithm="UCS"
        )

        if node == goal:
            path = _reconstruct(came_from, goal)
            yield SearchStep(expanded=set(expanded), frontier=set(frontier_s),
                             path=path, done=True, found=True, cost=cost,
                             nodes_expanded=len(expanded), algorithm="UCS")
            return

        for nb in grid.neighbours(*node):
            new_cost = cost_so_far[node] + grid.step_cost(*nb)
            if nb not in cost_so_far or new_cost < cost_so_far[nb]:
                cost_so_far[nb] = new_cost
                came_from[nb]   = node
                counter += 1
                heapq.heappush(heap, (new_cost, counter, nb))
                frontier_s.add(nb)

    yield SearchStep(expanded=set(expanded), frontier=set(),
                     done=True, found=False, nodes_expanded=len(expanded),
                     algorithm="UCS")


# ---- Greedy ----------------------------------------------------------
def greedy_gen(grid: Grid, h=manhattan):
    start, goal = grid.start, grid.goal
    counter      = 0
    heap         = [(h(start, goal), counter, start)]
    came_from    = {start: None}
    expanded     = set()
    frontier_s   = {start}

    while heap:
        _, _, node = heapq.heappop(heap)
        frontier_s.discard(node)
        if node in expanded:
            continue
        expanded.add(node)

        yield SearchStep(
            expanded=set(expanded),
            frontier=set(frontier_s),
            nodes_expanded=len(expanded),
            algorithm="Greedy"
        )

        if node == goal:
            path = _reconstruct(came_from, goal)
            cost = sum(grid.step_cost(r, c) for r, c in path[1:])
            yield SearchStep(expanded=set(expanded), frontier=set(frontier_s),
                             path=path, done=True, found=True, cost=cost,
                             nodes_expanded=len(expanded), algorithm="Greedy")
            return

        for nb in grid.neighbours(*node):
            if nb not in came_from:
                came_from[nb] = node
                counter += 1
                heapq.heappush(heap, (h(nb, goal), counter, nb))
                frontier_s.add(nb)

    yield SearchStep(expanded=set(expanded), frontier=set(),
                     done=True, found=False, nodes_expanded=len(expanded),
                     algorithm="Greedy")


# ---- A* --------------------------------------------------------------
def astar_gen(grid: Grid, h=manhattan, weight: float = 1.0):
    start, goal = grid.start, grid.goal
    label        = "A*" if weight == 1.0 else f"Weighted A*(w={weight})"
    counter      = 0
    g_cost       = {start: 0}
    came_from    = {start: None}
    heap         = [(h(start, goal) * weight, counter, start)]
    expanded     = set()
    frontier_s   = {start}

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
            algorithm=label
        )

        if node == goal:
            path = _reconstruct(came_from, goal)
            yield SearchStep(expanded=set(expanded), frontier=set(frontier_s),
                             path=path, done=True, found=True, cost=g_cost[goal],
                             nodes_expanded=len(expanded), algorithm=label)
            return

        for nb in grid.neighbours(*node):
            new_g = g_cost[node] + grid.step_cost(*nb)
            if nb not in g_cost or new_g < g_cost[nb]:
                g_cost[nb]    = new_g
                came_from[nb] = node
                counter += 1
                heapq.heappush(heap, (new_g + h(nb, goal) * weight, counter, nb))
                frontier_s.add(nb)

    yield SearchStep(expanded=set(expanded), frontier=set(),
                     done=True, found=False, nodes_expanded=len(expanded),
                     algorithm=label)
