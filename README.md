# 🔥 Escape the Fire: BFS vs A* with Mesa and Solara

An interactive game and AI visualizer. A fire spreads across a random maze one step at a time, and you have to reach the exit before it reaches you. You can play it yourself, or let **BFS** or **A\*** find the shortest *safe* route and compare how hard each algorithm has to work.

![Escape the Fire screenshot](docs/demo.png)

## Features

- **Two AI search algorithms**: Breadth-First Search and A\* (Manhattan-distance heuristic)
- **Time-aware safe pathfinding**: a cell is only usable if you can reach it *before* the fire does
- **Agent-based design** with [Mesa 3](https://mesa.readthedocs.io/): a `PlayerAgent`, a `FireAgent` and an `EscapeTheFireModel`
- **Interactive web UI** built with [Solara](https://solara.dev/)
- **Live BFS vs A\* comparison panel**: path length and number of cells explored from your current position
- **Auto escape mode**: watch the chosen algorithm walk the route for you
- Random maps are always checked to be solvable

## How it works

### The fire
At the start of each game, a BFS from the fire's source calculates the earliest turn each cell ignites (`fire_time`). The `FireAgent` then spreads one step each time the player moves, so the on-screen fire always matches those precomputed times.

### The search
Both algorithms search over `(row, col)` cells, but a neighbour is only expanded if

```
fire_time[neighbour] > current_turn + steps_taken + 1
```

so every path they return is guaranteed to stay ahead of the fire.

| | BFS | A\* |
|---|---|---|
| Frontier | FIFO queue | Priority queue |
| Priority | Steps taken | Steps taken + Manhattan distance to exit |
| Finds shortest safe path | Yes | Yes (heuristic is admissible) |

### Architecture

```
EscapeTheFireModel (mesa.Model)   map, fire timing, BFS/A* search, game rules
├── PlayerAgent (mesa.Agent)      position, selected algorithm, pending move
└── FireAgent   (mesa.Agent)      burning cells, spreads once per player move
Game                              controller between the model and the Solara UI
```

## Benchmark

`benchmark.py` runs both algorithms from the start position on 1,000 random solvable maps (seed 42):

| Metric | BFS | A\* |
|---|---|---|
| Average path length | 28.41 moves | 28.41 moves |
| Average cells explored | 141.6 | 97.4 |

Both always return a path of the same length, and A\* explored fewer cells or the same number on **1000/1000** maps, **31.2% fewer on average**.

## Getting started

```bash
git clone https://github.com/ashishbijupillai/escape-the-fire.git
cd escape-the-fire

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

solara run escape_the_fire.py
```

Then open the URL Solara prints (usually http://localhost:8765).

To reproduce the benchmark:

```bash
python3 benchmark.py
```

## Controls

| Control | Action |
|---|---|
| ▲ ◀ ▼ ▶ | Move the player |
| BFS / A\* toggle | Choose the algorithm |
| Show/Hide path | Display the suggested safe route and explored cells |
| Next step | Take one step along the route |
| Auto escape | Let the algorithm play out the whole route |
| Stop | Stop auto escape |
| New map | Generate a new solvable map |

**Legend:** 🟧 fire, 🟠 ignites next turn, 🟦 explored by the search, 🟠● suggested path, 🚪 exit

## Project structure

```
.
├── escape_the_fire.py   # model, agents, search algorithms and Solara UI
├── benchmark.py         # BFS vs A* comparison
├── requirements.txt
├── docs/
│   └── demo.png         # screenshot of the game
└── README.md
```

## Limitations and ideas

- Fire spreads deterministically and only through open cells, with no randomness or walls burning
- Single player and a single fire source
- Ideas: multiple fire sources, probabilistic spread, weighted terrain, other algorithms (Dijkstra, greedy best-first, IDA\*), and a side-by-side algorithm race

## License

MIT