"""
Escape the Fire — Mesa 3.x + Solara
AI Algorithms: BFS and A*
Agents: PlayerAgent and FireAgent
Run: solara run escape_the_fire.py
"""
import heapq
import random
import threading
import time
from collections import deque
import solara
from mesa import Agent, Model

# ============================================================
# CONSTANTS
# ============================================================
N = 15
WALL_PROB = 0.24
CELL_PX = 28
DIRS = [(0, -1), (0, 1), (-1, 0), (1, 0)]
INF = float("inf")
ALGOS = ["BFS", "A*"]
MONO = {"font-family": "monospace", "white-space": "pre", "font-size": "13px", "display": "block"}

# ============================================================
# HEURISTIC
# ============================================================
def manhattan(a, b):
    """Manhattan distance heuristic for A*."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])

# ============================================================
# MESA AGENT 1: FIRE AGENT
# ============================================================
class FireAgent(Agent):
    """Mesa agent representing the spreading fire."""
    def __init__(self, model, initial_position):
        super().__init__(model)
        self.initial_position = initial_position
        self.burning = {initial_position}
        self.steps = 0

    def step(self):
        """Fire spreads one step per player move (stays in sync with model.turn)."""
        if self.steps >= self.model.turn:
            return  # player did not move (e.g. bumped into a wall): fire waits
        new_fire = set()
        for r, c in self.burning:
            for dr, dc in DIRS:
                nr, nc = r + dr, c + dc
                if self.model.is_open(nr, nc):
                    cell = (nr, nc)
                    if cell not in self.burning:
                        new_fire.add(cell)
        self.burning.update(new_fire)
        self.steps += 1
        self.model.current_fire = set(self.burning)

# ============================================================
# MESA AGENT 2: PLAYER AGENT
# ============================================================
class PlayerAgent(Agent):
    """Mesa agent representing the player."""
    def __init__(self, model, initial_position):
        super().__init__(model)
        self.position = initial_position
        self.algo = "BFS"
        self.pending_move = None

    def step(self):
        """Execute the pending movement action."""
        if self.pending_move is None:
            return
        dr, dc = self.pending_move
        self.pending_move = None
        self.model.execute_player_move(dr, dc)

    def find_path(self, start=None, turn=None):
        """Find a safe path using the selected algorithm."""
        if start is None:
            start = self.position
        if turn is None:
            turn = self.model.turn
        return self.model.search(self.algo, start, turn)

# ============================================================
# MESA MODEL: ESCAPE THE FIRE
# ============================================================
class EscapeTheFireModel(Model):
    """Mesa model managing the environment, agents, and simulation."""
    def __init__(self):
        super().__init__()
        self.turn = 0
        self.over = False
        self.won = False
        self.message = ""
        self.wall = [[random.random() < WALL_PROB for _ in range(N)] for _ in range(N)]
        self.player_start = (0, 0)
        self.exit = (N - 1, N - 1)
        while True:
            fire = (random.randrange(N), random.randrange(N))
            if sum(fire) >= 8 and fire != self.exit:
                break
        for r, c in (self.player_start, self.exit, fire):
            self.wall[r][c] = False
        self.fire_time = self.spread(fire)
        self.current_fire = {fire}
        self.player_agent = PlayerAgent(self, self.player_start)
        self.fire_agent = FireAgent(self, fire)

    # ========================================================
    # ENVIRONMENT
    # ========================================================
    def is_open(self, r, c):
        return 0 <= r < N and 0 <= c < N and not self.wall[r][c]

    # ========================================================
    # FIRE SPREAD BFS
    # ========================================================
    def spread(self, source):
        """Calculate the earliest turn each cell catches fire."""
        t = [[INF] * N for _ in range(N)]
        t[source[0]][source[1]] = 0
        q = deque([source])
        while q:
            r, c = q.popleft()
            for dr, dc in DIRS:
                nr, nc = r + dr, c + dc
                if self.is_open(nr, nc) and t[nr][nc] == INF:
                    t[nr][nc] = t[r][c] + 1
                    q.append((nr, nc))
        return t

    # ========================================================
    # BFS AND A* PATHFINDING
    # ========================================================
    def search(self, algo, start, turn):
        """Find the shortest safe route to the exit."""
        goal = self.exit
        dist = {start: 0}
        prev = {start: None}
        explored = []
        tie = 0
        if algo == "A*":
            frontier = [(manhattan(start, goal), 0, 0, start)]
        else:
            frontier = deque([(0, start)])
        while frontier:
            if algo == "A*":
                _, _, g, cur = heapq.heappop(frontier)
            else:
                g, cur = frontier.popleft()
            if g > dist[cur]:
                continue
            explored.append(cur)
            if cur == goal:
                path = []
                while cur is not None:
                    path.append(cur)
                    cur = prev[cur]
                return path[::-1], explored
            for dr, dc in DIRS:
                nr, nc = cur[0] + dr, cur[1] + dc
                nxt = (nr, nc)
                if (self.is_open(nr, nc) and self.fire_time[nr][nc] > turn + g + 1 and g + 1 < dist.get(nxt, INF)):
                    dist[nxt] = g + 1
                    prev[nxt] = cur
                    if algo == "A*":
                        tie += 1
                        priority = g + 1 + manhattan(nxt, goal)
                        heapq.heappush(frontier, (priority, tie, g + 1, nxt))
                    else:
                        frontier.append((g + 1, nxt))
        return None, explored

    # ========================================================
    # PLAYER MOVEMENT
    # ========================================================
    def execute_player_move(self, dr, dc):
        """Execute player movement and check the game state."""
        if self.over:
            return
        player = self.player_agent
        nr, nc = player.position[0] + dr, player.position[1] + dc
        if not self.is_open(nr, nc):
            return
        player.position = (nr, nc)
        self.turn += 1
        if player.position == self.exit:
            self.over = True
            self.won = True
            self.message = f"You escaped in {self.turn} moves!"
            return
        if self.fire_time[nr][nc] <= self.turn:
            self.over = True
            self.message = "The fire caught you!"
            return
        path, _ = self.search(player.algo, player.position, self.turn)
        if path:
            self.message = f"Turn {self.turn}. Keep moving!"
        else:
            self.message = "No safe route left - run!"

    # ========================================================
    # MESA SIMULATION STEP
    # ========================================================
    def step(self):
        """Activate all registered Mesa agents for one simulation step."""
        if self.over:
            return
        self.agents.do("step")

# ============================================================
# GAME CONTROLLER
# ============================================================
class Game:
    def __init__(self):
        self.algo = "BFS"
        self.new_game()

    def new_game(self):
        while True:
            self.model = EscapeTheFireModel()
            self.player = self.model.player_agent
            self.player.algo = self.algo
            self.fire_agent = self.model.fire_agent
            self.wall = self.model.wall
            self.exit = self.model.exit
            self.fire_time = self.model.fire_time
            self.turn = 0
            self.over = False
            self.won = False
            if self.search("BFS", self.player.position, 0)[0]:
                break
        self.auto_running = False
        self.show_path = False
        self.path = None
        self.explored = set()
        self.message = "Reach the exit before the fire reaches you!"

    def is_open(self, r, c):
        return self.model.is_open(r, c)

    def search(self, algo, start, turn):
        return self.model.search(algo, start, turn)

    def move(self, dr, dc):
        if self.model.over:
            return
        self.player.pending_move = (dr, dc)
        self.model.step()
        self.turn = self.model.turn
        self.over = self.model.over
        self.won = self.model.won
        self.message = self.model.message

    def refresh(self):
        self.path = None
        self.explored = set()
        if self.show_path and not self.over:
            path, explored = self.search(self.algo, self.player.position, self.turn)
            self.path = path
            self.explored = set(explored)
            if not path:
                self.message = f"{self.algo} found no safe path."

    def next_step(self):
        path, _ = self.search(self.algo, self.player.position, self.turn)
        if path and len(path) > 1:
            nxt = path[1]
            self.move(nxt[0] - self.player.position[0], nxt[1] - self.player.position[1])
        else:
            self.message = f"{self.algo} found no safe path."

# ============================================================
# GLOBAL GAME INSTANCE
# ============================================================
game = Game()
tick = solara.reactive(0)

# ============================================================
# SOLARA CONTROLLER FUNCTIONS
# ============================================================
def act(fn, *args):
    fn(*args)
    game.refresh()
    tick.value += 1

def set_algo(name):
    game.algo = name
    game.player.algo = name
    game.refresh()
    tick.value += 1

def toggle_path():
    game.show_path = not game.show_path

# ============================================================
# AUTO ESCAPE
# ============================================================
def auto_run():
    g = game
    if g.auto_running or g.over:
        return
    path, explored = g.search(g.algo, g.player.position, g.turn)
    if not path or len(path) < 2:
        g.message = f"{g.algo} found no safe path."
        tick.value += 1
        return
    g.auto_running = True
    g.show_path = True
    g.explored = set(explored)

    def worker():
        try:
            for i in range(1, len(path)):
                if not g.auto_running or g.over or g.player.position != path[i - 1]:
                    break
                g.move(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1])
                g.path = path[i:]
                tick.value += 1
                time.sleep(0.25)
        finally:
            g.auto_running = False
            tick.value += 1

    threading.Thread(target=worker, daemon=True).start()

def stop_auto():
    game.auto_running = False
    tick.value += 1

# ============================================================
# UI CELL
# ============================================================
@solara.component
def Cell(bg, txt="", txt_color="inherit"):
    with solara.Div(style={"background": bg, "width": f"{CELL_PX}px", "height": f"{CELL_PX}px", "display": "flex", "align-items": "center", "justify-content": "center", "border-radius": "3px", "font-size": "18px", "color": txt_color}):
        if txt:
            solara.Text(txt)

# ============================================================
# GRID
# ============================================================
@solara.component
def Grid():
    tick.value
    g = game
    on_path = set(g.path[1:-1]) if g.show_path and g.path and not g.over else set()
    with solara.Div(style={"display": "grid", "gap": "1px", "width": "max-content", "grid-template-columns": f"repeat({N}, {CELL_PX}px)"}):
        for r in range(N):
            for c in range(N):
                ft = g.fire_time[r][c]
                txt = ""
                txt_color = "inherit"
                if g.wall[r][c]:
                    bg = "#2b2b33"
                elif (r, c) == g.exit:
                    bg = "#1c7ed6"
                elif (r, c) in g.model.current_fire:
                    bg = "#e8590c"
                elif ft == g.turn + 1:
                    bg = "#fab078"
                elif (r, c) in g.explored:
                    bg = "#a5d8ff"
                else:
                    bg = "#ece8e1"
                if (r, c) == g.player.position:
                    txt = "💀" if g.over and not g.won else "🏃"
                elif (r, c) == g.exit:
                    txt = "🚪"
                elif (r, c) in on_path:
                    txt = "●"
                    txt_color = "#e67700"
                Cell(bg, txt, txt_color)

# ============================================================
# BFS VS A* COMPARISON PANEL
# ============================================================
@solara.component
def ComparePanel():
    tick.value
    g = game
    solara.Text("BFS vs A* from the current position", style={"font-weight": "bold"})
    if g.over:
        solara.Text("Game over - press New map.", style=MONO)
        return
    solara.Text(f"{'Algorithm':<11}{'Moves':>6}{'Explored':>10}", style=MONO)
    for name in ALGOS:
        path, explored = g.search(name, g.player.position, g.turn)
        moves = len(path) - 1 if path else "-"
        solara.Text(f"{name:<11}{moves:>6}{len(explored):>10}{' <' if name == g.algo else ''}", style=MONO)
    solara.Text(f"A* heuristic h = Manhattan distance to exit = {manhattan(g.player.position, g.exit)}", style=MONO)
    solara.Text("Both find the shortest safe path; A* explores fewer cells.", style={**MONO, "color": "#868e96"})

# ============================================================
# MAIN SOLARA PAGE
# ============================================================
@solara.component
def Page():
    tick.value
    g = game
    with solara.Column(align="center", style={"padding": "16px"}):
        solara.Text("🔥 Escape the Fire", style={"font-size": "28px", "font-weight": "bold"})
        solara.Text(g.message, style={"font-weight": "bold", "min-height": "24px"})
        solara.ToggleButtonsSingle(value=g.algo, values=ALGOS, on_value=set_algo)
        Grid()
        solara.Text("🟧 fire   🟠 ignites next   🟦 explored   🟠● path   🚪 exit")
        with solara.Row(justify="center"):
            solara.Button("▲", on_click=lambda: act(g.move, -1, 0))
        with solara.Row(justify="center"):
            solara.Button("◀", on_click=lambda: act(g.move, 0, -1))
            solara.Button("▼", on_click=lambda: act(g.move, 1, 0))
            solara.Button("▶", on_click=lambda: act(g.move, 0, 1))
        with solara.Row(justify="center"):
            solara.Button("Show/Hide path", on_click=lambda: act(toggle_path))
            solara.Button("Auto escape", on_click=auto_run)
            solara.Button("Stop", on_click=stop_auto)
            solara.Button("Next step", on_click=lambda: act(g.next_step))
            solara.Button("New map", on_click=lambda: act(g.new_game))
        solara.Div(style={"height": "12px"})
        ComparePanel()