# -*- coding: utf-8 -*-
"""Pure-Python pathfinding utilities for a toroidal grid."""
import heapq

from .constants import COLS, ROWS, UP, DOWN, LEFT, RIGHT


def torus_dist(pos, targets: set) -> int:
    """Manhattan distance on a toroidal grid from pos to the nearest target."""
    x, y = pos
    best = 10 ** 9
    for tx, ty in targets:
        dx = abs(tx - x);  dy = abs(ty - y)
        best = min(best, min(dx, COLS - dx) + min(dy, ROWS - dy))
    return best


def astar_path(start, targets: set, blocked: set):
    """Return the list of direction steps from *start* to the nearest target.

    Returns an empty list if *start* is already a target, or None if
    no path exists.
    """
    if start in targets:
        return []
    h0   = torus_dist(start, targets)
    heap = [(h0, 0, start)]
    came_from: dict = {start: (None, None)}
    g_score: dict   = {start: 0}

    while heap:
        _, g, node = heapq.heappop(heap)
        if g > g_score.get(node, 10 ** 9):
            continue
        x, y = node
        for d in (UP, DOWN, LEFT, RIGHT):
            nb = ((x + d[0]) % COLS, (y + d[1]) % ROWS)
            if nb in blocked:
                continue
            ng = g + 1
            if ng < g_score.get(nb, 10 ** 9):
                g_score[nb]   = ng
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
                heapq.heappush(heap, (ng + torus_dist(nb, targets), ng, nb))
    return None


def flood_count(start, blocked: set) -> int:
    """Count cells reachable from *start* on a toroidal grid, excluding blocked."""
    if start in blocked:
        return 0
    visited = {start}
    stack   = [start]
    while stack:
        x, y = stack.pop()
        for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            nb = ((x + dx) % COLS, (y + dy) % ROWS)
            if nb not in blocked and nb not in visited:
                visited.add(nb)
                stack.append(nb)
    return len(visited)
