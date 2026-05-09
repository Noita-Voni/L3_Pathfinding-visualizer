"""
Version 3 — Weighted A* and Heuristic Lab (Pygame)

New features over Version 2:
  • Diagonal movement toggle  (D key)
  • Heuristic selector        (H key cycles through heuristics)
  • Weight selector           (W key cycles through weights: 1.0 → 1.5 → 2.0 → 3.0)
  • Lab mode                  (L key) — runs all heuristic/weight combos and prints table
"""
import sys
import pygame
from grid import Grid, EMPTY, WALL, WEIGHTED
from heuristic import HEURISTICS, manhattan
from search_algorithms import astar_gen, run_lab
from sound_engine import SoundEngine

# ── layout ────────────────────────────────────────────────────────────
ROWS, COLS  = 25, 35
CELL        = 24
SIDEBAR     = 300
FPS         = 60
STEP_DELAY  = 30

WIN_W = COLS * CELL + SIDEBAR
WIN_H = ROWS * CELL

# ── colours ───────────────────────────────────────────────────────────
BG         = (18,  18,  18)
GRID_LINE  = (40,  40,  40)
C_EMPTY    = (30,  30,  30)
C_WALL     = (20,  20,  20)
C_WEIGHTED = (100, 60,  10)
C_START    = (0,   180, 255)
C_GOAL     = (50,  220, 50)
C_EXPANDED = (60,  60,  110)
C_FRONTIER = (120, 80,  200)
C_PATH     = (255, 200, 0)
C_PANEL    = (25,  25,  35)
C_TEXT     = (210, 210, 210)
C_HEADING  = (255, 200, 0)
C_KEY      = (130, 200, 255)
C_SUCCESS  = (50,  220, 50)
C_FAIL     = (220, 60,  60)
C_WTXT     = (255, 165, 0)
C_DIM      = (100, 100, 100)


class HeuristicLab:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIN_W, WIN_H))
        pygame.display.set_caption("Heuristic Lab — Weighted A* (Lecture 3)")
        self.clock  = pygame.time.Clock()
        self.font   = pygame.font.SysFont("Consolas", 13)
        self.font_b = pygame.font.SysFont("Consolas", 14, bold=True)
        self.font_h = pygame.font.SysFont("Consolas", 16, bold=True)

        self.grid = Grid(rows=ROWS, cols=COLS,
                         start=(2, 2), goal=(ROWS - 3, COLS - 3))

        # heuristic state
        self._h_names  = list(HEURISTICS.keys())
        self._h_idx    = 0
        self._weights  = [1.0, 1.5, 2.0, 3.0]
        self._w_idx    = 0

        # sound
        self._sound = SoundEngine()

        # search state
        self._gen        = None
        self._step       = None
        self._running    = False
        self._done       = False
        self._step_timer = 0
        self._mode       = None
        self._drag_type  = None

    @property
    def _h_name(self): return self._h_names[self._h_idx]
    @property
    def _h(self):      return HEURISTICS[self._h_name]
    @property
    def _weight(self): return self._weights[self._w_idx]

    # ── grid helpers ─────────────────────────────────────────────────
    def cell_rect(self, r, c):
        return pygame.Rect(c * CELL, r * CELL, CELL, CELL)

    def pixel_to_cell(self, x, y):
        if x >= COLS * CELL:
            return None
        return y // CELL, x // CELL

    # ── draw ─────────────────────────────────────────────────────────
    def draw_grid(self):
        expanded  = self._step.expanded if self._step else set()
        frontier  = self._step.frontier if self._step else set()
        path_set  = set(self._step.path) if (self._step and self._step.path) else set()

        for r in range(ROWS):
            for c in range(COLS):
                pos  = (r, c)
                rect = self.cell_rect(r, c)
                cell = self.grid.cells[r][c]

                if pos == self.grid.start:     colour = C_START
                elif pos == self.grid.goal:    colour = C_GOAL
                elif pos in path_set:          colour = C_PATH
                elif pos in frontier:          colour = C_FRONTIER
                elif pos in expanded:          colour = C_EXPANDED
                elif cell == WALL:             colour = C_WALL
                elif cell == WEIGHTED:         colour = C_WEIGHTED
                else:                          colour = C_EMPTY

                pygame.draw.rect(self.screen, colour, rect)
                pygame.draw.rect(self.screen, GRID_LINE, rect, 1)

                if cell == WEIGHTED and pos not in path_set:
                    w   = self.grid.weights.get(pos, 5)
                    txt = self.font.render(str(w), True, C_WTXT)
                    self.screen.blit(txt, txt.get_rect(center=rect.center))

        for pos, label in [(self.grid.start, "S"), (self.grid.goal, "G")]:
            rect = self.cell_rect(*pos)
            txt  = self.font_b.render(label, True, (0, 0, 0))
            self.screen.blit(txt, txt.get_rect(center=rect.center))

    def draw_panel(self):
        px = COLS * CELL
        pygame.draw.rect(self.screen, C_PANEL, pygame.Rect(px, 0, SIDEBAR, WIN_H))

        y = 10
        def put(text, colour=C_TEXT, bold=False):
            nonlocal y
            f = self.font_b if bold else self.font
            s = f.render(text, True, colour)
            self.screen.blit(s, (px + 10, y))
            y += s.get_height() + 3

        put("HEURISTIC LAB", C_HEADING, bold=True)
        put("Weighted A*  ·  Lecture 3", C_DIM)
        y += 6

        # current settings
        put("Settings:", C_KEY, bold=True)
        put(f"  Heuristic : {self._h_name}")
        put(f"  Weight    : {self._weight:.1f}  (f = g + {self._weight:.1f}·h)")
        put(f"  Diagonal  : {'ON' if self.grid.diagonal else 'OFF'}",
            C_SUCCESS if self.grid.diagonal else C_DIM)
        muted = self._sound._muted
        put(f"  Sound     : {'MUTED' if muted else 'ON'}",
            C_FAIL if muted else C_SUCCESS)
        y += 4

        # stats
        if self._step:
            s = self._step
            sc = C_SUCCESS if s.found else (C_FAIL if s.done else C_TEXT)
            st = "PATH FOUND" if s.found else ("NO PATH" if s.done else "Searching…")
            put(f"Status:   {st}", sc)
            put(f"Expanded: {s.nodes_expanded}")
            put(f"Frontier: {len(s.frontier)}")
            if s.found:
                put(f"Path len: {len(s.path)}")
                put(f"Cost:     {s.cost:.2f}")
        y += 6

        pygame.draw.line(self.screen, GRID_LINE, (px+5, y), (px+SIDEBAR-5, y))
        y += 6

        put("CONTROLS", C_KEY, bold=True)
        for key, desc in [
            ("SPACE",  "Run / Pause"),
            ("R",      "Reset search"),
            ("C",      "Clear board"),
            ("H",      "Cycle heuristic"),
            ("W",      "Cycle weight"),
            ("D",      "Toggle diagonal"),
            ("M",      "Toggle sound"),
            ("L",      "Print lab table"),
            ("S",      "Set start (click)"),
            ("G",      "Set goal (click)"),
            ("+/-",    "Speed up/down"),
        ]:
            kw = self.font_b.size(key)[0]
            self.screen.blit(self.font_b.render(key, True, C_KEY), (px+10, y))
            self.screen.blit(self.font.render(f"  {desc}", True, C_TEXT), (px+10+kw, y))
            y += 16
        y += 4

        pygame.draw.line(self.screen, GRID_LINE, (px+5, y), (px+SIDEBAR-5, y))
        y += 6
        put("MOUSE", C_KEY, bold=True)
        put("Left-drag  → wall")
        put("Right-drag → weight (5)")
        put("Mid-drag   → erase")
        y += 6

        pygame.draw.line(self.screen, GRID_LINE, (px+5, y), (px+SIDEBAR-5, y))
        y += 6
        put("LEGEND", C_KEY, bold=True)
        for col, label in [
            (C_START, "Start"), (C_GOAL, "Goal"),
            (C_EXPANDED, "Expanded"), (C_FRONTIER, "Frontier"),
            (C_PATH, "Path"), (C_WALL, "Wall"), (C_WEIGHTED, "Weighted"),
        ]:
            pygame.draw.rect(self.screen, col, pygame.Rect(px+10, y+2, 12, 12))
            self.screen.blit(self.font.render(f"  {label}", True, C_TEXT), (px+22, y))
            y += 16

        if self._mode:
            put(f">> Click to place {'START' if self._mode=='s' else 'GOAL'}", C_HEADING, bold=True)

    # ── search ───────────────────────────────────────────────────────
    def start_search(self):
        self._gen     = astar_gen(self.grid, h=self._h, weight=self._weight,
                                  h_name=self._h_name)
        self._step    = None
        self._done    = False
        self._running = True
        max_d = manhattan(self.grid.start, self.grid.goal)
        self._sound.start(max_d, heuristic=self._h_name, weight=self._weight)

    def reset_search(self):
        self._sound.stop()
        self._gen     = None
        self._step    = None
        self._running = False
        self._done    = False

    def _advance(self):
        if self._gen and not self._done:
            try:
                self._step = next(self._gen)
                if self._step.done:
                    self._done    = True
                    self._running = False
                    if self._step.found:
                        self._sound.play_found()
                    else:
                        self._sound.play_not_found()
                elif self._step.frontier:
                    goal  = self.grid.goal
                    min_d = min(manhattan(n, goal) for n in self._step.frontier)
                    self._sound.update(min_d, pygame.time.get_ticks())
            except StopIteration:
                self._done    = True
                self._running = False
                self._sound.play_not_found()

    def print_lab_table(self):
        print("\n" + "=" * 80)
        print("  HEURISTIC LAB — Weighted A* comparison")
        print(f"  Grid {ROWS}x{COLS}   Diagonal={self.grid.diagonal}")
        print("=" * 80)
        cols_w = [20, 12, 8, 12, 16, 12, 12]
        headers = ["Heuristic", "Weight", "Found", "Cost", "Expanded", "Path len", "ms"]
        sep = "+" + "+".join("-" * w for w in cols_w) + "+"

        def row(*cells):
            parts = [str(c).center(w) for c, w in zip(cells, cols_w)]
            print("|" + "|".join(parts) + "|")

        print(sep); row(*headers); print(sep)
        for h_name, h_fn in HEURISTICS.items():
            results = run_lab(self.grid, h_fn, h_name, self._weights)
            for r in results:
                cost = f"{r.path_cost:.2f}" if r.found else "—"
                row(r.heuristic, f"{r.weight:.1f}", "Yes" if r.found else "No",
                    cost, r.nodes_expanded, r.path_length, f"{r.elapsed_ms:.3f}")
            print(sep)
        print()

    # ── main loop ────────────────────────────────────────────────────
    def run(self):
        global STEP_DELAY
        while True:
            dt = self.clock.tick(FPS)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit(); sys.exit()

                elif event.type == pygame.KEYDOWN:
                    k = event.key
                    if k == pygame.K_SPACE:
                        if self._gen is None:
                            self.start_search()
                        elif not self._done:
                            self._running = not self._running
                    elif k == pygame.K_r:
                        self.reset_search()
                    elif k == pygame.K_c:
                        self.reset_search()
                        self.grid.reset_cells()
                    elif k == pygame.K_h:
                        self._h_idx = (self._h_idx + 1) % len(self._h_names)
                        self.reset_search()
                    elif k == pygame.K_w:
                        self._w_idx = (self._w_idx + 1) % len(self._weights)
                        self.reset_search()
                    elif k == pygame.K_d:
                        self.grid.diagonal = not self.grid.diagonal
                        self.reset_search()
                    elif k == pygame.K_l:
                        self.print_lab_table()
                    elif k == pygame.K_s:
                        self._mode = 's'
                    elif k == pygame.K_g:
                        self._mode = 'g'
                    elif k == pygame.K_EQUALS or k == pygame.K_PLUS:
                        STEP_DELAY = max(5, STEP_DELAY - 10)
                    elif k == pygame.K_MINUS:
                        STEP_DELAY = min(500, STEP_DELAY + 10)
                    elif k == pygame.K_m:
                        self._sound.toggle_mute()
                    elif k == pygame.K_ESCAPE:
                        self._mode = None

                elif event.type == pygame.MOUSEBUTTONDOWN:
                    pos = self.pixel_to_cell(*event.pos)
                    if pos:
                        r, c = pos
                        if self._mode == 's':
                            self.grid.set_start(r, c); self.reset_search(); self._mode = None
                        elif self._mode == 'g':
                            self.grid.set_goal(r, c); self.reset_search(); self._mode = None
                        elif event.button == 1:
                            self._drag_type = WALL
                            self.grid.set_wall(r, c); self.reset_search()
                        elif event.button == 3:
                            self._drag_type = WEIGHTED
                            self.grid.set_weighted(r, c, 5); self.reset_search()
                        elif event.button == 2:
                            self._drag_type = 'erase'
                            self.grid.clear_cell(r, c); self.reset_search()

                elif event.type == pygame.MOUSEBUTTONUP:
                    self._drag_type = None

                elif event.type == pygame.MOUSEMOTION:
                    if self._drag_type and self._mode is None:
                        pos = self.pixel_to_cell(*event.pos)
                        if pos:
                            r, c = pos
                            if self._drag_type == WALL:
                                self.grid.set_wall(r, c)
                            elif self._drag_type == WEIGHTED:
                                self.grid.set_weighted(r, c, 5)
                            elif self._drag_type == 'erase':
                                self.grid.clear_cell(r, c)

            if self._running and not self._done:
                self._step_timer += dt
                if self._step_timer >= STEP_DELAY:
                    self._step_timer = 0
                    self._advance()

            self.screen.fill(BG)
            self.draw_grid()
            self.draw_panel()
            pygame.display.flip()


if __name__ == "__main__":
    HeuristicLab().run()
