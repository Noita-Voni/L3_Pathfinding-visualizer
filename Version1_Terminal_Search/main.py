"""
Version 1 — Terminal Search Comparison
Run: python main.py
"""
from grid import Grid, make_simple_grid, make_maze_grid
from search_algorithms import bfs, dfs, ucs, greedy, astar, manhattan, euclidean


def run_all(grid: Grid, label: str):
    results = [
        bfs(grid),
        dfs(grid),
        ucs(grid),
        greedy(grid, h=manhattan),
        astar(grid, h=manhattan, weight=1.0),
    ]

    print(f"\n{'=' * 70}")
    print(f"  Grid: {label}  ({grid.rows}x{grid.cols})   "
          f"Start={grid.start}  Goal={grid.goal}")
    print(f"{'=' * 70}")

    # ---- comparison table ----
    col_w = [14, 12, 12, 18, 18, 12, 26]
    headers = ["Algorithm", "Found?", "Path Cost", "Nodes Expanded",
               "Max Frontier", "Time (ms)", "Optimal?"]
    sep = "+" + "+".join("-" * w for w in col_w) + "+"

    def row(*cells):
        parts = []
        for cell, w in zip(cells, col_w):
            parts.append(str(cell).ljust(w - 2).center(w))
        print("|" + "|".join(parts) + "|")

    print(sep)
    row(*headers)
    print(sep)
    for r in results:
        cost_str = f"{r.path_cost:.1f}" if r.found() else "—"
        row(r.algorithm, "Yes" if r.found() else "No",
            cost_str, r.nodes_expanded, r.max_frontier,
            f"{r.elapsed_ms:.3f}", r.optimal)
    print(sep)

    # ---- show winning path on the simple grid ----
    best = min((r for r in results if r.found()), key=lambda r: r.path_cost, default=None)
    if best:
        print(f"\n  Best path (A*) — length {len(best.path)} steps:")
        grid.display(path=best.path)

    # ---- individual algorithm maps ----
    print("\n  Per-algorithm grids (e=expanded, F=frontier, *=path):")
    for r in results:
        print(f"\n  [ {r.algorithm} ]")
        grid.display(path=r.path or [])


def interactive_demo():
    """Let the user build a custom grid."""
    print("\n=== Custom Grid Demo ===")
    rows = int(input("Rows (default 8): ") or 8)
    cols = int(input("Cols (default 8): ") or 8)
    grid = Grid(rows=rows, cols=cols)

    sr, sc = map(int, (input("Start row col (default 0 0): ") or "0 0").split())
    gr, gc = map(int, (input("Goal  row col (default "
                             f"{rows-1} {cols-1}): ") or f"{rows-1} {cols-1}").split())
    grid.set_start(sr, sc)
    grid.set_goal(gr, gc)

    print("Enter walls as 'r c' pairs, blank line to finish:")
    while True:
        line = input("  wall> ").strip()
        if not line:
            break
        r, c = map(int, line.split())
        grid.set_wall(r, c)

    run_all(grid, "Custom")


if __name__ == "__main__":
    # Run on the two pre-built grids
    run_all(make_simple_grid(), "Simple 10x10")
    run_all(make_maze_grid(),   "Maze 11x9")

    ans = input("\nRun custom grid? [y/N]: ").strip().lower()
    if ans == 'y':
        interactive_demo()
