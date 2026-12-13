"""ASCII Sky Lanterns (孔明灯) — lanterns rise from the lower right over a lake, mountains behind.

Seamless 16-second loop (no black screen): every lantern lives its own cycle,
lit on the lake at the lower right -> brightens -> lifts off -> drifts up-left -> fades into the stars.
One big lantern starts far away, grows as it floats toward the camera, passes by, then drifts off.

Keys: Space pause · R restart · S screenshot · Esc quit
Test: python sky_lanterns.py --shot 9.0 out.png   (headless single frame)
"""
import sys, os
import numpy as np

if "--shot" in sys.argv:
    os.environ["SDL_VIDEODRIVER"] = "dummy"
import pygame

pygame.font.init()

TITLE = "ASCII Sky Lanterns"
CW, CH, FONT_PX = 9, 14, 15
COLS, ROWS = 88, 74
W, H = COLS * CW, ROWS * CH
MONO = "consolas,menlo,dejavusansmono,couriernew,monospace"
HINT = "Space pause · R restart · S screenshot · Esc quit"
RAMP = " .:-=+*#%@"
TAU = np.pi * 2
BG = (5, 6, 14)
DIM = (96, 104, 122)

PAPER, RIB, RIM, FLAME = (255, 138, 38), (178, 74, 18), (255, 192, 78), (255, 232, 160)
SCALE = 88.0
WATER_ROW = 56                      # shoreline / water surface
WATER_PX = WATER_ROW * CH
GROUND_PX = WATER_PX                # lanterns start on the water
CAM = 9.0
LOOP = 16.0
N_LANT, HERO = 16, 5


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------- one lantern
def template():
    rng = np.random.default_rng(4)
    P, N, C, K, F = [], [], [], [], []

    def add(p, n, c, k, f):
        n = n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)
        P.append(p); N.append(n); K.append(np.full(len(p), k)); F.append(f)
        C.append(np.broadcast_to(np.asarray(c, float), p.shape))

    def radius(y): return 0.27 + 0.17 * np.sqrt(np.clip(y + 0.5, 0, 1))

    n = 800                                   # paper walls
    th = rng.uniform(0, TAU, n); y = rng.uniform(-0.5, 0.5, n); r = radius(y)
    add(np.stack([r * np.cos(th), y, r * np.sin(th)], 1), np.stack([np.cos(th), 0 * th, np.sin(th)], 1),
        PAPER, 0, y + 0.5)
    m = 220                                   # rounded top
    th = rng.uniform(0, TAU, m); ph = np.arccos(rng.uniform(0, 1, m))
    p = np.stack([0.44 * np.sin(ph) * np.cos(th), 0.5 + 0.16 * np.cos(ph), 0.44 * np.sin(ph) * np.sin(th)], 1)
    add(p, np.stack([p[:, 0], p[:, 1] - 0.5, p[:, 2]], 1), PAPER, 0, np.ones(m))
    for k in range(8):                        # ribs
        th = np.full(46, k * TAU / 8); y = np.linspace(-0.5, 0.5, 46); r = radius(y) * 1.02
        add(np.stack([r * np.cos(th), y, r * np.sin(th)], 1), np.stack([np.cos(th), 0 * th, np.sin(th)], 1),
            RIB, 1, y + 0.5)
    th = np.linspace(0, TAU, 70)              # bottom rim
    add(np.stack([0.27 * np.cos(th), np.full(70, -0.5), 0.27 * np.sin(th)], 1),
        np.stack([np.cos(th), 0 * th, np.sin(th)], 1), RIM, 2, np.zeros(70))
    g = rng.normal(size=(70, 3)) * [0.035, 0.08, 0.035]          # the flame
    add(g + [0, -0.40, 0], np.tile([0, 0, 1.0], (70, 1)), FLAME, 3, np.zeros(70))
    return [np.concatenate(a) for a in (P, N, C, K, F)]


TP, TN, TC, TK, TF = template()
NT = len(TP)

# lantern schedule (every lantern repeats once per LOOP, offset by its phase)
_r = np.random.default_rng(21)
L_PHASE = (np.arange(N_LANT) * LOOP / N_LANT + _r.uniform(0, 0.5, N_LANT)) % LOOP
L_PHASE[HERO] = 0.0
L_LIFE = np.full(N_LANT, 10.0)
L_X = _r.uniform(1.2, 3.8, N_LANT)
L_Z = _r.uniform(-4.5, 0.8, N_LANT)
L_V = _r.uniform(0.7, 1.05, N_LANT)
L_ZR = np.full(N_LANT, 0.28)              # how fast it recedes as it rises
L_DX = _r.uniform(-0.34, -0.08, N_LANT)   # drift to the left
L_PH = _r.uniform(0, TAU, N_LANT)
L_SZ = _r.uniform(0.5, 0.9, N_LANT)
ALT0 = np.full(N_LANT, 5.0)
L_LIFE[HERO], L_SZ[HERO], ALT0[HERO] = 14.5, 1.25, 99.0

_s = np.random.default_rng(9)
STAR_X = _s.integers(0, COLS, 320); STAR_Y = _s.integers(0, WATER_ROW - 8, 320)
STAR_PH = _s.uniform(0, TAU, 320); STAR_SP = _s.uniform(0.6, 2.6, 320); STAR_ON = np.zeros(320)
CELL_NOISE = _s.uniform(0, 1, (ROWS, COLS))
_c = np.arange(COLS)
RIDGE_F = (WATER_ROW - 11 - (3.2 * np.sin(_c * 0.06 + 0.8) + 2.4 * np.sin(_c * 0.17 + 2) + 1.2 * np.sin(_c * 0.41))).astype(int)
RIDGE_N = (WATER_ROW - 4 - (1.8 * np.sin(_c * 0.09 + 3) + 1.4 * np.sin(_c * 0.23 + 1))).astype(int)
FAR_C, NEAR_C = np.array((46, 56, 98)), np.array((26, 30, 56))


def lantern_state(t):
    """x, y, z (world), brightness, flame, altitude/end fade, alive — per lantern, looping."""
    tau = (t - L_PHASE) % LOOP
    alive = tau < L_LIFE
    tl = np.clip(tau - 2.0, 0, None)                       # time since lift-off
    y = L_V * tl * smooth(tl / 3.0)
    x = L_X + L_DX * tl + 0.14 * np.sin(0.8 * tl + L_PH) * (tl > 0)
    z = L_Z - L_ZR * y
    # the big one: far away -> grows toward the camera -> passes by -> drifts off
    h = tau[HERO]; th = max(h - 2.4, 0.0)
    z[HERO] = -4.5 + 8.6 * smooth(th / 7.0) - 7.6 * smooth((h - 10.0) / 4.5)
    y[HERO] = 0.32 * th * smooth(th / 3.0) + 3.0 * smooth((h - 9.4) / 5.0)
    x[HERO] = 3.4 - 4.2 * smooth(th / 7.0) - 1.2 * smooth((h - 9.4) / 5.0) + 0.12 * np.sin(0.8 * th)
    bright = smooth(tau / np.where(np.arange(N_LANT) == HERO, 2.4, 2.0))
    flame = smooth(tau / 0.7)
    alt = (1 - 0.88 * smooth((y - ALT0) / 5.0)) * smooth((L_LIFE - tau) / 1.5)
    return x, y, z, bright, flame, alt, alive


# ------------------------------------------------------------- rendering
class Renderer:
    def __init__(self):
        self.font = pygame.font.SysFont(MONO, FONT_PX)
        self.small = pygame.font.SysFont(MONO, 13)
        self.cache = {}
        self.fade = 1.0

    def glyph(self, ch, col):
        g = self.cache.get((ch, col))
        if g is None:
            g = self.cache[(ch, col)] = self.font.render(ch, True, col)
        return g

    def q(self, c):
        r, g, b = (int(np.clip(v * self.fade, 0, 255)) // 24 * 24 + 12 for v in c)
        return (min(r, 255), min(g, 255), min(b, 255))

    def frame(self, surf, t):
        surf.fill(BG)
        self.fade = 1.0
        lx, ly, lz, bright, flameb, alt, alive = lantern_state(t)
        ids = np.nonzero(alive)[0]
        k = len(ids)
        glow = np.zeros((ROWS, COLS))
        cr = np.zeros(ROWS * COLS); cg = cr.copy(); cb = cr.copy(); cl = cr.copy()
        cnt = np.zeros(ROWS * COLS)
        yy, xx = np.mgrid[0:ROWS, 0:COLS]
        if k:
            spin = 0.4 * t + L_PH[ids]
            rep = np.repeat(np.arange(k), NT)
            cs, sn = np.cos(spin)[rep], np.sin(spin)[rep]
            Pt = np.tile(TP, (k, 1)) * L_SZ[ids][rep][:, None]
            Nt = np.tile(TN, (k, 1))
            Zr = -Pt[:, 0] * sn + Pt[:, 2] * cs
            Nz = -Nt[:, 0] * sn + Nt[:, 2] * cs
            sway = 0.05 * np.sin(1.1 * t + L_PH[ids][rep])
            Xw = Pt[:, 0] * cs + Pt[:, 2] * sn + lx[ids][rep] + sway * Pt[:, 1]
            Yw = Pt[:, 1] + ly[ids][rep] + 0.5 * L_SZ[ids][rep]
            Zw = Zr + lz[ids][rep]
            f = CAM / (CAM - Zw)
            px = W / 2 + Xw * SCALE * f
            py = GROUND_PX - Yw * SCALE * f
            kind = np.tile(TK, k); fr = np.tile(TF, k); base = np.tile(TC, (k, 1))
            shade = np.clip(Nz, 0, 1)
            ph_ = L_PH[ids][rep]
            flick = 1 + 0.12 * np.sin(t * 11 + ph_ * 3) + 0.07 * np.sin(t * 27 + ph_)
            lit = np.where(kind == 3, 1.4, np.where(kind == 0, 0.5 + 0.5 * shade, np.where(kind == 1, 0.45, 0.95)))
            lit = lit * (1.0 - 0.35 * fr * (kind <= 1))
            lum = lit * np.where(kind == 3, flameb[ids][rep] * (0.3 + 0.7 * bright[ids][rep]), bright[ids][rep]) * flick * alt[ids][rep]
            rgb = base * lum[:, None]

            # reflection in the lake (dimmer, rippled, shimmering)
            n = len(px)
            rm = (py < WATER_PX + 4) & ((np.arange(n) + int(t * 8)) % 3 != 0)
            pyr = 2 * WATER_PX - py[rm]
            pxr = px[rm] + 6 * np.sin(pyr * 0.045 + t * 2.0)
            px_a = np.concatenate([px, pxr]); py_a = np.concatenate([py, pyr])
            z_a = np.concatenate([Zw, Zw[rm] - 50])
            rgb_a = np.concatenate([rgb, rgb[rm] * 0.4]); lum_a = np.concatenate([lum, lum[rm] * 0.4])

            col = (px_a // CW).astype(int); row = (py_a // CH).astype(int)
            ok = (col >= 0) & (col < COLS) & (row >= 0) & (row < ROWS)
            idx = (row * COLS + col)[ok]
            order = np.argsort(z_a[ok]); io = idx[order]
            cnt = np.bincount(idx, minlength=ROWS * COLS).astype(float)
            rgb_o, lum_o = rgb_a[ok][order], lum_a[ok][order]
            cr[io], cg[io], cb[io], cl[io] = rgb_o[:, 0], rgb_o[:, 1], rgb_o[:, 2], lum_o

            for i in ids:                                         # soft halos (and their reflections)
                fj = CAM / (CAM - lz[i])
                gc = (W / 2 + lx[i] * SCALE * fj) / CW
                gr = (GROUND_PX - (ly[i] + 0.5 * L_SZ[i]) * SCALE * fj) / CH
                sg = 3.6 * fj * (0.5 + 0.5 * L_SZ[i]) + 1.0
                w = 0.55 * bright[i] * alt[i]
                glow += np.exp(-(((xx - gc) / sg) ** 2 + ((yy - gr) / (sg * 0.7)) ** 2)) * w
                if gr < WATER_ROW:
                    glow += np.exp(-(((xx - gc) / sg) ** 2 + ((yy - (2 * WATER_ROW - gr)) / (sg * 0.5)) ** 2)) * w * 0.4
        cr, cg, cb, cl, cnt = [a_.reshape(ROWS, COLS) for a_ in (cr, cg, cb, cl, cnt)]
        occ = cnt > 0
        cov = np.clip(cnt / 2.5, 0, 1) ** 0.6
        level = np.clip(cl * 0.95 * cov, 0, 0.999)
        occ = occ & (level > 0.07)        # dim cells are not drawn, so a lantern fades in instead of punching a hole
        blit = surf.blit
        gl = self.glyph
        ramp_n = len(RAMP) - 1
        warm = np.clip(glow.mean() * 6, 0, 1) if k else 0.0
        tint = np.array((1.0 + 0.7 * warm, 1.0 + 0.1 * warm, 1.0))

        # ---- mountains: far range, near range
        for c_ in range(COLS):
            for r_ in range(RIDGE_F[c_], WATER_ROW):
                if occ[r_, c_]:
                    continue
                nearr = r_ >= RIDGE_N[c_]
                edge = r_ == RIDGE_F[c_] or r_ == RIDGE_N[c_]
                colr = (NEAR_C if nearr else FAR_C) * tint
                blit(gl("%" if edge else "#" if nearr and CELL_NOISE[r_, c_] < 0.5 else ":", self.q(colr)),
                     (c_ * CW, r_ * CH))

        # ---- lake: reflected mountains + shimmer
        for r_ in range(WATER_ROW, ROWS):
            d = r_ - WATER_ROW
            src = WATER_ROW - 1 - d
            for c_ in range(COLS):
                if occ[r_, c_]:
                    continue
                c2 = int(np.clip(c_ + round(1.6 * np.sin(r_ * 0.8 + t * 1.3 + c_ * 0.05)), 0, COLS - 1))
                if src >= 0 and src >= RIDGE_F[c2] and CELL_NOISE[r_, c_] < 0.78:
                    colr = (NEAR_C if src >= RIDGE_N[c2] else FAR_C) * 0.7 * tint
                    blit(gl(":" if CELL_NOISE[r_, c_] < 0.5 else ".", self.q(colr)), (c_ * CW, r_ * CH))
                elif CELL_NOISE[r_, c_] < 0.07 + 0.06 * np.sin(t * 1.4 + c_ * 0.7 + r_):
                    blit(gl("-", self.q((34, 48, 84))), (c_ * CW, r_ * CH))

        # ---- warm halo dither
        for r_, c_ in zip(*np.nonzero(~occ & (glow > 0.05))):
            gv = glow[r_, c_]
            if CELL_NOISE[r_, c_] < min(gv * 1.5, 0.9) + 0.02 * np.sin(t * 3 + CELL_NOISE[r_, c_] * 30):
                kk = 1 if gv < 0.2 else 2 if gv < 0.45 else 3
                h = min(1.0, gv * 1.6)
                blit(gl(RAMP[kk], self.q((150 * h + 20, 70 * h + 10, 18 * h + 8))), (c_ * CW, r_ * CH))

        # ---- stars, switching on one by one
        tw = 0.5 + 0.5 * np.sin(t * STAR_SP + STAR_PH)
        for x_, y_, w_, on in zip(STAR_X, STAR_Y, tw, STAR_ON):
            if not occ[y_, x_] and y_ < RIDGE_F[x_] - 1:
                v = 55 + 130 * w_
                blit(gl("*" if w_ > 0.93 else "." if w_ < 0.55 else "+", self.q((v * 0.82, v * 0.88, v))),
                     (x_ * CW, y_ * CH))

        # ---- lanterns (and reflections)
        for r_, c_ in zip(*np.nonzero(occ)):
            lv = level[r_, c_]
            surf.fill(BG, (c_ * CW, r_ * CH, CW, CH))
            blit(gl(RAMP[max(1, int(lv * ramp_n + 0.5))], self.q((cr[r_, c_], cg[r_, c_], cb[r_, c_]))),
                 (c_ * CW, r_ * CH))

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
                    shots += 1; pygame.image.save(screen, f"sky_lanterns_{shots}.png")
        dt = clock.tick(30) / 1000.0
        if not paused:
            t = (t + dt) % LOOP
        ren.frame(screen, t)
        pygame.display.set_caption(f"{TITLE}  {clock.get_fps():.0f} fps")
        pygame.display.flip()


if __name__ == "__main__":
    main()
