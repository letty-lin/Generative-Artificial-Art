"""A sparse, shifting character rendition of Sunset Crossing.

Run with Space to pause, R to replay, S to capture, and Esc to quit.
Test: python sunset_bridge_sparse.py --shot 17 sunset-sparse.png
"""
import heapq
import math

import numpy as np
import pygame

import sunset_bridge as bridge

TITLE = "ASCII Sunset Crossing · Sparse"
W, H = bridge.W, bridge.H
CELL_STRIDE = 2
CELL_W, CELL_H = bridge.CW * CELL_STRIDE, bridge.CH * CELL_STRIDE
FONT_PX = 15
ROTATING_GLYPHS = "aetxBQ08#&$"
STEPS = (1, 2, 3, 4, 5, 6)
BUDGETS = {
    "bridge": 390,
    "highlights": 65,
    "cars": 180,
    "buildings": 130,
    "road": 70,
    "shore": 45,
    "sun": 68,
    "upper_sky": 43,
    "middle_sky": 67,
    "lower_sky": 130,
    "water": 130,
}
OUTLINE_GLYPHS = {"/": "({", chr(92): ")}", "|": "[{", "_": "[]", "-": "[]",
                  "[": "[{", "]": "]}", "^": "({"}
STAR_GLYPHS = "+*"
SKY_LAYERS = ("upper_sky", "middle_sky", "lower_sky")
SKY_GLYPHS = ("aetx", "B0Q8", "#&$")


def rotating_glyph(x, y, time, choices=ROTATING_GLYPHS):
    """Adjacent cells cycle through the selected symbols on different clocks."""
    seed = (x * 173 + y * 317 + x * y * 37) % 997
    rate = 5 + seed % 5
    tick = int(time * rate + seed / 997)
    step = STEPS[seed % len(STEPS)] if choices == ROTATING_GLYPHS else 1
    return choices[(seed + tick * step) % len(choices)]


class Renderer(bridge.Renderer):
    def __init__(self):
        super().__init__()
        self.font = pygame.font.SysFont(bridge.MONO, FONT_PX)
        self.structure = self.rails.keys() | self.ribs.keys() | self.hangers.keys() | self.poles.keys()
        self.structure.update((x, y) for x, y, _, _ in self.bulbs)
        self.lanes = self.markings.keys()
        self.skyline = bridge.skyline(np.arange(bridge.COLS) / bridge.DETAIL) * bridge.DETAIL
        self.ranking = np.random.default_rng(63).random(bridge.X.shape).tolist()
        self.sky_sites = [(x, y) for x in range(0, bridge.COLS, CELL_STRIDE)
                          for y in range(0, math.ceil(self.skyline[x]), CELL_STRIDE)]
        self.water_area = bridge.Y >= bridge.skyline(bridge.X)
        self.open_water = {
            (x, y) for y, x in zip(*np.where(bridge.Y > bridge.shoreline(bridge.X) + 1))
            if (x, y) not in self.woods and (x, y) not in self.roadway and (x, y) not in self.structure
        }
        self.flare_sites = [pos for pos in self.water_sites if pos in self.open_water]

    def atmosphere_cells(self, colors, glyphs):
        cells = {(x, y): (":", tuple(colors[y][x])) for x, y in self.sky_sites}
        cells.update({(x, y): (glyphs[y, x], tuple(colors[y][x]))
                      for y, x in zip(*np.where(self.water_area & (glyphs != " ")))})
        return cells

    def air_effect(self, time):
        return {(x, y): ("+", (81, 85, 105)) for x, y, start, _ in self.stars if time >= start}

    def bridge_shape(self, time):
        def assembled(strokes):
            return {pos: (char, ink) for pos, (char, ink, start) in strokes.items() if time >= start}

        return assembled(self.hangers), assembled(self.rails) | assembled(self.ribs)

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
            cells[x, y] = ("+" if strength < .83 else "*", (white,) * 3)
            if strength < .54:
                continue
            # Horizontal rays stretch further than the vertical ones on the water.
            radius = round(2 + (2 + index % 3) * strength)
            for dx, dy, length in (
                (1, 0, radius), (-1, 0, radius), (0, 1, 2), (0, -1, 2),
                (1, 1, 1), (-1, -1, 1), (1, -1, 1), (-1, 1, 1),
            ):
                for step in range(1, length + 1):
                    pos = x + dx * step * CELL_STRIDE, y + dy * step * CELL_STRIDE
                    if pos not in self.open_water:
                        continue
                    level = round(white * .69 * (1 - step / (length + 1)))
                    if level > 23 and (pos not in cells or level > cells[pos][1][0]):
                        cells[pos] = ("+", (level,) * 3)
        return cells

    def choose_cells(self, dense, cars, highlights, time):
        # Keep one representative for each larger display cell within a layer.
        buckets = {name: {} for name in BUDGETS}
        sun_x, sun_y = bridge.grid(bridge.SUN_X, bridge.SUN_Y)
        sun_radius = bridge.DETAIL * (2 + 8 * bridge.smooth(bridge.SUN_START, 14, time))
        for pos, glyph in dense.items():
            x, y = pos
            char, ink = glyph
            if char == " " or not (0 <= x < bridge.COLS and 0 <= y < bridge.ROWS):
                continue
            rank = self.ranking[y][x]
            if pos in self.structure:
                name = "bridge"
                score = rank + ink[0] / 180
            elif highlights.get(pos) == glyph:
                name = "highlights"
                score = ink[0] / 255
            elif pos in cars and glyph == cars[pos]:
                name = "cars"
                score = rank + (1 if char in OUTLINE_GLYPHS or char in "*o" else 0)
            elif pos in self.buildings:
                name = "buildings"
                score = rank + (1 if char in "_|o:" else 0)
            elif pos in self.roadway or pos in self.lanes:
                name = "road"
                score = rank + (1 if pos in self.lanes else 0)
            elif pos in self.land:
                name = "shore"
                score = rank + (.62 if abs(y - self.skyline[x]) < 3 else 0)
            elif y < self.skyline[x]:
                distance = math.hypot(x - sun_x, (y - sun_y) * 1.55)
                if time >= bridge.SUN_START and distance < sun_radius:
                    name = "sun"
                    score = rank + 1 - distance / sun_radius
                else:
                    altitude = 1 - y / self.skyline[x]
                    name = SKY_LAYERS[0 if altitude > .56 else 1 if altitude > .27 else 2]
                    score = rank
            else:
                name = "water"
                score = rank + .12 * max(ink) / 255
            tile = x // CELL_STRIDE, y // CELL_STRIDE
            bucket = buckets[name]
            if tile not in bucket or score > bucket[tile][0]:
                bucket[tile] = (score, char, ink)

        selected = {}
        for name, bucket in buckets.items():
            available = ((score, pos, char, ink) for pos, (score, char, ink) in bucket.items()
                         if pos not in selected)
            for _, pos, char, ink in heapq.nlargest(BUDGETS[name], available):
                x, y = pos
                if name in ("bridge", "buildings", "cars", "road") and char in OUTLINE_GLYPHS:
                    char = rotating_glyph(x, y, time, OUTLINE_GLYPHS[char])
                elif name == "highlights" or (name in ("bridge", "cars") and char in STAR_GLYPHS + "o"):
                    char = "*" if char == "*" else "+"
                elif name in SKY_LAYERS or name == "sun":
                    choices = SKY_GLYPHS[1] if name == "sun" else SKY_GLYPHS[(x + 2 * y) % len(SKY_GLYPHS)]
                    char = rotating_glyph(x, y, time, choices)
                else:
                    char = rotating_glyph(x, y, time)
                if name in SKY_LAYERS[:2]:
                    ink = tuple(min(255, round(value * 1.22)) for value in ink)
                selected[pos] = (char, ink)
        return selected

    def paint_glyphs(self, surface, cells):
        surface.fill(bridge.BLACK)
        stamps = []
        for (col, row), (char, ink) in cells.items():
            glyph = self.glyph(char, tuple(channel // 8 * 8 + 3 for channel in ink))
            center = col * CELL_W + CELL_W // 2, row * CELL_H + CELL_H // 2
            stamps.append((glyph, glyph.get_rect(center=center)))
        surface.blits(stamps, doreturn=False)

    def frame(self, surface, time):
        dense, _, cars, highlights = self.scene(time)
        cells = self.choose_cells(dense, cars, highlights, time)
        self.paint_glyphs(surface, cells)


if __name__ == "__main__":
    bridge.main(Renderer, TITLE, "sunset_bridge_sparse", __doc__)
