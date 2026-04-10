# -*- coding: utf-8 -*-
import os

# ── Window & Grid ────────────────────────────────────────────────────────────
WIN_W, WIN_H = 800, 700
CELL  = 20
COLS  = WIN_W // CELL
UI_H  = 120
ROWS  = (WIN_H - UI_H) // CELL
GAME_TOP = UI_H

HIGH_SCORE_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "highscore.json")

# ── Directions ───────────────────────────────────────────────────────────────
UP    = ( 0, -1)
DOWN  = ( 0,  1)
LEFT  = (-1,  0)
RIGHT = ( 1,  0)
OPPOSITE = {UP: DOWN, DOWN: UP, LEFT: RIGHT, RIGHT: LEFT}

# ── Colours ──────────────────────────────────────────────────────────────────
C = {
    "bg":           (10,  10,  20),
    "grid":         (18,  18,  32),
    "ui_bg":        (14,  14,  28),
    "ui_line":      (40,  40,  70),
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
MODE_RESPAWN   = 0   # dead snakes respawn after 1 s
MODE_LAST      = 1   # game ends when all snakes are dead
RESPAWN_FRAMES = 60  # 1 second at 60 fps

# ── Per-snake colour palettes (head_color, tail_color) ───────────────────────
SNAKE_PALETTES = [
    ((60,  220, 120), (20,  90,  50)),   # 1 Green  (player)
    ((50,  200, 255), (15,  80, 120)),   # 2 Cyan
    ((255, 110,  50), (120, 40,  15)),   # 3 Orange
    ((200,  70, 255), (80,  20, 120)),   # 4 Purple
    ((255, 220,  30), (120, 100, 10)),   # 5 Yellow
    ((200, 200, 220), (80,  80, 100)),   # 6 Silver
]

# ── Starting positions (cx, cy, direction) ───────────────────────────────────
def make_starts():
    return [
        (COLS // 2,     ROWS // 2,     RIGHT),
        (COLS // 4,     ROWS // 4,     RIGHT),
        (3*COLS // 4,   ROWS // 4,     LEFT),
        (COLS // 4,     3*ROWS // 4,   RIGHT),
        (3*COLS // 4,   3*ROWS // 4,   LEFT),
        (COLS // 2,     ROWS // 8,     DOWN),
    ]
