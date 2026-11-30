"""Benchmark BFS vs A* on random solvable Escape the Fire maps."""
import random
import statistics

import escape_the_fire as game_module

RUNS = 1000
random.seed(42)

bfs_explored, astar_explored, moves = [], [], []
length_mismatches = 0

for _ in range(RUNS):
    g = game_module.Game()  # always generates a solvable map
    start = g.player.position
    bfs_path, bfs_seen = g.search("BFS", start, 0)
    astar_path, astar_seen = g.search("A*", start, 0)

    if len(bfs_path) != len(astar_path):
        length_mismatches += 1
    moves.append(len(bfs_path) - 1)
    bfs_explored.append(len(bfs_seen))
    astar_explored.append(len(astar_seen))

avg_bfs = statistics.mean(bfs_explored)
avg_astar = statistics.mean(astar_explored)

print(f"Maps tested               : {RUNS}")
print(f"Path length differences   : {length_mismatches}")
print(f"Average path length       : {statistics.mean(moves):.2f} moves")
print(f"Average cells explored BFS: {avg_bfs:.1f}")
print(f"Average cells explored A* : {avg_astar:.1f}")
print(f"A* explores {(1 - avg_astar / avg_bfs) * 100:.1f}% fewer cells")
print(f"A* <= BFS on {sum(a <= b for a, b in zip(astar_explored, bfs_explored))}/{RUNS} maps")
