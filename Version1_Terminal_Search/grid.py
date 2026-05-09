from dataclasses import dataclass, field
from typing import Optional


EMPTY = 0
WALL  = 1
WEIGHTED = 2


@dataclass
class Grid:
    rows: int
    cols: int
    start: tuple[int, int] = (0, 0)
    goal:  tuple[int, int] = (0, 0)
    cells: list = field(default_factory=list)   # 2-D: 0=empty,1=wall,2=weighted
    weights: dict = field(default_factory=dict)  # (r,c) -> extra cost

    def __post_init__(self):
        if not self.cells:
            self.cells = [[EMPTY] * self.cols for _ in range(self.rows)]

    # ------------------------------------------------------------------
    def set_wall(self, r: int, c: int):
        self.cells[r][c] = WALL

    def set_weighted(self, r: int, c: int, cost: int = 5):
        self.cells[r][c] = WEIGHTED
        self.weights[(r, c)] = cost

    def set_start(self, r: int, c: int):
        self.start = (r, c)

    def set_goal(self, r: int, c: int):
        self.goal = (r, c)

    # ------------------------------------------------------------------
    def is_valid(self, r: int, c: int) -> bool:
        return 0 <= r < self.rows and 0 <= c < self.cols

    def is_passable(self, r: int, c: int) -> bool:
        return self.is_valid(r, c) and self.cells[r][c] != WALL

    def step_cost(self, r: int, c: int) -> float:
        """Cost to enter cell (r, c)."""
        if self.cells[r][c] == WEIGHTED:
            return self.weights.get((r, c), 5)
        return 1

    # ------------------------------------------------------------------
    def neighbours(self, r: int, c: int, diagonal: bool = False):
        """Return list of passable neighbour (row, col) tuples."""
        dirs = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        if diagonal:
            dirs += [(-1, -1), (-1, 1), (1, -1), (1, 1)]
        result = []
        for dr, dc in dirs:
            nr, nc = r + dr, c + dc
            if self.is_passable(nr, nc):
                result.append((nr, nc))
        return result

    # ------------------------------------------------------------------
    def display(self, path=None, expanded=None, frontier=None):
        """Print grid to terminal with symbols."""
        symbols = {EMPTY: '.', WALL: '#', WEIGHTED: 'W'}
        path_set     = set(path)     if path     else set()
        expanded_set = set(expanded) if expanded else set()
        frontier_set = set(frontier) if frontier else set()

        print('+' + '-' * (self.cols * 2 - 1) + '+')
        for r in range(self.rows):
            row_str = []
            for c in range(self.cols):
                pos = (r, c)
                if pos == self.start:
                    row_str.append('S')
                elif pos == self.goal:
                    row_str.append('G')
                elif pos in path_set:
                    row_str.append('*')
                elif pos in frontier_set:
                    row_str.append('F')
                elif pos in expanded_set:
                    row_str.append('e')
                else:
                    row_str.append(symbols.get(self.cells[r][c], '?'))
            print('|' + ' '.join(row_str) + '|')
        print('+' + '-' * (self.cols * 2 - 1) + '+')


# ------------------------------------------------------------------
# Pre-built example grids
# ------------------------------------------------------------------

def make_simple_grid() -> Grid:
    """10x10 grid with a few walls."""
    g = Grid(rows=10, cols=10, start=(0, 0), goal=(9, 9))
    walls = [
        (1,3),(2,3),(3,3),(4,3),(5,3),
        (3,6),(4,6),(5,6),(6,6),(7,6),
        (2,7),(2,8),
    ]
    for r, c in walls:
        g.set_wall(r, c)
    g.set_weighted(4, 4, cost=8)
    g.set_weighted(4, 5, cost=8)
    g.set_weighted(5, 4, cost=8)
    return g


def make_maze_grid() -> Grid:
    """A tighter maze that shows DFS vs BFS differences clearly."""
    layout = [
        "#########",
        "#S  #   #",
        "### # # #",
        "#   # # #",
        "# ### # #",
        "#     # #",
        "####### #",
        "#       #",
        "#  ###  #",
        "#     #G#",
        "#########",
    ]
    rows = len(layout)
    cols = len(layout[0])
    g = Grid(rows=rows, cols=cols)
    start = goal = None
    for r, row in enumerate(layout):
        for c, ch in enumerate(row):
            if ch == '#':
                g.set_wall(r, c)
            elif ch == 'S':
                start = (r, c)
            elif ch == 'G':
                goal = (c, c)   # will be overwritten below
                goal = (r, c)
    g.set_start(*start)
    g.set_goal(*goal)
    return g
