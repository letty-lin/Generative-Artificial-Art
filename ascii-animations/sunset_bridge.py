"""A sunset over a two-way bridge, seen from a fixed rocky overlook.

The sky warms, flares, and settles over 14 seconds. Clouds, ripples, and
traffic run continuously through the reveal and the late-sunset hold.

Keys: Space pause · R replay · S screenshot · Esc quit
Test: python sunset_bridge.py --shot 7 sunset.png
"""
import argparse
import math
import os

import numpy as np
import pygame

TITLE = "ASCII Sunset Crossing"
CW, CH, FONT_PX = 7, 11, 11
COLS, ROWS = 120, 98
W, H = COLS * CW, ROWS * CH
MONO = "consolas,menlo,dejavusansmono,couriernew,monospace"
BACKGROUND = (7, 8, 17)
RAMP = np.array(list(" .,`:-~+=*#%@"))
X, Y = np.meshgrid(np.arange(COLS), np.arange(ROWS))
HORIZON = 52
SUN_X = 91

SKY_TOP = np.array([(25, 50, 128), (22, 42, 118), (16, 28, 83)])
SKY_LOW = np.array([(169, 62, 84), (252, 102, 51), (157, 47, 78)])
CLOUD_BRIGHT = np.array([(192, 53, 103), (255, 64, 47), (180, 47, 86)])
CLOUD_DARK = np.array([(50, 36, 91), (89, 32, 93), (44, 28, 66)])
GOLD = np.array([(255, 174, 71), (255, 223, 126), (238, 133, 64)])
CAR_COLORS = [(111, 117, 134), (122, 70, 59), (53, 85, 105), (143, 131, 121)]


def smooth(low, high, value):
    part = np.clip((value - low) / (high - low), 0, 1)
    return part * part * (3 - 2 * part)


def palette(colors, time):
    warm = smooth(0, 7, time)
    dusk = smooth(8, 14, time)
    return (colors[0] * (1 - warm) + colors[1] * warm) * (1 - dusk) + colors[2] * dusk


def road(depth, lane=0):
    """Return deck coordinates. Lane offsets are fractions of the half-width."""
    center = np.interp(depth, [0, .10, .20, .33, .58, .82, 1.08],
                       [26, 27, 32, 43, 66, 91, 126])
    half_width = .6 + 15.5 * depth ** 1.25
    return center + lane * half_width, HORIZON + 49 * depth ** 1.06


def skyline(x):
    return HORIZON + .4 * np.sin(x * .19) + .8 * np.sin(x * .078 + .6) - .4 * np.cos(x * .41)


def line(cells, points, color, glyph=None):
    """Stamp a connected stroke in character cells."""
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        dx, dy = x1 - x0, y1 - y0
        steps = max(1, math.ceil(2 * max(abs(dx), abs(dy))))
        if abs(dy) < abs(dx) * .35:
            stroke = "_"
        elif abs(dx) < abs(dy) * .45:
            stroke = "|"
        else:
            stroke = chr(92) if dx * dy > 0 else "/"
        for i in range(steps + 1):
            x, y = round(x0 + dx * i / steps), round(y0 + dy * i / steps)
            cells[x, y] = (glyph or stroke, color)


def landscape():
    """Static ridges, shore, roadway, and lane markings."""
    rng = np.random.default_rng(86)
    ridge = skyline(X)
    bank = 61 + 3.5 * np.sin(X * .032 + .4) + 1.2 * np.sin(X * .15)
    water = Y > bank
    land = (Y >= ridge) & ~water
    depth = np.maximum((Y - HORIZON) / 49, 0) ** (1 / 1.06)
    center, _ = road(depth)
    half_width = road(depth, 1)[0] - center
    lane = (X - center) / half_width
    deck = (Y >= HORIZON) & (np.abs(lane) <= 1)
    scene = {}
    for y, x in zip(*np.where(land)):
        height = y - ridge[y, x]
        grain = rng.random()
        color = (49, 33, 44) if height < 2 else (43, 31, 39)
        if grain > .76:
            color = (74, 49, 49)
        if grain > .975 and height > 3:
            scene[x, y] = (".", (146, 98, 72))
        else:
            scene[x, y] = (":~+^#"[rng.integers(5)], color)

    # Reflected trunks are interrupted by water; their crowns break the shore line.
    for x in range(4, COLS, 3):
        y = round(bank[0, x])
        height = rng.integers(1, 5)
        color = (56, 33, 42)
        line(scene, [(x, y + 1), (x, y - height)], color, "|")
        for offset in (-1, 0, 1):
            scene[x + offset, y - height] = ("+" if offset else "*", color)
        if height > 2:
            scene[x, y + 2] = (":", (101, 54, 55))

    for y, x in zip(*np.where(deck)):
        grain = rng.integers(-8, 10)
        dark = 9 if abs(lane[y, x]) < .11 else 0
        scene[x, y] = (".,:~-+"[rng.integers(6)],
                       (83 + grain - dark, 65 + grain - dark, 74 + grain - dark))
    depths = np.linspace(0, 1.04, 150)
    for side in (-1.0, 1.0):
        line(scene, list(zip(*road(depths, side))), (128, 93, 94))
        line(scene, list(zip(*road(depths, side * .91))), (107, 83, 87), ".")
    line(scene, list(zip(*road(depths))), (130, 97, 83), ":")
    for lane_edge in (-.49, .49):
        for start in np.arange(.16, 1.04, .055):
            points = zip(*road(np.linspace(start, start + .020, 4), lane_edge))
            line(scene, list(points), (126, 108, 109), "-")
    return scene, deck


def bridge():
    """Two steel ribs follow the deck and occlude the traffic drawn beneath."""
    cells = {}
    steel = (126, 74, 74)
    shadow = (63, 38, 51)
    highlight = (170, 97, 83)

    def arch(span, side):
        x, y = road(.18 + .49 * span, side)
        return x, y - 22 * np.sin(np.pi * span) ** .80

    span = np.linspace(0, 1, 82)
    for hanger in (.16, .28, .40, .52, .64, .76, .88):
        for side in (-1.05, 1.05):
            top = arch(hanger, side)
            bottom = road(.18 + .49 * hanger, side)
            line(cells, [top, bottom], shadow, "|")
        line(cells, [arch(hanger, -1.05), arch(hanger, 1.05)], steel)
    for side in (-1.05, 1.05):
        x, y = arch(span, side)
        line(cells, list(zip(x, y + 1)), shadow, "#")
        line(cells, list(zip(x, y)), highlight if side > 0 else steel)
        for depth in (.18, .67):
            x0, y0 = road(depth, side)
            line(cells, [(x0, y0 - 2), (x0 + side, y0 + 3)], steel, "#")
    return cells


def foreground():
    """Rock faces and branches frame the road and make the overlook feel high."""
    rng = np.random.default_rng(101)
    cells = {}
    rock_top = np.interp(X, [0, 10, 18, 24, 33, 41, 52, 60, 69, 79, 82],
                         [66, 66, 71, 78, 79, 84, 85, 90, 90, 96, 103])
    rock_top += .65 * np.sin(X * .68)
    for y, x in zip(*np.where(Y >= rock_top)):
        edge = y - rock_top[y, x]
        shelf = .5 + .5 * math.sin(x * .43 + y * 1.1)
        light = .12 + (.73 if edge < 2 else .43) * shelf * rng.uniform(.55, 1)
        light *= np.interp(x, [0, 21, 40, 77], [.37, .45, 1, .64])
        color = tuple(int(dark + light * tint) for dark, tint in zip((24, 26, 35), (123, 100, 97)))
        cells[x, y] = ("_/-:=+%#"[rng.integers(8)], color)

    for root, crown, height in [((13, 82), (13, 65), 13), ((5, 76), (4, 64), 10),
                                ((24, 86), (21, 73), 9), ((119, 91), (114, 78), 8)]:
        line(cells, [root, crown], (59, 40, 46), "|")
        for _ in range(20):
            tip_x = crown[0] + rng.normal(0, height * .46)
            tip_y = crown[1] + rng.uniform(-height * .43, height * .46)
            branch = (root[0] * .33 + crown[0] * .67, root[1] * .33 + crown[1] * .67)
            line(cells, [branch, (tip_x, tip_y)], (55, 37, 43))
            for _ in range(7):
                x = round(tip_x + rng.normal(0, 1.5))
                y = round(tip_y + rng.normal(0, .9))
                brightness = rng.integers(23, 64)
                cells[x, y] = (".:,*+"[rng.integers(5)],
                               (brightness + 19, brightness, brightness - 4))
    return cells


def atmosphere(time):
    """Two moving cloud fields share a color ramp with the river below."""
    altitude = np.clip((HORIZON - Y) / HORIZON, 0, 1)
    distance = X - SUN_X
    # Cloud streaks spread from the low sun, with slower, broader bands aloft.
    fan = np.arctan2(HORIZON + 3 - Y, distance * .61)
    drift = time * .19
    cloud = (
        .55 * np.sin(17 * fan + Y * .22 + .9 * np.sin(X * .051 - drift * .51) + drift * .48)
        + .24 * np.sin(Y * .41 + X * .087 - drift + 2 * np.sin(fan * 4))
        + .13 * np.sin(Y * .79 - X * .16 + drift * 1.5)
        + .08 * np.cos(X * .31 + Y * .91 - drift * .8)
    )
    cloud_cover = smooth(-.53, .54, cloud)
    rim = smooth(-.43, -.08, cloud) * (1 - smooth(-.04, .37, cloud))
    heat = np.exp(-((distance / 81) ** 2 + ((HORIZON - Y) / 32) ** 2))
    spread = .46 + .54 * smooth(0, 7, time)
    heat *= spread
    base = palette(SKY_LOW, time) * (1 - altitude[..., None]) + palette(SKY_TOP, time) * altitude[..., None]
    shadow = palette(CLOUD_DARK, time)
    lit = palette(CLOUD_BRIGHT, time)
    clouds = shadow + (lit - shadow) * (.17 + .72 * heat[..., None])
    blend = .67 * cloud_cover
    sky = base * (1 - blend[..., None]) + clouds * blend[..., None]
    halo = np.exp(-((distance / 29) ** 2 + ((HORIZON - Y - 2) / 8.5) ** 2))
    gold = palette(GOLD, time)
    flare = np.clip(halo * (.48 + rim * .39) + rim * heat * .29, 0, .92)
    sky = sky * (1 - flare[..., None]) + gold * flare[..., None]
    sky_level = .17 + .40 * cloud_cover + .33 * rim * heat + .38 * halo

    # Reflection widens toward the viewer. Wave crests break it into streaks.
    water_depth = np.clip((Y - 60) / 38, 0, 1)
    wave = np.sin(Y * 1.66 + X * .15 + time * 2.2) + .58 * np.sin(Y * .7 - X * .38 - time * 1.3)
    glints = smooth(-.3, 1.35, wave)
    reflection = np.exp(-((distance + wave * 2) / (27 + 27 * water_depth)) ** 2)
    reflection *= (.36 + .52 * glints) * (1 - .44 * water_depth)
    river_base = palette(np.array([(71, 41, 66), (104, 49, 68), (54, 35, 61)]), time)
    water = river_base * (1 - reflection[..., None]) + gold * reflection[..., None]
    above = Y < skyline(X)
    colors = np.where(above[..., None], sky, water)
    intensity = np.where(above, sky_level, .25 + .54 * glints)
    glyphs = RAMP[np.clip(np.rint(intensity * (len(RAMP) - 1)).astype(int), 0, len(RAMP) - 1)]
    ambient = np.where(above, .21 + .13 * heat + .13 * halo, .27 + .12 * reflection)
    return colors, glyphs, colors * ambient[..., None]


def traffic(time):
    """Cars wrap outside the visible road; each lane has a steady flow."""
    cars = []
    for lane_index, lane in enumerate((-.72, -.25, .25, .72)):
        approaching = lane < 0
        speed = (1 if approaching else -1) * (.075 + lane_index * .009)
        for index in range(7):
            offset = (index + .29 * lane_index) / 7
            variation = .018 * math.sin(time * .58 + index * 2.1 + lane_index)
            progress = (offset + time * speed + variation) % 1
            depth = 1.10 * progress ** 1.44
            color = CAR_COLORS[(index + lane_index) % len(CAR_COLORS)]
            cars.append((depth, lane, approaching, color, (index + lane_index) % 4 == 0))

    cells = {}
    for depth, lane, approaching, body, van in sorted(cars):
        x, y = road(depth, lane)
        light = (255, 222, 169) if approaching else (246, 68, 52)
        if depth < .34:
            cells[round(x), round(y)] = ("." if depth < .19 else ":", light)
            continue
        half = max(1, round(2.2 * depth))
        length = .030 + (.025 if van else .013) * depth
        front_x, front_y = map(round, road(depth + length, lane))
        top_x, top_y = map(round, road(depth, lane))
        rear_x, rear_y = map(round, road(depth - length, lane))
        shadow = (38, 33, 46)
        glass = (53, 52, 70)
        line(cells, [(rear_x, rear_y), (front_x, front_y)], body, "#")
        line(cells, [(rear_x - half, rear_y), (rear_x + half, rear_y)], body, "=")
        line(cells, [(top_x - half, top_y), (top_x + half, top_y)], glass, "+" if van else "=")
        line(cells, [(front_x - half, front_y), (front_x + half, front_y)], shadow, "=")
        cells[front_x, front_y] = ("-", body)
        for side in (-1, 1):
            cells[front_x + side * half, front_y] = ("*" if depth > .65 else "+", light)
    return cells


class Renderer:
    def __init__(self):
        pygame.font.init()
        self.font = pygame.font.SysFont(MONO, FONT_PX)
        self.glyphs = {}
        self.land, deck = landscape()
        self.structure = bridge()
        self.rocks = foreground()
        self.static = self.layer(self.land)
        self.overlay = self.layer({**self.structure, **self.rocks})
        terrain = {(x, y): glyph for (x, y), glyph in {**self.land, **self.rocks}.items()
                   if 0 <= x < COLS and 0 <= y < ROWS}
        self.terrain_x, self.terrain_y = np.array(list(terrain)).T
        road_cells = deck[self.terrain_y, self.terrain_x] & np.array(
            [position not in self.rocks for position in terrain]
        )
        shade = np.where(road_cells, .44, .23)
        self.terrain_shade = np.array([color for _, color in terrain.values()]) * shade[:, None]
        self.open_cells = [(x, y) for y in range(ROWS) for x in range(COLS)
                           if (x, y) not in self.land
                           and (x, y) not in self.structure and (x, y) not in self.rocks]

    def glyph(self, char, color):
        key = char, color
        if key not in self.glyphs:
            self.glyphs[key] = self.font.render(char, True, color)
        return self.glyphs[key]

    def stamps(self, cells):
        return [(self.glyph(char, color), (x * CW, y * CH))
                for (x, y), (char, color) in cells.items()
                if 0 <= x < COLS and 0 <= y < ROWS]

    def layer(self, cells):
        surface = pygame.Surface((W, H), pygame.SRCALPHA)
        surface.blits(self.stamps(cells), doreturn=False)
        return surface

    def frame(self, surface, time):
        colors, glyphs, ambient = atmosphere(max(0, time))
        ambient[self.terrain_y, self.terrain_x] = self.terrain_shade
        pixels = np.maximum(ambient, BACKGROUND).astype(np.uint8)
        backdrop = pygame.surfarray.make_surface(pixels.swapaxes(0, 1))
        surface.blit(pygame.transform.smoothscale(backdrop, (W, H)), (0, 0))
        colors = (np.clip(colors, 0, 255).astype(np.uint8) // 16 * 16 + 7).tolist()
        surface.blits([(self.glyph(glyphs[y, x], tuple(colors[y][x])), (x * CW, y * CH))
                       for x, y in self.open_cells], doreturn=False)
        surface.blit(self.static, (0, 0))
        visible_cars = {position: glyph for position, glyph in traffic(time).items()
                        if position not in self.structure and position not in self.rocks}
        surface.blits(self.stamps(visible_cars), doreturn=False)
        surface.blit(self.overlay, (0, 0))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shot", nargs=2, metavar=("SECONDS", "OUTPUT"))
    args = parser.parse_args()
    if args.shot:
        stamp, output = args.shot
        try:
            time = float(stamp)
        except ValueError:
            parser.error("shot time must be a number")
        if not math.isfinite(time) or time < 0:
            parser.error("shot time must be a finite nonnegative number")
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        surface = pygame.Surface((W, H))
        Renderer().frame(surface, time)
        pygame.image.save(surface, output)
        return

    pygame.display.init()
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption(TITLE)
    renderer, clock = Renderer(), pygame.time.Clock()
    time, paused, shots = 0.0, False, 0
    while True:
        elapsed = clock.tick(30) / 1000
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return
            if event.type != pygame.KEYDOWN:
                continue
            if event.key == pygame.K_ESCAPE:
                return
            if event.key == pygame.K_SPACE:
                paused = not paused
            elif event.key == pygame.K_r:
                time, elapsed, paused = 0.0, 0.0, False
            elif event.key == pygame.K_s:
                shots += 1
                pygame.image.save(screen, f"sunset_bridge_{shots}.png")
        if not paused:
            time += elapsed
        renderer.frame(screen, time)
        pygame.display.flip()


if __name__ == "__main__":
    main()
