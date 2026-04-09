# -*- coding: utf-8 -*-
import pygame
import random
import sys
import math
import json
import os
from collections import deque
import heapq

pygame.init()

# ── Window & Grid ────────────────────────────────────────────────────────────
WIN_W, WIN_H = 800, 700
CELL = 20
COLS = WIN_W // CELL
UI_H = 120
ROWS = (WIN_H - UI_H) // CELL
GAME_TOP = UI_H

screen = pygame.display.set_mode((WIN_W, WIN_H))
pygame.display.set_caption("SNAKE  · Ultra Edition")
clock = pygame.time.Clock()

HIGH_SCORE_FILE = os.path.join(os.path.dirname(__file__), "highscore.json")

# ── Directions ───────────────────────────────────────────────────────────────
UP    = ( 0, -1)
DOWN  = ( 0,  1)
LEFT  = (-1,  0)
RIGHT = ( 1,  0)
OPPOSITE = {UP: DOWN, DOWN: UP, LEFT: RIGHT, RIGHT: LEFT}

# ── Colours ──────────────────────────────────────────────────────────────────
C = {
    "bg":           (10, 10, 20),
    "grid":         (18, 18, 32),
    "ui_bg":        (14, 14, 28),
    "ui_line":      (40, 40, 70),
    "white":        (240, 240, 255),
    "dim":          (100, 100, 140),
    "snake_eye":    (255, 255, 255),
    "snake_pupil":  ( 10,  10,  10),
    "food_normal":  (230,  55,  55),
    "food_bonus":   (255, 210,   0),
    "food_fast":    ( 50, 190, 255),
    "food_slow":    (200,  60, 255),
    "food_shrink":  ( 60, 255, 160),
    "food_wall":    (255, 120,  30),
    "obstacle":     ( 80,  80, 110),
    "obstacle_hi":  (130, 130, 170),
    "autopilot":    ( 50, 220, 255),
    "autopilot_bg": ( 10,  50,  70),
    "glow_normal":  (230,  80,  80),
    "glow_bonus":   (255, 230,  50),
    "glow_fast":    ( 80, 210, 255),
    "glow_slow":    (220,  80, 255),
    "glow_shrink":  ( 80, 255, 190),
    "glow_wall":    (255, 160,  60),
}

# ── Food types ───────────────────────────────────────────────────────────────
FOOD_NORMAL = 0
FOOD_BONUS  = 1
FOOD_FAST   = 2
FOOD_SLOW   = 3
FOOD_SHRINK = 4
FOOD_WALL   = 5

FOOD_CFG = {
    FOOD_NORMAL: dict(pts=10, color="food_normal", glow="glow_normal", label="",        weight=60),
    FOOD_BONUS:  dict(pts=50, color="food_bonus",  glow="glow_bonus",  label="* BONUS", weight=8),
    FOOD_FAST:   dict(pts=15, color="food_fast",   glow="glow_fast",   label="+ FAST",  weight=12),
    FOOD_SLOW:   dict(pts=15, color="food_slow",   glow="glow_slow",   label="- SLOW",  weight=10),
    FOOD_SHRINK: dict(pts=30, color="food_shrink", glow="glow_shrink", label="x CUT",   weight=6),
    FOOD_WALL:   dict(pts=25, color="food_wall",   glow="glow_wall",   label="# WALL",  weight=4),
}

# ── Speed ────────────────────────────────────────────────────────────────────
BASE_FPS   = 12
MIN_FPS    = 4
MAX_FPS    = 20
EFFECT_DUR = 180

# ── Game modes ───────────────────────────────────────────────────────────────
MODE_RESPAWN = 0   # dead snakes respawn after 1s
MODE_LAST    = 1   # game ends when all snakes are dead

RESPAWN_FRAMES = 60  # 1 second at 60 fps

# ── Per-snake palettes (head_color, tail_color) ──────────────────────────────
SNAKE_PALETTES = [
    ((60,  220, 120), (20,  90,  50)),   # 1 Green   (player)
    ((50,  200, 255), (15,  80, 120)),   # 2 Cyan
    ((255, 110,  50), (120, 40,  15)),   # 3 Orange
    ((200,  70, 255), (80,  20, 120)),   # 4 Purple
    ((255, 220,  30), (120,100,  10)),   # 5 Yellow
    ((200, 200, 220), (80,  80, 100)),   # 6 Silver
]

# Starting positions (cx, cy, direction) — spread across grid
def _make_starts():
    return [
        (COLS // 2,       ROWS // 2,     RIGHT),
        (COLS // 4,       ROWS // 4,     RIGHT),
        (3 * COLS // 4,   ROWS // 4,     LEFT),
        (COLS // 4,       3 * ROWS // 4, RIGHT),
        (3 * COLS // 4,   3 * ROWS // 4, LEFT),
        (COLS // 2,       ROWS // 8,     DOWN),
    ]

# ── Fonts ────────────────────────────────────────────────────────────────────
def load_font(size, bold=False):
    for name in ["Consolas", "Courier New", "monospace"]:
        try:
            return pygame.font.SysFont(name, size, bold=bold)
        except Exception:
            pass
    return pygame.font.Font(None, size)

F_HUGE  = load_font(72, bold=True)
F_BIG   = load_font(36, bold=True)
F_MED   = load_font(22, bold=True)
F_SMALL = load_font(16)

# ── Helpers ──────────────────────────────────────────────────────────────────
def lerp_color(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def glow_surf(radius, color, alpha=90):
    size = radius * 2
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    for r in range(radius, 0, -1):
        a = int(alpha * (1 - r / radius) ** 1.5)
        pygame.draw.circle(s, (*color, a), (radius, radius), r)
    return s

def cell_rect(x, y, inset=1):
    return pygame.Rect(x * CELL + inset,
                       GAME_TOP + y * CELL + inset,
                       CELL - inset * 2,
                       CELL - inset * 2)

def random_pos(exclude=None):
    exclude = exclude or set()
    while True:
        p = (random.randint(0, COLS - 1), random.randint(0, ROWS - 1))
        if p not in exclude:
            return p

def load_high_score():
    try:
        with open(HIGH_SCORE_FILE) as f:
            return json.load(f).get("high_score", 0)
    except Exception:
        return 0

def save_high_score(score):
    try:
        with open(HIGH_SCORE_FILE, "w") as f:
            json.dump({"high_score": score}, f)
    except Exception:
        pass

# ── Particle ─────────────────────────────────────────────────────────────────
class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "color", "size")

    def __init__(self, x, y, color):
        angle = random.uniform(0, math.tau)
        speed = random.uniform(1.5, 4.5)
        self.x  = x;  self.y  = y
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.life = self.max_life = random.randint(20, 45)
        self.color = color
        self.size  = random.uniform(2, 5)

    def update(self):
        self.x += self.vx;  self.y += self.vy
        self.vx *= 0.92;    self.vy *= 0.92
        self.life -= 1

    def draw(self, surf):
        t     = self.life / self.max_life
        r,g,b = self.color
        alpha = int(255 * t)
        size  = max(1, int(self.size * t))
        s = pygame.Surface((size*2, size*2), pygame.SRCALPHA)
        pygame.draw.circle(s, (r, g, b, alpha), (size, size), size)
        surf.blit(s, (int(self.x) - size, int(self.y) - size))

# ── Snake object ──────────────────────────────────────────────────────────────
class SnakeObj:
    def __init__(self, idx, cx, cy, direction, head_color, tail_color, is_bot):
        d = direction
        self.idx    = idx
        self.body   = [((cx)          % COLS, (cy)          % ROWS),
                       ((cx - d[0])   % COLS, (cy - d[1])   % ROWS),
                       ((cx - d[0]*2) % COLS, (cy - d[1]*2) % ROWS)]
        self.direction     = direction
        self.next_dir      = direction
        self.score         = 0
        self.alive         = True
        self.respawn_timer = 0
        self.head_color    = head_color
        self.tail_color    = tail_color
        self.effect        = None      # ("fast"|"slow", frames_left)
        self.autopilot     = is_bot
        self.waiting_start = not is_bot
        self.pframe        = 0         # personal frame for move timing

    def move_every(self, level):
        """Frames between moves at this level/effect."""
        base = max(1, int(60 / min(MAX_FPS, BASE_FPS + (level - 1) * 1.2)))
        if self.effect:
            if self.effect[0] == "fast":
                return max(1, int(base / 1.7))
            if self.effect[0] == "slow":
                return min(30, int(base * 1.7))
        return base

    def should_move(self, level):
        """Advance personal tick. Returns True when it's time to move."""
        self.pframe += 1
        if self.pframe >= self.move_every(level):
            self.pframe = 0
            return True
        return False

# ── Game ─────────────────────────────────────────────────────────────────────
class Game:
    def __init__(self):
        self.high_score   = load_high_score()
        self._build_glow_cache()
        # Menu selection state
        self.menu_players = 1
        self.menu_mode    = MODE_RESPAWN
        self.state        = "menu"
        # Will be properly filled by _init_game
        self.snakes: list    = []
        self.obstacles: set  = set()
        self.foods: list     = []
        self.particles: list = []
        self.level           = 1
        self.game_mode       = MODE_RESPAWN
        self._init_game(1, MODE_RESPAWN)

    # ── Glow cache ───────────────────────────────────────────────────────────
    def _build_glow_cache(self):
        self._glow = {k: glow_surf(30, C[k], alpha=110)
                      for k in ("glow_normal","glow_bonus","glow_fast",
                                "glow_slow","glow_shrink","glow_wall")}

    # ── Init game ────────────────────────────────────────────────────────────
    def _init_game(self, num_players, game_mode):
        self.game_mode  = game_mode
        self.level      = 1
        self.obstacles  = set()
        self.foods      = []
        self.particles  = []

        starts = _make_starts()
        self.snakes = []
        for i in range(num_players):
            cx, cy, d = starts[i]
            hc, tc    = SNAKE_PALETTES[i]
            self.snakes.append(SnakeObj(i, cx, cy, d, hc, tc, is_bot=(i > 0)))

        # Safe zone covers all starting bodies + 2-cell margin
        safe: set = set()
        for s in self.snakes:
            for bx, by in s.body:
                for dx in range(-2, 3):
                    for dy in range(-2, 3):
                        safe.add(((bx + dx) % COLS, (by + dy) % ROWS))

        self._generate_walls(safe)
        self._spawn_food(count=max(2, num_players))

    # ── Helpers ──────────────────────────────────────────────────────────────
    def _all_bodies(self, exclude_snake=None):
        bodies: set = set()
        for s in self.snakes:
            if s.alive and s is not exclude_snake:
                bodies.update(s.body)
        return bodies

    def _occupied(self):
        b: set = set()
        for s in self.snakes:
            if s.alive:
                b.update(s.body)
        return b | self.obstacles | {f["pos"] for f in self.foods}

    def _spawn_food(self, count=1):
        occ     = self._occupied()
        weights = [FOOD_CFG[k]["weight"] for k in FOOD_CFG]
        types   = list(FOOD_CFG.keys())
        for _ in range(count):
            if len(occ) >= COLS * ROWS:
                break
            ftype = random.choices(types, weights=weights, k=1)[0]
            pos   = random_pos(occ)
            occ.add(pos)
            self.foods.append({"pos": pos, "type": ftype, "age": 0,
                               "ttl": None if ftype == FOOD_NORMAL
                                      else random.randint(180, 350)})

    # ── Wall generation ──────────────────────────────────────────────────────
    @staticmethod
    def _free_cells(obstacles):
        return {(x, y) for x in range(COLS) for y in range(ROWS)} - obstacles

    @staticmethod
    def _is_connected(free: set) -> bool:
        if not free:
            return True
        start   = next(iter(free))
        visited = {start}
        q       = deque([start])
        while q:
            x, y = q.popleft()
            for dx, dy in ((0,1),(0,-1),(1,0),(-1,0)):
                nb = ((x+dx)%COLS, (y+dy)%ROWS)
                if nb in free and nb not in visited:
                    visited.add(nb)
                    q.append(nb)
        return len(visited) == len(free)

    def _generate_walls(self, safe: set, target=50):
        candidates = [(x, y) for x in range(COLS) for y in range(ROWS)
                      if (x, y) not in safe]
        random.shuffle(candidates)
        walls: set = set()
        for pos in candidates:
            if len(walls) >= target:
                break
            walls.add(pos)
            if not self._is_connected(self._free_cells(walls)):
                walls.remove(pos)
        self.obstacles = walls

    def _add_wall_safe(self, pos):
        all_b = self._all_bodies()
        if pos in self.obstacles or pos in all_b:
            return
        self.obstacles.add(pos)
        if not self._is_connected(self._free_cells(self.obstacles)):
            self.obstacles.remove(pos)

    # ── Pathfinding ──────────────────────────────────────────────────────────
    @staticmethod
    def _torus_dist(pos, targets: set) -> int:
        x, y = pos
        best = 10**9
        for tx, ty in targets:
            dx = abs(tx - x);  dy = abs(ty - y)
            best = min(best, min(dx, COLS-dx) + min(dy, ROWS-dy))
        return best

    def _astar_path(self, start, targets: set, blocked: set):
        if start in targets:
            return []
        h0   = self._torus_dist(start, targets)
        heap = [(h0, 0, start)]
        came_from: dict = {start: (None, None)}
        g_score: dict   = {start: 0}
        while heap:
            _, g, node = heapq.heappop(heap)
            if g > g_score.get(node, 10**9):
                continue
            x, y = node
            for d in (UP, DOWN, LEFT, RIGHT):
                nb = ((x+d[0])%COLS, (y+d[1])%ROWS)
                if nb in blocked:
                    continue
                ng = g + 1
                if ng < g_score.get(nb, 10**9):
                    g_score[nb]  = ng
                    came_from[nb] = (node, d)
                    if nb in targets:
                        path = []
                        cur  = nb
                        while came_from[cur][0] is not None:
                            parent, direction = came_from[cur]
                            path.append(direction)
                            cur = parent
                        path.reverse()
                        return path
                    heapq.heappush(heap, (ng + self._torus_dist(nb, targets), ng, nb))
        return None

    def _flood_count(self, start, blocked: set) -> int:
        if start in blocked:
            return 0
        visited = {start}
        stack   = [start]
        while stack:
            x, y = stack.pop()
            for dx, dy in ((0,1),(0,-1),(1,0),(-1,0)):
                nb = ((x+dx)%COLS, (y+dy)%ROWS)
                if nb not in blocked and nb not in visited:
                    visited.add(nb)
                    stack.append(nb)
        return len(visited)

    # ── Autopilot (per snake) ────────────────────────────────────────────────
    def _autopilot_for(self, snake: SnakeObj):
        body         = snake.body
        head         = body[0]
        other_bodies = self._all_bodies(exclude_snake=snake)
        blocked      = set(body) | self.obstacles | other_bodies
        food_targets = {f["pos"] for f in self.foods}
        cur_opp      = OPPOSITE.get(snake.direction)

        # 1. A* to food + safety check
        path = self._astar_path(head, food_targets, blocked)
        if path:
            next_dir = path[0]
            hx, hy   = head
            new_head = ((hx + next_dir[0]) % COLS, (hy + next_dir[1]) % ROWS)
            sim_body    = [new_head] + list(body)
            tail        = sim_body[-1]
            sim_blocked = (set(sim_body) | self.obstacles | other_bodies) - {new_head, tail}
            reachable   = self._flood_count(new_head, sim_blocked)
            if reachable >= len(sim_body) - 1:
                snake.next_dir = next_dir
                return

        # 2. Chase own tail
        tail      = body[-1]
        tail_path = self._astar_path(head, {tail}, blocked - {tail})
        if tail_path:
            snake.next_dir = tail_path[0]
            return

        # 3. Most open neighbour
        hx, hy   = head
        best_dir = snake.direction
        best_cnt = -1
        tail_set = {body[-1]}
        for d in (snake.direction, UP, DOWN, LEFT, RIGHT):
            if d == cur_opp:
                continue
            nb = ((hx + d[0]) % COLS, (hy + d[1]) % ROWS)
            if nb in blocked:
                continue
            cnt = self._flood_count(nb, blocked - tail_set)
            if cnt > best_cnt:
                best_cnt = cnt
                best_dir = d
        snake.next_dir = best_dir

    # ── Main loop ────────────────────────────────────────────────────────────
    def run(self):
        while True:
            clock.tick(60)
            self._handle_events()
            self._update()
            self._draw()
            pygame.display.flip()

    # ── Events ───────────────────────────────────────────────────────────────
    def _handle_events(self):
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                save_high_score(self.high_score)
                pygame.quit()
                sys.exit()

            if e.type != pygame.KEYDOWN:
                continue

            if self.state == "menu":
                self._handle_menu_key(e.key)

            elif self.state == "playing":
                p1 = self.snakes[0]
                if e.key == pygame.K_b:
                    p1.autopilot      = not p1.autopilot
                    p1.waiting_start  = False
                elif not p1.autopilot:
                    prev = p1.next_dir
                    self._handle_dir(p1, e.key)
                    if p1.next_dir != prev:
                        p1.waiting_start = False
                if e.key == pygame.K_ESCAPE:
                    self.state = "paused"

            elif self.state == "paused":
                if e.key in (pygame.K_ESCAPE, pygame.K_SPACE):
                    self.state = "playing"

            elif self.state == "gameover":
                if e.key == pygame.K_SPACE:
                    self._init_game(len(self.snakes), self.game_mode)
                    self.state = "playing"
                if e.key == pygame.K_ESCAPE:
                    self.state = "menu"

    def _handle_menu_key(self, key):
        if key == pygame.K_UP:
            self.menu_players = min(6, self.menu_players + 1)
        elif key == pygame.K_DOWN:
            self.menu_players = max(1, self.menu_players - 1)
        elif key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.menu_mode = MODE_LAST if self.menu_mode == MODE_RESPAWN else MODE_RESPAWN
        elif key == pygame.K_SPACE:
            self._init_game(self.menu_players, self.menu_mode)
            self.state = "playing"

    def _handle_dir(self, snake: SnakeObj, key):
        mapping = {
            pygame.K_UP:    UP,    pygame.K_w: UP,
            pygame.K_DOWN:  DOWN,  pygame.K_s: DOWN,
            pygame.K_LEFT:  LEFT,  pygame.K_a: LEFT,
            pygame.K_RIGHT: RIGHT, pygame.K_d: RIGHT,
        }
        d = mapping.get(key)
        if d and d != OPPOSITE.get(snake.direction):
            snake.next_dir = d

    # ── Update ───────────────────────────────────────────────────────────────
    def _update(self):
        # Animate particles in all states
        self.particles = [p for p in self.particles
                          if p.life > 0 and (p.update() or True)]

        if self.state != "playing":
            return

        # Food TTL
        expired = [f for f in self.foods if f["ttl"] and f["age"] >= f["ttl"]]
        for f in expired:
            self.foods.remove(f)
        if len(self.foods) < max(2, len(self.snakes)):
            self._spawn_food()

        # Level from max score
        max_score  = max((s.score for s in self.snakes), default=0)
        self.level = max(1, max_score // 100 + 1)

        # Respawn timers
        for s in self.snakes:
            if not s.alive and s.respawn_timer > 0:
                s.respawn_timer -= 1
                if s.respawn_timer == 0:
                    self._respawn(s)

        # Move each snake
        for s in self.snakes:
            if not s.alive:
                continue
            if not s.should_move(self.level):
                continue

            # Tick food ages for this global tick (do once per snake 0)
            if s.idx == 0:
                for f in self.foods:
                    f["age"] += 1

            # Effect countdown
            if s.effect:
                kind, left = s.effect
                left -= 1
                s.effect = (kind, left) if left > 0 else None

            # Autopilot or waiting
            if s.autopilot:
                self._autopilot_for(s)
                s.waiting_start = False
            if s.waiting_start:
                continue

            # Move
            s.direction = s.next_dir
            hx, hy = s.body[0]
            dx, dy = s.direction
            nx, ny = (hx + dx) % COLS, (hy + dy) % ROWS

            # Collision: wall or any snake body
            all_b = self._all_bodies(exclude_snake=s)
            if (nx, ny) in self.obstacles or (nx, ny) in set(s.body) or (nx, ny) in all_b:
                self._kill_snake(s)
                continue

            s.body.insert(0, (nx, ny))

            # Eat food?
            eaten = next((f for f in self.foods if f["pos"] == (nx, ny)), None)
            if eaten:
                self.foods.remove(eaten)
                cfg = FOOD_CFG[eaten["type"]]
                s.score += cfg["pts"]
                if s.score > self.high_score:
                    self.high_score = s.score
                self._burst(nx, ny, C[cfg["glow"]], 18)

                ftype = eaten["type"]
                if ftype == FOOD_FAST:
                    s.effect = ("fast", EFFECT_DUR)
                elif ftype == FOOD_SLOW:
                    s.effect = ("slow", EFFECT_DUR)
                elif ftype == FOOD_SHRINK:
                    cut = min(3, len(s.body) - 2)
                    s.body = s.body[:-cut] if cut else s.body
                elif ftype == FOOD_WALL:
                    occ = self._occupied()
                    for _ in range(random.randint(2, 4)):
                        op = random_pos(occ)
                        self._add_wall_safe(op)
                        occ.add(op)
                self._spawn_food()
            else:
                s.body.pop()

        # Check game-over for MODE_LAST
        if self.game_mode == MODE_LAST:
            if all(not s.alive for s in self.snakes):
                save_high_score(self.high_score)
                self.state = "gameover"

    def _kill_snake(self, snake: SnakeObj):
        for seg in snake.body:
            self._burst(seg[0], seg[1], snake.head_color, 5)
        snake.alive = False
        if self.game_mode == MODE_RESPAWN:
            snake.respawn_timer = RESPAWN_FRAMES

    def _respawn(self, snake: SnakeObj):
        starts = _make_starts()
        cx, cy, d = starts[snake.idx]
        occ = self._occupied()
        # Try original start, else random free spot
        if (cx, cy) not in occ:
            pos = (cx, cy)
        else:
            pos = random_pos(occ)
        snake.body = [(pos[0], pos[1]),
                      ((pos[0] - d[0]) % COLS, (pos[1] - d[1]) % ROWS),
                      ((pos[0] - d[0]*2) % COLS, (pos[1] - d[1]*2) % ROWS)]
        snake.direction    = d
        snake.next_dir     = d
        snake.effect       = None
        snake.alive        = True
        snake.waiting_start = (snake.idx == 0 and not snake.autopilot)
        snake.pframe       = 0

    def _burst(self, gx, gy, color, n=14):
        cx = gx * CELL + CELL // 2
        cy = GAME_TOP + gy * CELL + CELL // 2
        for _ in range(n):
            self.particles.append(Particle(cx, cy, color))

    # ── Draw ─────────────────────────────────────────────────────────────────
    def _draw(self):
        screen.fill(C["bg"])
        if self.state == "menu":
            self._draw_menu()
            return

        self._draw_grid()
        self._draw_obstacles()
        self._draw_foods()
        self._draw_all_snakes()
        for p in self.particles:
            p.draw(screen)
        self._draw_ui()

        p1 = self.snakes[0]
        if p1.waiting_start and p1.alive:
            self._draw_ready_banner()
        elif self.state == "paused":
            self._draw_overlay("PAUSED", "SPACE / ESC  to resume", C["glow_bonus"])
        elif self.state == "gameover":
            self._draw_gameover()

    def _draw_grid(self):
        for x in range(0, WIN_W, CELL):
            pygame.draw.line(screen, C["grid"], (x, GAME_TOP), (x, WIN_H))
        for y in range(GAME_TOP, WIN_H, CELL):
            pygame.draw.line(screen, C["grid"], (0, y), (WIN_W, y))

    def _draw_obstacles(self):
        for ox, oy in self.obstacles:
            r = cell_rect(ox, oy, inset=1)
            pygame.draw.rect(screen, C["obstacle"],    r, border_radius=3)
            pygame.draw.rect(screen, C["obstacle_hi"], r, width=1, border_radius=3)

    def _draw_foods(self):
        t = pygame.time.get_ticks() / 1000
        for f in self.foods:
            fx, fy   = f["pos"]
            ftype    = f["type"]
            cfg      = FOOD_CFG[ftype]
            color    = C[cfg["color"]]
            glow_key = cfg["glow"]
            pulse = 0.85 + 0.15 * math.sin(t * 3 + fx + fy)
            if ftype == FOOD_BONUS:
                pulse = 0.8 + 0.2 * abs(math.sin(t * 5))
            cx = fx * CELL + CELL // 2
            cy = GAME_TOP + fy * CELL + CELL // 2
            r  = int(CELL // 2 * pulse)
            if ftype == FOOD_NORMAL:
                pygame.draw.circle(screen, color, (cx, cy), r)
                pygame.draw.circle(screen, lerp_color(color,(255,255,255),0.4),
                                   (cx-r//3, cy-r//3), max(2, r//3))
            elif ftype == FOOD_BONUS:
                self._draw_star(cx, cy, r, color)
            elif ftype == FOOD_FAST:
                pts = [(cx,cy-r),(cx+r//2,cy),(cx-r//4,cy),
                       (cx,cy+r),(cx-r//2,cy),(cx+r//4,cy)]
                pygame.draw.polygon(screen, color, pts)
            elif ftype == FOOD_SLOW:
                pygame.draw.circle(screen, color, (cx, cy), r, 3)
                pygame.draw.circle(screen, color, (cx, cy), r//3)
            elif ftype == FOOD_SHRINK:
                pts = [(cx,cy-r),(cx+r,cy),(cx,cy+r),(cx-r,cy)]
                pygame.draw.polygon(screen, color, pts)
                pygame.draw.polygon(screen, C["bg"], pts, 3)
                pygame.draw.polygon(screen, color, pts, 1)
            elif ftype == FOOD_WALL:
                pygame.draw.rect(screen, color, (cx-r, cy-r, r*2, r*2), border_radius=2)
                pygame.draw.line(screen, C["bg"], (cx-r,cy),(cx+r,cy), 2)
                pygame.draw.line(screen, C["bg"], (cx,cy-r),(cx,cy+r), 2)
            label = cfg["label"]
            if label:
                ls = F_SMALL.render(label, True, C[glow_key])
                screen.blit(ls, (cx - ls.get_width()//2, cy + r + 2))
            if f["ttl"]:
                ratio = 1 - f["age"] / f["ttl"]
                bar_r = pygame.Rect(fx*CELL+2, GAME_TOP+fy*CELL+CELL-4,
                                    int((CELL-4)*ratio), 3)
                pygame.draw.rect(screen, C[glow_key], bar_r, border_radius=1)

    def _draw_star(self, cx, cy, r, color):
        pts = []
        for i in range(10):
            angle  = math.pi / 5 * i - math.pi / 2
            radius = r if i % 2 == 0 else r * 0.45
            pts.append((cx + radius*math.cos(angle), cy + radius*math.sin(angle)))
        pygame.draw.polygon(screen, color, pts)

    def _draw_all_snakes(self):
        t_now = pygame.time.get_ticks() / 1000
        for snake in self.snakes:
            if not snake.alive:
                continue
            n = len(snake.body)
            for i, (sx, sy) in enumerate(reversed(snake.body)):
                idx = n - 1 - i
                t   = idx / max(1, n - 1)
                seg_color = lerp_color(snake.tail_color, snake.head_color, t)
                shimmer   = 0.08 * math.sin(t_now * 4 - i * 0.5)
                seg_color = lerp_color(seg_color,
                                       (min(255, seg_color[0]+60),
                                        min(255, seg_color[1]+60),
                                        min(255, seg_color[2]+60)),
                                       max(0, shimmer))
                r = cell_rect(sx, sy, inset=1)
                pygame.draw.rect(screen, seg_color, r, border_radius=5)
                hi_r = pygame.Rect(r.x+2, r.y+2, r.w//2, r.h//3)
                pygame.draw.rect(screen, lerp_color(seg_color,(255,255,255),0.35),
                                 hi_r, border_radius=3)

            # Eyes
            hx, hy = snake.body[0]
            hr = cell_rect(hx, hy, inset=0)
            dx, dy = snake.direction
            eye_offsets = {
                RIGHT: [(13,4),(13,13)], LEFT: [(4,4),(4,13)],
                UP:    [(4,4),(13,4)],   DOWN: [(4,13),(13,13)],
            }.get(snake.direction, [(13,4),(13,13)])
            for ox, oy in eye_offsets:
                ex = hr.x + ox;  ey = hr.y + oy
                pygame.draw.circle(screen, C["snake_eye"],   (ex, ey), 3)
                pygame.draw.circle(screen, C["snake_pupil"], (ex+dx, ey+dy), 2)

    # ── UI ───────────────────────────────────────────────────────────────────
    def _draw_ui(self):
        pygame.draw.rect(screen, C["ui_bg"], pygame.Rect(0, 0, WIN_W, UI_H))
        pygame.draw.line(screen, C["ui_line"], (0, UI_H-1), (WIN_W, UI_H-1), 2)

        n = len(self.snakes)

        if n == 1:
            # Original single-player layout
            s = self.snakes[0]
            sc_s = F_BIG.render(f"{s.score:06d}", True, C["white"])
            screen.blit(sc_s, (20, 10))
            screen.blit(F_SMALL.render("SCORE", True, C["dim"]), (20, 50))

            hs_s = F_BIG.render(f"{self.high_score:06d}", True, C["glow_bonus"])
            screen.blit(hs_s, (200, 10))
            screen.blit(F_SMALL.render("BEST", True, C["dim"]), (200, 50))

            lv_s = F_BIG.render(f"LVL {self.level}", True, C["glow_fast"])
            screen.blit(lv_s, (400, 10))
            screen.blit(F_MED.render(f"LEN {len(s.body)}", True, C["dim"]), (400, 48))

            if s.effect:
                kind, left = s.effect
                col  = C["glow_fast"] if kind=="fast" else C["glow_slow"]
                text = "+ TURBO" if kind=="fast" else "- SLOW"
                screen.blit(F_MED.render(text, True, col), (580, 10))
                pygame.draw.rect(screen, C["ui_line"], pygame.Rect(580,40,160,8), border_radius=4)
                pygame.draw.rect(screen, col, pygame.Rect(580,40,int(160*left/EFFECT_DUR),8), border_radius=4)

            spd = (min(MAX_FPS, BASE_FPS+(self.level-1)*1.2) - MIN_FPS) / (MAX_FPS - MIN_FPS)
            pygame.draw.rect(screen, C["ui_line"], pygame.Rect(580,72,160,8), border_radius=4)
            pygame.draw.rect(screen, s.head_color, pygame.Rect(580,72,int(160*spd),8), border_radius=4)
            screen.blit(F_SMALL.render("SPEED", True, C["dim"]), (580, 56))

            if s.autopilot:
                badge_r = pygame.Rect(WIN_W//2-70, 8, 140, 30)
                pygame.draw.rect(screen, C["autopilot_bg"], badge_r, border_radius=6)
                pygame.draw.rect(screen, C["autopilot"],    badge_r, width=1, border_radius=6)
                ap_s = F_MED.render("[ AUTOPILOT ]", True, C["autopilot"])
                screen.blit(ap_s, (WIN_W//2 - ap_s.get_width()//2, 12))

        else:
            # Multiplayer scoreboard: up to 3 per row
            col_w = WIN_W // min(n, 3)
            for i, s in enumerate(self.snakes):
                row = i // 3
                col = i % 3
                x   = col * col_w + 8
                y   = row * 52 + 6
                # Colour swatch
                pygame.draw.rect(screen, s.head_color, pygame.Rect(x, y+2, 10, 24), border_radius=3)
                label = "P1" if i == 0 else f"B{i+1}"
                lbl_s = F_SMALL.render(label, True, s.head_color)
                screen.blit(lbl_s, (x + 14, y))
                # Score
                sc_col = C["dim"] if not s.alive else C["white"]
                sc_s = F_MED.render(f"{s.score:05d}", True, sc_col)
                screen.blit(sc_s, (x + 14, y + 16))
                # Dead / respawning badge
                if not s.alive and s.respawn_timer > 0:
                    pct = s.respawn_timer / RESPAWN_FRAMES
                    bar = pygame.Rect(x + 14, y + 38, int(60 * pct), 4)
                    pygame.draw.rect(screen, C["glow_normal"], bar, border_radius=2)
                elif not s.alive:
                    dead_s = F_SMALL.render("DEAD", True, C["glow_normal"])
                    screen.blit(dead_s, (x + 14, y + 38))
                # Autopilot tag for P1
                if i == 0 and s.autopilot:
                    ap_s = F_SMALL.render("[AP]", True, C["autopilot"])
                    screen.blit(ap_s, (x + 14 + sc_s.get_width() + 4, y + 16))

            # Level
            lv_x = WIN_W - 90
            screen.blit(F_MED.render(f"LVL {self.level}", True, C["glow_fast"]), (lv_x, 8))

        # Mode badge (bottom right)
        mode_text = "RESPAWN" if self.game_mode == MODE_RESPAWN else "LAST ALIVE"
        mode_col  = C["glow_shrink"] if self.game_mode == MODE_RESPAWN else C["glow_normal"]
        ms = F_SMALL.render(mode_text, True, mode_col)
        screen.blit(ms, (WIN_W - ms.get_width() - 4, UI_H - 20))

        # Hint
        hint = F_SMALL.render("WASD/Arrows move  |  B autopilot  |  ESC pause", True, C["dim"])
        screen.blit(hint, (WIN_W//2 - hint.get_width()//2, UI_H - 20))

    # ── Overlays ─────────────────────────────────────────────────────────────
    def _draw_ready_banner(self):
        t     = pygame.time.get_ticks() / 1000
        alpha = int(180 + 70 * math.sin(t * 3))
        s = F_MED.render("Press a direction key to start", True,
                         (alpha, alpha, min(255, alpha+30)))
        screen.blit(s, (WIN_W//2 - s.get_width()//2,
                        GAME_TOP + ROWS*CELL//2 - s.get_height()//2))

    def _draw_overlay(self, title, subtitle, color):
        ov = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 160))
        screen.blit(ov, (0, 0))
        t_surf = F_HUGE.render(title, True, color)
        gw = glow_surf(80, color[:3], alpha=70)
        tx = WIN_W//2 - t_surf.get_width()//2
        ty = WIN_H//2 - 80
        screen.blit(gw, (WIN_W//2-80, ty-20), special_flags=pygame.BLEND_ADD)
        screen.blit(t_surf, (tx, ty))
        for i, line in enumerate(subtitle.split("\n")):
            s = F_MED.render(line, True, C["white"])
            screen.blit(s, (WIN_W//2 - s.get_width()//2, WIN_H//2 + 20 + i*32))

    def _draw_gameover(self):
        ov = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 170))
        screen.blit(ov, (0, 0))

        title = F_HUGE.render("GAME OVER", True, C["glow_normal"])
        gw    = glow_surf(80, C["glow_normal"], alpha=70)
        screen.blit(gw, (WIN_W//2-80, WIN_H//2-130), special_flags=pygame.BLEND_ADD)
        screen.blit(title, (WIN_W//2 - title.get_width()//2, WIN_H//2 - 110))

        # Rankings
        ranked = sorted(self.snakes, key=lambda s: s.score, reverse=True)
        for i, s in enumerate(ranked):
            label = "P1" if s.idx == 0 else f"Bot {s.idx+1}"
            text  = f"#{i+1}  {label}  {s.score:05d} pts"
            col   = C["glow_bonus"] if i == 0 else C["white"]
            rs    = F_MED.render(text, True, col)
            # Small colour dot
            pygame.draw.circle(screen, s.head_color,
                               (WIN_W//2 - rs.get_width()//2 - 14,
                                WIN_H//2 + i*30 - 10), 6)
            screen.blit(rs, (WIN_W//2 - rs.get_width()//2, WIN_H//2 - 10 + i*30))

        hint = F_MED.render("SPACE restart  |  ESC menu", True, C["dim"])
        screen.blit(hint, (WIN_W//2 - hint.get_width()//2, WIN_H - 60))

    # ── Menu ─────────────────────────────────────────────────────────────────
    def _draw_menu(self):
        t = pygame.time.get_ticks() / 1000
        self._draw_grid()

        # Decorative snake
        sx = int(WIN_W//2 + math.sin(t*1.2)*200)
        sy = int(WIN_H//2 + math.cos(t*0.8)*80)
        for i in range(12):
            angle = t*1.2 - i*0.3
            bx = int(sx + math.sin(angle)*30) - CELL//2
            by = int(sy + math.cos(angle*1.5)*15) - CELL//2
            col = lerp_color(SNAKE_PALETTES[0][1], SNAKE_PALETTES[0][0], i/12)
            pygame.draw.rect(screen, col, pygame.Rect(bx, by, CELL-2, CELL-2), border_radius=4)

        # Title
        pulse  = 0.9 + 0.1*math.sin(t*2)
        raw    = F_HUGE.render("SNAKE", True, SNAKE_PALETTES[0][0])
        w, h   = raw.get_size()
        scaled = pygame.transform.scale(raw, (int(w*pulse), int(h*pulse)))
        screen.blit(scaled, (WIN_W//2 - scaled.get_width()//2, 60))

        sub = F_BIG.render("Ultra Edition", True, C["glow_bonus"])
        screen.blit(sub, (WIN_W//2 - sub.get_width()//2, 150))

        # ── Player count selector ─────────────────────────────────────────
        py = 230
        lbl = F_MED.render("PLAYERS:", True, C["dim"])
        screen.blit(lbl, (WIN_W//2 - 160, py))
        for i in range(1, 7):
            box_x = WIN_W//2 - 80 + (i-1)*44
            color = SNAKE_PALETTES[i-1][0]
            if i == self.menu_players:
                pygame.draw.rect(screen, color, pygame.Rect(box_x, py, 36, 36), border_radius=6)
                num = F_MED.render(str(i), True, C["bg"])
            else:
                pygame.draw.rect(screen, C["ui_line"], pygame.Rect(box_x, py, 36, 36), border_radius=6)
                pygame.draw.rect(screen, color, pygame.Rect(box_x, py, 36, 36), width=2, border_radius=6)
                num = F_MED.render(str(i), True, color)
            screen.blit(num, (box_x + 18 - num.get_width()//2, py + 7))
        screen.blit(F_SMALL.render("UP/DOWN to change", True, C["dim"]), (WIN_W//2 - 160, py+42))

        # ── Mode selector ─────────────────────────────────────────────────
        my = 320
        screen.blit(F_MED.render("MODE:", True, C["dim"]), (WIN_W//2 - 160, my))
        modes = [("RESPAWN", MODE_RESPAWN, C["glow_shrink"]),
                 ("LAST ALIVE", MODE_LAST, C["glow_normal"])]
        for i, (name, mode, col) in enumerate(modes):
            bx = WIN_W//2 - 80 + i*150
            if self.menu_mode == mode:
                pygame.draw.rect(screen, col, pygame.Rect(bx, my, 130, 34), border_radius=6)
                ms = F_MED.render(name, True, C["bg"])
            else:
                pygame.draw.rect(screen, C["ui_line"], pygame.Rect(bx, my, 130, 34), border_radius=6)
                pygame.draw.rect(screen, col, pygame.Rect(bx, my, 130, 34), width=2, border_radius=6)
                ms = F_MED.render(name, True, col)
            screen.blit(ms, (bx + 65 - ms.get_width()//2, my + 6))
        screen.blit(F_SMALL.render("LEFT/RIGHT to change", True, C["dim"]), (WIN_W//2 - 160, my+40))

        # Description of mode
        desc = ("Dead snakes respawn after 1s" if self.menu_mode == MODE_RESPAWN
                else "Last snake alive wins!")
        ds = F_SMALL.render(desc, True, C["dim"])
        screen.blit(ds, (WIN_W//2 - ds.get_width()//2, my+64))

        # ── Start ─────────────────────────────────────────────────────────
        sp_t = 0.7 + 0.3*abs(math.sin(t*2))
        sp_col = tuple(int(c*sp_t) for c in C["white"])
        sp_s = F_BIG.render("SPACE  ->  START", True, sp_col)
        screen.blit(sp_s, (WIN_W//2 - sp_s.get_width()//2, 430))

        # ── Controls ──────────────────────────────────────────────────────
        lines = [
            ("WASD / Arrows  ->  Move (P1)",  C["dim"]),
            ("B  ->  Toggle Autopilot (P1)",  C["autopilot"]),
            ("ESC  ->  Pause",                C["dim"]),
        ]
        for i, (text, col) in enumerate(lines):
            s = F_SMALL.render(text, True, col)
            screen.blit(s, (WIN_W//2 - s.get_width()//2, 490 + i*24))

        # ── Food legend ───────────────────────────────────────────────────
        items = [("o",C["food_normal"],"+10 Normal"), ("*",C["food_bonus"],"+50 Bonus"),
                 ("+",C["food_fast"], "+15 Fast"),    ("-",C["food_slow"], "+15 Slow"),
                 ("x",C["food_shrink"],"+30 Cut"),    ("#",C["food_wall"], "+25 Wall")]
        col_w  = 230
        start_x = WIN_W//2 - col_w
        for idx, (sym, col, desc) in enumerate(items):
            xs = start_x + (idx%2)*col_w
            ys = 586 + (idx//2)*22
            screen.blit(F_SMALL.render(sym,  True, col),      (xs, ys))
            screen.blit(F_SMALL.render(desc, True, C["dim"]), (xs+18, ys))

        if self.high_score:
            hs = F_MED.render(f"Best: {self.high_score}", True, C["glow_bonus"])
            screen.blit(hs, (WIN_W//2 - hs.get_width()//2, WIN_H - 30))


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    Game().run()
