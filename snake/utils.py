# -*- coding: utf-8 -*-
import json
import math
import random
import pygame

from .constants import (
    CELL, COLS, ROWS, GAME_TOP, HIGH_SCORE_FILE,
)


# ── Colour helpers ───────────────────────────────────────────────────────────
def lerp_color(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def glow_surf(radius, color, alpha=90):
    size = radius * 2
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    for r in range(radius, 0, -1):
        a = int(alpha * (1 - r / radius) ** 1.5)
        pygame.draw.circle(s, (*color, a), (radius, radius), r)
    return s


# ── Grid helpers ─────────────────────────────────────────────────────────────
def cell_rect(x, y, inset=1):
    return pygame.Rect(
        x * CELL + inset,
        GAME_TOP + y * CELL + inset,
        CELL - inset * 2,
        CELL - inset * 2,
    )


def random_pos(exclude=None):
    exclude = exclude or set()
    while True:
        p = (random.randint(0, COLS - 1), random.randint(0, ROWS - 1))
        if p not in exclude:
            return p


# ── Persistence ──────────────────────────────────────────────────────────────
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


# ── Fonts ────────────────────────────────────────────────────────────────────
def _load_font(size, bold=False):
    for name in ["Consolas", "Courier New", "monospace"]:
        try:
            return pygame.font.SysFont(name, size, bold=bold)
        except Exception:
            pass
    return pygame.font.Font(None, size)


F_HUGE  = _load_font(72, bold=True)
F_BIG   = _load_font(36, bold=True)
F_MED   = _load_font(22, bold=True)
F_SMALL = _load_font(16)
