"""ASCII Lantern — storyboard version.

Timeline (seconds, loops):
   0.3  a thin cord lowers from the top of the black screen
   1.9  golden skeleton is drawn top-to-bottom, rib by rib
   5.7  red silk fills the lantern from the bottom like water
   7.9  the wick lights with a pop; the glow spreads outward
   8.4  tassel strands drop one by one, then start to sway
   0.3  stars, embers and far-away fireworks are there from the start
  12.0  a stream of sparks leaves one side, circles the lantern, forms 福
  21.0  fade out, then replay

Keys: Space pause · R restart · S screenshot · Esc quit
Test: python lantern_ascii.py --shot 12.0 out.png   (headless single frame)
"""
import sys, os
import numpy as np

if "--shot" in sys.argv:
    os.environ["SDL_VIDEODRIVER"] = "dummy"
import pygame

pygame.font.init()

TITLE = "ASCII Lantern"
CW, CH, FONT_PX = 9, 14, 15
COLS, ROWS = 88, 74
W, H = COLS * CW, ROWS * CH
MONO = "consolas,menlo,dejavusansmono,couriernew,monospace"
HINT = "Space pause · R restart · S screenshot · Esc quit"
RAMP = " .:-=+*#%@"
TAU = np.pi * 2
BG = (7, 8, 16)
DIM = (96, 104, 122)

RED, DEEP, GOLD, WARM = (214, 28, 32), (150, 14, 24), (255, 198, 72), (255, 170, 70)
FU_COL = (255, 222, 110)
SCALE = 190.0
PIVOT_PX = (W / 2, 74)
CAM = 9.0
PIVOT_Y = 0.82 + 0.16 + 0.95      # model height of the cord's top end
LOOP = 23.0
T_IGNITE, T_FADE = 7.9, 21.0

# kinds: 0 silk · 1 gold fittings · 2 cord · 3 tassel strand · 4 character · 6 ribs/hoops


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- geometry
def fu_mask():
    """Bitmap of the character 福 from any CJK font on the system."""
    for name in ("pingfangsc", "hiraginosansgb", "stheitimedium", "stheiti", "songtisc",
                 "arialunicodems", "notosanscjksc", "microsoftyahei", "simhei", "wenquanyimicrohei"):
        path = pygame.font.match_font(name)
        if not path:
            continue
        try:
            f = pygame.font.Font(path, 72)
            if f.metrics("福")[0] is None:
                continue
            a = pygame.surfarray.array_alpha(f.render("福", True, (255, 255, 255))).T > 110
            ys, xs = np.nonzero(a)
            if len(ys) > 200:
                return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        except Exception:
            continue
    return None


def build():
    rng = np.random.default_rng(11)
    P, N, C, S, K, T0, SC, DUR = ([] for _ in range(8))

    def add(p, n, c, t0, s=0.0, kind=0, sc=None, dur=0.0):
        p = np.asarray(p, float)
        n = np.asarray(n, float)
        n = n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)
        m = len(p)
        P.append(p); N.append(n)
        C.append(np.broadcast_to(np.asarray(c, float), p.shape))
        S.append(np.broadcast_to(np.asarray(s, float), (m,)).copy())
        K.append(np.full(m, kind))
        T0.append(np.broadcast_to(np.asarray(t0, float), (m,)).copy())
        SC.append(np.zeros((m, 3)) if sc is None else sc)
        DUR.append(np.full(m, dur))

    R, HH = 1.0, 0.82
    y_top, y_bot = HH * 0.97, -HH * 0.97

    def radius(y):
        return R * np.sqrt(np.clip(1 - (y / HH) ** 2, 0, 1)) ** 0.85

    def body_pt(theta, y):
        r = radius(y)
        return np.stack([r * np.cos(theta), y, r * np.sin(theta)], 1)

    def body_n(p):
        return np.stack([p[:, 0] / R ** 2, p[:, 1] / HH ** 2 * 0.6, p[:, 2] / R ** 2], 1)

    # silk: fills from the bottom up like water
    n = 11000
    th = rng.uniform(0, TAU, n)
    y = HH * np.cos(np.arccos(rng.uniform(-1, 1, n))) * 0.97
    p = body_pt(th, y)
    tone = rng.uniform(0, 1, (n, 1))
    frac = (y + HH) / (2 * HH)
    t0 = 5.7 + 2.0 * frac ** 0.9 + 0.12 * np.sin(4 * th + 1.0) + rng.uniform(0, 0.05, n)
    add(p, body_n(p), RED * (1 - tone) + np.array(DEEP) * tone, t0)

    # ribs, drawn top-to-bottom one after another
    for k in range(12):
        th = np.full(260, k * TAU / 12) + rng.normal(0, 0.004, 260)
        y = np.linspace(y_top, y_bot, 260)
        p = body_pt(th, y) * 1.012
        add(p, body_n(p), GOLD, 2.4 + k * 0.16 + 0.55 * (y_top - y) / (y_top - y_bot), kind=6)
    for j, yy in enumerate((0.52, 0.0, -0.52)):
        th = np.linspace(0, TAU, 420)
        p = body_pt(th, np.full(420, yy)) * 1.014
        add(p, body_n(p), GOLD, 4.8 + j * 0.3 + 0.45 * th / TAU, kind=6)

    # caps
    for sgn, base in ((1, 1.9), (-1, 5.0)):
        yc0, yc1 = sgn * HH * 0.93, sgn * (HH + 0.16)
        m = 1800
        th = rng.uniform(0, TAU, m)
        y = rng.uniform(min(yc0, yc1), max(yc0, yc1), m)
        p = np.stack([0.42 * np.cos(th), y, 0.42 * np.sin(th)], 1)
        add(p, np.stack([np.cos(th), np.zeros(m), np.sin(th)], 1), GOLD, base + rng.uniform(0, 0.4, m), kind=1)
        m = 700
        th = rng.uniform(0, TAU, m)
        r = 0.42 * np.sqrt(rng.uniform(0, 1, m))
        p = np.stack([r * np.cos(th), np.full(m, yc1), r * np.sin(th)], 1)
        add(p, np.tile([0, sgn, 0.0], (m, 1)), GOLD, base + 0.2 + rng.uniform(0, 0.4, m), kind=1)

    # cord (lowers from the top) and its bead
    m = 500
    yy = rng.uniform(HH + 0.16, PIVOT_Y, m)
    th = rng.uniform(0, TAU, m)
    p = np.stack([0.025 * np.cos(th), yy, 0.025 * np.sin(th)], 1)
    add(p, np.stack([np.cos(th), 0 * th, np.sin(th)], 1), (190, 150, 70),
        0.3 + 1.5 * (PIVOT_Y - yy) / 0.95, kind=2)
    sph = rng.normal(size=(260, 3)); sph /= np.linalg.norm(sph, axis=1, keepdims=True)
    yb = HH + 0.46
    add(sph * 0.075 + [0, yb, 0], sph, GOLD, 0.3 + 1.5 * (PIVOT_Y - yb) / 0.95, kind=1)

    # tassel
    y0, L = -(HH + 0.16), 1.05
    sph = rng.normal(size=(360, 3)); sph /= np.linalg.norm(sph, axis=1, keepdims=True)
    add(sph * 0.11 + [0, y0 - 0.12, 0], sph, GOLD, 7.0, s=0.08, kind=1)
    ring = np.linspace(0, TAU, 160)
    add(np.stack([0.095 * np.cos(ring), np.full(160, y0 - 0.30), 0.095 * np.sin(ring)], 1),
        np.stack([np.cos(ring), 0 * ring, np.sin(ring)], 1), GOLD, 7.3, s=0.2, kind=1)
    for i in range(46):
        a = rng.uniform(0, TAU)
        spread = rng.uniform(0.02, 0.17)
        s = rng.uniform(0.22, 1.0, 34)
        r = 0.04 + (spread - 0.04) * s
        ps = np.stack([r * np.cos(a), y0 - 0.2 - L * s, r * np.sin(a)], 1)
        col = np.array(RED) if rng.uniform() < 0.8 else np.array(GOLD)
        add(ps, np.stack([np.cos(a) * np.ones(34), 0 * s, np.sin(a) * np.ones(34)], 1), col,
            8.4 + i * 0.035 + 0.55 * s, s=s, kind=3)

    # the character 福, assembled from scattered points
    mask = fu_mask()
    if mask is not None:
        hh, ww = mask.shape
        rr, cc = np.nonzero(mask)
        rr = np.repeat(rr, 2); cc = np.repeat(cc, 2)
        u = (cc + rng.uniform(0, 1, len(cc))) / ww - 0.5
        v = 0.5 - (rr + rng.uniform(0, 1, len(rr))) / hh
        size = 1.15
        x, yv = u * size * ww / hh, v * size + 0.02
        z = np.sqrt(np.clip(radius(yv) ** 2 - x ** 2, 0, None)) + 0.02
        p = np.stack([x, yv, z], 1)
        add(p, body_n(p), FU_COL, 12.0 + rng.uniform(0, 1.0, len(p)), kind=4,
            sc=rng.normal(size=(len(p), 3)), dur=1.7)

    P = np.concatenate(P); N = np.concatenate(N); C = np.concatenate(C)
    S = np.concatenate(S); K = np.concatenate(K); T0 = np.concatenate(T0)
    SC = np.concatenate(SC); DUR = np.concatenate(DUR)
    FR = (K == 6) & (P[:, 2] > 0) & (np.abs(P[:, 0]) < 0.72)   # ribs/hoops behind the character
    P[:, 1] -= PIVOT_Y
    return P, N, C, S, K, T0, SC, DUR, FR


GEO = build()

_rng = np.random.default_rng(5)
STAR_X = _rng.integers(0, COLS, 240); STAR_Y = _rng.integers(0, ROWS, 240)
STAR_PH = _rng.uniform(0, TAU, 240); STAR_SP = _rng.uniform(0.6, 2.4, 240)
CELL_NOISE = _rng.uniform(0, 1, (ROWS, COLS))
N_EMBER = 46
EMB_X = _rng.uniform(-1.2, 1.2, N_EMBER); EMB_PH = _rng.uniform(0, 1, N_EMBER)
EMB_SP = _rng.uniform(0.05, 0.14, N_EMBER); EMB_WIG = _rng.uniform(0.2, 0.7, N_EMBER)

# far-away fireworks: launch time, x, burst row, radius, colour, particles
FW_COLS = [(255, 200, 90), (255, 110, 140), (120, 200, 255), (190, 255, 170), (255, 255, 255), (255, 150, 60)]
RISE, LIFE = 1.1, 1.8
_fr = np.random.default_rng(3)
FIREWORKS = []
for _i in range(13):
    m = 70
    FIREWORKS.append(dict(
        tl=1.2 + _i * 1.45 + _fr.uniform(0, 0.4),
        x=int(_fr.integers(8, COLS - 8)), row=int(_fr.integers(9, 30)), rad=_fr.uniform(5, 9),
        col=FW_COLS[_i % len(FW_COLS)],
        ang=_fr.uniform(0, TAU, m), spd=_fr.uniform(0.55, 1.0, m)))


def rot(ax, a):
    c, s = np.cos(a), np.sin(a)
    if ax == "y": return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    if ax == "z": return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


# ------------------------------------------------------------- rendering
class Renderer:
    def __init__(self):
        self.font = pygame.font.SysFont(MONO, FONT_PX)
        self.small = pygame.font.SysFont(MONO, 13)
        self.cache = {}
        self.fade = 1.0

    def glyph(self, ch, col):
        key = (ch, col)
        g = self.cache.get(key)
        if g is None:
            g = self.cache[key] = self.font.render(ch, True, col)
        return g

    def q(self, c):
        r, g, b = (int(np.clip(v * self.fade, 0, 255)) // 24 * 24 + 12 for v in c)
        return (min(r, 255), min(g, 255), min(b, 255))

    def frame(self, surf, t):
        surf.fill(BG)
        P, N, C, S, K, T0, SC, DUR, FR = GEO
        self.fade = 1 - smooth((t - T_FADE) / 1.6)
        ti = t - T_IGNITE
        ig = smooth(ti / 0.12)                                   # the pop
        pop = np.exp(-ti * 6) * 1.3 if ti > 0 else 0.0
        flick = 1 + ig * (0.07 * np.sin(t * 9) + 0.05 * np.sin(t * 23 + 1) + 0.03 * np.sin(t * 41))
        glow = (0.26 + 0.74 * ig + pop) * flick

        vis = (T0 <= t) & ~((K == 4) & (t < T0 + DUR) & (np.arange(len(T0)) % 6 != 0))   # thin sparks while in flight
        Q = P[vis].copy(); Nv = N[vis]; Cv = C[vis]; Kv = K[vis]; Sv = S[vis]; T0v = T0[vis]
        # character points fly in from scatter positions
        fm = Kv == 4
        if fm.any():                     # stream leaves the right edge, circles the lantern, settles into 福
            s_ = np.clip((t - T0v[fm]) / DUR[vis][fm], 0, 1)
            sc_ = SC[vis][fm]
            ang = TAU * 2.2 * s_ + sc_[:, 2] * 0.25
            rad_ = 1.4 + 0.12 * sc_[:, 0]
            w_ = smooth((s_ - 0.55) / 0.45)[:, None]
            orb = np.stack([rad_ * np.cos(ang), Q[fm][:, 1] + 0.18 * sc_[:, 1] * (1 - s_), rad_ * np.sin(ang)], 1)
            Q[fm] = orb * (1 - w_) + Q[fm] * w_
        # tassel sway
        amp = smooth((t - 9.3) / 2.0)
        sw = Sv ** 1.6 * amp
        Q[:, 0] += 0.20 * sw * np.sin(t * 2.1 - 2.4 * Sv)
        Q[:, 2] += 0.10 * sw * np.sin(t * 1.7 + 1.0 - 2.0 * Sv)

        A = 0.9 - 0.7 * smooth((t - 11.5) / 2.0)
        spin = A * np.sin(0.5 * t)
        pa = smooth((t - 6.5) / 3.0)
        pend = rot("z", 0.08 * pa * np.sin(t * 1.25)) @ rot("x", 0.06 * pa * np.sin(t * 1.05 + 1))
        M = pend @ rot("y", spin)
        Qr = Q @ M.T
        Nr = Nv @ M.T

        f = CAM / (CAM - Qr[:, 2])
        px = PIVOT_PX[0] + Qr[:, 0] * SCALE * f
        py = PIVOT_PX[1] - Qr[:, 1] * SCALE * f
        col = (px // CW).astype(int); row = (py // CH).astype(int)
        ok = (col >= 0) & (col < COLS) & (row >= 0) & (row < ROWS)
        idx = (row * COLS + col)[ok]
        z = Qr[ok, 2]; shade = np.clip(Nr[ok, 2], 0, 1)
        base = Cv[ok]; kind = Kv[ok]; age = (t - T0v[ok]); fr = FR[vis][ok]
        lit = np.where(kind == 0, 0.16 + 0.78 * shade ** 1.3,
              np.where(kind == 4, 1.2 + 0.3 * shade,
              np.where(kind == 6, 0.55 + 0.4 * shade, np.where(kind == 1, 0.55 + 0.4 * shade, 0.75))))
        lum = lit * np.where(kind == 4, 1.0, glow)
        lum = np.where(fr, lum * (1 - 0.65 * smooth((t - 12.4) / 1.0)), lum)
        lum = np.where(kind == 0, lum * (1 - 0.6 * smooth((t - 13.6) / 1.2)), lum)   # silk dims so 福 stands out
        flash = np.where(kind == 0, 0.0, np.exp(-np.clip(age, 0, None) * 7))
        lum = lum + 1.0 * flash
        rgb = base * lum[:, None] + np.array(WARM) * ((kind == 0) * shade ** 3 * 0.30 * glow)[:, None]
        rgb = rgb + np.array((255, 235, 190)) * (0.45 * flash)[:, None]

        # character: keep only cells where the strokes are dense, so 福 stays legible
        keep = np.ones(len(idx), bool)
        fu = (kind == 4) & (age > 1.75)
        if fu.any():
            fc = np.bincount(idx[fu], minlength=ROWS * COLS)
            thr = 0.3 * np.percentile(fc[fc > 0], 85)
            keep = ~(fu & (fc[idx] < thr))
        idx, z, lum, rgb = idx[keep], z[keep], lum[keep], rgb[keep]
        order = np.argsort(z)
        idx_o = idx[order]
        cnt = np.bincount(idx, minlength=ROWS * COLS).reshape(ROWS, COLS)
        cr = np.zeros(ROWS * COLS); cg = cr.copy(); cb = cr.copy(); cl = cr.copy()
        cr[idx_o] = rgb[order, 0]; cg[idx_o] = rgb[order, 1]; cb[idx_o] = rgb[order, 2]; cl[idx_o] = lum[order]
        cr, cg, cb, cl = [a.reshape(ROWS, COLS) for a in (cr, cg, cb, cl)]
        cov = np.clip(cnt / 3.0, 0, 1) ** 0.6
        level = np.clip(cl * 0.95 * cov + (cnt > 0) * 0.12, 0, 0.999)
        occ = cnt > 0

        # lantern centre in pixels (halo + shock ring)
        cxp, cyp = PIVOT_PX[0], PIVOT_PX[1] + PIVOT_Y * SCALE
        yy, xx = np.mgrid[0:ROWS, 0:COLS]
        dxp, dyp = (xx + 0.5) * CW - cxp, (yy + 0.5) * CH - cyp
        rad = 0.25 + 0.75 * smooth(ti / 2.2)
        d2 = (dxp / 270.0) ** 2 + (dyp / 380.0) ** 2
        halo = np.exp(-d2 / rad ** 2 * 1.6) * 0.55 * glow * ig * 0.8
        blit = surf.blit
        ramp_n = len(RAMP) - 1
        gl = self.glyph

        for r_, c_ in zip(*np.nonzero(~occ & (halo > 0.03))):
            if CELL_NOISE[r_, c_] < halo[r_, c_] * 1.6 + 0.02 * np.sin(t * 3 + CELL_NOISE[r_, c_] * 30):
                k = 1 if halo[r_, c_] < 0.2 else 2 if halo[r_, c_] < 0.38 else 3
                h = min(1.0, halo[r_, c_] * 2.2)
                blit(gl(RAMP[k], self.q((120 * h + 30, 36 * h + 14, 30 * h + 14))), (c_ * CW, r_ * CH))

        if 0 < ti < 1.2:                                         # expanding shock ring
            dist = np.hypot(dxp, dyp)
            rr_ = ti * 720
            ring = np.abs(dist - rr_) < 16
            for r_, c_ in zip(*np.nonzero(ring & ~occ)):
                v = 1 - ti / 1.2
                blit(gl(":" if v > 0.5 else ".", self.q((255 * v, 190 * v, 90 * v))), (c_ * CW, r_ * CH))

        sf = 0.75 + 0.25 * smooth((t - 7.8) / 2.5)
        if sf > 0:
            tw = 0.5 + 0.5 * np.sin(t * STAR_SP + STAR_PH)
            for x_, y_, w_ in zip(STAR_X, STAR_Y, tw):
                if not occ[y_, x_]:
                    v = (60 + 120 * w_) * sf
                    blit(gl("*" if w_ > 0.92 else "." if w_ < 0.6 else "+", self.q((v * 0.8, v * 0.85, v))),
                         (x_ * CW, y_ * CH))

        def put(c_, r_, ch, colr, v=1.0):
            if 0 <= c_ < COLS and 0 <= r_ < ROWS and not occ[r_, c_]:
                blit(gl(ch, self.q((colr[0] * v, colr[1] * v, colr[2] * v))), (c_ * CW, r_ * CH))

        for fw in FIREWORKS:                                     # far fireworks
            tau = t - fw["tl"]
            if tau < 0 or tau > RISE + LIFE:
                continue
            if tau < RISE:                                       # rocket climbing, small
                u = tau / RISE
                for j in range(6):
                    uj = max(0.0, u - j * 0.035)
                    ry = (ROWS - 3) - ((ROWS - 3) - fw["row"]) * (1 - (1 - uj) ** 2)
                    put(fw["x"] + int(np.sin(uj * 9) * 0.6), int(ry), "*" if j == 0 else ":" if j < 3 else ".",
                        (255, 220, 160), 1.0 - j * 0.15)
            else:                                                # bloom: small -> big, then fall and fade
                b = tau - RISE
                grow = 1 - np.exp(-3.4 * b)
                v = (1 - b / LIFE) ** 1.2
                if b < 0.12:
                    put(fw["x"], fw["row"], "@", (255, 255, 255))
                for a_, s_ in zip(fw["ang"], fw["spd"]):
                    rr = fw["rad"] * s_ * grow
                    cx_ = fw["x"] + int(round(np.cos(a_) * rr * 1.55))
                    cy_ = fw["row"] + int(round(np.sin(a_) * rr + 2.4 * b * b))
                    put(cx_, cy_, "*" if v > 0.65 else "+" if v > 0.35 else ".", fw["col"], 0.3 + 0.7 * v)

        ef = smooth((t - 0.3) / 1.5)
        if ef > 0:                                               # embers rising
            ccx, ccy = cxp / CW, cyp / CH
            for i in range(N_EMBER):
                ph = (t * EMB_SP[i] + EMB_PH[i]) % 1.0
                ex = ccx + (EMB_X[i] * 14 + np.sin(t * 1.3 + EMB_PH[i] * 20) * EMB_WIG[i] * 8) * (0.6 + ph)
                ey = ccy + 6 - ph * 62
                v = (1 - ph) * ef
                put(int(ex), int(ey), "*" if v > 0.6 else ".", (255, 170, 60), v)

        for r_, c_ in zip(*np.nonzero(occ)):                     # the lantern itself
            lv = level[r_, c_]
            ch = RAMP[max(1, int(lv * ramp_n + 0.5))]
            blit(gl(ch, self.q((cr[r_, c_], cg[r_, c_], cb[r_, c_]))), (c_ * CW, r_ * CH))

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
                    shots += 1; pygame.image.save(screen, f"lantern_{shots}.png")
        dt = clock.tick(30) / 1000.0
        if not paused:
            t = (t + dt) % LOOP
        ren.frame(screen, t)
        pygame.display.set_caption(f"{TITLE}  {clock.get_fps():.0f} fps")
        pygame.display.flip()


if __name__ == "__main__":
    main()
