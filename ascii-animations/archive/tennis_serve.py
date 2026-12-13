"""ASCII Tennis Serve — a pixel-art server rendered as characters, with a green ball and night-court effects.

8-second seamless loop (no black screen). Time `tt` runs -1.6 .. 6.4:
  -1.6  the ball glows into the server's hand
  -1.0  two small bounces, then caught
   1.2  toss: ball rises while the player winds up into the trophy pose
   2.92 contact: flash + shock ring, ball shoots to the far court (crosscourt)
   3.82 first bounce in the service box (dust ring), ball runs on and fades
   4.2  follow-through eases back to the ready stance

Keys: Space pause · R restart · S screenshot · Esc quit
Test: python tennis_serve.py --shot 2.92 out.png     (headless frame at time tt)
"""
import sys, os
import numpy as np

if "--shot" in sys.argv:
    os.environ["SDL_VIDEODRIVER"] = "dummy"
import pygame

pygame.font.init()

TITLE = "ASCII Tennis Serve"
CW, CH, FONT_PX = 9, 14, 15
COLS, ROWS = 88, 74
W, H = COLS * CW, ROWS * CH
MONO = "consolas,menlo,dejavusansmono,couriernew,monospace"
HINT = "Space pause · R restart · S screenshot · Esc quit"
TAU = np.pi * 2
BG = (6, 8, 18)
DIM = (96, 104, 122)
LOOP = 8.0
T0 = -1.6

BALL, BALL_CORE = (130, 235, 60), (225, 255, 170)

# sprite -> character grid
SCX, SCY = 1.05, 0.68                   # cols / rows per sprite pixel (keeps the character's proportions)
SPR_COLS, SPR_ROWS = int(48 * SCX), int(48 * SCY)
OX, OY = 9, 34                          # top-left cell of the sprite box (feet land on the baseline)
def spr_cell(sx, sy):                   # sprite pixel -> screen (col,row)
    return OX + SCX * (sx + 0.5), OY + SCY * (sy + 0.5)

# court projection (camera behind the server)
HOR, BASE_ROW, CX, SX, SY = 10.0, 62.0, 44.0, 8.0, 11.0
def proj(x, y, z):
    s = 1.0 / (1.0 + 0.045 * z)
    return CX + x * SX * s, HOR + (BASE_ROW - HOR) * s - y * SY * s, s


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


# ----------------------------------------------------------------- sprites
def load_frames():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "sprite_sheet_48.png")
    sheet = pygame.image.load(path)
    rgb = pygame.surfarray.array3d(sheet).transpose(1, 0, 2).astype(float)
    alp = pygame.surfarray.array_alpha(sheet).T
    sxi = np.minimum((np.arange(SPR_COLS) / SCX).astype(int), 47)
    syi = np.minimum((np.arange(SPR_ROWS) / SCY).astype(int), 47)
    out = {}
    # back-view serve frames from the sheet (row, col)
    for name, (r, c) in dict(ready=(2, 3), trophy=(0, 3), contact=(0, 4), follow=(0, 5)).items():
        y0, x0 = r * 48, c * 48
        f_rgb = rgb[y0:y0 + 48, x0:x0 + 48][syi][:, sxi]
        f_alp = alp[y0:y0 + 48, x0:x0 + 48][syi][:, sxi] > 110
        out[name] = (f_rgb, f_alp)
    return out


FRAMES = load_frames()
NOISE = np.random.default_rng(2).uniform(0, 1, (SPR_ROWS, SPR_COLS))


def pose(tt):
    """(frame_a, frame_b, weight_of_b) for the server at time tt."""
    if tt < 1.2: return "ready", "ready", 0.0
    if tt < 2.0: return "ready", "trophy", smooth((tt - 1.2) / 0.8)
    if tt < 2.45: return "trophy", "trophy", 0.0
    if tt < 2.8: return "trophy", "contact", smooth((tt - 2.45) / 0.35)
    if tt < 3.05: return "contact", "contact", 0.0
    if tt < 3.3: return "contact", "follow", smooth((tt - 3.05) / 0.25)
    if tt < 4.2: return "follow", "follow", 0.0
    if tt < 5.3: return "follow", "ready", smooth((tt - 4.2) / 1.1)
    return "ready", "ready", 0.0


# -------------------------------------------------------------------- ball
HAND = (27.0, 27.0)                      # sprite coords of the toss hand in the ready pose
T_TOSS, T_HIT, T_LAND = 1.2, 2.92, 3.82
APEX_Y, TOSS_K = -9.0, 36.0              # sprite-space apex height and parabola curvature
HIT_SX, HIT_SY = 31.0, 9.4               # racket head at contact (sprite px)
TARGET_X, TARGET_Z, FLY = 2.3, 16.5, T_LAND - T_HIT
_hc, _hr = spr_cell(HIT_SX, HIT_SY)
X0 = (_hc - CX) / SX
Y0 = (BASE_ROW - _hr) / SY


def ball_pos(tt):
    """Ball (col, row, scale) at time tt, or None when it is not there."""
    if tt < T0 or tt > T_LAND + 1.4:
        return None
    if tt < T_TOSS:
        if tt < -1.0:
            sx, sy = HAND
        elif tt < 0.2:                                   # two bounces
            p = ((tt + 1.0) / 0.6) % 1.0
            sx, sy = HAND[0], HAND[1] + 14 * (1 - (1 - 2 * p) ** 2)
        else:
            sx, sy = HAND
        c, r = spr_cell(sx, sy)
        return c, r, 1.0
    if tt < T_HIT:                                       # toss
        sy = APEX_Y + TOSS_K * (tt - (T_TOSS + 1.0)) ** 2
        sx = HAND[0] + (HIT_SX - HAND[0]) * smooth((tt - T_TOSS) / (T_HIT - T_TOSS))
        c, r = spr_cell(sx, sy)
        return c, r, 1.0
    if tt <= T_LAND:                                     # serve flight
        u = (tt - T_HIT) / FLY
        x = X0 + (TARGET_X - X0) * u
        z = TARGET_Z * u
        y = Y0 * (1 - u) + 0.5 * np.sin(np.pi * u)
    else:                                                # bounce and run-on
        tb = tt - T_LAND
        x = TARGET_X + 1.2 * tb
        z = TARGET_Z + (TARGET_Z / FLY) * 0.5 * tb
        y = 1.5 * abs(np.sin(np.pi * tb / 0.75)) * np.exp(-1.6 * tb)
    c, r, s = proj(x, y, z)
    return c, r, s


# ------------------------------------------------------------- static scene
def build_static(font):
    surf = pygame.Surface((W, H))
    surf.fill(BG)
    rng = np.random.default_rng(8)
    cache = {}

    def put(c, r, ch, col):
        c, r = int(c), int(r)
        if 0 <= c < COLS and 0 <= r < ROWS:
            col = tuple(int(np.clip(v, 0, 255)) // 8 * 8 for v in col)
            g = cache.get((ch, col))
            if g is None:
                g = cache[(ch, col)] = font.render(ch, True, col)
            surf.blit(g, (c * CW, r * CH))

    yy, xx = np.mgrid[0:ROWS, 0:COLS]
    # floodlight glow, top left and top right
    for lc in (6, 82):
        d = np.exp(-(((xx - lc) / 15.0) ** 2 + ((yy - 8) / 11.0) ** 2))
        noise = rng.uniform(0, 1, (ROWS, COLS))
        for r, c in zip(*np.nonzero((noise < d * 1.1) & (d > 0.05))):
            v = d[r, c]
            put(c, r, "." if v < 0.25 else ":" if v < 0.5 else "+", (255 * v * 0.7 + 14, 235 * v * 0.7 + 14, 190 * v * 0.7 + 22))
        for dr in range(2):
            for dc in range(-2, 3):
                put(lc + dc, 7 + dr, "@", (255, 245, 210))

    # stands / backdrop
    for r in range(24, 35):
        for c in range(COLS):
            put(c, r, ":" if rng.uniform() < 0.6 else ".", (20, 26, 46))
    for _ in range(46):
        put(rng.integers(0, COLS), rng.integers(21, 34), rng.choice(["o", "*", "."]),
            tuple(rng.choice([(255, 220, 150), (200, 220, 255), (255, 170, 120)])) )

    # court surface (including the run-off behind the baseline)
    far_row = proj(0, 0, 23.77)[1]
    for r in range(int(far_row) - 1, ROWS):
        s = (r - HOR) / (BASE_ROW - HOR)
        if s <= 0: continue
        z = (1 / s - 1) / 0.045
        for c in range(COLS):
            x = (c - CX) / (SX * s)
            if z < 23.77 + 0.1 and z > -6.5 and abs(x) < 5.6:
                inside = abs(x) < 4.1 and 0 <= z <= 23.77
                if rng.uniform() < (0.38 if inside else 0.22):
                    put(c, r, ".", (20, 62, 84) if inside else (16, 42, 60))
            elif rng.uniform() < 0.07:
                put(c, r, ".", (14, 24, 38))

    # court lines
    cells = {}
    def line(p, q, bright=1.0):
        n = 260
        pts = [proj(p[0] + (q[0] - p[0]) * k / n, 0, p[1] + (q[1] - p[1]) * k / n) for k in range(n + 1)]
        for a, b in zip(pts[:-1], pts[1:]):
            dc, dr = (b[0] - a[0]) * CW, (b[1] - a[1]) * CH
            if abs(dr) > 2.2 * abs(dc): ch = "|"
            elif abs(dc) > 2.2 * abs(dr): ch = "-"
            else: ch = "/" if dc * dr < 0 else "\\"
            cells[(int(round(a[0])), int(round(a[1])))] = (ch, a[2] * 0.5 + 0.5, bright)
    Z = 23.77
    line((-4.1, 0), (4.1, 0)); line((-4.1, Z), (4.1, Z))
    line((-4.1, 0), (-4.1, Z)); line((4.1, 0), (4.1, Z))
    line((-4.1, 5.5), (4.1, 5.5)); line((-4.1, Z - 5.5), (4.1, Z - 5.5))
    line((0, 5.5), (0, Z - 5.5)); line((0, 0), (0, 0.45))
    line((-5.5, 0), (-5.5, Z), 0.45); line((5.5, 0), (5.5, Z), 0.45)
    for (c, r), (ch, s, b) in cells.items():
        put(c, r, ch, (185 * s * b, 205 * s * b, 240 * s * b))

    # net
    zn = 11.9
    for k in range(-50, 51):
        x = k * 0.1
        c, r_top, s = proj(x, 0.62, zn)
        put(c, r_top, "=", (225, 230, 240))
        _, r_gr, _ = proj(x, 0.0, zn)
        for rr in range(int(r_top) + 1, int(r_gr) + 1):
            if k % 3 == 0 and (rr + k // 3) % 2 == 0:
                put(c, rr, ":", (95, 105, 135))
    for sgn in (-1, 1):
        c, r_top, s = proj(sgn * 5.0, 0.68, zn)
        _, r_gr, _ = proj(sgn * 5.0, 0.0, zn)
        for rr in range(int(r_top), int(r_gr) + 1):
            put(c, rr, "|", (200, 205, 215))
    return surf


STAR_RNG = np.random.default_rng(12)
STARS = [(int(STAR_RNG.integers(0, COLS)), int(STAR_RNG.integers(0, 21)), STAR_RNG.uniform(0, TAU), STAR_RNG.uniform(0.6, 2.4))
         for _ in range(120)]


# --------------------------------------------------------------- rendering
class Renderer:
    def __init__(self):
        self.font = pygame.font.SysFont(MONO, FONT_PX)
        self.small = pygame.font.SysFont(MONO, 13)
        self.cache = {}
        self.static = build_static(self.font)

    def g(self, ch, col):
        col = tuple(int(np.clip(v, 0, 255)) // 12 * 12 for v in col)
        k = (ch, col)
        s = self.cache.get(k)
        if s is None:
            s = self.cache[k] = self.font.render(ch, True, col)
        return s

    def put(self, surf, c, r, ch, col):
        c, r = int(round(c)), int(round(r))
        if 0 <= c < COLS and 0 <= r < ROWS:
            surf.blit(self.g(ch, col), (c * CW, r * CH))

    def frame(self, surf, tt, T):
        surf.blit(self.static, (0, 0))
        for x, y, ph, sp in STARS:                                       # twinkling stars
            v = 40 + 110 * (0.5 + 0.5 * np.sin(T * sp + ph))
            self.put(surf, x, y, "." if v < 110 else "+", (v * 0.8, v * 0.85, v))

        # ---- the server (pixel art -> characters)
        a, b, w = pose(tt)
        mask = NOISE < w
        rgb = np.where(mask[..., None], FRAMES[b][0], FRAMES[a][0])
        alp = np.where(mask, FRAMES[b][1], FRAMES[a][1])
        bob = int(round(0.6 * np.sin(T * 3.0))) if tt < 1.2 or tt > 5.3 else 0
        for rr, cc in zip(*np.nonzero(alp)):
            col, row = OX + cc, OY + rr + bob
            if not (0 <= col < COLS and 0 <= row < ROWS):
                continue
            c = np.clip(rgb[rr, cc] * 1.35 + 18, 0, 255)
            lum = (0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]) / 255
            ch = "=+*#%@"[int(np.clip(lum * 5.2, 0, 5))]
            surf.blit(self.g(ch, c), (col * CW, row * CH))
        # soft shadow under the feet
        for dc in range(-8, 9):
            self.put(surf, OX + 25 + dc, OY + 29, ":" if abs(dc) < 6 else ".", (6, 12, 20))

        # ---- the ball: trail, glow, ball
        bp = ball_pos(tt)
        if bp:
            fly = tt >= T_HIT
            trail_len = 0.34 if fly else 0.12
            for k in range(1, 9):
                tp = tt - k * trail_len / 8
                q = ball_pos(tp) if tp >= T0 else None
                if q is None or (fly and tp < T_HIT - 0.0001 and False):
                    continue
                f = 1 - k / 9
                ch = "*" if k <= 2 else "+" if k <= 4 else ":" if k <= 6 else "."
                self.put(surf, q[0], q[1], ch, tuple(v * f * (1.0 if fly else 0.55) for v in BALL))
            c, r, s = bp
            appear = smooth((tt - T0) / 0.5) if tt < -1.0 else 1.0
            if appear < 1:                                                  # ball glows into the hand
                for k, (dc, dr) in enumerate(((1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0))):
                    self.put(surf, c + dc, r + dr, "+", tuple(v * appear * 0.8 for v in BALL))
            big = s > 0.72
            for dc in ((0, 1) if big else (0,)):
                self.put(surf, c + dc, r, "@", tuple(v * appear for v in BALL_CORE))
            if big:
                self.put(surf, c - 1, r, "O", tuple(v * appear * 0.8 for v in BALL))
            # ground marker under the flying ball
            if fly and tt <= T_LAND + 1.0:
                u = (tt - T_HIT) / FLY
                if tt <= T_LAND:
                    gx, gz = X0 + (TARGET_X - X0) * u, TARGET_Z * u
                else:
                    tb = tt - T_LAND
                    gx, gz = TARGET_X + 1.2 * tb, TARGET_Z + (TARGET_Z / FLY) * 0.5 * tb
                gc, gr, _ = proj(gx, 0, gz)
                self.put(surf, gc, gr, ":", (40, 90, 40))

        # ---- contact flash and shock ring
        tau = tt - T_HIT
        if 0 <= tau < 0.5:
            c0, r0 = _hc, _hr
            fade = 1 - tau / 0.5
            if tau < 0.12:
                for k in range(-3, 4):
                    self.put(surf, c0 + k, r0, "@" if k == 0 else "*", (255, 255, 230))
                    self.put(surf, c0, r0 + k * 0.6, "*", (255, 255, 230))
            rad = 3 + tau * 55
            for k in range(44):
                ang = k * TAU / 44
                rr_ = rad * (0.5 if k % 2 else 0.55)
                self.put(surf, c0 + np.cos(ang) * rad, r0 + np.sin(ang) * rad * 0.64 * 0.9,
                         "*" if fade > 0.6 else "+" if fade > 0.3 else ".",
                         (200 * fade + 40, 255 * fade + 20, 150 * fade + 20))

        # ---- landing dust ring
        tb = tt - T_LAND
        if 0 <= tb < 0.55:
            lc, lr, ls = proj(TARGET_X, 0, TARGET_Z)
            fade = 1 - tb / 0.55
            for k in range(30):
                ang = k * TAU / 30
                self.put(surf, lc + np.cos(ang) * (1 + tb * 16) * (ls + 0.4), lr + np.sin(ang) * (0.4 + tb * 3.2) * (ls + 0.3),
                         ":" if fade > 0.5 else ".", (120 * fade + 20, 150 * fade + 30, 110 * fade + 30))
            if tb < 0.1:
                self.put(surf, lc, lr, "*", (240, 255, 200))

        surf.blit(self.small.render(f"{TITLE}   {HINT}", True, DIM), (12, H - 20))


# ------------------------------------------------------------------ main
def main():
    pygame.init()
    if "--shot" in sys.argv:
        i = sys.argv.index("--shot")
        surf = pygame.Surface((W, H))
        Renderer().frame(surf, float(sys.argv[i + 1]), 3.0)
        pygame.image.save(surf, sys.argv[i + 2])
        return
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption(TITLE)
    ren, clock = Renderer(), pygame.time.Clock()
    t, clk, paused, shots = 0.0, 0.0, False, 0
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                return
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_SPACE: paused = not paused
                elif e.key == pygame.K_r: t = 0.0
                elif e.key == pygame.K_s:
                    shots += 1; pygame.image.save(screen, f"tennis_{shots}.png")
        dt = clock.tick(30) / 1000.0
        if not paused:
            t = (t + dt) % LOOP
            clk += dt
        ren.frame(screen, (t + 1.6) % LOOP + T0 if False else t + T0, clk)
        pygame.display.set_caption(f"{TITLE}  {clock.get_fps():.0f} fps")
        pygame.display.flip()


if __name__ == "__main__":
    main()
