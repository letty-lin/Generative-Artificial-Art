"""ASCII Christmas Room, v2 — pine skirts drop down white-hot and cool to green, a gold garland winds round
the tree (white head, gold behind it), baubles pop out along it, little gifts land at the end.
Only a fireplace and its warm light are left of the room; everything in it is lit by the fire and the tree.

14-second seamless loop (the room stays, only the tree dissolves and grows again).

    0.5  the first skirt (top) drops and spreads; a new one follows every 0.38 s — white, then green
    4.2  the garland starts: a white head runs round the tree, leaving a gold ribbon behind it
    7.4  fairy lights twinkle on, baubles pop out along the garland, the star flashes at ~8.3
    9.0  three small gifts drop at the foot of the tree
   12.4  the tree dissolves, the room stays, the tree grows again

Keys: Space pause · R restart · S screenshot · Esc quit
Test: python christmas_room.py --shot 6.0 out.png   (headless single frame)
"""
import sys, os
import numpy as np

if "--shot" in sys.argv:
    os.environ["SDL_VIDEODRIVER"] = "dummy"
import pygame

pygame.font.init()

TITLE = "ASCII Christmas Room"
CW, CH, FONT_PX = 7, 11, 11
COLS, ROWS = 120, 92
NC = COLS * ROWS
W, H = COLS * CW, ROWS * CH
MONO = "consolas,menlo,dejavusansmono,couriernew,monospace"
HINT = "Space pause · R restart · S screenshot · Esc quit"
TAU = np.pi * 2
BG = (5, 9, 17)
DIM = (96, 104, 122)
LOOP = 14.0
TREE_CX, BASE_ROW = 81, 85
SCALE, CAM = 190.0, 9.0
CX_PX, BASE_PX = TREE_CX * CW, BASE_ROW * CH

# timeline
T_TIER0, T_TIER_STEP, T_DROP = 0.5, 0.38, 1.2
TG0, TGD = 4.2, 3.8                    # garland head: start, duration
T_STAR = 8.3
T_GIFTS = (9.0, 9.4, 9.75)
T_FADE = 12.4

WHITE = np.array((246.0, 250.0, 244.0))
GOLD = np.array((236.0, 190.0, 84.0))
WARM = np.array((255.0, 222.0, 150.0))
FIRE_T = np.array((1.0, 0.62, 0.30))
TREE_T = np.array((1.0, 0.80, 0.44))
AMB = np.array((0.20, 0.29, 0.42))

CHARS = " .,:;^&%#@*+=oO-|_~!'`/\\"
CI = {c: i for i, c in enumerate(CHARS)}
RAMP = np.array([CI[c] for c in " .,:;^&%#@"])


def fr(m):                      # angular speed that repeats exactly m times per loop
    return TAU * m / LOOP


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def rot_y(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def ease_back(x):
    x = np.clip(x, 0, 1) - 1
    return 1 + 2.70158 * x ** 3 + 1.70158 * x ** 2


# ------------------------------------------------------------------ tree geometry
NT = 9


def build_tiers():
    top, bot, rad = [], [], []
    for i in range(NT):
        u = i / (NT - 1)
        h = 0.43 + 0.12 * u
        t_ = 3.4 if i == 0 else bot[-1] + 0.34 * h
        top.append(t_); bot.append(t_ - h); rad.append(0.30 + 0.92 * u ** 0.95)
    sh = 0.22 - bot[-1]
    return np.array(top) + sh, np.array(bot) + sh, np.array(rad)


TOP, BOT, RAD = build_tiers()
YT = TOP[0]


def outer_radius(y):
    r = np.zeros_like(y)
    for i in range(NT):
        v = (TOP[i] - y) / (TOP[i] - BOT[i])
        ins = (v >= 0) & (v <= 1)
        r = np.maximum(r, np.where(ins, RAD[i] * (0.12 + 0.88 * np.clip(v, 0, 1) ** 0.9), 0))
    return r


def garland_pos(u, rib):
    y = YT - 0.20 - (YT - 0.20 - 0.45) * u
    ph = rib * np.pi + 0.4 + TAU * 3.6 * u
    r = outer_radius(y) * 1.045 + 0.012
    return np.stack([r * np.cos(ph), y, r * np.sin(ph)], 1), ph


def build_scene():
    rng = np.random.default_rng(7)
    S = {}
    # ---- needles (skirts) + trunk
    P, N, C, T0, DR, RS, DU = ([] for _ in range(7))
    for i in range(NT):
        n = int(900 + 2000 * RAD[i] / RAD[-1])
        v = rng.uniform(0, 1, n * 3)
        v = v[rng.uniform(0, 1, n * 3) < (0.12 + 0.88 * v ** 0.9)][:n]
        n = len(v)
        th = rng.uniform(0, TAU, n)
        ruf = 1 + (0.07 * np.sin(9 * th + 1.3 * i) + 0.04 * np.sin(5 * th + i)) * v ** 2.5
        rho = RAD[i] * (0.12 + 0.88 * v ** 0.9) * ruf * (1 - 0.10 * rng.uniform(0, 1, n) ** 2)
        y = TOP[i] - (TOP[i] - BOT[i]) * v - 0.06 * v ** 3 * np.maximum(0, np.sin(9 * th + 1.3 * i))
        P.append(np.stack([rho * np.cos(th), y, rho * np.sin(th)], 1))
        N.append(np.stack([np.cos(th), 0.55 + 0 * th, np.sin(th)], 1))
        C.append(np.array((38, 116, 68)) * rng.uniform(0.80, 1.20, (n, 1)) * (0.38 + 0.80 * v ** 1.4)[:, None])
        T0.append(T_TIER0 + T_TIER_STEP * i + 0.30 * v)
        DR.append(np.full(n, 1.4)); RS.append(np.full(n, 0.82)); DU.append(np.full(n, T_DROP))
    n = 260
    th = rng.uniform(0, TAU, n); y = rng.uniform(0, BOT[-1] + 0.1, n)
    P.append(np.stack([0.07 * np.cos(th), y, 0.07 * np.sin(th)], 1))
    N.append(np.stack([np.cos(th), 0 * th, np.sin(th)], 1))
    C.append(np.array((92, 62, 40)) * rng.uniform(0.8, 1.2, (n, 1)))
    T0.append(np.full(n, 0.3)); DR.append(np.zeros(n)); RS.append(np.zeros(n)); DU.append(np.full(n, 0.5))
    cat = np.concatenate
    S["tree"] = dict(P=cat(P), N=cat(N), C=cat(C), T0=cat(T0), DR=cat(DR), RS=cat(RS), DU=cat(DU))

    # ---- fairy lights (sparse twinkles on the skirt surface)
    n = 2400
    i = rng.integers(0, NT, n)
    v = rng.uniform(0.2, 1.0, n); th = rng.uniform(0, TAU, n)
    rho = RAD[i] * (0.12 + 0.88 * v ** 0.9) * 1.015
    y = TOP[i] - (TOP[i] - BOT[i]) * v
    S["lights"] = dict(P=np.stack([rho * np.cos(th), y, rho * np.sin(th)], 1), T0=rng.uniform(7.4, 9.6, n),
                       SP=fr(rng.integers(6, 23, n)), PH=rng.uniform(0, TAU, n))

    # ---- garland: two ribbons
    GP, GU, GPH = [], [], []
    for rib in (0, 1):
        n = 2600
        u = rng.uniform(0, 1, n)
        pos, _ = garland_pos(u, rib)
        pos = pos + np.stack([rng.normal(0, 0.008, n), rng.uniform(-0.035, 0.035, n), rng.normal(0, 0.008, n)], 1)
        GP.append(pos); GU.append(u); GPH.append(rng.uniform(0, TAU, n))
    S["garland"] = dict(P=cat(GP), U=cat(GU), PH=cat(GPH))

    # ---- baubles hung under the garland
    cols = [(196, 32, 50), (232, 184, 72), (240, 228, 200), (150, 24, 44)]
    BP, BC, BCEN, BT = [], [], [], []
    nb = 14
    for j in range(nb):
        u = np.linspace(0.08, 0.94, nb)[j]
        pos, ph = garland_pos(np.array([u]), j % 2)
        y = pos[0, 1] - 0.10
        r = outer_radius(np.array([y]))[0] * 1.03 + 0.035
        cen = np.array([r * np.cos(ph[0]), y, r * np.sin(ph[0])])
        rad = 0.075 + 0.045 * u
        vv = rng.normal(size=(90, 3)); vv /= np.linalg.norm(vv, axis=1, keepdims=True)
        BP.append(cen + vv * rad); BC.append(np.broadcast_to(cols[(j * 3) % 4] if j % 3 else cols[j % 4], (90, 3)))
        BCEN.append(np.broadcast_to(cen, (90, 3))); BT.append(np.full(90, TG0 + TGD * u + 0.45))
    S["orn"] = dict(P=cat(BP), C=cat(BC).astype(float), CEN=cat(BCEN), T0=cat(BT))

    # ---- gifts
    GFP, GFN, GFC, GFT, GFBOX = [], [], [], [], []
    boxes = [(-0.80, 1.05, 0.20, 0.34, (170, 30, 46), (232, 190, 84)),
             (1.10, 0.90, 0.17, 0.27, (226, 216, 190), (190, 34, 50)),
             (0.20, 1.50, 0.19, 0.31, (30, 92, 72), (232, 190, 84))]
    for b, (cx, cz, w, hh, col, rib) in enumerate(boxes):
        n = 420
        f = rng.integers(0, 5, n); a = rng.uniform(-1, 1, n); b2 = rng.uniform(0, 1, n); a2 = rng.uniform(-1, 1, n)
        pos = np.zeros((n, 3)); nrm = np.zeros((n, 3))
        for k, (px, pz, nx, nz) in enumerate([(1, 0, 1, 0), (-1, 0, -1, 0), (0, 1, 0, 1), (0, -1, 0, -1)]):
            m = f == k
            if px: pos[m] = np.stack([px * w + 0 * a[m], b2[m] * hh, a[m] * w], 1)
            else: pos[m] = np.stack([a[m] * w, b2[m] * hh, pz * w + 0 * a[m]], 1)
            nrm[m] = (nx, 0, nz)
        m = f == 4
        pos[m] = np.stack([a[m] * w, hh + 0 * a[m], a2[m] * w], 1); nrm[m] = (0, 1, 0)
        band = np.where(f == 4, (np.abs(a) < 0.16) | (np.abs(a2) < 0.16), np.abs(a) < 0.16)
        colr = np.where(band[:, None], np.array(rib, float), np.array(col, float))
        # bow
        nbw = 40
        th = rng.uniform(0, TAU, nbw); rr = rng.uniform(0.05, 0.16, nbw) * w / 0.2
        bow = np.stack([rr * np.cos(th) * 1.3, hh + 0.03 + 0.05 * np.abs(np.sin(th * 2)) * rr / 0.1, rr * np.sin(th) * 0.5], 1)
        pos = np.concatenate([pos, bow]); nrm = np.concatenate([nrm, np.tile((0, 1, 0.3), (nbw, 1))])
        colr = np.concatenate([colr, np.tile(np.array(rib, float), (nbw, 1))])
        pos[:, 0] += cx; pos[:, 2] += cz
        GFP.append(pos); GFN.append(nrm); GFC.append(colr)
        GFT.append(np.full(len(pos), T_GIFTS[b]))
    S["gift"] = dict(P=cat(GFP), N=cat(GFN), C=cat(GFC), T0=cat(GFT))

    # ---- star (flat, faces the camera)
    n = 240
    ph = rng.uniform(0, TAU, n)
    rs = 0.075 + 0.075 * (0.5 + 0.5 * np.cos(5 * (ph - np.pi / 2))) ** 1.2
    rr = rs * np.sqrt(rng.uniform(0, 1, n))
    S["star"] = dict(P=np.stack([rr * np.cos(ph), rr * np.sin(ph), 0.03 + 0 * ph], 1))
    return S


SCENE = build_scene()
_rn = np.random.default_rng(11)
CN = _rn.uniform(0, 1, NC)
YY, XX = np.divmod(np.arange(NC), COLS)
YY = YY.astype(float); XX = XX.astype(float)

# snow: seamless (period of the fall = 96 rows = one loop for 'far', two for 'near')
S_FAR = dict(x0=_rn.uniform(0, COLS, 70), ph=_rn.uniform(0, 1, 70), m=_rn.integers(1, 4, 70), wph=_rn.uniform(0, TAU, 70))
S_NEAR = dict(x0=_rn.uniform(0, COLS, 34), ph=_rn.uniform(0, 1, 34), m=_rn.integers(1, 4, 34), wph=_rn.uniform(0, TAU, 34))
FLAME_N = 300
F_X0 = np.clip(20 + _rn.normal(0, 5.5, FLAME_N), 9, 31)
F_PH = _rn.uniform(0, 1, FLAME_N)
F_SP = _rn.integers(8, 17, FLAME_N) / 8.4
F_WPH = _rn.uniform(0, TAU, FLAME_N)
F_H = _rn.uniform(10, 21, FLAME_N) * (1 - ((F_X0 - 20) / 13) ** 2 * 0.6)

# light fields (static shape; scaled per frame)
GF0 = np.clip(np.exp(-(((XX - 20) / 20) ** 2 + ((YY - 74) / 18) ** 2)) + 0.5 * np.exp(-(((XX - 22) / 26) ** 2 + ((YY - 88) / 4) ** 2)), 0, 1)
GT0 = np.clip(0.8 * np.exp(-(((XX - TREE_CX) / 30) ** 2 + ((YY - 56) / 28) ** 2))
              + 0.7 * np.exp(-(((XX - TREE_CX) / 30) ** 2 + ((YY - 88) / 4) ** 2)), 0, 1)


# --------------------------------------------------------------- the static room
def build_room():
    rng = np.random.default_rng(2)
    code = np.zeros(NC, np.int32); alb = np.zeros((NC, 3))

    def put(c, r, ch, a):
        if 0 <= c < COLS and 0 <= r < ROWS:
            i = r * COLS + c
            code[i] = CI[ch]; alb[i] = a

    for r in range(0, 86):                                    # faint wall texture
        for c in range(COLS):
            x = rng.uniform()
            if x < 0.040: put(c, r, ".", (125, 152, 170))
            elif x < 0.048: put(c, r, ":", (100, 125, 145))
    for c in range(0, 45):                                    # mantel
        put(c, 52, "=", (160, 122, 76)); put(c, 53, "#", (95, 70, 44))
    for r in range(54, 84):                                   # bricks
        for c in range(0, 43):
            if 6 <= c <= 34 and 62 <= r <= 83:
                if rng.uniform() < 0.55:                       # the dark inside of the fireplace
                    put(c, r, ":" if rng.uniform() < 0.6 else ".", (118, 84, 70))
                continue
            seam = (r % 3 == 0) or ((c + 3 * ((r // 3) % 2)) % 6 == 0)
            if seam: put(c, r, "-", (84, 74, 70))
            else: put(c, r, "#", np.array((150, 112, 98)) * rng.uniform(0.82, 1.15))
    for r in (60, 61):                                        # stone lintel
        for c in range(4, 37):
            put(c, r, "#", (146, 134, 118))
    for c in range(9, 33):                                    # logs
        put(c, 82, "=", (104, 66, 38)); put(c, 81, "-", (70, 44, 26))
    for r in (84, 85):                                        # hearth
        for c in range(0, 47):
            put(c, r, "-" if c % 5 == 0 else "#", (150, 142, 128))
    for r in range(86, ROWS):                                 # floor
        for c in range(COLS):
            if r % 2 == 0: put(c, r, "=", np.array((96, 80, 66)) * rng.uniform(0.85, 1.1))
            elif rng.uniform() < 0.5: put(c, r, rng.choice(["-", ".", "~"]), (84, 70, 58))
    idx = np.nonzero(code)[0]
    return idx, code[idx], alb[idx]


R_IDX, R_CODE, R_ALB = build_room()


# --------------------------------------------------------------- rendering
class Renderer:
    def __init__(self):
        self.font = pygame.font.SysFont(MONO, FONT_PX)
        self.small = pygame.font.SysFont(MONO, 12)
        self.cache = {}

    def glyph(self, k):
        s = self.cache.get(k)
        if s is None:
            c, rem = divmod(k, 13824)
            r, g, b = rem // 576, (rem // 24) % 24, rem % 24
            s = self.cache[k] = self.font.render(CHARS[c], True, (min(255, r * 11 + 5), min(255, g * 11 + 5), min(255, b * 11 + 5)))
        return s

    # ---------- the tree layer (returns full-grid code / rgb arrays)
    def tree_layer(self, t, ft, glow, fl):
        S = SCENE
        tcode = np.zeros(NC, np.int32); trgb = np.zeros((NC, 3))
        M = rot_y(0.30 * np.sin(fr(1) * t))
        Qs, Rs, Ks = [], [], []

        def shade(Nr):
            return np.clip(0.38 + 0.5 * Nr[:, 2] + 0.28 * Nr[:, 1], 0, 1)

        def add(Q, Nn, rgb, kind):
            Nr = Nn @ M.T
            Qs.append(Q); Rs.append(rgb(shade(Nr), Nr)); Ks.append(np.full(len(Q), kind))

        # skirts + trunk
        G = S["tree"]; m = t > G["T0"]
        if m.any():
            q = np.clip((t - G["T0"][m]) / G["DU"][m], 0, 1); p = 1 - (1 - q) ** 3
            Q = G["P"][m].copy(); s = 1 - G["RS"][m] * (1 - p)
            Q[:, 0] *= s; Q[:, 2] *= s; Q[:, 1] += G["DR"][m] * (1 - p)
            hot = (1 - q) ** 1.4; base = G["C"][m]

            def rgb(sh, Nr, base=base, hot=hot):
                c = base * (0.5 + 0.8 * sh)[:, None]
                c = c * (1 - hot)[:, None] + WHITE * (hot * (0.65 + 0.35 * sh))[:, None]
                c = c + GOLD * (glow * 0.22 * sh)[:, None] + np.array((230, 120, 50)) * (0.09 * fl * np.clip(-Nr[:, 0], 0, 1))[:, None]
                return c
            add(Q, G["N"][m], rgb, 0)

        # baubles
        G = S["orn"]; m = t >= G["T0"]
        if m.any():
            x = (t - G["T0"][m]) / 0.5; sc = ease_back(x)[:, None]
            cen = G["CEN"][m]; Q = cen + (G["P"][m] - cen) * sc
            Q[:, 1] += 0.012 * np.sin(fr(3) * t + cen[:, 0] * 5) * np.clip(x - 1, 0, 1)
            flash = np.exp(-(t - G["T0"][m]) / 0.3); base = G["C"][m]
            Nn = G["P"][m] - cen

            def rgb(sh, Nr, base=base, flash=flash):
                c = base * (0.45 + 0.9 * sh)[:, None] + GOLD * (0.10 * glow)
                c = c + WHITE * ((sh > 0.9) * 0.55)[:, None]
                return c * (1 - 0.9 * flash)[:, None] + WHITE * (0.9 * flash)[:, None]
            add(Q, Nn, rgb, 2)

        # gifts
        G = S["gift"]; m = t >= G["T0"]
        if m.any():
            tt = t - G["T0"][m]; q = np.clip(tt / 0.7, 0, 1)
            dy = 2.6 * (1 - q ** 2) + np.where((tt > 0.7) & (tt < 1.1), 0.12 * np.sin(np.pi * (tt - 0.7) / 0.4), 0)
            Q = G["P"][m].copy(); Q[:, 1] += dy; base = G["C"][m]
            land = np.exp(-np.clip(tt - 0.7, 0, None) / 0.25) * (tt > 0.7)

            def rgb(sh, Nr, base=base, land=land):
                c = base * (0.40 + 0.8 * sh)[:, None] * (0.7 + 0.5 * glow) + np.array((230, 120, 50)) * (0.10 * fl * np.clip(-Nr[:, 0], 0, 1))[:, None]
                return c * (1 - 0.5 * land)[:, None] + WHITE * (0.5 * land)[:, None]
            add(Q, G["N"][m], rgb, 5)

        # star
        if t >= T_STAR:
            G = S["star"]; x = (t - T_STAR) / 0.5
            Q = G["P"] * ease_back(x) + np.array((0, YT + 0.12, 0))
            fl_s = np.exp(-(t - T_STAR) / 0.6)

            def rgb(sh, Nr, fl_s=fl_s):
                c = np.tile(np.array((255, 214, 112)) * (0.88 + 0.12 * np.sin(fr(9) * t)), (len(sh), 1))
                return c * (1 - 0.8 * fl_s) + WHITE * (0.8 * fl_s)
            add(Q, np.tile((0.0, 0.2, 1.0), (len(Q), 1)), rgb, 6)

        kcell = np.full(NC, -1); cnt_m = np.zeros(NC, np.int64); rgb_c = np.zeros((NC, 3)); zb = np.full(NC, -9.0)
        if Qs:
            Q = np.concatenate(Qs); R = np.concatenate(Rs); K = np.concatenate(Ks)
            col, row, z, ok = self.project(Q, M)
            idx = (row * COLS + col)[ok]; zz = z[ok]; order = np.argsort(zz); io = idx[order]
            zb[io] = zz[order]; kcell[io] = K[ok][order]; rgb_c[io] = R[ok][order]
            cnt_m = np.bincount(idx, minlength=NC)
        has = cnt_m > 0
        lum = rgb_c.max(1) / 255.0
        # needles & trunk: density ramp
        nd = has & (kcell == 0)
        rc = RAMP[np.clip((lum * 11.5).astype(int), 1, 9)]
        tcode[nd] = rc[nd]; trgb[nd] = rgb_c[nd]
        orn = has & (kcell == 2)
        tcode[orn] = np.where(lum[orn] > 0.75, CI["@"], np.where(lum[orn] > 0.45, CI["O"], CI["o"])); trgb[orn] = rgb_c[orn]
        gf = has & (kcell == 5)
        tcode[gf] = np.where(lum[gf] > 0.4, CI["#"], CI["%"]); trgb[gf] = rgb_c[gf]
        st = has & (kcell == 6)
        tcode[st] = np.where(lum[st] > 0.8, CI["@"], CI["*"]); trgb[st] = rgb_c[st]
        solid = orn | gf | st

        # fairy lights (hidden when behind the front skirts)
        G = S["lights"]; m = t >= G["T0"]
        if m.any():
            col, row, z, ok = self.project(G["P"][m], M); idx = row * COLS + col
            seen = ok & (z >= zb[np.where(ok, idx, 0)] - 0.12)
            ii = idx[seen]
            w = (0.55 + 0.45 * np.sin(t * G["SP"][m][seen] + G["PH"][m][seen])) * smooth((t - G["T0"][m][seen]) / 0.35) \
                * (1 + 1.4 * np.exp(-(t - G["T0"][m][seen]) * 5))
            cl = np.bincount(ii, minlength=NC); sl = np.bincount(ii, weights=w, minlength=NC)
            lv = np.clip(sl * 0.7, 0, 1)
            show = (cl > 0) & ~solid & (CN <= 0.30 + 0.55 * lv)
            ch = np.where(cl == 1, CI["."], np.where(cl == 2, CI[":"], np.where(cl == 3, CI["*"], CI["+"])))
            colr = WARM * (0.4 + 0.6 * lv)[:, None] + (np.array((255, 248, 225)) - WARM) * (np.maximum(0, lv - 0.7) * 2.5)[:, None]
            tcode[show] = ch[show]; trgb[show] = colr[show]

        # garland
        G = S["garland"]; Tp = TG0 + TGD * G["U"]; m = Tp <= t
        if m.any():
            col, row, z, ok = self.project(G["P"][m], M); idx = row * COLS + col
            seen = ok & (z >= zb[np.where(ok, idx, 0)] - 0.12)
            ii = idx[seen]; age = (t - Tp[m])[seen]
            hot = np.exp(-age / 0.4)
            cg = np.bincount(ii, minlength=NC); hg = np.bincount(ii, weights=hot, minlength=NC) / np.maximum(cg, 1)
            gold = GOLD * (0.82 + 0.18 * np.sin(fr(7) * t + G["PH"][m][seen]))[:, None]
            gr = np.stack([np.bincount(ii, weights=gold[:, k], minlength=NC) for k in range(3)], 1) / np.maximum(cg, 1)[:, None]
            gc = gr * (1 - hg)[:, None] + WHITE * hg[:, None]
            ch = np.where(cg == 1, CI[":"], np.where(cg == 2, CI["="], np.where(cg == 3, CI["%"], CI["#"])))
            ch = np.where(hg > 0.6, np.where(cg <= 2, CI["*"], CI["@"]), ch)
            show = (cg > 0) & ~orn & ~gf & ~st
            tcode[show] = ch[show]; trgb[show] = gc[show]
            # the bright head, with a little cross of light
            u = (t - TG0) / TGD
            if 0 < u < 1:
                for rib in (0, 1):
                    pos, _ = garland_pos(np.array([u]), rib)
                    col, row, z, ok = self.project(pos, M)
                    if ok[0] and z[0] >= zb[row[0] * COLS + col[0]] - 0.15:
                        c0, r0 = int(col[0]), int(row[0])
                        for dc, dr, chh, v in [(0, 0, "@", 1.0), (-1, 0, "+", 0.8), (1, 0, "+", 0.8), (0, -1, "+", 0.7),
                                               (0, 1, "+", 0.7), (-2, 0, ".", 0.6), (2, 0, ".", 0.6)]:
                            if 0 <= c0 + dc < COLS and 0 <= r0 + dr < ROWS:
                                i = (r0 + dr) * COLS + c0 + dc
                                tcode[i] = CI[chh]; trgb[i] = (255 * v, 250 * v, 232 * v)

        # light rays when the star appears
        if T_STAR <= t < T_STAR + 1.0:
            k = (t - T_STAR) / 1.0
            tx, ty = CX_PX / CW, (BASE_PX - (YT + 0.12) * SCALE) / CH
            for a in range(10):
                ang = a * TAU / 10 + 0.3
                for s in range(2, 10):
                    if s / 9 < k:
                        v = (1 - k) * (1 - s / 10)
                        c0, r0 = int(tx + np.cos(ang) * s * 1.8), int(ty + np.sin(ang) * s * 1.1)
                        if 0 <= c0 < COLS and 0 <= r0 < ROWS:
                            i = r0 * COLS + c0
                            tcode[i] = CI["*" if s < 4 else "+" if s < 7 else "."]; trgb[i] = (255 * v + 8, 232 * v + 8, 180 * v + 8)
        return tcode, trgb

    @staticmethod
    def project(Q, M):
        Qr = Q @ M.T
        f = CAM / (CAM - Qr[:, 2])
        px = CX_PX + Qr[:, 0] * SCALE * f
        py = BASE_PX - Qr[:, 1] * SCALE * f
        col = (px // CW).astype(np.int64); row = (py // CH).astype(np.int64)
        ok = (col >= 0) & (col < COLS) & (row >= 0) & (row < ROWS)
        return col, row, Qr[:, 2], ok

    def frame(self, surf, t):
        ft = 1 - smooth((t - T_FADE) / 1.0)
        glow = (0.35 * smooth((t - TG0) / TGD) + 0.65 * smooth((t - 7.4) / 2.4)) * ft \
            * (1 + 0.05 * np.sin(fr(3) * t) * smooth((t - 9) / 2))
        fl = 0.88 + 0.07 * np.sin(fr(20) * t) + 0.05 * np.sin(fr(37) * t + 1.0)
        Gf, Gt = GF0 * fl, GT0 * glow
        code = np.zeros(NC, np.int32); rgb = np.zeros((NC, 3))

        # room: every surface is lit by the cool ambient, the fire and the tree
        L = AMB + Gf[R_IDX, None] * FIRE_T * 1.7 + Gt[R_IDX, None] * TREE_T
        code[R_IDX] = R_CODE; rgb[R_IDX] = np.minimum(R_ALB * L, 255)

        # warm halos (dithered dots)
        v = Gf * 0.8 + Gt * 0.9
        em = (code == 0) & (CN < v * 0.6) & (v > 0.07)
        wf = Gf * 0.8 / (v + 1e-6)
        hc = np.array((235, 120, 52)) * wf[:, None] + np.array((240, 196, 104)) * (1 - wf)[:, None]
        rgb[em] = hc[em] * np.minimum(1, v[em] * 1.1)[:, None]; code[em] = CI["."]

        # far snow (behind everything)
        s = S_FAR
        r = ((s["ph"] * 96 + t * 96 / LOOP) % 96 - 2).astype(int)
        c = ((s["x0"] + 2 * np.sin(fr(s["m"]) * t + s["wph"])) % COLS).astype(int)
        ok = (r >= 0) & (r < ROWS); i = r[ok] * COLS + c[ok]; i = i[code[i] == 0]
        code[i] = CI["."]; rgb[i] = (95, 110, 135)

        # fire
        p = (t * F_SP * 0.6 + F_PH) % 1.0
        x = F_X0 + 1.4 * np.sin(p * 6 + F_WPH) * p + 0.6 * np.sin(fr(11) * t + F_WPH)
        rr = 80 - p * F_H * (0.85 + 0.15 * np.sin(fr(13) * t + F_PH * 9))
        o = np.argsort(-p)
        for k in o:
            cc, r_ = int(round(x[k])), int(round(rr[k]))
            if 0 <= cc < COLS and 0 <= r_ < ROWS:
                pp = p[k]
                if pp < 0.18: ch, colr = "#", (255, 246, 205)
                elif pp < 0.42: ch, colr = "*", (255, 200, 90)
                elif pp < 0.70: ch, colr = "^", (238, 130, 44)
                else: ch, colr = ".", (160, 56, 26)
                code[r_ * COLS + cc] = CI[ch]; rgb[r_ * COLS + cc] = np.array(colr) * min(1.0, fl)
        for cc in range(9, 33):                                  # embers on the logs
            if CN[81 * COLS + cc] < 0.5 + 0.3 * np.sin(fr(9) * t + cc):
                code[81 * COLS + cc] = CI["*"]; rgb[81 * COLS + cc] = (232, 96 + 40 * np.sin(fr(5) * t + cc), 30)

        # tree (dissolves into the room at the end of the loop)
        if t > 0.25:
            tcode, trgb = self.tree_layer(t, ft, glow, fl)
            keep = (tcode > 0) & (CN < ft + 0.001)
            code[keep] = tcode[keep]; rgb[keep] = trgb[keep] * ft ** 0.5

        # near snow (in front)
        s = S_NEAR
        r = ((s["ph"] * 96 + t * 2 * 96 / LOOP) % 96 - 2).astype(int)
        c = ((s["x0"] + 3 * np.sin(fr(s["m"]) * t + s["wph"])) % COLS).astype(int)
        ok = (r >= 0) & (r < ROWS); i = r[ok] * COLS + c[ok]
        code[i] = CI["*"]; rgb[i] = (205, 218, 236)

        # draw
        surf.fill(BG)
        sel = np.nonzero((code > 0) & (rgb.max(1) > 10))[0]
        q = np.clip((rgb[sel] / 11).astype(np.int64), 0, 23)
        keys = (code[sel] * 13824 + q[:, 0] * 576 + q[:, 1] * 24 + q[:, 2]).tolist()
        xs = ((sel % COLS) * CW).tolist(); ys = ((sel // COLS) * CH).tolist()
        g = self.glyph
        surf.blits([(g(k), (a, b)) for k, a, b in zip(keys, xs, ys)], False)
        surf.blit(self.small.render(f"{TITLE}   {HINT}", True, DIM), (10, H - 15))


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
                    shots += 1; pygame.image.save(screen, f"christmas_room_{shots}.png")
        dt = clock.tick(30) / 1000.0
        if not paused:
            t = (t + dt) % LOOP
        ren.frame(screen, t)
        pygame.display.set_caption(f"{TITLE}  {clock.get_fps():.0f} fps")
        pygame.display.flip()


if __name__ == "__main__":
    main()
