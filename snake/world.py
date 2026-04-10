# -*- coding: utf-8 -*-
"""Wall generation and connectivity checks for the game grid."""
import random
from collections import deque

from .constants import COLS, ROWS


# ── Connectivity helpers ──────────────────────────────────────────────────────
def free_cells(obstacles: set) -> set:
    return {(x, y) for x in range(COLS) for y in range(ROWS)} - obstacles


def is_connected(free: set) -> bool:
    """Return True if all free cells form a single connected component
    on a toroidal grid."""
    if not free:
        return True
    start   = next(iter(free))
    visited = {start}
    q       = deque([start])
    while q:
        x, y = q.popleft()
        for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            nb = ((x + dx) % COLS, (y + dy) % ROWS)
            if nb in free and nb not in visited:
                visited.add(nb)
                q.append(nb)
    return len(visited) == len(free)


# ── Wall generation ───────────────────────────────────────────────────────────
def generate_walls(safe: set, target: int = 50) -> set:
    """Place up to *target* wall cells outside *safe*, keeping the grid connected.

    Returns the resulting obstacle set.
    """
    candidates = [(x, y) for x in range(COLS) for y in range(ROWS)
                  if (x, y) not in safe]
    random.shuffle(candidates)
    walls: set = set()
    for pos in candidates:
        if len(walls) >= target:
            break
        walls.add(pos)
        if not is_connected(free_cells(walls)):
            walls.remove(pos)
    return walls


def add_wall_safe(pos, obstacles: set, all_bodies: set) -> None:
    """Try to add *pos* to *obstacles* in-place; roll back if it disconnects the grid."""
    if pos in obstacles or pos in all_bodies:
        return
    obstacles.add(pos)
    if not is_connected(free_cells(obstacles)):
        obstacles.remove(pos)
