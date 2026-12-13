"""A sunset over a two-way bridge, seen from a fixed rocky overlook.

The banks take shape, then the deck and arches. The sun lights the sky
from one point on the horizon. Traffic, water, and stars keep moving at dusk.

Keys: Space pause · R replay · S screenshot · Esc quit
Test: python sunset_bridge.py --shot 15 sunset.png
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
RAMP = np.array(list(" .,`:~+=*#%@"))
X, Y = np.meshgrid(np.arange(COLS), np.arange(ROWS))
HORIZON = 52
SUN_X, SUN_Y = 91, 52.0
DECK_START, TRAFFIC_START = 3.0, 7.1
ARCH_START, ARCH_CLOSE, HANGERS_END = 7.1, 9.6, 10.6
SUN_START, DUSK_START, DUSK_HOLD = 10.7, 18.0, 22.0

CAR_COLORS = [(111, 117, 134), (122, 70, 59), (53, 85, 105), (143, 131, 121)]


def smooth(low, high, value):
    part = np.clip((value - low) / (high - low), 0, 1)
    return part * part * (3 - 2 * part)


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
    """Build the terrain, deck material, and road markings as separate layers."""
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
        if height < 1.3:
            scene[x, y] = ("_/^"[rng.integers(3)], (105, 92, 116))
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

    roadway = {}
    for y, x in zip(*np.where(deck)):
        grain = rng.integers(-8, 10)
        dark = 15 if abs(lane[y, x]) < .11 else 0
        roadway[x, y] = (".:;=+o"[rng.integers(6)],
                         (151 + grain - dark, 132 + grain - dark, 129 + grain - dark))
    markings = {}
    depths = np.linspace(0, 1.04, 150)
    for side in (-1.0, 1.0):
        line(markings, list(zip(*road(depths, side))), (183, 144, 120))
        line(markings, list(zip(*road(depths, side * .91))), (136, 115, 104), ".")
    line(markings, list(zip(*road(depths))), (192, 152, 96), ":")
    for lane_edge in (-.49, .49):
        for start in np.arange(.16, 1.04, .055):
            points = zip(*road(np.linspace(start, start + .020, 4), lane_edge))
            line(markings, list(points), (167, 152, 137), "-")
    return scene, roadway, markings


def timed_line(cells, points, starts, color, glyph=None):
    """Assign each segment its own reveal time so a stroke visibly extends."""
    for first, second, start in zip(points, points[1:], starts):
        segment = {}
        line(segment, [first, second], color, glyph)
        for pos, (char, ink) in segment.items():
            cells[pos] = (char, ink, min(start, cells[pos][2]) if pos in cells else start)


def bridge():
    """Two steel ribs follow the deck and occlude the traffic drawn beneath."""
    ribs, hangers = {}, {}
    steel = (126, 74, 74)
    shadow = (63, 38, 51)
    highlight = (170, 97, 83)

    def arch(span, side):
        x, y = road(.18 + .49 * span, side)
        return x, y - 22 * np.sin(np.pi * span) ** .80

    span = np.linspace(0, 1, 83)
    hanger_positions = (.16, .88, .28, .76, .40, .64, .52)
    hanger_starts = np.linspace(ARCH_CLOSE, HANGERS_END - .31, len(hanger_positions))
    for hanger, start in zip(hanger_positions, hanger_starts):
        for side in (-1.05, 1.05):
            top = arch(hanger, side)
            bottom = road(.18 + .49 * hanger, side)
            points = list(zip(np.linspace(top[0], bottom[0], 21), np.linspace(top[1], bottom[1], 21)))
            timed_line(hangers, points, np.linspace(start, start + .31, 20), shadow, "|")
        timed_line(hangers, [arch(hanger, -1.05), arch(hanger, 1.05)], [start], steel)
    for side in (-1.05, 1.05):
        x, y = arch(span, side)
        closure = 1 - np.abs(2 * (span[:-1] + span[1:]) * .5 - 1)
        starts = ARCH_START + (ARCH_CLOSE - ARCH_START) * closure
        timed_line(ribs, list(zip(x, y + 1)), starts, shadow, "#")
        timed_line(ribs, list(zip(x, y)), starts, highlight if side > 0 else steel)
        for depth in (.18, .67):
            x0, y0 = road(depth, side)
            timed_line(ribs, [(x0, y0 - 2), (x0 + side, y0 + 3)], [ARCH_START], steel, "#")
    return ribs, hangers


def road_lights(roadway):
    """Add bulbs along the rails and associate nearby asphalt with each bulb."""
    poles, bulbs, pools = {}, [], []
    road_cells = np.array(list(roadway))
    for index, depth in enumerate(np.linspace(.23, .94, 9)):
        side = (-1, 1)[index % 2]
        foot_x, foot_y = road(depth, 1.02 * side)
        lamp_x = round(foot_x - side * (.5 + depth))
        lamp_y = round(foot_y - 1.2 - 2.5 * depth)
        start = 5.8 + index * .31
        timed_line(poles, [(foot_x, foot_y), (foot_x, lamp_y), (lamp_x, lamp_y)],
                   [start - .15] * 2, (134, 110, 93))
        bulbs.append((lamp_x, lamp_y, start, depth))
        pool_x, pool_y = road(depth, .62 * side)
        distance = ((road_cells[:, 0] - pool_x) / (1.1 + 4 * depth)) ** 2
        distance += ((road_cells[:, 1] - pool_y) / (.8 + 2.1 * depth)) ** 2
        pools.extend((tuple(pos), start, (1 - float(radius)) ** .75)
                     for pos, radius in zip(road_cells[distance < 1], distance[distance < 1]))
    return poles, bulbs, pools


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
    """Light irregular cloud edges as the sunset front reaches each cell."""
    dx = X - SUN_X
    dy = SUN_Y - Y
    altitude = np.clip(dy / HORIZON, 0, 1)
    sweep = np.arctan2(dy + 2, dx)
    drift = time * .12
    cloud = (
        .52 * np.sin(4 * sweep + dy * .32 + 1.6 * np.sin(X * .048 - drift))
        + .29 * np.cos(X * .123 + Y * .26 + 1.1 * np.sin(Y * .18 + drift * .7))
        + .14 * np.sin(X * .254 - Y * .39 - drift * 1.7)
        + .05 * np.cos(X * .67 + Y * .56 + drift)
    )
    body = smooth(-.50, .42, cloud)
    edge = smooth(-.36, -.07, cloud) * (1 - smooth(-.04, .34, cloud))
    distance = np.hypot(dx * .79, dy * 1.52)
    distance += 4 * np.sin(3 * sweep) + 3 * np.cos(dx * .13 - dy * .23)
    distance = np.maximum(distance, 0)
    reach = 5 + 82 * smooth(SUN_START + .35, 17.8, time)
    ignition = smooth(SUN_START, SUN_START + .55, time)
    arrival = ignition * (1 - smooth(reach - 10, reach + 3, distance))
    dusk = smooth(DUSK_START, DUSK_HOLD, time)
    heat = (1 - smooth(3, 37, distance)) * (1 - .48 * dusk)
    ember = 1 - smooth(24, 91, distance)
    base = np.array((54, 42, 85)) + altitude[..., None] * np.array((-10, 5, 21))
    red = np.array((184, 54, 146)) + ember[..., None] * np.array((70, 23, -87))
    glow = red + heat[..., None] * (np.array((255, 221, 145)) - red)
    wisps = .5 + .5 * np.cos(Y * .55 - X * .19 + 1.3 * np.sin(X * .092 + drift))
    lit = arrival * (.32 + .44 * edge + .17 * (1 - body) + .11 * wisps) * (1 - .38 * dusk)
    sky = base + lit[..., None] * (glow - base)
    sky_level = (.03 + .18 * smooth(0, 3, time) * body
                 + arrival * (.19 + .28 * edge + .16 * body + .26 * heat + .09 * wisps) * (1 - .19 * dusk))

    # A compact semicircle grows from the same point that lights the clouds.
    disc = np.hypot(dx, dy * 1.55)
    radius = 1 + 6.9 * smooth(SUN_START, 13.0, time)
    solar = (1 - smooth(radius - 1, radius + .6, disc)) * ignition
    solar *= (1 - .45 * dusk)
    sun_ink = np.array((255, 234, 179)) - dusk * np.array((6, 53, 67))
    sky = sky + solar[..., None] * (sun_ink - sky)
    sky_level = np.maximum(sky_level, solar)

    # The same light reaches the water first below the sun, then spreads.
    water_depth = np.clip((Y - 62) / 36, 0, 1)
    wave = np.sin(Y * 1.44 + X * .13 + time * 1.9) + .59 * np.sin(Y * .7 - X * .29 - time * 1.4)
    glints = smooth(-.1, 1.37, wave)
    reflection = np.exp(-((dx + wave * 2) / (13 + 31 * water_depth)) ** 2)
    wet_distance = np.hypot(dx * .98, (Y - 61) * 1.6)
    reflected_light = reflection * (1 - smooth(reach - 15, reach, wet_distance))
    reflected_light *= ignition * (.19 + .81 * glints) * (1 - .52 * dusk)
    river_base = np.array((54, 41, 69))
    river = river_base + reflected_light[..., None] * (sun_ink - river_base)
    water_level = (.10 + .16 * glints) * smooth(1.1, 3.0, time) + .60 * reflected_light

    above = Y < skyline(X)
    colors = np.where(above[..., None], sky, river)
    intensity = np.where(above, sky_level, water_level)
    glyphs = RAMP[np.clip(np.rint(intensity * (len(RAMP) - 1)).astype(int), 0, len(RAMP) - 1)]
    return colors, glyphs


def light_points():
    rng = np.random.default_rng(49)
    windows = []
    for center, width in ((14, 6), (46, 10), (73, 8), (107, 5)):
        for _ in range(12):
            x = center + rng.integers(-width, width + 1)
            y = round(skyline(x)) + rng.integers(2, 8)
            windows.append((x, y, rng.uniform(1.7, 5.2), rng.uniform(0, math.tau)))
    stars = [(rng.integers(2, COLS - 1), rng.integers(2, 30),
              rng.uniform(16.8, 22.8), rng.uniform(0, math.tau)) for _ in range(31)]
    return windows, stars


def twinkle(points, time, color):
    cells = {}
    for x, y, start, phase in points:
        if time < start:
            continue
        glow = min(1, (time - start) / .65) * (.57 + .43 * math.sin(1.8 * time + phase) ** 2)
        char = "*" if glow > .91 else "." if glow < .69 else "+"
        cells[x, y] = (char, tuple(round(channel * glow) for channel in color))
    return cells


def falling_sparks(time):
    cells = {}
    for start, origin, side, duration in ((17.8, 28, 1, 2.5), (19.7, 100, -1, 2.9), (22.1, 69, 1, 2.6)):
        if time < start:
            continue
        age = ((time - start) % 8.7) / duration
        if age >= 1:
            continue
        x = round(origin + side * (5 * age + 1.2 * math.sin(age * 5)))
        y = round(7 + origin % 12 + 15 * age)
        strength = min(1, age * 7) * (1 - age)
        ink = tuple(round(channel * strength) for channel in (240, 215, 183))
        cells[x, y] = ("*" if age < .4 else "+", ink)
        cells[x - side, y - 1] = (".", tuple(channel // 2 for channel in ink))
    return cells


def reveal(strokes, time):
    """A brief bright leading edge fades into the material behind it."""
    cells = {}
    for (x, y), (char, ink, start) in strokes.items():
        age = time - start
        if age >= 0:
            flash = .40 * max(0, 1 - age / .34)
            color = tuple(round(channel + (232 - channel) * flash) for channel in ink) if flash else ink
            cells[x, y] = (char, color)
    return cells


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
        land, roadway, markings = landscape()
        horizon = skyline(np.arange(COLS))
        self.land = {
            (x, y): (char, ink, .17 + .014 * x + .072 * max(0, y - horizon[x]))
            for (x, y), (char, ink) in land.items()
        }
        self.rocks = {
            (x, y): (char, ink, 1.15 + .014 * max(0, x) + .045 * (ROWS - y)
                     + .19 * math.sin((x // 4) * 1.7 + (y // 3)))
            for (x, y), (char, ink) in foreground().items()
        }
        self.roadway = self.road_reveal(roadway)
        self.markings = self.road_reveal(markings, delay=.29)
        self.ribs, self.hangers = bridge()
        self.poles, self.bulbs, self.pools = road_lights(roadway)
        self.windows, self.stars = light_points()

    @staticmethod
    def road_reveal(cells, delay=0):
        return {
            (x, y): (char, ink, DECK_START + .077 * max(0, y - HORIZON) + delay)
            for (x, y), (char, ink) in cells.items()
        }

    def glyph(self, char, color):
        key = char, color
        if key not in self.glyphs:
            self.glyphs[key] = self.font.render(char, True, color)
        return self.glyphs[key]

    def lit_road(self, time):
        cells = reveal(self.roadway, time)
        cells.update(reveal(self.markings, time))
        for pos, start, falloff in self.pools:
            if pos not in cells or time < start:
                continue
            char, ink = cells[pos]
            light = falloff * min(1, (time - start) / .52) * .85
            gold = (244, 193, 137)
            warm_ink = tuple(round(value + (target - value) * light) for value, target in zip(ink, gold))
            if char in ".,:;" and light >= .28:
                char = "#" if light > .59 else "*" if light > .43 else "+"
            cells[pos] = (char, warm_ink)
        return cells

    def frame(self, surface, time):
        surface.fill(BACKGROUND)
        colors, glyphs = atmosphere(time)
        colors = np.clip(colors, 0, 255).astype(np.uint8).tolist()
        cells = {(x, y): (glyphs[y, x], tuple(colors[y][x]))
                 for y, x in zip(*np.where(glyphs != " "))}
        cells.update(twinkle(self.stars, time, (218, 215, 243)))
        cells.update(falling_sparks(time))
        land = reveal(self.land, time)
        cells.update(land)
        cells.update({pos: glyph for pos, glyph in twinkle(self.windows, time, (243, 181, 109)).items()
                      if pos in land})
        cells.update(self.lit_road(time))

        if time >= TRAFFIC_START:
            drive_time = time - TRAFFIC_START
            fade = min(1, drive_time / 1.25)
            cars = {pos: (char, tuple(round(channel * fade) for channel in ink))
                    for pos, (char, ink) in traffic(drive_time).items() if fade > .10}
            cells.update(cars)
        cells.update(reveal(self.poles, time))
        for x, y, start, depth in self.bulbs:
            if time >= start:
                gain = min(1, .45 + (time - start) * 1.7)
                ink = tuple(round(channel * gain) for channel in (255, 215, 148))
                cells[x, y] = ("*" if depth > .51 else "+", ink)
        cells.update(reveal(self.hangers, time))
        cells.update(reveal(self.ribs, time))
        cells.update(reveal(self.rocks, time))

        surface.blits([
            (self.glyph(char, tuple(channel // 8 * 8 + 3 for channel in ink)), (x * CW, y * CH))
            for (x, y), (char, ink) in cells.items() if 0 <= x < COLS and 0 <= y < ROWS
        ], doreturn=False)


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
