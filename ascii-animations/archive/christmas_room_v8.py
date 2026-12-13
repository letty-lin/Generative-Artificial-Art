"""ASCII Christmas Room, v4 — the pine tree grows from the bottom up, one ring after another: each tier sweeps round
white-hot and cools to green. A bright white ribbon then winds up the tree (rippling, shimmering, loose ends fluttering),
baubles pop out along it and a star flashes on top. The tree stays; there is no loop, everything keeps moving.
The tree has depth (alternating tiers, contact shadows, outlines drawn as | - / \\ _) and a light-green fringe that sways.
The fireplace fire is a heat field drawn from brightness pools of characters, with its silhouette outlined.

    0.5  the bottom skirt grows round; a new tier follows every 0.38 s, up to the top
    4.2  the ribbon starts at the foot of the tree and winds upward
    0.3  a white-hot ring spreads under the tree and cools to a red velvet skirt
    5.0  a dark pine swag runs along the mantel, then garlands hang down both sides of the fireplace
    6.4  a red stocking hangs from the middle of the swag
    8.6  two white deer start bounding through the background, far to near, for ever
    7.4  fairy lights twinkle on, white glints on the greenery, baubles pop out along the ribbon, the star flashes at ~8.3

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
T_SPARK = 7.4                           # white glints on the greenery start
HOLD = True                            # no loop: the tree grows once and stays (periodic motion uses LOOP)

WHITE = np.array((246.0, 250.0, 244.0))
GOLD = np.array((236.0, 190.0, 84.0))
LG = np.array((120.0, 238.0, 130.0))      # light green: tree edge, fringe
RIBBON = np.array((236.0, 244.0, 255.0))  # silvery white ribbon
WARM = np.array((255.0, 222.0, 150.0))
FIRE_T = np.array((1.0, 0.62, 0.30))
TREE_T = np.array((1.0, 0.80, 0.44))
AMB = np.array((0.20, 0.29, 0.42))

CHARS = " .,:;^&%#@*+=oO-|_~!'`/\\x8"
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
    P, N, C, T0, DR, RS, DU, V, I, AMP, PH, TIP = ([] for _ in range(12))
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
        tone = 0.90 + 0.20 * (i % 2)                       # alternate light / dark tiers: depth
        C.append(np.array((40, 128, 72)) * tone * rng.uniform(0.80, 1.20, (n, 1)) * (0.38 + 0.80 * v ** 1.4)[:, None])
        T0.append(T_TIER0 + T_TIER_STEP * (NT - 1 - i) + 0.32 * th / TAU + 0.08 * v)     # bottom tier first, sweeping round
        DR.append(np.full(n, -0.35)); RS.append(np.full(n, 0.82)); DU.append(np.full(n, T_DROP))
        V.append(v); I.append(np.full(n, i)); AMP.append(0.022 * v ** 2); PH.append(1.3 * i + th); TIP.append(np.zeros(n, bool))
        # light-green fringe hanging off the rim of the skirt: these are the ones that sway
        nt = int(380 + 700 * RAD[i] / RAD[-1])
        th = rng.uniform(0, TAU, nt)
        vt = 1.0 - 0.14 * rng.uniform(0, 1, nt) ** 1.6
        spike = np.abs(np.sin(6.5 * th + 1.7 * i + 1.0)) ** 0.7 * rng.uniform(0.4, 1.0, nt)
        rho = RAD[i] * (0.12 + 0.88 * vt ** 0.9) * (1.02 + 0.09 * spike)
        y = TOP[i] - (TOP[i] - BOT[i]) * vt - 0.07 * spike
        P.append(np.stack([rho * np.cos(th), y, rho * np.sin(th)], 1))
        N.append(np.stack([np.cos(th), 0.15 + 0 * th, np.sin(th)], 1))
        C.append(np.array((78, 168, 92)) * rng.uniform(0.85, 1.10, (nt, 1)))
        T0.append(T_TIER0 + T_TIER_STEP * (NT - 1 - i) + 0.32 * th / TAU + 0.08 * vt)
        DR.append(np.full(nt, -0.35)); RS.append(np.full(nt, 0.82)); DU.append(np.full(nt, T_DROP))
        V.append(vt); I.append(np.full(nt, i)); AMP.append(0.040 + 0.030 * spike); PH.append(1.3 * i + th); TIP.append(np.ones(nt, bool))
    n = 260
    th = rng.uniform(0, TAU, n); y = rng.uniform(0, BOT[-1] + 0.1, n)
    P.append(np.stack([0.07 * np.cos(th), y, 0.07 * np.sin(th)], 1))
    N.append(np.stack([np.cos(th), 0 * th, np.sin(th)], 1))
    C.append(np.array((92, 62, 40)) * rng.uniform(0.8, 1.2, (n, 1)))
    T0.append(np.full(n, 0.3)); DR.append(np.zeros(n)); RS.append(np.zeros(n)); DU.append(np.full(n, 0.5))
    V.append(np.zeros(n)); I.append(np.full(n, NT)); AMP.append(np.zeros(n)); PH.append(np.zeros(n)); TIP.append(np.zeros(n, bool))
    cat = np.concatenate
    S["tree"] = dict(P=cat(P), N=cat(N), C=cat(C), T0=cat(T0), DR=cat(DR), RS=cat(RS), DU=cat(DU),
                     V=cat(V), I=cat(I), AMP=cat(AMP), PH=cat(PH), TIP=cat(TIP))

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
        pos = pos + np.stack([rng.normal(0, 0.008, n), rng.uniform(-0.024, 0.024, n), rng.normal(0, 0.008, n)], 1)
        GP.append(pos); GU.append(u); GPH.append(rng.uniform(0, TAU, n))
    S["garland"] = dict(P=cat(GP), U=cat(GU), PH=cat(GPH))

    # ---- loose ribbon ends that hang from the bottom of each garland and flutter
    TB, TS, TPH, TT = [], [], [], []
    for rib in (0, 1):
        n = 200
        s = rng.uniform(0, 1, n)
        base, _ = garland_pos(np.array([1.0]), rib)
        TB.append(base + np.stack([rng.normal(0, 0.012, n), -0.62 * s, rng.normal(0, 0.012, n)], 1))
        TS.append(s); TPH.append(rng.uniform(0, TAU, n) + rib * 2.0); TT.append(TG0 + 0.15 + 0.9 * s)
    S["tail"] = dict(P=cat(TB), S=cat(TS), PH=cat(TPH), T0=cat(TT))

    # ---- baubles hung under the garland (bright red / green / gold / white)
    RED_B, GREEN_B, GOLD_B, SNOW_B = (255, 56, 70), (64, 236, 118), (255, 214, 86), (250, 246, 236)
    cols = [RED_B, GREEN_B, GOLD_B, RED_B, GREEN_B, SNOW_B]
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
        BP.append(cen + vv * rad); BC.append(np.broadcast_to(cols[j % 6], (90, 3)))
        BCEN.append(np.broadcast_to(cen, (90, 3))); BT.append(np.full(90, TG0 + TGD * (1 - u) + 0.45))
    S["orn"] = dict(P=cat(BP), C=cat(BC).astype(float), CEN=cat(BCEN), T0=cat(BT))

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
# fire: a cloud of rising particles, summed per cell into a heat field (see Renderer.fire)
_f = np.random.default_rng(17)
FN = 2200
FT = _f.integers(0, 6, FN)                      # which tongue of flame the particle belongs to
TC = np.array([-7.5, -4.5, -1.5, 1.5, 4.5, 7.5]) * 0.95 + 20
TH0 = np.array([8.0, 13.0, 18.5, 14.5, 17.0, 9.5])
TPH = np.array([0.3, 2.1, 4.0, 1.2, 5.1, 3.3])
TM = np.array([3, 5, 4, 6, 3, 5])
FX0 = TC[FT] + _f.normal(0, 1.7, FN)
FPH = _f.uniform(0, 1, FN)
FK = _f.integers(7, 15, FN)                      # cycles per loop, so the flame repeats seamlessly
FW = _f.uniform(0, TAU, FN)
FSW = _f.integers(2, 6, FN)
FU = _f.uniform(0.65, 1.0, FN)
SN = 40
SX = _f.normal(0, 1, SN); SPH = _f.uniform(0, 1, SN); SK = _f.integers(2, 5, SN); SW = _f.uniform(0, TAU, SN)
HASH = ((YY * 7919 + XX * 104729) % 9973).astype(int)
# character pools, dark -> bright; the hash picks one per cell and the clock shifts it, so the fill shimmers
POOL = np.array([[CI[c] for c in p] for p in (".,'`.,'`", ":;^~:;^~", "*+=ox*+=", "#%@&8#%@")])
HEAT_STOPS = np.array([0.10, 0.40, 0.70, 1.00, 1.25])
HEAT_RGB = np.array([(150, 40, 22), (232, 88, 30), (255, 168, 58), (255, 232, 165), (255, 252, 232)], float)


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


# --------------------------------------------------------------- greenery: garlands and stocking
# Each piece is a bundle of strands braided round a path (in screen pixels). Every point has a time at which a
# white-hot line reaches it; after that it cools to green, and its leaves sprout a moment later.
def build_strands(path, K, half_w, turns, n, t0, dur, stag, qk, leaf, seed, a0, a1, nspark):
    rng = np.random.default_rng(seed)
    P, Z, T0, C, LF, A, PH, Q = ([] for _ in range(8))

    def add(p, z, t, c, lf, amp, ph, q):
        P.append(p); Z.append(z); T0.append(t); C.append(c); LF.append(np.full(len(p), lf)); A.append(amp); PH.append(ph); Q.append(q)

    for k in range(K):
        s = rng.uniform(0, 1, n)
        ctr, nor, tan = path(s)
        phi = TAU * turns * s + TAU * k / K + rng.normal(0, 0.08, n)
        pos = ctr + nor * (half_w * np.cos(phi))[:, None]
        sh = (0.5 + 0.5 * np.sin(phi))[:, None]
        q = qk(s, k)
        tt = t0 + stag * k + dur * q
        amp = a0 + a1 * s
        ph0 = rng.uniform(0, TAU, n)
        z = half_w * np.sin(phi)
        add(pos, z, tt, np.array((30, 98, 60)) * rng.uniform(0.85, 1.15) * (0.30 + 0.95 * sh), False, amp, ph0, q)
        for sgn in (-1, 1):
            ang = rng.uniform(0.3, 1.2, n) * rng.choice([-1, 1], n)
            d = sgn * nor * np.cos(ang)[:, None] + tan * np.sin(ang)[:, None]
            lp = pos + d * (rng.uniform(0.4, 1.0, n) * leaf)[:, None]
            add(lp, z + rng.normal(0, 2, n), tt + 0.12, np.array((46, 130, 76)) * rng.uniform(0.85, 1.15) * (0.30 + 0.95 * sh), True, amp + 1.5, ph0, q)
    cat_ = np.concatenate
    lf = cat_(LF)
    sp = rng.choice(np.flatnonzero(~lf), nspark, replace=False)
    return dict(P=cat_(P), Z=cat_(Z), T0=cat_(T0), C=cat_(C), A=cat_(A), PH=cat_(PH), Q=cat_(Q),
                SP=sp, SPH=rng.uniform(0, TAU, nspark), SM=rng.integers(3, 10, nspark))


def hang_path(x0, y0, length, ph):
    def f(s):
        n = len(s)
        ctr = np.stack([x0 + 4 * np.sin(TAU * 1.2 * s + ph), y0 + length * s], 1)
        return ctr, np.tile((1.0, 0.0), (n, 1)), np.tile((0.0, 1.0), (n, 1))
    return f


def swag_path(xa, xb, y0, sag):
    def f(s):
        n = len(s)
        ctr = np.stack([xa + (xb - xa) * s, y0 + sag * np.sin(np.pi * s)], 1)
        return ctr, np.tile((0.0, 1.0), (n, 1)), np.tile((1.0, 0.0), (n, 1))
    return f


GARLAND_EDGE = np.array((66.0, 150.0, 90.0))


def with_edge(ob, edge):
    ob["EDGE"] = np.array(edge, float)
    return ob


def build_stocking(hx, hy, t0, dur):
    """One Santa stocking hanging from (hx, hy): a red loop, a fat white cuff, a leg that narrows to the ankle,
    and a rounded foot turned to the right (after the reference photo)."""
    rng = np.random.default_rng(21)
    p = rng.uniform((-16, -12), (40, 63), (4200, 2))
    x, y = p[:, 0], p[:, 1]
    cuff = (np.abs(x) <= 14) & (y >= 0.08 * x) & (y <= 10 + 0.08 * x)
    leg = (y > 8) & (y <= 50) & (np.abs(x) <= 10.5 - 0.06 * np.clip(y - 8, 0, None))
    foot = (((x - 15) / 24) ** 2 + ((y - 50) / 12) ** 2) <= 1
    ring = np.hypot(x, y + 6) <= 5.5
    loop = ring & (np.hypot(x, y + 6) >= 2.6)
    inside = cuff | leg | foot | loop
    x, y, cuff, loop = x[inside], y[inside], cuff[inside], loop[inside]
    n = len(x)
    # velvet: a soft light stripe down the leg, darker toward the back edge
    sh = 0.80 + 0.32 * np.exp(-((x + 3) / 5.5) ** 2) - 0.12 * np.clip(x / 30, 0, 1) + rng.normal(0, 0.05, n)
    col = np.array((238.0, 34.0, 56.0)) * sh[:, None]
    col[cuff] = np.array((248.0, 246.0, 240.0)) * (0.86 + 0.14 * rng.uniform(0, 1, cuff.sum()))[:, None]
    q = (y + 12) / 75.0
    return with_edge(dict(P=np.stack([hx + 1.5 * x, hy + 1.5 * y], 1), Z=np.zeros(n), T0=t0 + dur * q, C=col,
                          A=0.4 + 3.2 * q, PH=np.full(n, 0.6) + 0.3 * q, Q=q,
                          SP=np.zeros(0, int), SPH=np.zeros(0), SM=np.zeros(0, int)), (255, 96, 110))


# deer: white, leaping (after the reference silhouettes). Built from ellipses and line segments in a local frame,
# y up, facing right, origin at the middle of the body. Legs tuck on take-off and landing and stretch at the top.
def _ell(rng, cx, cy, rx, ry, dens=1.0):
    n = max(int(np.pi * rx * ry * dens), 4)
    a = rng.uniform(0, TAU, n); r = np.sqrt(rng.uniform(0, 1, n))
    return np.stack([cx + rx * r * np.cos(a), cy + ry * r * np.sin(a)], 1)


def _seg(rng, p0, p1, thick, dens=1.0):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    n = max(int(np.linalg.norm(p1 - p0) * thick * dens), 3)
    u = rng.uniform(0, 1, n)[:, None]
    return p0 + (p1 - p0) * u + rng.normal(0, thick * 0.35, (n, 2))


def _seg4(rng, p0, p1, thick, dens=1.0):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    pts = _seg(rng, p0, p1, thick, dens)
    d = (p1 - p0) / (np.linalg.norm(p1 - p0) + 1e-9)
    return np.concatenate([pts, np.tile(d, (len(pts), 1))], 1)


_dr = np.random.default_rng(5)
DEER_BODY = np.concatenate([
    _ell(_dr, 0, 0, 22, 6.5), _ell(_dr, 15, 1, 12, 8), _ell(_dr, -15, 0, 13, 7),       # belly, chest, rump
    _seg(_dr, (24, 4), (36, 19), 8),                                                  # neck
    _ell(_dr, 41, 24, 8.5, 4.2), _ell(_dr, 49, 22, 5, 3),                             # head, snout
    _seg(_dr, (37, 28), (34, 36), 2.5), _ell(_dr, -29, 5, 3.5, 4.5)])                 # ear, tail
def _sa(p):                                    # antlers: scale about the base of the head
    return (38 + 0.68 * (p[0] - 38), 28 + 0.68 * (p[1] - 28))


_beam = [_sa(p) for p in [(38, 28), (33, 38), (30, 48), (34, 58)]]
_tines = [(_sa(a), _sa(b)) for a, b in [((33, 38), (42, 43)), ((42, 43), (46, 51)), ((30, 48), (22, 52)), ((22, 52), (19, 59)),
                                        ((31, 50), (39, 54)), ((34, 58), (41, 63)), ((34, 58), (28, 64))]]
_ants = []
for dx, dy in ((0, 0), (-4, 1)):
    _ants += [_seg4(_dr, (a[0] + dx, a[1] + dy), (b[0] + dx, b[1] + dy), 1.6, 1.6) for a, b in zip(_beam, _beam[1:])]
    _ants += [_seg4(_dr, (a[0] + dx, a[1] + dy), (b[0] + dx, b[1] + dy), 1.5, 1.6) for a, b in _tines]
DEER_ANTLER = np.concatenate(_ants)
T_DEER, DEER_P, DEER_BOUNDS = 8.6, 14.0, 9


def deer_legs(e, rng):
    """e = 0 legs tucked under the body, 1 front legs reaching forward and hind legs kicked back."""
    out = []
    # (hip, upper angle tucked -> stretched, lower angle tucked -> stretched); angles from straight down, + = forward
    for hip, u0, u1, l0, l1 in (((16, -5), 0.15, 1.20, -1.00, 1.45), ((13, -5), 0.45, 0.85, -0.70, 1.00),
                                ((-16, -5), -0.15, -1.20, 0.90, -1.50), ((-13, -5), -0.40, -0.80, 0.60, -1.10)):
        tu, tl = u0 + (u1 - u0) * e, l0 + (l1 - l0) * e
        knee = np.array(hip, float) + 17 * np.array([np.sin(tu), -np.cos(tu)])
        hoof = knee + 18 * np.array([np.sin(tl), -np.cos(tl)])
        out.append(_seg4(rng, hip, knee, 2.4, 1.4)); out.append(_seg4(rng, knee, hoof, 1.8, 1.4))
    return np.concatenate(out)


DECO = [
    with_edge(build_strands(swag_path(14, 294, 574, 38), 3, 5, 3, 150, 5.0, 1.3, 0.05, lambda s, k: 2 * np.minimum(s, 1 - s), 12, 5, 0.8, 0.0, 40), GARLAND_EDGE),
    with_edge(build_strands(hang_path(22, 596, 334, 0.0), 3, 4, 3.5, 170, 5.8, 1.8, 0.05, lambda s, k: s, 13, 4, 1.0, 4.5, 50), GARLAND_EDGE),
    with_edge(build_strands(hang_path(284, 596, 334, 2.0), 3, 4, 3.5, 170, 5.9, 1.8, 0.05, lambda s, k: s, 14, 4, 1.0, 4.5, 50), GARLAND_EDGE),
    build_stocking(114, 612, 6.4, 1.0),          # hangs from the middle of the swag
]


# --------------------------------------------------------------- rendering
def edge_char(gx, gy):
    """Line character that runs along a silhouette; (gx, gy) points toward the empty side."""
    ax, ay = np.abs(gx), np.abs(gy)
    c = np.where(ax > 2 * ay, CI["|"],
                 np.where(ay > 2 * ax, np.where(gy > 0, CI["_"], CI["-"]),
                          np.where(gx * gy > 0, CI["/"], CI["\\"])))
    return np.where(ax + ay == 0, CI["+"], c)


def shift(a, dy, dx, fill):
    """a moved by (dy, dx) with `fill` coming in at the border (a[y, x] -> out[y+dy, x+dx])."""
    out = np.full_like(a, fill)
    ys, yd = (slice(0, a.shape[0] - dy), slice(dy, None)) if dy >= 0 else (slice(-dy, None), slice(0, a.shape[0] + dy))
    xs, xd = (slice(0, a.shape[1] - dx), slice(dx, None)) if dx >= 0 else (slice(-dx, None), slice(0, a.shape[1] + dx))
    out[yd, xd] = a[ys, xs]
    return out


def silhouette(body):
    """Cells of `body` that touch empty space (4-neighbours) and which way the empty side lies."""
    gx = np.zeros(body.shape); gy = np.zeros(body.shape); edge = np.zeros(body.shape, bool)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dx == dy == 0:
                continue
            out = body & ~shift(body, -dy, -dx, False)
            gx += dx * out; gy += dy * out
            if dx == 0 or dy == 0:
                edge |= out
    return edge, gx, gy


class Renderer:
    def __init__(self):
        font = pygame.font.SysFont(MONO, FONT_PX)
        self.small = pygame.font.SysFont(MONO, 12)
        # glyph atlas: one grey coverage mask per character, rendered once
        self.atlas = np.zeros((len(CHARS), CH, CW), np.float32)
        for k, ch in enumerate(CHARS):
            s = pygame.Surface((CW, CH))
            g = font.render(ch, True, (255, 255, 255))
            s.blit(g, ((CW - g.get_width()) // 2, (CH - g.get_height()) // 2))
            self.atlas[k] = pygame.surfarray.array3d(s)[:, :, 0].T / 255.0
        self.mask8 = (np.minimum(1.0, self.atlas * 1.12) * 255).astype(np.uint8)

    def paint(self, surf, code, rgb):
        """The whole grid at once: look up every mask, tint it (SDL multiply), put it over the background."""
        m = self.mask8[code.reshape(ROWS, COLS)].transpose(0, 2, 1, 3).reshape(H, W)
        if not hasattr(self, "shape"):
            self.shape = pygame.Surface((W, H))
        pygame.surfarray.blit_array(self.shape, np.repeat(m[..., None], 3, 2).transpose(1, 0, 2))
        col = np.clip(rgb, 0, 255).astype(np.uint8).reshape(ROWS, COLS, 3)
        tint = pygame.transform.scale(pygame.surfarray.make_surface(col.transpose(1, 0, 2)), (W, H))
        self.shape.blit(tint, (0, 0), special_flags=pygame.BLEND_MULT)
        surf.fill(BG)
        surf.blit(self.shape, (0, 0), special_flags=pygame.BLEND_ADD)
        # soft bloom: blurred copies (made small, so cheap) added back
        for k, amt in ((4, 0.18), (10, 0.16)):
            g = pygame.transform.smoothscale(surf, (W // k, H // k))
            g.fill((int(255 * amt),) * 3, special_flags=pygame.BLEND_MULT)
            surf.blit(pygame.transform.smoothscale(g, (W, H)), (0, 0), special_flags=pygame.BLEND_ADD)

    # ---------- the tree layer (returns full-grid code / rgb arrays)
    def tree_layer(self, t, glow, fl):
        S = SCENE
        tcode = np.zeros(NC, np.int32); trgb = np.zeros((NC, 3))
        M = rot_y(0.30 * np.sin(fr(1) * t))
        Qs, Rs, Ks, Ps = [], [], [], []

        def shade(Nr):
            return np.clip(0.38 + 0.5 * Nr[:, 2] + 0.28 * Nr[:, 1], 0, 1)

        def add(Q, Nn, rgb, kind, part):
            Nr = Nn @ M.T
            Qs.append(Q); Rs.append(rgb(shade(Nr), Nr)); Ks.append(np.full(len(Q), kind)); Ps.append(part)

        # skirts + trunk. The fringe of each skirt sways; part id = tier index (trunk = NT)
        G = S["tree"]; m = t > G["T0"]
        if m.any():
            q = np.clip((t - G["T0"][m]) / G["DU"][m], 0, 1); p = 1 - (1 - q) ** 3
            Q = G["P"][m].copy(); s = 1 - G["RS"][m] * (1 - p)
            Q[:, 0] *= s; Q[:, 2] *= s; Q[:, 1] += G["DR"][m] * (1 - p)
            amp = G["AMP"][m] * q ** 2; ph = G["PH"][m]
            Q[:, 0] += amp * np.sin(fr(2) * t + ph)
            Q[:, 1] += 0.45 * amp * np.sin(fr(3) * t + 1.3 * ph + 1.0)
            Q[:, 2] += 0.50 * amp * np.sin(fr(2) * t + ph + 1.6)
            hot = (1 - q) ** 1.4; base = G["C"][m]
            shim = np.where(G["TIP"][m], 0.80 + 0.20 * np.sin(fr(3) * t + 3.0 * ph), 1.0)

            def rgb(sh, Nr, base=base, hot=hot, shim=shim):
                c = base * (0.5 + 0.8 * sh)[:, None] * shim[:, None]
                c = c * (1 - hot)[:, None] + WHITE * (hot * (0.65 + 0.35 * sh))[:, None]
                c = c + GOLD * (glow * 0.22 * sh)[:, None] + np.array((230, 120, 50)) * (0.09 * fl * np.clip(-Nr[:, 0], 0, 1))[:, None]
                return c
            add(Q, G["N"][m], rgb, 0, G["I"][m])

        # baubles
        G = S["orn"]; m = t >= G["T0"]
        if m.any():
            x = (t - G["T0"][m]) / 0.5; sc = ease_back(x)[:, None]
            cen = G["CEN"][m]; Q = cen + (G["P"][m] - cen) * sc
            Q[:, 1] += 0.012 * np.sin(fr(3) * t + cen[:, 0] * 5) * np.clip(x - 1, 0, 1)
            flash = np.exp(-(t - G["T0"][m]) / 0.3); base = G["C"][m]
            Nn = G["P"][m] - cen

            def rgb(sh, Nr, base=base, flash=flash):
                c = base * (0.66 + 0.70 * sh)[:, None] + GOLD * (0.10 * glow)
                c = c + WHITE * (np.clip((sh - 0.78) * 3.5, 0, 1) * 0.55)[:, None]
                return c * (1 - 0.9 * flash)[:, None] + WHITE * (0.9 * flash)[:, None]
            add(Q, Nn, rgb, 2, np.full(len(Q), 40))

        # star
        if t >= T_STAR:
            G = S["star"]; x = (t - T_STAR) / 0.5
            Q = G["P"] * ease_back(x) + np.array((0, YT + 0.12, 0))
            fl_s = np.exp(-(t - T_STAR) / 0.6)

            def rgb(sh, Nr, fl_s=fl_s):
                c = np.tile(np.array((255, 214, 112)) * (0.88 + 0.12 * np.sin(fr(9) * t)), (len(sh), 1))
                return c * (1 - 0.8 * fl_s) + WHITE * (0.8 * fl_s)
            add(Q, np.tile((0.0, 0.2, 1.0), (len(Q), 1)), rgb, 6, np.full(len(Q), 41))

        kcell = np.full(NC, -1); pbuf = np.full(NC, -1); cnt_m = np.zeros(NC, np.int64); rgb_c = np.zeros((NC, 3)); zb = np.full(NC, -9.0)
        if Qs:
            Q = np.concatenate(Qs); R = np.concatenate(Rs); K = np.concatenate(Ks); Pt = np.concatenate(Ps)
            col, row, z, ok = self.project(Q, M)
            idx = (row * COLS + col)[ok]; zz = z[ok]; order = np.argsort(zz); io = idx[order]
            zb[io] = zz[order]; kcell[io] = K[ok][order]; rgb_c[io] = R[ok][order]; pbuf[io] = Pt[ok][order]
            cnt_m = np.bincount(idx, minlength=NC)
        has = cnt_m > 0

        # ---- layering + outlines, from the part / depth buffers
        P2, Z2 = pbuf.reshape(ROWS, COLS), zb.reshape(ROWS, COLS)
        body = P2 >= 0
        gx = np.zeros((ROWS, COLS)); gy = np.zeros((ROWS, COLS))
        empty_edge = np.zeros((ROWS, COLS), bool); any_edge = np.zeros((ROWS, COLS), bool)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx == dy == 0:
                    continue
                nb = shift(P2, -dy, -dx, -1); nz = shift(Z2, -dy, -dx, -9.0)      # the neighbour at (dy, dx)
                out = body & ((nb < 0) | ((nb != P2) & (nz < Z2 - 0.10)))
                gx += dx * out; gy += dy * out
                if dx == 0 or dy == 0:
                    any_edge |= out
                    empty_edge |= body & (nb < 0)
        # contact shadow: a skirt that sits just under the rim of the tier above is darker
        Pu, Zu = shift(P2, 1, 0, -1), shift(Z2, 1, 0, -9.0)
        s1 = body & (P2 < NT) & (Pu >= 0) & (Pu < P2) & (Zu > Z2)
        shadow = (s1 | (shift(s1, 1, 0, False) & body & (P2 < NT))).ravel()
        rgb_c[shadow & (kcell == 0)] *= 0.62
        lum = rgb_c.max(1) / 255.0
        # needles & trunk: density ramp
        nd = has & (kcell == 0)
        rc = RAMP[np.clip((lum * 9.0).astype(int), 1, 9)]
        tcode[nd] = rc[nd]; trgb[nd] = rgb_c[nd]
        orn = has & (kcell == 2)
        tcode[orn] = np.where(lum[orn] > 0.75, CI["@"], np.where(lum[orn] > 0.45, CI["O"], CI["o"])); trgb[orn] = rgb_c[orn]
        st = has & (kcell == 6)
        tcode[st] = np.where(lum[st] > 0.8, CI["@"], CI["*"]); trgb[st] = rgb_c[st]
        solid = orn | st
        # outlines: along the tree's edge in swaying light green, between tiers fainter
        ech = edge_char(gx, gy).ravel()
        wave = (0.62 + 0.38 * np.sin(fr(3) * t + XX * 0.5 + YY * 0.28))[:, None]
        tree_e = any_edge.ravel() & (kcell == 0) & (pbuf < NT)
        tcode[tree_e] = ech[tree_e]
        sil = (tree_e & empty_edge.ravel())[:, None]
        trgb[tree_e] = np.where(sil, np.maximum(rgb_c * 0.85, LG * wave), np.maximum(rgb_c * 0.9, LG * wave * 0.30))[tree_e]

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

        # garland: a bright white ribbon. It ripples, shimmers along its length, and its loose ends flutter.
        G, Tl = S["garland"], S["tail"]
        Tp = TG0 + TGD * (1 - G["U"]); m = Tp <= t; mt = Tl["T0"] <= t
        if m.any():
            Pg, Ug, Phg, age = G["P"][m], G["U"][m], G["PH"][m], t - Tp[m]
            ramp = smooth(age / 1.2)
            rad = Pg[:, [0, 2]] / (np.linalg.norm(Pg[:, [0, 2]], axis=1, keepdims=True) + 1e-9)
            wv = np.sin(fr(4) * t - TAU * 2.2 * Ug + 0.2 * Phg) * 0.040 * ramp
            Pg = Pg + np.stack([rad[:, 0] * wv, 0.028 * ramp * np.sin(fr(3) * t + TAU * 4 * Ug), rad[:, 1] * wv], 1)
            Ps_, Us_, Phs_, Ages_ = [Pg], [Ug], [Phg], [age]
            if mt.any():
                s_, ph_ = Tl["S"][mt], Tl["PH"][mt]
                Pt_ = Tl["P"][mt].copy()
                Pt_[:, 0] += 0.11 * s_ ** 1.5 * np.sin(fr(3) * t + 6 * s_ + ph_ * 0.3) + 0.03 * s_
                Pt_[:, 2] += 0.07 * s_ * np.cos(fr(2) * t + 4 * s_ + ph_ * 0.3) + 0.03 * s_
                Ps_.append(Pt_); Us_.append(1.0 + 0.4 * s_); Phs_.append(ph_); Ages_.append(t - Tl["T0"][mt])
            Pall, Uall, Phall, age = (np.concatenate(a) for a in (Ps_, Us_, Phs_, Ages_))
            col, row, z, ok = self.project(Pall, M); idx = row * COLS + col
            seen = ok & (z >= zb[np.where(ok, idx, 0)] - 0.12)
            ii = idx[seen]; age = age[seen]
            hot = np.exp(-age / 0.4)
            glide = 0.5 + 0.5 * np.sin(fr(5) * t - TAU * 3.0 * Uall + Phall)          # brightness running along the ribbon
            spark = np.clip(np.sin(fr(6) * t + 7.0 * Phall), 0, 1) ** 12
            ribc = (RIBBON * (0.80 + 0.20 * glide)[:, None] + 70 * spark[:, None])[seen]
            cg = np.bincount(ii, minlength=NC); hg = np.bincount(ii, weights=hot, minlength=NC) / np.maximum(cg, 1)
            gr = np.stack([np.bincount(ii, weights=ribc[:, k], minlength=NC) for k in range(3)], 1) / np.maximum(cg, 1)[:, None]
            gc = gr * (1 - hg)[:, None] + WHITE * hg[:, None]
            ch = np.where(cg == 1, CI[":"], np.where(cg == 2, CI["="], np.where(cg == 3, CI["%"], CI["#"])))
            ch = np.where((hg > 0.6) | (gr.max(1) > 262), np.where(cg <= 2, CI["*"], CI["@"]), ch)
            show = (cg > 0) & ~orn & ~st
            tcode[show] = ch[show]; trgb[show] = gc[show]
            # the bright head, with a little cross of light
            u = (t - TG0) / TGD
            if 0 < u < 1:
                for rib in (0, 1):
                    pos, _ = garland_pos(np.array([1 - u]), rib)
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
    def strand_layer(ob, t, glow, code, rgb):
        """One braided piece of greenery: white-hot line, cools to green, sways, light-green outline, white glints."""
        key = int(t * 15)                      # the greenery moves slowly: work it out 15 times a second, not 30
        if ob.get("key") != key:
            ob["key"] = key; ob["res"] = Renderer.strand_compute(ob, t, glow)
        if ob["res"] is None:
            return
        m, ch, cell, glints = ob["res"]
        code[m] = ch; rgb[m] = cell
        for pos, v in glints:
            code[pos] = CI["*"] if v >= 0 else CI["-"]
            rgb[pos] = WHITE * (0.6 + 0.4 * abs(v)) if v >= 0 else WHITE * 0.7

    @staticmethod
    def strand_compute(ob, t, glow):
        i = np.flatnonzero(t >= ob["T0"])
        if len(i) == 0:
            return None
        A, PH = ob["A"][i], ob["PH"][i]
        X = ob["P"][i, 0] + A * np.sin(fr(2) * t + PH)
        Y = ob["P"][i, 1] + 0.4 * A * np.sin(fr(3) * t + PH + 1.0)
        col, row = (X // CW).astype(np.int64), (Y // CH).astype(np.int64)
        ok = (col >= 0) & (col < COLS) & (row >= 0) & (row < ROWS)
        hot = np.exp(-(t - ob["T0"][i]) / 0.7)
        glide = 0.84 + 0.16 * np.sin(fr(5) * t - TAU * 3.0 * ob["Q"][i] + 0.2 * PH)
        c = ob["C"][i] * glide[:, None]
        c = c * (1 - hot)[:, None] + WHITE * hot[:, None] + GOLD * (0.10 * glow)
        idx = (row * COLS + col)[ok]; order = np.argsort(ob["Z"][i][ok]); io = idx[order]
        cell = np.zeros((NC, 3)); cell[io] = c[ok][order]
        body = (np.bincount(idx, minlength=NC) > 0).reshape(ROWS, COLS)
        lum = cell.max(1) / 255.0
        ch = RAMP[np.clip((lum * 9.0).astype(int), 1, 9)]
        edge, gx, gy = silhouette(body)
        solid = sum(shift(body, dy, dx, False).astype(int) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dx or dy) >= 4
        e = (edge & solid).ravel()
        wave = (0.62 + 0.38 * np.sin(fr(3) * t + XX * 0.5 + YY * 0.28))[:, None]
        ch = np.where(e, edge_char(gx, gy).ravel(), ch)
        cell = np.where(e[:, None], np.maximum(cell * 0.85, ob.get("EDGE", LG) * wave), cell)
        m = np.flatnonzero(body.ravel())
        ch, cell = ch[m], cell[m]
        # white glints that twinkle on the strands
        sp = ob["SP"]; live = t >= ob["T0"][sp] + 1.0
        tw = np.clip(np.sin(fr(ob["SM"]) * t + ob["SPH"]), 0, 1) ** 6 * smooth((t - T_SPARK) / 1.5) * live
        a = ob["A"][sp]
        sx = ((ob["P"][sp, 0] + a * np.sin(fr(2) * t + ob["PH"][sp])) // CW).astype(int)
        sy = ((ob["P"][sp, 1] + 0.4 * a * np.sin(fr(3) * t + ob["PH"][sp] + 1.0)) // CH).astype(int)
        glints = []
        for k in np.flatnonzero((tw > 0.4) & (sx > 1) & (sx < COLS - 2) & (sy > 1) & (sy < ROWS - 2)):
            c0, r0, v = sx[k], sy[k], tw[k]
            glints.append((r0 * COLS + c0, v))
        return m, ch, cell, glints

    @staticmethod
    def skirt(t, code, rgb):
        """Red velvet tree skirt: a white-hot ring spreads out from the trunk and cools to velvet red."""
        cx, cy, a, b = CX_PX, 944.0, 175.0, 33.0
        u = ((XX + 0.5) * CW - cx) / a; v = ((YY + 0.5) * CH - cy) / b
        rho, th = np.hypot(u, v), np.arctan2(v, u)
        re = 1 + 0.045 * np.sin(13 * th) + 0.025 * np.sin(29 * th + 1.0)
        k = (t - 0.3) / 1.3
        reach = np.clip(k, 0, 1.2) * 1.08
        inside = (rho < re) & (rho > 0.10) & (rho < reach)
        if not inside.any():
            return
        fold = 0.5 + 0.5 * np.sin(11 * th + 2.2 * rho + 0.6 * np.sin(5 * th))
        shade = (0.55 + 0.55 * fold) * (1 - 0.22 * rho)
        hot = np.exp(-(reach - rho) / 0.12) * (1 - smooth((k - 1.0) / 0.5))
        c = np.array((236.0, 34.0, 58.0)) * shade[:, None] + WHITE * (0.22 * fold ** 6)[:, None]
        c = c * (1 - hot)[:, None] + WHITE * hot[:, None]
        ch = RAMP[np.clip((shade * 9.0).astype(int), 1, 9)]
        body = inside.reshape(ROWS, COLS)
        edge, gx, gy = silhouette(body)
        e = edge.ravel()
        ch = np.where(e, edge_char(gx, gy).ravel(), ch)
        c = np.where(e[:, None], np.maximum(c, np.array((255.0, 96.0, 110.0))), c)
        m = body.ravel()
        code[m] = ch[m]; rgb[m] = c[m]

    @staticmethod
    def deer(t, code, rgb):
        """Two white deer bounding through the background, far to near, one left-to-right, one right-to-left."""
        if t < T_DEER:
            return
        rng = np.random.default_rng(int(t * 30) % 977)
        grow = smooth((t - T_DEER) / 1.5)
        for off, sgn, y_far, y_near in ((0.0, 1, 335.0, 535.0), (0.5, -1, 318.0, 515.0)):
            u = ((t - T_DEER) / DEER_P + off) % 1.0
            alpha = smooth(u / 0.10) * (1 - smooth((u - 0.90) / 0.10)) * grow
            if alpha < 0.02:
                continue
            sc = 0.95 + 0.95 * u
            lp = ((TAU * DEER_BOUNDS * u) % TAU) / 2          # 0 .. pi: one leap, take-off -> top -> landing
            e = np.sin(lp) ** 1.5
            pitch = 0.32 * np.cos(lp)                         # nose up on the way up, nose down on the way down
            y0 = y_far + (y_near - y_far) * u
            n_body = len(DEER_BODY)
            thin = np.concatenate([deer_legs(e, rng), DEER_ANTLER])              # legs and antlers: thin lines
            pts = np.concatenate([DEER_BODY, thin[:, :2]])
            dirs = thin[:, 2:]
            cp, sp_ = np.cos(pitch), np.sin(pitch)
            pts = np.stack([pts[:, 0] * cp - pts[:, 1] * sp_, pts[:, 0] * sp_ + pts[:, 1] * cp], 1)
            dirs = np.stack([dirs[:, 0] * cp - dirs[:, 1] * sp_, dirs[:, 0] * sp_ + dirs[:, 1] * cp], 1)
            x0 = 30 + 780 * u if sgn > 0 else 810 - 780 * u
            lift = 36 + 36 * np.sin(lp)
            X = x0 + sgn * sc * pts[:, 0]; Y = y0 - sc * (pts[:, 1] + lift)
            ang = np.arctan2(-dirs[:, 1], sgn * dirs[:, 0]) % np.pi                 # screen angle of each line piece
            lch = np.where((ang < np.pi / 8) | (ang > 7 * np.pi / 8), CI["-"],
                           np.where(ang < 3 * np.pi / 8, CI["\\"], np.where(ang < 5 * np.pi / 8, CI["|"], CI["/"])))
            col, row = (X // CW).astype(np.int64), (Y // CH).astype(np.int64)
            ok = (col >= 1) & (col < COLS - 1) & (row >= 1) & (row < ROWS - 1)
            idx = row * COLS + col
            is_body = np.arange(len(pts)) < n_body
            ib = idx[ok & is_body]
            full = np.bincount(ib, minlength=NC) * (sc * sc) / (1.0 * CW * CH)
            it = idx[ok & ~is_body]
            ant = np.bincount(it, minlength=NC) > 0
            tch = np.zeros(NC, int)
            tch[it] = lch[ok[n_body:]]                 # lch has one entry per thin point
            bodym = (full > 0.07).reshape(ROWS, COLS)
            edge, gx, gy = silhouette(bodym)
            ch = np.where(full > 0.6, CI["@"], np.where(full > 0.4, CI["#"], np.where(full > 0.25, CI["%"], CI[":"])))
            ch = np.where(edge.ravel(), edge_char(gx, gy).ravel(), ch)
            ch = np.where(~bodym.ravel() & ant, tch, ch)
            show = (bodym.ravel() | ant) & (CN < alpha)
            tint = np.array((236.0, 244.0, 255.0))
            code[show] = ch[show]
            rgb[show] = tint * (0.60 + 0.40 * np.clip(full[show] * 1.6, 0, 1))[:, None]

    @staticmethod
    def fire(t, fl, code, rgb):
        """Flame as a heat field: bin particles per cell, pick characters from brightness pools,
        outline the silhouette with | / \\ - characters."""
        p = (t * FK / LOOP + FPH) % 1.0
        ctr = TC[FT] + 1.6 * np.sin(fr(TM[FT]) * t + TPH[FT]) * p
        x = ctr + (FX0 - TC[FT]) * (1 - 0.88 * p) + 0.9 * np.sin(p * 7 + FW) * p
        y = 81 - p ** 0.9 * FU * TH0[FT] * (0.78 + 0.22 * np.sin(fr(TM[FT] + 2) * t + TPH[FT] * 2))
        c, r = np.round(x).astype(int), np.round(y).astype(int)
        ok = (c >= 7) & (c <= 33) & (r >= 62) & (r < 83)
        d = np.bincount((r * COLS + c)[ok], weights=((1 - p) ** 1.6)[ok], minlength=NC).reshape(ROWS, COLS)
        d = d + 0.30 * (shift(d, 0, 1, 0.0) + shift(d, 0, -1, 0.0)) + 0.35 * (shift(d, 1, 0, 0.0) + shift(d, -1, 0, 0.0))
        heat = np.clip(d / 17.0, 0, 1.25) * fl
        body = heat > 0.10
        gx = np.zeros((ROWS, COLS)); gy = np.zeros((ROWS, COLS)); edge = np.zeros((ROWS, COLS), bool)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx == dy == 0:
                    continue
                out = body & ~shift(body, -dy, -dx, False)
                gx += dx * out; gy += dy * out
                if dx == 0 or dy == 0:
                    edge |= out
        lvl = np.clip((heat * 3.4).astype(int), 0, 3)
        ch = POOL[lvl, ((HASH + int(t * 9)) % 8).reshape(ROWS, COLS)]
        rgbf = np.stack([np.interp(heat, HEAT_STOPS, HEAT_RGB[:, k]) for k in range(3)], -1)
        flick = 0.82 + 0.18 * np.sin(fr(17) * t + XX.reshape(ROWS, COLS) * 0.7 + YY.reshape(ROWS, COLS) * 0.4)
        ch = np.where(edge, edge_char(gx, gy), ch)
        rgbf = np.where(edge[..., None], np.maximum(rgbf, np.array((255, 138, 46)) * flick[..., None]), rgbf)
        m = body.ravel()
        code[m] = ch.ravel()[m]; rgb[m] = rgbf.reshape(-1, 3)[m]
        # sparks leaving the fire
        q = (t * SK / LOOP + SPH) % 1.0
        sc = np.round(20 + SX * 4.5 * q + 1.5 * np.sin(fr(3) * t + SW)).astype(int)
        sr = np.round(78 - q * 17).astype(int)
        ok = (sc >= 7) & (sc <= 33) & (sr >= 62)
        i = sr[ok] * COLS + sc[ok]
        code[i] = np.where(q[ok] < 0.55, CI["*"], CI["."])
        rgb[i] = np.stack([255 * np.ones(ok.sum()), 200 - 110 * q[ok], 90 - 60 * q[ok]], 1) * (1 - 0.6 * q[ok])[:, None]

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
        glow = (0.35 * smooth((t - TG0) / TGD) + 0.65 * smooth((t - 7.4) / 2.4)) \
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
        self.fire(t, fl, code, rgb)
        for cc in range(9, 33):                                  # embers on the logs
            if CN[81 * COLS + cc] < 0.5 + 0.3 * np.sin(fr(9) * t + cc):
                code[81 * COLS + cc] = CI["*"]; rgb[81 * COLS + cc] = (232, 96 + 40 * np.sin(fr(5) * t + cc), 30)

        # deer in the background, greenery on the wall, then the skirt under the tree
        self.deer(t, code, rgb)
        for ob in DECO:
            self.strand_layer(ob, t, glow, code, rgb)
        self.skirt(t, code, rgb)

        # tree
        if t > 0.25:
            key = int(t * 15) if t > 9.5 else None          # once grown, the tree only sways: 15 updates a second is plenty
            if key is None or key != getattr(self, "tkey", None):
                self.tres = self.tree_layer(t, glow, fl); self.tkey = key
            tcode, trgb = self.tres
            keep = tcode > 0
            code[keep] = tcode[keep]; rgb[keep] = trgb[keep]

        # near snow (in front)
        s = S_NEAR
        r = ((s["ph"] * 96 + t * 2 * 96 / LOOP) % 96 - 2).astype(int)
        c = ((s["x0"] + 3 * np.sin(fr(s["m"]) * t + s["wph"])) % COLS).astype(int)
        ok = (r >= 0) & (r < ROWS); i = r[ok] * COLS + c[ok]
        code[i] = CI["*"]; rgb[i] = (205, 218, 236)

        # draw
        self.paint(surf, code, rgb)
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
            t += dt
        ren.frame(screen, t)
        pygame.display.set_caption(f"{TITLE}  {clock.get_fps():.0f} fps")
        pygame.display.flip()


if __name__ == "__main__":
    main()
