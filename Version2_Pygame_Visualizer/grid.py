from dataclasses import dataclass, field

EMPTY    = 0
WALL     = 1
WEIGHTED = 2


@dataclass
class Grid:
    rows: int
    cols: int
    start: tuple = (0, 0)
    goal:  tuple = (0, 0)
    cells: list  = field(default_factory=list)
    weights: dict = field(default_factory=dict)

    def __post_init__(self):
        if not self.cells:
            self.cells = [[EMPTY] * self.cols for _ in range(self.rows)]

    def reset_cells(self):
        self.cells   = [[EMPTY] * self.cols for _ in range(self.rows)]
        self.weights = {}

    def set_wall(self, r, c):
        if (r, c) not in (self.start, self.goal):
            self.cells[r][c] = WALL
            self.weights.pop((r, c), None)

    def set_weighted(self, r, c, cost=5):
        if (r, c) not in (self.start, self.goal):
            self.cells[r][c] = WEIGHTED
            self.weights[(r, c)] = cost

    def clear_cell(self, r, c):
        if (r, c) not in (self.start, self.goal):
            self.cells[r][c] = EMPTY
            self.weights.pop((r, c), None)

    def set_start(self, r, c):
        self.cells[r][c] = EMPTY
        self.start = (r, c)

    def set_goal(self, r, c):
        self.cells[r][c] = EMPTY
        self.goal = (r, c)

    def is_valid(self, r, c) -> bool:
        return 0 <= r < self.rows and 0 <= c < self.cols

    def is_passable(self, r, c) -> bool:
        return self.is_valid(r, c) and self.cells[r][c] != WALL

    def step_cost(self, r, c) -> float:
        if self.cells[r][c] == WEIGHTED:
            return self.weights.get((r, c), 5)
        return 1

    def neighbours(self, r, c, diagonal=False):
        dirs = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        if diagonal:
            dirs += [(-1, -1), (-1, 1), (1, -1), (1, 1)]
        return [(r + dr, c + dc)
                for dr, dc in dirs
                if self.is_passable(r + dr, c + dc)]
