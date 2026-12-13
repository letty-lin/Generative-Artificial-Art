"""ASCII Racket — a red-framed, white-strung tennis racket grows out of light, turns, and drives a green ball into the distance.

Endless rally: the racket forms once (while the first ball rises), then stays. Every 2.4 s a new
ball is tossed up from below the screen and is hit the moment it arrives. The racket does not swing
from the handle: the hand holds the grip and the HEAD changes angle, turning its face and snapping
through contact. Each ball shoots away into the distance, shrinking, in a slightly different direction.

Keys: Space pause · R restart · S screenshot · Esc quit
Test: python racket_ascii.py --shot 5.6 out.png   (headless single frame)
"""
import sys, os
import numpy as np

if "--shot" in sys.argv:
    os.environ["SDL_VIDEODRIVER"] = "dummy"
import pygame

pygame.font.init()

TITLE = "ASCII Racket"
CW, CH, FONT_PX = 9, 14, 15
COLS, ROWS = 88, 74
W, H = COLS * CW, ROWS * CH
MONO = "consolas,menlo,dejavusansmono,couriernew,monospace"
HINT = "Space pause · R restart · S screenshot · Esc quit"
RAMP = " .:-=+*#%@"
TAU = np.pi * 2
BG = (6, 7, 16)
DIM = (96, 104, 122)

FRAME_C, FRAME_HI, HANDLE_C, STRING_C = (214, 28, 32), (255, 96, 76), (150, 16, 26), (236, 238, 248)
BALL_C, BALL_SEAM = (120, 232, 56), (232, 255, 214)
SCALE = 300.0
CAM = 9.0
CENTER_PX = (W / 2, H * 0.50)
P0 = np.array([0.0, 0.55, -0.28])        # contact point: the centre of the strings, the ball just behind them
A_START = np.array([1.1, -2.4, -0.1])    # below the screen: the ball is tossed up from here


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- geometry
def build():
    rng = np.random.default_rng(3)
    P, N, C, K, T0 = [], [], [], [], []

    def add(p, n, c, k, t0):
        n = n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)
        P.append(p); N.append(n); K.append(np.full(len(p), k)); T0.append(np.broadcast_to(np.asarray(t0, float), (len(p),)).copy())
        C.append(np.broadcast_to(np.asarray(c, float), p.shape))

    A, B, HY = 0.42, 0.52, 0.55             # head semi-axes and centre height
    YB = HY - B                              # bottom of the head

    # handle (grows upward from the butt)
    ys = np.arange(-1.06, -0.26, 0.008)
    th = np.arange(8) * TAU / 8
    Y, T = np.meshgrid(ys, th, indexing="ij")
    p = np.stack([0.048 * np.cos(T), Y, 0.048 * np.sin(T)], 1).reshape(-1, 3) if False else \
        np.stack([0.048 * np.cos(T).ravel(), Y.ravel(), 0.048 * np.sin(T).ravel()], 1)
    band = (np.floor((Y.ravel() + 1.06) / 0.07) % 2).astype(float)
    col = np.where(band[:, None] > 0, np.array(HANDLE_C), np.array((95, 10, 20)))
    add(p, np.stack([np.cos(T).ravel(), 0 * Y.ravel(), np.sin(T).ravel()], 1), col, 0, 0.2 + 1.0 * (Y.ravel() + 1.06) / 0.8)

    # throat: two arms from the handle top to the head bottom
    for sgn in (-1, 1):
        s = np.linspace(0, 1, 70)
        y = -0.26 + (YB + 0.03 - (-0.26)) * s
        x = sgn * (0.045 + (0.19 - 0.045) * s ** 1.4)
        for k in range(5):
            a = k * TAU / 5
            p = np.stack([x + 0.026 * np.cos(a), y, 0.026 * np.sin(a) + 0 * s], 1)
            add(p, np.stack([np.cos(a) + 0 * s, 0 * s, np.sin(a) + 0 * s], 1), FRAME_C, 1, 1.1 + 0.45 * s)

    # head frame: tube drawn from the bottom, both sides at once, meeting at the top
    n_ring = 520
    ang = np.linspace(0, np.pi, n_ring)             # angle from the bottom going up one side
    for sgn in (-1, 1):
        ex, ey = sgn * A * np.sin(ang), HY - B * np.cos(ang)
        tx, ty = sgn * A * np.cos(ang), B * np.sin(ang)       # tangent
        tn = np.hypot(tx, ty) + 1e-9
        nx, ny = ty / tn, -tx / tn                              # outward normal in the plane
        for k in range(5):
            a = k * TAU / 5
            off = 0.03
            p = np.stack([ex + off * (np.cos(a) * nx), ey + off * (np.cos(a) * ny), off * np.sin(a) + 0 * ex], 1)
            nrm = np.stack([np.cos(a) * nx, np.cos(a) * ny, np.sin(a) + 0 * ex], 1)
            col = np.where((np.sin(a) > 0.2), 1.0, 0.0)
            add(p, nrm, np.array(FRAME_HI) * col + np.array(FRAME_C) * (1 - col), 2, 1.55 + 1.05 * ang / np.pi)

    # strings: woven one by one (verticals first, then horizontals)
    nv = int(2 * A / 0.105)
    for i in range(nv + 1):
        x = -A * 0.93 + 2 * A * 0.93 * i / nv
        h = B * np.sqrt(max(1 - (x / A) ** 2, 0)) * 0.96
        yy = np.arange(-h, h, 0.007)
        if len(yy) == 0: continue
        p = np.stack([np.full(len(yy), x), HY + yy, np.zeros(len(yy))], 1)
        add(p, np.tile([0, 0, 1.0], (len(yy), 1)), STRING_C, 3, 2.45 + 0.75 * i / nv + 0.22 * (yy + h) / (2 * h))
    nh = int(2 * B / 0.15)
    for j in range(nh + 1):
        y = -B * 0.93 + 2 * B * 0.93 * j / nh
        w = A * np.sqrt(max(1 - (y / B) ** 2, 0)) * 0.96
        xx = np.arange(-w, w, 0.007)
        if len(xx) == 0: continue
        p = np.stack([xx, HY + y + 0 * xx, np.zeros(len(xx))], 1)
        add(p, np.tile([0, 0, 1.0], (len(xx), 1)), STRING_C, 3, 3.1 + 0.75 * j / nh + 0.22 * (xx + w) / (2 * w))

    P = np.concatenate(P); N = np.concatenate(N); C = np.concatenate(C)
    K = np.concatenate(K); T0 = np.concatenate(T0)
    T0 = 0.2 + (T0 - 0.2) * 0.7                     # the racket forms while the ball is still rising
    return P, N, C, K, T0


GEO = build()


def build_ball():
    rng = np.random.default_rng(7)
    v = rng.normal(size=(520, 3)); v /= np.linalg.norm(v, axis=1, keepdims=True)
    az = np.arctan2(v[:, 2], v[:, 0])
    seam = np.abs(v[:, 1] - 0.55 * np.sin(2 * az)) < 0.09
    col = np.where(seam[:, None], np.array(BALL_SEAM), np.array(BALL_C))
    return v * 0.15, v, col.astype(float)


BP, BN, BC = build_ball()

_s = np.random.default_rng(9)
STAR = [(int(_s.integers(0, COLS)), int(_s.integers(0, ROWS)), _s.uniform(0, TAU), _s.uniform(0.6, 2.4)) for _ in range(190)]
MOTES = [(_s.uniform(0, COLS), _s.uniform(0.02, 0.07), _s.uniform(0, 1), _s.uniform(0, TAU)) for _ in range(42)]
SPARKS = [(_s.uniform(0, TAU), _s.uniform(0.6, 1.0)) for _ in range(40)]


# ---------------------------------------------------------------- motion
PERIOD, T_FIRST = 2.4, 3.1               # a new ball is hit every PERIOD seconds, starting at T_FIRST
PIVOT = np.array([0.0, -0.7, 0.0])       # the hand holds the grip: the handle barely moves, the head changes angle
KEYS = [(-1.2, 0.0, 0.0), (-0.8, 0.0, 0.0), (-0.15, 0.40, -0.45), (0.12, -0.55, 0.70), (1.2, 0.0, 0.0)]  # r, pitch, yaw


def hit_time(k):
    return T_FIRST + k * PERIOD


def hit_index(t):                         # last hit that has happened (-1 before the first)
    return int(np.floor((t - T_FIRST) / PERIOD))


def rel_to_hit(t):                        # time relative to the nearest hit (>= first)
    return t - hit_time(max(0, int(round((t - T_FIRST) / PERIOD))))


def racket_angles(t):
    r = rel_to_hit(t)
    pitch = yaw = 0.0
    for a, b in zip(KEYS[:-1], KEYS[1:]):
        if a[0] <= r <= b[0]:
            u = smooth((r - a[0]) / (b[0] - a[0]))
            if a[0] == -0.15: u = 1 - (1 - u) ** 2.5     # the head snaps through contact, then settles
            pitch, yaw = a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u
            break
    return pitch + 0.03 * np.sin(1.1 * t), yaw + 0.07 * np.sin(0.8 * t)


def rot(ax, a):
    c, s = np.cos(a), np.sin(a)
    if ax == "y": return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    if ax == "z": return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def racket_matrix(t):
    pitch, yaw = racket_angles(t)
    return rot("x", pitch) @ rot("y", yaw), np.array([0.0, 0.02 * np.sin(1.3 * t), 0.0])


def to_world(p, t):
    M, off = racket_matrix(t)
    return (p - PIVOT) @ M.T + PIVOT + off


def ball_state(t, k):
    """(world position, spin angle, light) of ball k, or None when it is not on screen."""
    tk = hit_time(k)
    t0 = 0.3 if k == 0 else tk - 2.2
    if t < t0 or t > tk + 2.9:
        return None
    if t < tk:                                            # tossed up from below, slowing as it climbs
        u = (t - t0) / (tk - t0)
        a = np.array([0.3 + 0.35 * np.sin(1.7 * k), -2.4, -0.1])
        pos = a + (P0 - a) * (1 - (1 - u) ** 2) + np.array([0.06 * np.sin(np.pi * u), 0, 0])
        return pos, 3.0 * t + k, smooth((t - t0) / 0.6)
    tau = t - tk                                          # hit: it flies off into the distance
    z = P0[2] - 9 * tau - 6 * tau ** 2
    ang = np.radians(35 + 18 * ((k * 5) % 3))             # alternate right / left, different elevations
    sgn = 1 if k % 2 == 0 else -1
    pos = np.array([P0[0] + sgn * 2.6 * np.cos(ang) * tau, P0[1] + 2.4 * np.sin(ang) * tau, z])
    return pos, 3.0 * t + k + 16 * tau, 1 - smooth((tau - 2.2) / 0.7)


def balls_at(t):
    hi = hit_index(t)
    return [(k, ball_state(t, k)) for k in range(max(0, hi - 1), max(0, hi) + 3) if ball_state(t, k)]


def project(p):
    f = CAM / (CAM - p[..., 2])
    return CENTER_PX[0] + p[..., 0] * SCALE * f, CENTER_PX[1] - p[..., 1] * SCALE * f, f


# ------------------------------------------------------------- rendering
class Renderer:
    def __init__(self):
        self.font = pygame.font.SysFont(MONO, FONT_PX)
        self.small = pygame.font.SysFont(MONO, 13)
        self.cache = {}

    def g(self, ch, col):
        col = tuple(int(np.clip(v, 0, 255)) // 16 * 16 + 8 for v in col)
        k = (ch, min(col[0], 255), min(col[1], 255), min(col[2], 255))
        s = self.cache.get(k)
        if s is None:
            s = self.cache[k] = self.font.render(ch, True, k[1:])
        return s

    def put(self, surf, c, r, ch, col):
        c, r = int(round(c)), int(round(r))
        if 0 <= c < COLS and 0 <= r < ROWS:
            surf.blit(self.g(ch, col), (c * CW, r * CH))

    def cell(self, p):                       # world -> fractional cell
        x, y, f = project(np.asarray(p, float))
        return x / CW, y / CH, f

    def frame(self, surf, t):
        surf.fill(BG)
        P, N, C, K, T0 = GEO
        grow = smooth((t - 0.2) / 2.0)
        hi = hit_index(t)
        hit = t - hit_time(hi) if hi >= 0 else -1.0       # time since the last hit
        rr = rel_to_hit(t)

        # ---- background: halo behind the racket, stars, drifting motes
        yy, xx = np.mgrid[0:ROWS, 0:COLS]
        hc, hr, _ = self.cell(to_world(np.array([0, 0.45, 0]), t))
        halo = np.exp(-(((xx - hc) / 17.0) ** 2 + ((yy - hr) / 20.0) ** 2)) * (0.22 * grow + (0.5 * np.exp(-hit * 4) if hit >= 0 else 0))
        rn = np.random.default_rng(1).uniform(0, 1, (ROWS, COLS))
        for r_, c_ in zip(*np.nonzero((rn < halo * 1.6) & (halo > 0.03))):
            v = min(1.0, halo[r_, c_] * 2.4)
            self.put(surf, c_, r_, "." if v < 0.4 else ":", (150 * v + 20, 40 * v + 12, 40 * v + 18))
        for x, y, ph, sp in STAR:
            v = 40 + 110 * (0.5 + 0.5 * np.sin(t * sp + ph))
            self.put(surf, x, y, "." if v < 110 else "+", (v * 0.8, v * 0.86, v))
        for x0, sp, off, ph in MOTES:
            yph = (1 - ((t * sp + off) % 1.0))
            self.put(surf, x0 + 2.5 * np.sin(t * 0.7 + ph), yph * ROWS, ".", (150, 110, 80))

        # ---- racket points
        vis = T0 <= t
        Pv, Nv, Cv, Kv, T0v = P[vis], N[vis], C[vis], K[vis], T0[vis]
        M, off = racket_matrix(t)
        Wp = (Pv - PIVOT) @ M.T + PIVOT + off
        Wn = Nv @ M.T
        light = np.array([-0.35, 0.55, 0.75]); light /= np.linalg.norm(light)
        shade = np.where(Kv == 3, np.abs(Wn[:, 2]), np.clip(Wn @ light, 0, 1))
        lum = np.where(Kv == 3, 0.95 + 0.25 * shade, 0.25 + 0.85 * shade)
        age = t - T0v
        flash = np.exp(-np.clip(age, 0, None) * 6)
        windup = max(0.0, 1 - abs(rr + 0.15) / 0.7) if t > T_FIRST - 0.9 else 0.0
        pulse = 1 + 0.35 * windup + (1.6 * np.exp(-hit * 5) if hit >= 0 else 0) * (Kv == 3)
        sweep = -1.2 + 2.6 * smooth((t - 1.8) / 1.3)                    # a glint crossing the strings while they form
        glint = np.exp(-(((Pv[:, 0] * 0.9 + (Pv[:, 1] - 0.55) * 0.5) - sweep) ** 2) / 0.012) * (Kv == 3) * (0.6 if 1.8 < t < 3.1 else 0)
        lum = lum * pulse + flash * 1.0 + glint
        rgb = Cv * lum[:, None] + np.array((255, 230, 210)) * (0.35 * flash + 0.5 * glint)[:, None]
        px, py, f = project(Wp)
        z = Wp[:, 2]

        # ---- the balls (one is rising while the previous one flies away)
        trails = []
        light_v = light
        for k, (bpos, spin, blight) in balls_at(t):
            Rb = rot("y", spin) @ rot("x", 0.5 * spin)
            bw = (BP @ Rb.T) + bpos
            bn = BN @ Rb.T
            bsh = np.clip(bn @ light_v, 0, 1)
            blum = (0.45 + 0.8 * bsh) * blight * 1.1
            bx, by, bf = project(bw)
            px = np.concatenate([px, bx]); py = np.concatenate([py, by]); z = np.concatenate([z, bw[:, 2]])
            rgb = np.concatenate([rgb, BC * blum[:, None]]); lum = np.concatenate([lum, blum])
            for j in range(1, 12):
                tp = t - j * 0.04
                q = ball_state(tp, k)
                if q and ((t < hit_time(k)) == (tp < hit_time(k))):
                    c_, r_, ff = self.cell(q[0]); trails.append((c_, r_, j, q[2]))

        col = (px // CW).astype(int); row = (py // CH).astype(int)
        ok = (col >= 0) & (col < COLS) & (row >= 0) & (row < ROWS)
        idx = (row * COLS + col)[ok]
        order = np.argsort(z[ok]); io = idx[order]
        cnt = np.bincount(idx, minlength=ROWS * COLS).astype(float).reshape(ROWS, COLS)
        cr = np.zeros(ROWS * COLS); cg = cr.copy(); cb = cr.copy(); cl = cr.copy()
        rgb_o, lum_o = rgb[ok][order], lum[ok][order]
        cr[io], cg[io], cb[io], cl[io] = rgb_o[:, 0], rgb_o[:, 1], rgb_o[:, 2], lum_o
        cr, cg, cb, cl = [a_.reshape(ROWS, COLS) for a_ in (cr, cg, cb, cl)]
        cov = np.clip(cnt / 2.2, 0, 1) ** 0.6
        level = np.clip(cl * 0.85 * cov, 0, 0.999)

        # ---- swing arc: a bright ribbon following the racket head
        if t > T_FIRST - 0.3 and -0.3 < rr < 0.6:
            for j in range(1, 16):
                tp = t - j * 0.022
                if rel_to_hit(tp) < -0.4: break
                c_, r_, _ = self.cell(to_world(np.array([0.05, 1.04, 0.0]), tp))
                v = (1 - j / 16) * (1 - smooth((rr - 0.1) / 0.5))
                self.put(surf, c_, r_, "*" if j < 5 else "+" if j < 10 else ".", (255 * v, 130 * v + 20, 100 * v + 20))

        # ---- ball trails
        for c_, r_, j, lt in trails:
            v = (1 - j / 12) * lt
            self.put(surf, c_, r_, "*" if j < 3 else "+" if j < 6 else ":" if j < 9 else ".",
                     (BALL_C[0] * v, BALL_C[1] * v, BALL_C[2] * v))

        for r_, c_ in zip(*np.nonzero(level > 0.06)):
            lv = level[r_, c_]
            surf.blit(self.g(RAMP[max(1, int(lv * 9 + 0.5))], (cr[r_, c_], cg[r_, c_], cb[r_, c_])), (c_ * CW, r_ * CH))

        # ---- contact: flash, shock ring, sparks
        if 0 <= hit < 0.7:
            c0, r0, _ = self.cell(P0)
            fade = 1 - hit / 0.7
            if hit < 0.14:
                for k in range(-4, 5):
                    self.put(surf, c0 + k, r0, "@" if k == 0 else "*", (255, 255, 235))
                    self.put(surf, c0, r0 + k * 0.6, "*", (255, 255, 235))
            rad = 2 + hit * 70
            for k in range(54):
                a = k * TAU / 54
                self.put(surf, c0 + np.cos(a) * rad, r0 + np.sin(a) * rad * 0.6,
                         "*" if fade > 0.6 else "+" if fade > 0.3 else ".", (255 * fade + 10, 200 * fade + 20, 160 * fade + 20))
            for a, sp in SPARKS:
                d = hit * 60 * sp
                self.put(surf, c0 + np.cos(a) * d, r0 + np.sin(a) * d * 0.6, "." if fade < 0.5 else "*",
                         (255 * fade, 130 * fade + 30, 60 * fade + 20))

        # ---- the spark at the grip that starts everything
        if t < 0.5:
            sp_fade = 1 - smooth(t / 0.5)
            c_, r_, _ = self.cell(np.array([0, -1.06, 0]))
            pl = 0.6 + 0.4 * np.sin(t * 14)
            for dc, dr, ch in ((0, 0, "@"), (1, 0, "*"), (-1, 0, "*"), (0, -1, "+"), (0, 1, "+")):
                self.put(surf, c_ + dc, r_ + dr, ch, (255 * sp_fade * pl, 190 * sp_fade * pl, 110 * sp_fade * pl))

        surf.blit(self.small.render(f"{TITLE}   {HINT}", True, DIM), (12, H - 20))


# ------------------------------------------------------------------ main
def main():
    pygame.init()
    if "--shot" in sys.argv:
        i = sys.argv.index("--shot")
        surf = pygame.Surface((W, H))
        Renderer().frame(surf, float(sys.argv[i + 1]))
        pygame.image.save(surf, sys.argv[i + 2])
        return
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption(TITLE)
    ren, clock = Renderer(), pygame.time.Clock()
    t, paused, shots = 0.0, False, 0
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                return
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_SPACE: paused = not paused
                elif e.key == pygame.K_r: t = 0.0
                elif e.key == pygame.K_s:
                    shots += 1; pygame.image.save(screen, f"racket_{shots}.png")
        dt = clock.tick(30) / 1000.0
        if not paused:
            t = t + dt
        ren.frame(screen, t)
        pygame.display.set_caption(f"{TITLE}  {clock.get_fps():.0f} fps")
        pygame.display.flip()


if __name__ == "__main__":
    main()
