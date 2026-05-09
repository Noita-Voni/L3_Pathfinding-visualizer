"""
Version 2 — Pygame Visualizer
"""
import sys
import pygame
from grid import Grid, EMPTY, WALL, WEIGHTED
from search_algorithms import (
    bfs_gen, dfs_gen, ucs_gen, greedy_gen, astar_gen,
    manhattan, euclidean
)
from sound_engine import SoundEngine

# ── layout ────────────────────────────────────────────────────────────
ROWS, COLS   = 25, 35
CELL         = 24          # px per cell
SIDEBAR      = 280         # info panel width
FPS          = 60
STEP_DELAY   = 30          # ms between auto-steps

WIN_W = COLS * CELL + SIDEBAR
WIN_H = ROWS * CELL

# ── colours ───────────────────────────────────────────────────────────
BG          = (18,  18,  18)
GRID_LINE   = (40,  40,  40)
C_EMPTY     = (30,  30,  30)
C_WALL      = (20,  20,  20)
C_WEIGHTED  = (100, 60,  10)
C_START     = (0,   180, 255)
C_GOAL      = (50,  220, 50)
C_EXPANDED  = (60,  60,  110)
C_FRONTIER  = (120, 80,  200)
C_PATH      = (255, 200, 0)
C_PANEL     = (25,  25,  35)
C_TEXT      = (210, 210, 210)
C_HEADING   = (255, 200, 0)
C_KEY       = (130, 200, 255)
C_SUCCESS   = (50,  220, 50)
C_FAIL      = (220, 60,  60)
C_WEIGHT_TXT= (255, 165, 0)


class Visualizer:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIN_W, WIN_H))
        pygame.display.set_caption("Search Algorithm Visualizer — Lecture 3")
        self.clock  = pygame.time.Clock()
        self.font   = pygame.font.SysFont("Consolas", 13)
        self.font_b = pygame.font.SysFont("Consolas", 14, bold=True)
        self.font_h = pygame.font.SysFont("Consolas", 16, bold=True)

        self.grid = Grid(rows=ROWS, cols=COLS,
                         start=(2, 2), goal=(ROWS - 3, COLS - 3))

        # sound
        self._sound = SoundEngine()

        # search state
        self._gen        = None
        self._step       = None     # latest SearchStep
        self._running    = False    # auto-stepping
        self._step_timer = 0
        self._done       = False
        self._algo_name  = "None"
        self._mode       = None     # 's'=set start, 'g'=set goal

        # mouse drag state
        self._drag_type  = None     # WALL / WEIGHTED / 'erase'

    # ── grid → screen coords ──────────────────────────────────────────
    def cell_rect(self, r, c):
        return pygame.Rect(c * CELL, r * CELL, CELL, CELL)

    def pixel_to_cell(self, x, y):
        if x >= COLS * CELL:
            return None
        return y // CELL, x // CELL

    # ── drawing ───────────────────────────────────────────────────────
    def draw_grid(self):
        expanded = self._step.expanded if self._step else set()
        frontier = self._step.frontier if self._step else set()
        path_set = set(self._step.path) if (self._step and self._step.path) else set()

        for r in range(ROWS):
            for c in range(COLS):
                pos  = (r, c)
                rect = self.cell_rect(r, c)
                cell = self.grid.cells[r][c]

                if pos == self.grid.start:
                    colour = C_START
                elif pos == self.grid.goal:
                    colour = C_GOAL
                elif pos in path_set:
                    colour = C_PATH
                elif pos in frontier:
                    colour = C_FRONTIER
                elif pos in expanded:
                    colour = C_EXPANDED
                elif cell == WALL:
                    colour = C_WALL
                elif cell == WEIGHTED:
                    colour = C_WEIGHTED
                else:
                    colour = C_EMPTY

                pygame.draw.rect(self.screen, colour, rect)
                pygame.draw.rect(self.screen, GRID_LINE, rect, 1)

                # weight label
                if cell == WEIGHTED and pos not in path_set:
                    w   = self.grid.weights.get(pos, 5)
                    txt = self.font.render(str(w), True, C_WEIGHT_TXT)
                    self.screen.blit(txt, txt.get_rect(center=rect.center))

        # start / goal labels on top
        for pos, label, col in [
            (self.grid.start, "S", C_START),
            (self.grid.goal,  "G", C_GOAL),
        ]:
            rect = self.cell_rect(*pos)
            txt  = self.font_b.render(label, True, (0, 0, 0))
            self.screen.blit(txt, txt.get_rect(center=rect.center))

    def draw_panel(self):
        panel_x = COLS * CELL
        pygame.draw.rect(self.screen, C_PANEL,
                         pygame.Rect(panel_x, 0, SIDEBAR, WIN_H))

        def txt(text, y, colour=C_TEXT, bold=False):
            f = self.font_b if bold else self.font
            s = f.render(text, True, colour)
            self.screen.blit(s, (panel_x + 10, y))
            return y + s.get_height() + 3

        y = 10
        y = txt("SEARCH VISUALIZER", y, C_HEADING, bold=True)
        y = txt("Lecture 3 · AI", y, (120, 120, 140))
        y += 8

        # algorithm
        y = txt("Algorithm:", y, C_KEY, bold=True)
        y = txt(f"  {self._algo_name}", y, C_HEADING)
        y += 6

        # stats
        if self._step:
            s = self._step
            status_col = C_SUCCESS if s.found else (C_FAIL if s.done else C_TEXT)
            status_txt = ("PATH FOUND" if s.found else
                          ("NO PATH" if s.done else "Searching…"))
            y = txt(f"Status:   {status_txt}", y, status_col)
            y = txt(f"Expanded: {s.nodes_expanded}", y)
            frontier_count = len(s.frontier)
            y = txt(f"Frontier: {frontier_count}", y)
            if s.found:
                y = txt(f"Path len: {len(s.path)}", y)
                y = txt(f"Cost:     {s.cost:.1f}", y)
        y += 10

        # separator
        pygame.draw.line(self.screen, GRID_LINE,
                         (panel_x + 5, y), (panel_x + SIDEBAR - 5, y))
        y += 8

        # mute indicator
        muted = self._sound._muted
        mute_col = C_FAIL if muted else C_SUCCESS
        y = txt(f"Sound: {'MUTED (M)' if muted else 'ON  (M to mute)'}", y, mute_col)
        y += 6

        y = txt("CONTROLS", y, C_KEY, bold=True)
        controls = [
            ("1", "BFS"),
            ("2", "DFS"),
            ("3", "UCS"),
            ("4", "Greedy Best-First"),
            ("5", "A*"),
            ("R", "Reset search"),
            ("C", "Clear board"),
            ("S", "Set Start (click)"),
            ("G", "Set Goal (click)"),
            ("SPACE", "Pause / Resume"),
            ("M", "Toggle sound"),
            ("+/-", "Speed up / down"),
        ]
        for key, desc in controls:
            kw = self.font_b.size(key)[0]
            ks = self.font_b.render(key, True, C_KEY)
            ds = self.font.render(f"  {desc}", True, C_TEXT)
            self.screen.blit(ks, (panel_x + 10, y))
            self.screen.blit(ds, (panel_x + 10 + kw, y))
            y += ds.get_height() + 2
        y += 8

        pygame.draw.line(self.screen, GRID_LINE,
                         (panel_x + 5, y), (panel_x + SIDEBAR - 5, y))
        y += 8
        y = txt("MOUSE", y, C_KEY, bold=True)
        mouse_help = [
            "Left-drag  → place wall",
            "Right-drag → place weight (cost 5)",
            "Mid-drag   → erase cell",
        ]
        for line in mouse_help:
            y = txt(line, y)

        y += 8
        pygame.draw.line(self.screen, GRID_LINE,
                         (panel_x + 5, y), (panel_x + SIDEBAR - 5, y))
        y += 8

        # legend
        y = txt("LEGEND", y, C_KEY, bold=True)
        legend = [
            (C_START,    "Start"),
            (C_GOAL,     "Goal"),
            (C_EXPANDED, "Expanded"),
            (C_FRONTIER, "Frontier"),
            (C_PATH,     "Path"),
            (C_WALL,     "Wall"),
            (C_WEIGHTED, "Weighted cell"),
        ]
        for col, label in legend:
            pygame.draw.rect(self.screen, col,
                             pygame.Rect(panel_x + 10, y + 2, 12, 12))
            self.screen.blit(self.font.render(f"  {label}", True, C_TEXT),
                             (panel_x + 22, y))
            y += 16

        # mode indicator
        if self._mode:
            mode_txt = "Click to place START" if self._mode == 's' else "Click to place GOAL"
            y += 6
            txt(f">> {mode_txt}", y, C_HEADING, bold=True)

    # ── search control ────────────────────────────────────────────────
    ALGO_MAP = {
        pygame.K_1: ("BFS",    lambda g: bfs_gen(g)),
        pygame.K_2: ("DFS",    lambda g: dfs_gen(g)),
        pygame.K_3: ("UCS",    lambda g: ucs_gen(g)),
        pygame.K_4: ("Greedy", lambda g: greedy_gen(g, manhattan)),
        pygame.K_5: ("A*",     lambda g: astar_gen(g, manhattan)),
    }

    def start_algo(self, key):
        if key not in self.ALGO_MAP:
            return
        name, factory = self.ALGO_MAP[key]
        self._algo_name = name
        self._gen       = factory(self.grid)
        self._step      = None
        self._done      = False
        self._running   = True
        max_d = manhattan(self.grid.start, self.grid.goal)
        self._sound.start(max_d)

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

    def reset_search(self):
        self._sound.stop()
        self._gen      = None
        self._step     = None
        self._running  = False
        self._done     = False
        self._algo_name = "None"

    # ── main loop ────────────────────────────────────────────────────
    def run(self):
        global STEP_DELAY
        while True:
            dt = self.clock.tick(FPS)

            # ---- events ----
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit(); sys.exit()

                elif event.type == pygame.KEYDOWN:
                    if event.key in self.ALGO_MAP:
                        self.start_algo(event.key)
                    elif event.key == pygame.K_r:
                        self.reset_search()
                    elif event.key == pygame.K_c:
                        self.reset_search()
                        self.grid.reset_cells()
                    elif event.key == pygame.K_s:
                        self._mode = 's'
                    elif event.key == pygame.K_g:
                        self._mode = 'g'
                    elif event.key == pygame.K_SPACE:
                        if not self._done:
                            self._running = not self._running
                    elif event.key == pygame.K_EQUALS or event.key == pygame.K_PLUS:
                        STEP_DELAY = max(5, STEP_DELAY - 10)
                    elif event.key == pygame.K_MINUS:
                        STEP_DELAY = min(500, STEP_DELAY + 10)
                    elif event.key == pygame.K_m:
                        self._sound.toggle_mute()
                    elif event.key == pygame.K_ESCAPE:
                        self._mode = None

                elif event.type == pygame.MOUSEBUTTONDOWN:
                    pos = self.pixel_to_cell(*event.pos)
                    if pos:
                        r, c = pos
                        if self._mode == 's':
                            self.grid.set_start(r, c)
                            self.reset_search()
                            self._mode = None
                        elif self._mode == 'g':
                            self.grid.set_goal(r, c)
                            self.reset_search()
                            self._mode = None
                        elif event.button == 1:
                            self._drag_type = WALL
                            self.grid.set_wall(r, c)
                            self.reset_search()
                        elif event.button == 3:
                            self._drag_type = WEIGHTED
                            self.grid.set_weighted(r, c, cost=5)
                            self.reset_search()
                        elif event.button == 2:
                            self._drag_type = 'erase'
                            self.grid.clear_cell(r, c)
                            self.reset_search()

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
                                self.grid.set_weighted(r, c, cost=5)
                            elif self._drag_type == 'erase':
                                self.grid.clear_cell(r, c)

            # ---- auto-step ----
            if self._running and not self._done:
                self._step_timer += dt
                if self._step_timer >= STEP_DELAY:
                    self._step_timer = 0
                    self._advance()

            # ---- draw ----
            self.screen.fill(BG)
            self.draw_grid()
            self.draw_panel()
            pygame.display.flip()
