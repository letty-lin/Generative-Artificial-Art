"""A sparse, shifting character rendition of Sunset Crossing.

Run with Space to pause, R to replay, S to capture, and Esc to quit.
Test: python sunset_bridge_sparse.py --shot 17 sunset-sparse.png
"""
import heapq
import math
import string

import numpy as np
import pygame

import sunset_bridge as bridge

TITLE = "ASCII Sunset Crossing · Sparse"
W, H = bridge.W, bridge.H
ALPHANUMERICS = string.ascii_letters + string.digits
STEPS = (1, 5, 9, 15, 17, 21)
BUDGETS = {
    "bridge": 900,
    "buildings": 320,
    "cars": 440,
    "road": 210,
    "shore": 170,
    "sky": 645,
    "water": 320,
}
STRUCTURAL_CHARS = "/\\|_[]-"


def rotating_glyph(x, y, time):
    """Adjacent cells walk through the alphabet and digits on different clocks."""
    seed = (x * 173 + y * 317 + x * y * 37) % 997
    rate = 5 + seed % 5
    tick = int(time * rate + seed / 997)
    step = STEPS[seed % len(STEPS)]
    return ALPHANUMERICS[(seed + tick * step) % len(ALPHANUMERICS)]


class Renderer(bridge.Renderer):
    def __init__(self):
        super().__init__()
        self.font = pygame.font.SysFont(bridge.MONO, 9)
        self.structure = self.rails.keys() | self.ribs.keys() | self.hangers.keys() | self.poles.keys()
        self.structure.update((x, y) for x, y, _, _ in self.bulbs)
        self.lanes = self.markings.keys()
        self.skyline = bridge.skyline(np.arange(bridge.COLS) / bridge.DETAIL) * bridge.DETAIL
        self.ranking = np.random.default_rng(63).random(bridge.X.shape).tolist()
        self.background_scale = np.where(bridge.Y < bridge.skyline(bridge.X), .51, .33)[..., None]
        self.open_water = {
            (x, y) for y, x in zip(*np.where(bridge.Y > bridge.shoreline(bridge.X) + 1))
            if (x, y) not in self.woods and (x, y) not in self.roadway and (x, y) not in self.structure
        }
        self.flare_sites = [pos for pos in self.water_sites if pos in self.open_water]

    def water_effect(self, time):
        elapsed = time - bridge.SUN_START - .85
        if elapsed <= 0:
            return {}
        interval = .38
        latest = int(elapsed / interval)
        cells = {}
        for index in range(max(0, latest - 4), latest + 1):
            age = (elapsed - index * interval) / (.86 + .13 * (index % 4))
            if not 0 < age < 1:
                continue
            strength = math.sin(math.pi * age)
            if strength < .12:
                continue
            x, y = self.flare_sites[(index * 13) % len(self.flare_sites)]
            white = round(255 * strength)
            cells[x, y] = ("." if strength < .44 else "+" if strength < .83 else "*", (white,) * 3)
            if strength < .54:
                continue
            # Horizontal rays stretch further than the vertical ones on the water.
            radius = round(2 + (2 + index % 3) * strength)
            for dx, dy, char, length in (
                (1, 0, "-", radius), (-1, 0, "-", radius),
                (0, 1, "|", 2), (0, -1, "|", 2),
                (1, 1, chr(92), 1), (-1, -1, chr(92), 1),
                (1, -1, "/", 1), (-1, 1, "/", 1),
            ):
                for step in range(1, length + 1):
                    pos = x + dx * step, y + dy * step
                    if pos not in self.open_water:
                        continue
                    level = round(white * .69 * (1 - step / (length + 1)))
                    if level > 23 and (pos not in cells or level > cells[pos][1][0]):
                        cells[pos] = (char if level > 55 else ".", (level,) * 3)
        return cells

    def choose_cells(self, dense, cars, highlights, time):
        buckets = {name: [] for name in BUDGETS}
        selected = {}
        for pos, glyph in dense.items():
            x, y = pos
            char, ink = glyph
            if char == " " or not (0 <= x < bridge.COLS and 0 <= y < bridge.ROWS):
                continue
            rank = self.ranking[y][x]
            if pos in self.structure:
                name = "bridge"
                score = rank + ink[0] / 180
            elif pos in cars and glyph == cars[pos]:
                name = "cars"
                score = rank + (1 if char in STRUCTURAL_CHARS or char in "*o" else 0)
            elif pos in self.buildings:
                name = "buildings"
                score = rank + (1 if char in "_|o:" else 0)
            elif pos in self.roadway or pos in self.lanes:
                name = "road"
                score = rank + (1 if pos in self.lanes else 0)
            elif pos in self.land:
                name = "shore"
                score = rank + (.62 if abs(y - self.skyline[x]) < 3 else 0)
            elif highlights.get(pos) == glyph:
                selected[pos] = glyph
                continue
            else:
                name = "sky" if y < self.skyline[x] else "water"
                score = rank + .12 * max(ink) / 255
            buckets[name].append((score, pos, glyph))

        for name, bucket in buckets.items():
            for _, pos, (char, ink) in heapq.nlargest(BUDGETS[name], bucket):
                x, y = pos
                fleck = name in ("sky", "water", "road", "shore") and self.ranking[y][x] > .86
                if char.isalnum() or (fleck and char not in STRUCTURAL_CHARS):
                    char = rotating_glyph(x, y, time)
                    pulse = .84 + .16 * math.sin(time * 2.7 + x * .17 + y * .31) ** 2
                    ink = tuple(round(value * pulse) for value in ink)
                selected[pos] = (char, ink)
        return selected

    def frame(self, surface, time):
        dense, backdrop, cars, highlights = self.scene(time)
        cells = self.choose_cells(dense, cars, highlights, time)
        self.paint(surface, cells, backdrop * self.background_scale)


if __name__ == "__main__":
    bridge.main(Renderer, TITLE, "sunset_bridge_sparse", __doc__)
