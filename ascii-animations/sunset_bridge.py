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
CW, CH, FONT_PX = 5, 8, 8
WORLD_W, WORLD_H = 120, 98
DETAIL = 2
COLS, ROWS = WORLD_W * DETAIL, WORLD_H * DETAIL
W, H = COLS * CW, ROWS * CH
MONO = "consolas,menlo,dejavusansmono,couriernew,monospace"
BACKGROUND = (7, 8, 17)
BLACK = (0, 0, 0)
X, Y = np.meshgrid(np.arange(COLS) / DETAIL, np.arange(ROWS) / DETAIL)
HORIZON = 52
SUN_X, SUN_Y = 91, 52.0
DECK_START, TRAFFIC_START = 3.0, 7.1
ARCH_START, ARCH_CLOSE, HANGERS_END = 7.1, 9.6, 10.6
SUN_START, DUSK_START, DUSK_HOLD = 10.7, 18.0, 22.0

CAR_COLORS = [(108, 126, 150), (153, 76, 61), (50, 109, 127), (156, 140, 114)]


def smooth(low, high, value):
    part = np.clip((value - low) / (high - low), 0, 1)
    return part * part * (3 - 2 * part)


def grid(x, y):
    return round(x * DETAIL), round(y * DETAIL)


def road(depth, lane=0):
    """Return deck coordinates. Lane offsets are fractions of the half-width."""
    center = np.interp(depth, [0, .10, .20, .33, .58, .82, 1.08],
                       [26, 27, 32, 43, 66, 91, 126])
    half_width = .6 + 15.5 * depth ** 1.25
    return center + lane * half_width, HORIZON + 49 * depth ** 1.06


def skyline(x):
    return HORIZON + .4 * np.sin(x * .19) + .8 * np.sin(x * .078 + .6) - .4 * np.cos(x * .41)


def shoreline(x):
    return 61 + 3.5 * np.sin(x * .032 + .4) + 1.2 * np.sin(x * .15)


def line(cells, points, color, glyph=None):
    """Stamp a connected stroke in character cells."""
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        dx, dy = x1 - x0, y1 - y0
        steps = max(1, math.ceil(2 * DETAIL * max(abs(dx), abs(dy))))
        if abs(dy) < abs(dx) * .35:
            stroke = "_"
        elif abs(dx) < abs(dy) * .45:
            stroke = "|"
        else:
            stroke = chr(92) if dx * dy > 0 else "/"
        for i in range(steps + 1):
            x, y = grid(x0 + dx * i / steps, y0 + dy * i / steps)
            cells[x, y] = (glyph or stroke, color)


def landscape():
    """Build the terrain, deck material, and road markings as separate layers."""
    rng = np.random.default_rng(86)
    ridge = skyline(X)
    bank = shoreline(X)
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
    for x in range(4, WORLD_W, 3):
        y = bank[0, x * DETAIL]
        height = rng.integers(1, 5)
        color = (56, 33, 42)
        line(scene, [(x, y + 1), (x, y - height)], color, "|")
        for offset in (-1, -.5, 0, .5, 1):
            scene[grid(x + offset, y - height)] = ("^" if offset else "*", color)
        if height > 2:
            scene[grid(x, y + 2)] = (":", (101, 54, 55))

    roadway = {}
    for y, x in zip(*np.where(deck)):
        grain = rng.integers(-8, 10)
        dark = 15 if abs(lane[y, x]) < .11 else 0
        roadway[x, y] = (".:;=+o"[rng.integers(6)],
                         (151 + grain - dark, 132 + grain - dark, 129 + grain - dark))
    markings, rails = {}, {}
    depths = np.linspace(0, 1.04, 150)
    for side in (-1.0, 1.0):
        x, y = road(depths, side)
        line(rails, list(zip(x, y + .5)), (142, 142, 142))
        line(rails, list(zip(x, y)), (232, 232, 232))
    line(markings, list(zip(*road(depths))), (192, 152, 96), ":")
    for lane_edge in (-.49, .49):
        for start in np.arange(.16, 1.04, .055):
            points = zip(*road(np.linspace(start, start + .020, 4), lane_edge))
            line(markings, list(points), (167, 152, 137), "-")
    return scene, roadway, markings, rails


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
    crossbrace = (147, 147, 147)
    hanger_ink = (125, 125, 125)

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
            timed_line(hangers, points, np.linspace(start, start + .31, 20), hanger_ink, "|")
        timed_line(hangers, [arch(hanger, -1.05), arch(hanger, 1.05)], [start], crossbrace)
    underlay = {}
    for side in (-1.05, 1.05):
        x, y = arch(span, side)
        closure = 1 - np.abs(2 * (span[:-1] + span[1:]) * .5 - 1)
        starts = ARCH_START + (ARCH_CLOSE - ARCH_START) * closure
        timed_line(underlay, list(zip(x, y + .5)), starts, (146, 146, 146))
        white = 237 if side > 0 else 217
        timed_line(ribs, list(zip(x, y)), starts, (white,) * 3)
        for depth in (.18, .67):
            x0, y0 = road(depth, side)
            timed_line(underlay, [(x0, y0 - 2), (x0 + side, y0 + 3)], [ARCH_START], crossbrace, "#")
    return {**underlay, **ribs}, hangers


def road_lights(roadway):
    """Add bulbs along the rails and associate nearby asphalt with each bulb."""
    poles, bulbs, pools = {}, [], []
    road_indices = np.array(list(roadway))
    road_cells = road_indices / DETAIL
    for index, depth in enumerate(np.linspace(.23, .94, 9)):
        side = (-1, 1)[index % 2]
        foot_x, foot_y = road(depth, 1.02 * side)
        lamp_x = foot_x - side * (.5 + depth)
        lamp_y = foot_y - 1.2 - 2.5 * depth
        start = 5.8 + index * .31
        timed_line(poles, [(foot_x, foot_y), (foot_x, lamp_y), (lamp_x, lamp_y)],
                   [start - .15] * 2, (134, 110, 93))
        bulbs.append((*grid(lamp_x, lamp_y), start, depth))
        pool_x, pool_y = road(depth, .62 * side)
        distance = ((road_cells[:, 0] - pool_x) / (1.1 + 4 * depth)) ** 2
        distance += ((road_cells[:, 1] - pool_y) / (.8 + 2.1 * depth)) ** 2
        pools.extend((tuple(pos), start, (1 - float(radius)) ** .75)
                     for pos, radius in zip(road_indices[distance < 1], distance[distance < 1]))
    return poles, bulbs, pools


def foreground():
    """Cut the overlook and foliage out as a solid black silhouette."""
    rng = np.random.default_rng(101)
    rock_top = np.interp(X, [0, 10, 18, 24, 33, 41, 52, 60, 69, 79, 82],
                         [66, 66, 71, 78, 79, 84, 85, 90, 90, 96, 103])
    rock_top += .8 * np.sin(X * .68) + .41 * np.sin(X * 1.91)
    silhouette = {pos: (" ", BLACK) for pos in zip(*np.where((Y >= rock_top).T))}

    trees = (((13, 82), (13, 67), 10), ((5, 76), (4, 64), 8),
             ((24, 86), (21, 74), 8), ((119, 92), (115, 82), 6))
    for root, crown, size in trees:
        for offset in (-.6, -.2, .2, .6):
            line(silhouette, [(root[0] + offset, root[1]), crown], BLACK, " ")
        for _ in range(18):
            tip_x = crown[0] + rng.normal(0, size * .47)
            tip_y = crown[1] + rng.uniform(-size * .54, size * .46)
            branch = (root[0] * .28 + crown[0] * .72, root[1] * .28 + crown[1] * .72)
            line(silhouette, [branch, (tip_x, tip_y)], BLACK, " ")
            rx, ry = rng.uniform(1.4, 3.5), rng.uniform(.8, 2.3)
            oval = ((X - tip_x) / rx) ** 2 + ((Y - tip_y) / ry) ** 2
            fringe = .16 * np.sin(X * 3.7 + Y * 4.1)
            for x, y in zip(*np.where((oval + fringe < 1).T)):
                silhouette[x, y] = (" ", BLACK)
    return silhouette


def glint_sites(land, roadway, foreground_mask):
    """Pick fixed water positions clear of the bridge deck and silhouettes."""
    rng = np.random.default_rng(114)
    sites = []
    for x, y in zip(*np.where(((Y > shoreline(X) + 3) & (X > 62) & (Y < 95)).T)):
        if (x, y) not in land and (x, y) not in roadway and (x, y) not in foreground_mask:
            sites.append((x, y))
    return [sites[index] for index in rng.choice(len(sites), 59, replace=False)]


def water_glints(sites, time):
    """Give each water reflection its own short, offset rise and fall."""
    elapsed = time - (SUN_START + .85)
    if elapsed <= 0:
        return {}
    interval = .34
    latest = int(elapsed / interval)
    cells = {}
    for index in range(max(0, latest - 4), latest + 1):
        age = elapsed - index * interval
        duration = .79 + .14 * (index % 4)
        if not 0 < age < duration:
            continue
        strength = math.sin(math.pi * age / duration)
        if strength < .15:
            continue
        char = "+**+x."[index % 6] if strength > .56 else "."
        white = round(255 * strength)
        cells[sites[index % len(sites)]] = (char, (white,) * 3)
    return cells


# Low-contrast stipple breaks up repeated characters without shifting the light.
TEXTURE = np.random.default_rng(95).random(X.shape)
SKY_GLYPHS = np.array(list("   `.,:;'il!o"))
WATER_GLYPHS = np.array(list(" `.,:_~"))
SKY_STOPS = (0, .09, .27, .49, .72, 1)
SUNSET_COLORS = ((255, 202, 113), (247, 122, 60), (207, 59, 127),
                 (123, 52, 131), (49, 48, 114), (23, 34, 83))


def sky_tint(height):
    return np.stack([np.interp(height, SKY_STOPS, channel)
                     for channel in zip(*SUNSET_COLORS)], axis=-1)


def atmosphere(time):
    """A continuous pool of sunset color behind finely stippled cloud glyphs."""
    dx, dy = X - SUN_X, SUN_Y - Y
    altitude = np.clip(dy / HORIZON, 0, 1)
    drift = time * .13
    # Broad interleaved fields give the clouds soft edges and mixed orientations.
    cloud = (.48 * np.sin(Y * .17 + X * .075 + 1.6 * np.sin(X * .034 - drift))
             + .32 * np.cos(X * .16 - Y * .10 + np.sin(Y * .10 + drift * .5))
             + .15 * np.sin(Y * .36 + X * .23 - drift * 1.24)
             + .05 * np.cos(X * .61 - Y * .43 + drift))
    volume = smooth(-.62, .66, cloud)
    distance = np.hypot(dx * .70, dy * 1.35)
    ignition = smooth(SUN_START, SUN_START + .70, time)
    reach = 1 + 134 * smooth(SUN_START, 17.9, time)
    arrival = ignition * (1 - smooth(reach - 24, reach + 3, distance))
    dusk = smooth(DUSK_START, DUSK_HOLD, time)
    haze = np.exp(-((dx / 30) ** 2 + (dy / 12) ** 2))
    hue_height = np.clip(altitude * .83 + .088 * volume + .12 * (1 - np.exp(-abs(dx) / 40)), 0, 1)
    sunset = sky_tint(hue_height)
    sunset += (np.array((255, 213, 131)) - sunset) * (.64 * haze[..., None])
    sunset *= (.79 + .21 * volume * (1 - .55 * altitude))[..., None]
    blue = np.array((22, 29, 60)) + altitude[..., None] * np.array((-5, 4, 19))
    sunlit = arrival * (1 - .51 * dusk)
    sky = blue + (sunset - blue) * sunlit[..., None]
    early = .27 + .73 * smooth(.6, 3, time)
    sky_bg = sky * ((.32 + .17 * arrival) * early)[..., None]
    sky_ink = sky * (1.02 + .30 * volume)[..., None]
    sky_density = (.15 + .55 * volume) * (.47 + .53 * sunlit) * early
    radius = 1.3 + 6.5 * smooth(SUN_START, 13, time)
    disc = np.hypot(dx, dy * 1.55) / radius
    core = np.exp(-1.1 * disc ** 2)
    center = np.exp(-5.6 * disc ** 2)
    spill = np.exp(-.27 * disc ** 2)
    solar = (.71 * core + .24 * spill) * ignition * (1 - .65 * dusk)
    sun_ink = np.array((255, 239, 190)) - dusk * np.array((3, 52, 84))
    sky_ink += solar[..., None] * (sun_ink - sky_ink)
    sky_bg += solar[..., None] * (sun_ink * (.55 + .10 * center[..., None]) - sky_bg)
    sky_density += .61 * solar
    sky_chars = SKY_GLYPHS[np.minimum(len(SKY_GLYPHS) - 1,
                                     (sky_density * 8 + TEXTURE * 5).astype(int))]

    water_depth = np.clip((Y - 62) / 36, 0, 1)
    wave = (np.sin(Y * (1.62 - .33 * water_depth) + X * .12 + time * 1.9
                   + .83 * np.sin(X * .28 + time * .8))
            + .59 * np.sin(Y * .78 - X * .31 - time * 1.4)
            + .30 * np.sin(Y * 2.26 + X * .71 + time * 1.2))
    glints = smooth(-.1, 1.37, wave)
    reflection = np.exp(-((dx + wave * 2) / (13 + 31 * water_depth)) ** 2)
    wet_distance = np.hypot(dx * .98, (Y - 61) * 1.6)
    reflected_light = reflection * (1 - smooth(reach - 15, reach, wet_distance))
    reflected_light *= ignition * (.17 + .51 * glints) * (1 - .52 * dusk)
    river_base = np.array((64, 48, 84))
    river = river_base + reflected_light[..., None] * (sun_ink - river_base)
    water_level = (.10 + .24 * glints) * smooth(1.1, 3.0, time) + .45 * reflected_light
    water_chars = WATER_GLYPHS[np.minimum(len(WATER_GLYPHS) - 1,
                                          (water_level * 8 + TEXTURE * 2.3).astype(int))]

    above = Y < skyline(X)
    colors = np.where(above[..., None], sky_ink, river)
    glyphs = np.where(above, sky_chars, water_chars)
    river_tint = river * (.16 + .24 * reflected_light[..., None])
    river_tint += (arrival * reflection * (1 - .6 * dusk))[..., None] * np.array((25, 8, 16))
    backdrop = np.where(above[..., None], sky_bg, river_tint)
    return np.clip(colors, 0, 255), glyphs, np.maximum(backdrop, BACKGROUND)


def cityscape():
    """Three groups of individually drawn buildings sit between the far ridges."""
    rng = np.random.default_rng(49)
    buildings, windows = {}, []
    groups = ((5, 21, 3.1), (41, 77, 8.5), (99, 117, 5.2))
    for left, right, tallest in groups:
        x = left
        while x < right:
            width = rng.uniform(1.9, 4.3)
            span = min(x + width, right)
            center = (left + right) * .5
            shape = 1 - .57 * abs(x - center) / ((right - left) * .5)
            height = rng.uniform(.41, 1.05) * tallest * shape
            roof = skyline(x) + 3 - height
            base = skyline(x) + rng.uniform(3.3, 4.7)
            x0, y0 = grid(x, roof)
            x1, y1 = grid(span, base)
            start = 1.4 + x * .012 + rng.uniform(0, .28)
            facade = tuple(int(channel + rng.integers(-6, 7)) for channel in (56, 49, 68))
            for col in range(x0, x1 + 1):
                for row in range(y0, y1 + 1):
                    if row == y0:
                        char, ink = "_", (204, 204, 204)
                    elif col == x0 or col == x1:
                        slope = (row - y0) / max(1, y1 - y0)
                        white = round(194 - 56 * slope)
                        char, ink = "|", (white,) * 3
                    elif (row - y0) % 4 == 1:
                        char, ink = ".", (72, 64, 79)
                    else:
                        char = "|" if (col - x0) % 4 == 0 else " "
                        ink = facade
                    buildings[col, row] = (char, ink, start + (y1 - row) * .035)
                    if (col - x0) % 2 == 1 and (row - y0) % 2 == 0 and row > y0 + 1 and col < x1:
                        if rng.random() > .33:
                            windows.append((col, row, start + .6 + rng.uniform(0, 2.2),
                                            rng.uniform(0, math.tau)))
            if height > 4.1:
                cap = {}
                midpoint = (x + span) * .5
                step = min(.72, height * .12)
                line(cap, [(x + .52, roof), (x + .52, roof - step),
                           (span - .52, roof - step), (span - .52, roof)], (190, 190, 190))
                line(cap, [(midpoint, roof - step), (midpoint, roof - height * .27)], (178, 178, 178), "|")
                for position, (char, ink) in cap.items():
                    buildings[position] = (char, ink, start + .48)
            x = span + rng.uniform(.5, 1.1)
    stars = [(*grid(rng.integers(2, WORLD_W - 1), rng.integers(2, 30)),
              rng.uniform(16.8, 22.8), rng.uniform(0, math.tau)) for _ in range(45)]
    return buildings, windows, stars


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
        x, y = grid(origin + side * (5 * age + 1.2 * math.sin(age * 5)),
                    7 + origin % 12 + 15 * age)
        strength = min(1, age * 7) * (1 - age)
        ink = tuple(round(channel * strength) for channel in (240, 215, 183))
        cells[x, y] = ("*" if age < .4 else "+", ink)
        cells[x - side, y - 1] = (".", tuple(channel // 2 for channel in ink))
    return cells


def reveal(strokes, time, shimmer=False):
    """A brief bright leading edge fades into the material behind it."""
    cells = {}
    for (x, y), (char, ink, start) in strokes.items():
        age = time - start
        if age >= 0:
            flash = .40 * max(0, 1 - age / .34)
            if shimmer:
                phase = ((x + .47 * y) / DETAIL - 22 * time) % 44
                glint = max(0, 1 - abs(phase - 22) / 5) ** 2
                flash = max(flash, .95 * glint)
            peak = 255 if shimmer else 232
            color = tuple(round(channel + (peak - channel) * flash) for channel in ink) if flash else ink
            cells[x, y] = (char, color)
    return cells


def draw_vehicle(cells, depth, lane, approaching, body, van):
    light = (255, 230, 177) if approaching else (255, 77, 60)
    x, y = road(depth, lane)
    if depth < .19:
        cells[grid(x, y)] = (".", light)
        return
    if depth < .31:
        head_x, head_y = grid(x, y)
        for offset in (-1, 1):
            cells[head_x + offset, head_y] = (".", light)
        return

    length = .020 + (.029 if van else .020) * depth
    back_x, back_y = grid(*road(depth - length, lane))
    near_x, near_y = grid(*road(depth + length, lane))
    roof_y = back_y - (1 if van or depth > .57 else 0)
    height = near_y - roof_y
    half = max(2, round((.55 + 1.85 * depth) * DETAIL))
    metal = tuple(min(255, channel + 42) for channel in body)
    trim = tuple(min(255, channel + 74) for channel in body)
    glass = (70, 98, 134) if approaching else (71, 78, 105)
    for index in range(height + 1):
        row = roof_y + index
        part = index / height
        center = round(back_x + (near_x - back_x) * part)
        inset = round(half * (.35 if van else .49)) if index == 0 else 1 if part < .48 else 0
        width = half - inset
        for offset in range(-width, width + 1):
            outside = abs(offset) == width
            if index == 0:
                char, ink = ("/" if offset < 0 else chr(92), trim) if outside else ("_", trim)
            elif index == height:
                if abs(offset) == max(1, width - 1):
                    char, ink = ("o" if depth > .64 else ":", light)
                elif outside:
                    char, ink = ("[" if offset < 0 else "]", trim)
                else:
                    char, ink = ("-" if offset else "=", (106, 101, 109))
            elif part < (.67 if van else .52):
                char, ink = ("|" if outside else ":" if offset % 2 else ".", trim if outside else glass)
            elif outside:
                char, ink = ("[" if offset < 0 else "]", trim)
            else:
                char, ink = (":" if offset % 2 else ".", metal)
            cells[center + offset, row] = (char, ink)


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
        draw_vehicle(cells, depth, lane, approaching, body, van)
    return cells


class Renderer:
    def __init__(self):
        pygame.font.init()
        self.font = pygame.font.SysFont(MONO, FONT_PX)
        self.glyphs = {}
        land, roadway, markings, rails = landscape()
        horizon = skyline(np.arange(COLS) / DETAIL)
        self.land = {
            (x, y): (char, ink, .17 + .014 * x / DETAIL + .072 * max(0, y / DETAIL - horizon[x]))
            for (x, y), (char, ink) in land.items()
        }
        woods = foreground()
        self.woods = {
            (x, y): (char, ink, 1.15 + (.014 * max(0, x) + .045 * (ROWS - y)) / DETAIL
                     + .19 * math.sin((x // 8) * 1.7 + (y // 6)))
            for (x, y), (char, ink) in woods.items()
        }
        self.roadway = self.road_reveal(roadway)
        self.markings = self.road_reveal(markings, delay=.29)
        self.rails = self.road_reveal(rails, delay=.29)
        self.ribs, self.hangers = bridge()
        self.poles, self.bulbs, self.pools = road_lights(roadway)
        self.buildings, self.windows, self.stars = cityscape()
        self.water_sites = glint_sites(land, {**roadway, **rails}, woods)
        self.backdrop = None

    @staticmethod
    def road_reveal(cells, delay=0):
        return {
            (x, y): (char, ink, DECK_START + .077 * max(0, y / DETAIL - HORIZON) + delay)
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

    def water_effect(self, time):
        return water_glints(self.water_sites, time)

    def air_effect(self, time):
        cells = twinkle(self.stars, time, (218, 215, 243))
        cells.update(falling_sparks(time))
        return cells

    def bridge_shape(self, time):
        hangers = reveal(self.hangers, time)
        lines = reveal(self.rails, time, shimmer=True)
        lines.update(reveal(self.ribs, time, shimmer=True))
        return hangers, lines

    def atmosphere_cells(self, colors, glyphs):
        return {(x, y): (glyphs[y, x], tuple(colors[y][x]))
                for y, x in zip(*np.where(glyphs != " "))}

    def scene(self, time):
        colors, glyphs, backdrop = atmosphere(time)
        colors = colors.astype(np.uint8).tolist()
        cells = self.atmosphere_cells(colors, glyphs)
        highlights = self.air_effect(time)
        highlights.update(self.water_effect(time))
        cells.update(highlights)
        land = reveal(self.land, time)
        city = reveal(self.buildings, time)
        cells.update(land)
        cells.update(city)
        for pos, (char, ink) in twinkle(self.windows, time, (255, 204, 127)).items():
            if pos in city:
                cells[pos] = ("o" if char == "*" else ":" if char == "+" else ".", ink)
        road_surface = self.lit_road(time)
        cells.update(road_surface)

        cars = {}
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
        hangers, bridge_lines = self.bridge_shape(time)
        cells.update(hangers)
        cells.update(bridge_lines)
        woods = reveal(self.woods, time)
        cells.update(woods)

        for layer, shade in ((land, .33), (city, .26), (road_surface, .26), (cars, .31),
                             (bridge_lines, .22), (woods, 0)):
            for (x, y), (_, ink) in layer.items():
                if 0 <= x < COLS and 0 <= y < ROWS:
                    backdrop[y, x] = tuple(value * shade for value in ink)
        return cells, backdrop, cars, highlights

    def paint(self, surface, cells, backdrop):
        tiny = pygame.surfarray.make_surface(backdrop.astype(np.uint8).swapaxes(0, 1))
        if self.backdrop is None:
            self.backdrop = pygame.transform.scale(tiny, (W, H))
        else:
            pygame.transform.scale(tiny, (W, H), self.backdrop)
        surface.blit(self.backdrop, (0, 0))

        surface.blits([
            (self.glyph(char, tuple(channel // 8 * 8 + 3 for channel in ink)), (x * CW, y * CH))
            for (x, y), (char, ink) in cells.items() if char != " " and 0 <= x < COLS and 0 <= y < ROWS
        ], doreturn=False)

    def frame(self, surface, time):
        cells, backdrop, _, _ = self.scene(time)
        self.paint(surface, cells, backdrop)


def main(renderer_type=Renderer, title=TITLE, screenshot_stem="sunset_bridge", description=__doc__, *, argv=None):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--shot", nargs=2, metavar=("SECONDS", "OUTPUT"))
    args = parser.parse_args(argv)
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
        renderer_type().frame(surface, time)
        pygame.image.save(surface, output)
        return

    pygame.display.init()
    desktop_w, desktop_h = pygame.display.get_desktop_sizes()[0]
    zoom = min(1, (desktop_w - 48) / W, (desktop_h - 88) / H)
    window = pygame.display.set_mode((round(W * zoom), round(H * zoom)))
    screen = window if zoom == 1 else pygame.Surface((W, H))
    pygame.display.set_caption(title)
    renderer, clock = renderer_type(), pygame.time.Clock()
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
                pygame.image.save(screen, f"{screenshot_stem}_{shots}.png")
        if not paused:
            time += elapsed
        renderer.frame(screen, time)
        if screen is not window:
            window.blit(pygame.transform.smoothscale(screen, window.get_size()), (0, 0))
        pygame.display.flip()


if __name__ == "__main__":
    main()
