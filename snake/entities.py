# -*- coding: utf-8 -*-
import math
import random
import pygame

from .constants import COLS, ROWS, OPPOSITE, BASE_FPS, MAX_FPS, MIN_FPS


# ── Particle ─────────────────────────────────────────────────────────────────
class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "color", "size")

    def __init__(self, x, y, color):
        angle = random.uniform(0, math.tau)
        speed = random.uniform(1.5, 4.5)
        self.x  = x;      self.y  = y
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.life = self.max_life = random.randint(20, 45)
        self.color = color
        self.size  = random.uniform(2, 5)

    def update(self):
        self.x  += self.vx;  self.y  += self.vy
        self.vx *= 0.92;     self.vy *= 0.92
        self.life -= 1

    def draw(self, surf):
        t     = self.life / self.max_life
        r, g, b = self.color
        alpha = int(255 * t)
        size  = max(1, int(self.size * t))
        s = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
        pygame.draw.circle(s, (r, g, b, alpha), (size, size), size)
        surf.blit(s, (int(self.x) - size, int(self.y) - size))


# ── Snake object ──────────────────────────────────────────────────────────────
class SnakeObj:
    def __init__(self, idx, cx, cy, direction, head_color, tail_color, is_bot):
        d = direction
        self.idx   = idx
        self.body  = [
            ( cx          % COLS,  cy          % ROWS),
            ((cx - d[0])  % COLS, (cy - d[1])  % ROWS),
            ((cx - d[0]*2)% COLS, (cy - d[1]*2)% ROWS),
        ]
        self.direction     = direction
        self.next_dir      = direction
        self.score         = 0
        self.alive         = True
        self.respawn_timer = 0
        self.head_color    = head_color
        self.tail_color    = tail_color
        self.effect        = None          # ("fast"|"slow", frames_left)
        self.autopilot     = is_bot
        self.waiting_start = not is_bot
        self.pframe        = 0            # personal frame counter for move timing

    def move_every(self, level):
        """Frames between moves at the current level / effect."""
        base = max(1, int(60 / min(MAX_FPS, BASE_FPS + (level - 1) * 1.2)))
        if self.effect:
            if self.effect[0] == "fast":
                return max(1, int(base / 1.7))
            if self.effect[0] == "slow":
                return min(30, int(base * 1.7))
        return base

    def should_move(self, level):
        """Advance personal tick. Returns True when it is time to move."""
        self.pframe += 1
        if self.pframe >= self.move_every(level):
            self.pframe = 0
            return True
        return False
