# Lecture 3 — Search Algorithm Visualizer

Lecture 3: Solving Problems by Searching  
Implements BFS, DFS, UCS, Greedy Best-First, A*, and Weighted A*.

## Setup

```
pip install pygame
```

---

## Version 1 — Terminal Comparison

```
cd Version1_Terminal_Search
python main.py
```

Runs all five algorithms on two pre-built grids and prints a comparison table.
Optionally lets you draw a custom grid interactively.

**What it shows:**
- Path found / not found
- Path cost
- Nodes expanded
- Max frontier size
- Time (ms)
- Whether the path is optimal

### Screenshot — Simple 10×10 grid

![Version 1 simple grid](Version1_Terminal_Search/ver1_image1.png)

All five algorithms find the same optimal cost (18.0) on the open grid, but behave very differently:

- **BFS** expands 88 nodes — it explores every cell at the same distance layer before moving outward, guaranteeing the shortest path in terms of step count.
- **DFS** finds a path of cost 26.0 — it dives deep immediately and gets lucky on one route, but that route is 44% more expensive than optimal. It uses the largest frontier (32 nodes held in memory at once).
- **UCS** also expands 88 nodes, matching BFS exactly here because all non-weighted cells cost 1. On weighted grids UCS pulls ahead of BFS.
- **Greedy** expands only 19 nodes — it rushes straight toward the goal using the Manhattan heuristic and finds the optimal path by luck on this open grid. It is the fastest but not guaranteed optimal.
- **A\*** expands 74 nodes — fewer than BFS/UCS because the heuristic prunes dead-end directions, yet still guarantees the optimal path.

The grid map below the table shows `*` for the path cells, confirming A\* finds the direct diagonal-hugging route down the left wall and across the bottom.

### Screenshot — Maze 11×9 grid

![Version 1 maze grid](Version1_Terminal_Search/ver1_image2.png)

On the tighter maze, all algorithms converge on the same cost (26.0) because there is essentially only one route through the corridors:

- **DFS** now expands the most nodes (41) because it follows dead-end corridors before backtracking.
- **BFS and UCS** expand the fewest (28 each) — in a single-path maze, level-by-level exploration wastes nothing.
- **Greedy and A\*** expand 27 nodes — the heuristic correctly points toward the goal at every junction, shaving one extra expansion off even BFS.

This illustrates a key lecture insight: **the maze structure matters as much as the algorithm**. On open grids, heuristic guidance helps a lot; in constrained mazes the savings are smaller.

---

## Version 2 — Pygame Visualizer

```
cd Version2_Pygame_Visualizer
python main.py
```

**Keyboard controls:**

| Key | Action |
|-----|--------|
| `1` | BFS |
| `2` | DFS |
| `3` | UCS |
| `4` | Greedy Best-First |
| `5` | A* |
| `SPACE` | Pause / Resume animation |
| `R` | Reset search (keep board) |
| `C` | Clear board entirely |
| `S` | Enter Set-Start mode, then click |
| `G` | Enter Set-Goal mode, then click |
| `+` / `-` | Speed up / slow down |

**Mouse:**
- Left-drag → place wall
- Right-drag → place weighted cell (cost 5)
- Middle-drag → erase cell

**Cell colours:**
- Blue = Start
- Green = Goal
- Dark purple = Expanded nodes
- Bright purple = Frontier
- Yellow = Final path
- Dark = Wall
- Orange = Weighted cell

### Screenshot — A* on an open grid

![Version 2 Pygame visualizer](Version2_Pygame_Visualizer/ver2_image.png)

This shows A\* after it has finished on a large 25×35 grid with no walls:

- **Dark purple cells** — the 438 nodes A\* expanded. Notice how the expansion forms a diamond/ellipse shape pointing from Start (top-left blue cell) toward the Goal (bottom-right green cell). A\* never wastes time expanding cells behind the start because the heuristic immediately tells it those cells are moving away from the goal.
- **Yellow path** — the 117-step optimal route snaking toward the bottom-right corner. Cost 116.0 (slightly less than 117 because the first step from Start has no entry cost).
- **Bright purple cells** — the 14 frontier nodes still in the priority queue when the goal was popped. These are the "known but not yet explored" neighbours sitting just past the path boundary.
- **Sound indicator** — `Sound: ON (M to mute)` in the panel. During the search you would have heard a low UAV engine hum start when you pressed `5`, and a radar ping accelerating from one every ~2 seconds (when the frontier was far away) to rapid clicking as A\* closed in on the goal, finishing with a four-note ascending fanfare when the path was found.

**Key observation:** Compare the purple expanded region here with what DFS would produce. DFS would fill most of the grid with dark purple before finding any path, while A\* concentrates its search in the corridor between Start and Goal.

---

## Version 3 — Heuristic Lab (Weighted A*)

```
cd Version3_Heuristic_Lab
python main.py
```

Extends Version 2 with:

| Key | Action |
|-----|--------|
| `H` | Cycle heuristic: Manhattan → Euclidean → Chebyshev → Octile → Zero |
| `W` | Cycle weight: 1.0 → 1.5 → 2.0 → 3.0 |
| `D` | Toggle diagonal movement |
| `L` | Print full lab comparison table to terminal |

**Heuristics:**
- **Manhattan** — admissible on 4-connected unit-cost grids
- **Euclidean** — tighter lower bound, admissible everywhere
- **Chebyshev** — admissible on 8-connected grids (uniform diagonal)
- **Octile** — admissible on 8-connected grids (diagonal cost = √2)
- **Zero** — reduces A* to UCS; useful for comparison

**Weighted A*:**  
`f(n) = g(n) + w × h(n)`.  
When `w > 1` the algorithm is faster but the path may be suboptimal by at most a factor of `w`.

### Screenshot — Heuristic Lab: Manhattan distance, weight 1.0

![Version 3 Heuristic Lab](Version3_Heuristic_Lab/ver3_image.png)

This shows standard A\* (weight = 1.0) with the Manhattan heuristic on the same 25×35 grid:

- **Settings panel** shows `Heuristic: Manhattan`, `Weight: 1.0 (f = g + 1.0·h)`, `Sound: ON`. This is the classic optimal A\* configuration.
- **400 nodes expanded**, path length 103, cost 102.00 — slightly different numbers from the V2 screenshot because this run had walls drawn on the board, making the algorithm work harder to route around them.
- **Purple expansion cloud** — notice how the expanded region is pushed to the right by the walls. The algorithm correctly identifies that going around the obstacle is cheaper than finding a different start direction.
- **Yellow path** — curves around the wall cluster in the upper-centre and upper-right, then drops diagonally to the goal.
- **Sound** — Manhattan heuristic uses the 85 Hz baseline engine hum. Switch to `Zero (UCS)` with H and you will hear the tone drop to 68 Hz (sluggish, no direction) and the ping rate slow down as the algorithm expands in all directions instead of pointing toward the goal. Switch weight to 3.0 with W and the hum gains a fast 12 Hz tremolo pulse — audible feedback that the algorithm is now "cutting corners" on optimality.

**Try the lab table (press L):** It runs every heuristic × every weight combination and prints a table showing how nodes expanded decreases (faster search) as weight increases, at the cost of a potentially longer path — the core Weighted A\* tradeoff from Lecture 3.

---

## Search concept → maze mapping

| Search concept | Maze meaning |
|---------------|--------------|
| Initial state | Start cell |
| State | Current grid position (r, c) |
| Actions | Up, Down, Left, Right (+ diagonals in V3) |
| Transition model | Move to neighbouring passable cell |
| Goal test | Is current cell == goal? |
| Path cost | Steps taken, or weighted movement cost |
| Frontier | Discovered but not yet expanded |
| Explored / reached | Already expanded |
