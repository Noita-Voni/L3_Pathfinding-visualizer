"""
Heuristic functions for Version 3.

All take (node, goal) as (row,col) tuples and return a float.
All are admissible on a unit-cost 4-connected grid.
"""
import math

#############################################################################

def manhattan(node, goal):
    """Admissible on 4-connected grids (unit cost)."""
    return abs(node[0] - goal[0]) + abs(node[1] - goal[1])


def euclidean(node, goal):
    """Admissible on any grid — tighter than manhattan for diagonals."""
    return math.sqrt((node[0] - goal[0]) ** 2 + (node[1] - goal[1]) ** 2)


def chebyshev(node, goal):
    """Admissible on 8-connected (diagonal) grids with unit diagonal cost."""
    return max(abs(node[0] - goal[0]), abs(node[1] - goal[1]))


def octile(node, goal):
    """Admissible on 8-connected grids where diagonal cost = sqrt(2)."""
    dr = abs(node[0] - goal[0])
    dc = abs(node[1] - goal[1])
    return max(dr, dc) + (math.sqrt(2) - 1) * min(dr, dc)


def zero(node, goal):
    """Null heuristic — A* degenerates to UCS."""
    return 0.0


# Registry used by the visualizer for the dropdown
HEURISTICS = {
    "Manhattan":  manhattan,
    "Euclidean":  euclidean,
    "Chebyshev":  chebyshev,
    "Octile":     octile,
    "Zero (UCS)": zero,
}
