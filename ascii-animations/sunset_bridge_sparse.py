"""A sparse, shifting character rendition of Sunset Crossing.

Run with Space to pause, R to replay, S to capture, and Esc to quit.
Test: python sunset_bridge_sparse.py --shot 17 sunset-sparse.png
"""
import argparse
import math
from dataclasses import dataclass

import numpy as np
import pygame

import sunset_bridge as bridge

TITLE = "ASCII Sunset Crossing · Sparse"
W, H = bridge.W, bridge.H
DEFAULT_POOLS = ("tx", "ae$", "0&#Q", "B8Q#")
OUTLINE_GLYPHS = {"/": "({", chr(92): ")}", "|": "[{", "_": "[]", "-": "[]",
                  "[": "[{", "]": "]}", "^": "({"}
STAR_GLYPHS = "+*"
LAYER_PRIORITY = {name: index for index, name in enumerate(
    ("sky", "water", "shore", "buildings", "road", "cars", "edge", "highlights", "bridge")
)}


@dataclass(frozen=True)
class GlyphStyle:
    font_size: int = 22
    cell_width: int = 15
    cell_height: int = 23
    glyph_pools: tuple[str, ...] = DEFAULT_POOLS
    surface_density: float = .86
    background_opacity: float = 0
    glow_intensity: float = .13

    def __post_init__(self):
        for name in ("font_size", "cell_width", "cell_height"):
            value = getattr(self, name)
            if type(value) is not int or not 1 <= value <= 120:
                raise ValueError(f"{name} must be an integer between 1 and 120")
        for name in ("surface_density", "background_opacity", "glow_intensity"):
            if not 0 <= getattr(self, name) <= 1:
                raise ValueError(f"{name} must be between 0 and 1")
        if len(self.glyph_pools) != 4 or any(
            not pool or any(not 33 <= ord(char) <= 126 for char in pool) for pool in self.glyph_pools
        ):
            raise ValueError("glyph_pools must contain four nonempty printable ASCII pools")


def rotating_glyph(x, y, time, choices):
    """Adjacent cells cycle through the selected symbols on different clocks."""
    seed = (x * 173 + y * 317 + x * y * 37) % 997
    rate = 5 + seed % 5
    tick = int(time * rate + seed / 997)
    return choices[(seed + tick) % len(choices)]


class Renderer(bridge.Renderer):
    def __init__(self, style=GlyphStyle()):
        super().__init__()
        self.style = style
        self.cols = math.ceil(W / style.cell_width)
        self.rows = math.ceil(H / style.cell_height)
        self.font = pygame.font.SysFont(bridge.MONO, style.font_size)
        self.halos = {}
        self.structure = self.rails.keys() | self.ribs.keys() | self.hangers.keys() | self.poles.keys()
        self.structure.update((x, y) for x, y, _, _ in self.bulbs)
        self.lanes = self.markings.keys()
        self.skyline = bridge.skyline(np.arange(bridge.COLS) / bridge.DETAIL) * bridge.DETAIL
        self.ranking = np.random.default_rng(63).random((self.rows, self.cols)).tolist()
        source_x = range(0, bridge.COLS, max(1, style.cell_width // bridge.CW))
        source_y = range(0, bridge.ROWS, max(1, style.cell_height // bridge.CH))
        self.sky_sites = [(x, y) for x in source_x for y in source_y if y < self.skyline[x]]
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
        pitch_x = max(1, round(self.style.cell_width / bridge.CW))
        pitch_y = max(1, round(self.style.cell_height / bridge.CH))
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
                    pos = x + dx * step * pitch_x, y + dy * step * pitch_y
                    if pos not in self.open_water:
                        continue
                    level = round(white * .69 * (1 - step / (length + 1)))
                    if level > 23 and (pos not in cells or level > cells[pos][1][0]):
                        cells[pos] = ("+", (level,) * 3)
        return cells

    def glyph_pool(self, ink):
        red, green, blue = ink
        light = .213 * red + .715 * green + .072 * blue
        index = int(light >= 56) + int(light >= 104) + int(light >= 169)
        return self.style.glyph_pools[index]

    def choose_cells(self, dense, cars, highlights, time):
        # Resample the existing scene in screen space so changing the cell pitch
        # changes the typography without moving any of the source geometry.
        cells = {}
        sun_x, sun_y = bridge.grid(bridge.SUN_X, bridge.SUN_Y)
        sun_radius = bridge.DETAIL * (2 + 8 * bridge.smooth(bridge.SUN_START, 14, time))
        for (x, y), (char, ink) in dense.items():
            if not (0 <= x < bridge.COLS and 0 <= y < bridge.ROWS):
                continue
            pos = x, y
            py = y * bridge.CH + bridge.CH // 2
            px = x * bridge.CW + bridge.CW // 2
            col, row = px // self.style.cell_width, py // self.style.cell_height
            tile = col, row
            if char == " " and (pos not in self.buildings or pos in self.woods):
                continue
            if pos in self.structure:
                name = "bridge"
            elif highlights.get(pos) == (char, ink):
                name = "highlights"
            elif cars.get(pos) == (char, ink):
                name = "cars"
            elif pos in self.buildings:
                name = "edge" if char in "_|" else "buildings"
            elif pos in self.lanes:
                name = "edge"
            elif pos in self.roadway:
                name = "road"
            elif pos in self.land:
                name = "shore"
            elif y < self.skyline[x]:
                name = "sky"
            else:
                name = "water"

            direction = name in ("bridge", "edge", "cars") and char in OUTLINE_GLYPHS
            is_sun = name == "sky" and time >= bridge.SUN_START and math.hypot(
                x - sun_x, (y - sun_y) * 1.55
            ) < sun_radius
            density = self.style.surface_density
            rank = self.ranking[row][col]
            coverage = 1
            if name == "sky":
                altitude = 1 - y / self.skyline[x]
                patch = .5 + .5 * math.cos(col * .25 - row * .37 + 1.4 * math.sin(row * .19 + col * .09))
                coverage = .10 + (1 - altitude) * (.29 + .40 * patch)
                if is_sun:
                    coverage = 1
            elif name == "water":
                coverage = .12 + .32 * (max(ink) / 255)
            elif name == "shore":
                coverage = .35
            if not direction and name not in ("bridge", "highlights", "edge") and rank >= density * coverage:
                continue

            # Favor the edge or the nearest source cell within the display cell.
            proximity = (abs(px % self.style.cell_width - self.style.cell_width / 2) / self.style.cell_width
                         + abs(py % self.style.cell_height - self.style.cell_height / 2) / self.style.cell_height)
            priority = (LAYER_PRIORITY[name], direction, -proximity, max(ink))
            previous = cells.get(tile)
            if previous is None or priority > previous[0]:
                cells[tile] = (priority, name, char, ink)
        result = {}
        for (col, row), (_, name, char, ink) in cells.items():
            if name in ("bridge", "edge", "cars") and char in OUTLINE_GLYPHS:
                char = rotating_glyph(col, row, time, OUTLINE_GLYPHS[char])
            elif name == "highlights" or (name in ("bridge", "cars") and char in STAR_GLYPHS + "o"):
                char = "*" if char == "*" else "+"
            else:
                if name in ("road", "shore"):
                    shade = .71 if name == "road" else .84
                    ink = tuple(round(value * shade) for value in ink)
                char = rotating_glyph(col, row, time, self.glyph_pool(ink))
            result[col, row] = char, ink
        return result

    def glyph_halo(self, char, ink, glyph):
        key = char, ink
        if key not in self.halos:
            pad = max(2, self.style.font_size // 8)
            width, height = glyph.get_width() + 2 * pad, glyph.get_height() + 2 * pad
            padded = pygame.Surface((width, height), pygame.SRCALPHA)
            padded.blit(glyph, (pad, pad))
            small = pygame.transform.smoothscale(padded, (max(1, width // 3), max(1, height // 3)))
            halo = pygame.transform.smoothscale(small, (width, height))
            halo.set_alpha(round(255 * self.style.glow_intensity))
            self.halos[key] = halo
        return self.halos[key]

    def paint_glyphs(self, surface, cells, backdrop):
        surface.fill(bridge.BLACK)
        if self.style.background_opacity:
            pixels = (backdrop * self.style.background_opacity).astype(np.uint8)
            tiny = pygame.surfarray.make_surface(pixels.swapaxes(0, 1))
            surface.blit(pygame.transform.smoothscale(tiny, (W, H)), (0, 0))
        stamps, halos = [], []
        for (col, row), (char, ink) in cells.items():
            color = tuple(channel // 8 * 8 + 3 for channel in ink)
            glyph = self.glyph(char, color)
            center = ((2 * col + 1) * self.style.cell_width // 2,
                      (2 * row + 1) * self.style.cell_height // 2)
            stamps.append((glyph, glyph.get_rect(center=center)))
            if self.style.glow_intensity:
                halo = self.glyph_halo(char, color, glyph)
                halos.append((halo, halo.get_rect(center=center)))
        if halos:
            surface.blits(halos, doreturn=False)
        surface.blits(stamps, doreturn=False)

    def frame(self, surface, time):
        dense, backdrop, cars, highlights = self.scene(time)
        cells = self.choose_cells(dense, cars, highlights, time)
        self.paint_glyphs(surface, cells, backdrop)


def main(argv=None):
    defaults = GlyphStyle()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("--shot", nargs=2, metavar=("SECONDS", "OUTPUT"))
    parser.add_argument("--font-size", type=int, default=defaults.font_size, help="font size in pixels")
    parser.add_argument("--cell-width", type=int, default=defaults.cell_width, help="horizontal cell pitch in pixels")
    parser.add_argument("--cell-height", type=int, default=defaults.cell_height, help="vertical cell pitch in pixels")
    parser.add_argument("--glyph-pools", nargs=4, metavar=("LIGHT", "MID_LIGHT", "MID_HEAVY", "HEAVY"),
                        default=defaults.glyph_pools, help="four ASCII glyph pools in increasing brightness order")
    parser.add_argument("--surface-density", type=float, default=defaults.surface_density,
                        help="interior coverage from 0 to 1")
    parser.add_argument("--background-opacity", type=float, default=defaults.background_opacity,
                        help="amount of ambient background fill from 0 to 1")
    parser.add_argument("--glow-intensity", type=float, default=defaults.glow_intensity,
                        help="opacity of the soft glyph halo from 0 to 1")
    args = parser.parse_args(argv)
    try:
        style = GlyphStyle(args.font_size, args.cell_width, args.cell_height, tuple(args.glyph_pools),
                           args.surface_density, args.background_opacity, args.glow_intensity)
    except ValueError as error:
        parser.error(str(error))
    shot = ["--shot", *args.shot] if args.shot else []
    bridge.main(lambda: Renderer(style), TITLE, "sunset_bridge_sparse", __doc__, argv=shot)


if __name__ == "__main__":
    main()
