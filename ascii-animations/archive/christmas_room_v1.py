"""ASCII Christmas Room — a fir tree grows, thousands of tiny warm lights switch on from the roots up,
candy-coloured baubles drop on, while a fireplace burns and red candles flicker.

Finer grid than the other animations (120 x 92 cells of 7 x 11 px) so every light is a tiny dot.
14-second loop; the room (fire, candles, ceiling) is there from the first frame, only the tree regrows.

   0.2  wicker basket weaves up around the base
   1.0  the tree grows from the bottom up, still dark green
   3.6  fairy lights switch on from the base to the tip, each with a little flash
   7.6  a burst of light at the top; baubles drop one by one, bounce, settle
  10.4  everything breathes; the floor glows
  13.2  the tree fades out gently, then grows again

Keys: Space pause · R restart · S screenshot · Esc quit
Test: python christmas_room.py --shot 9.0 out.png   (headless single frame)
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
W, H = COLS * CW, ROWS * CH
MONO = "consolas,menlo,dejavusansmono,couriernew,monospace"
HINT = "Space pause · R restart · S screenshot · Esc quit"
TAU = np.pi * 2
BG = (4, 9, 9)
DIM = (96, 104, 122)
LOOP = 14.0

TREE_CX, BASE_ROW = 80, 85
SCALE, CAM = 170.0, 9.0
CX_PX, BASE_PX = TREE_CX * CW, BASE_ROW * CH
R0, Y0, Y1 = 1.2, 0.32, 3.2
WARM = np.array((255, 206, 124))


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def rot_y(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


# ----------------------------------------------------------------- the tree
def envelope(u):
    """Tree radius at relative height u (0 bottom .. 1 top) with drooping tiers."""
    frac = (u * 10) % 1.0
    return R0 * (1 - u) ** 0.95 * (0.62 + 0.38 * (1 - frac) ** 0.8)


ORN_COLORS = [(232, 62, 132), (84, 196, 84), (236, 96, 72), (238, 226, 192), (34, 160, 142), (240, 170, 150),
              (176, 176, 224), (232, 62, 132), (84, 196, 84), (236, 96, 72), (34, 160, 142), (238, 226, 192)]
ORN_U = [0.12, 0.22, 0.30, 0.37, 0.46, 0.53, 0.61, 0.68, 0.76, 0.84, 0.27, 0.57]
ORN_R = 0.19


def build_tree():
    rng = np.random.default_rng(5)
    P, N, C, K, T0, TL, PH, SP, TD = ([] for _ in range(9))

    def add(p, n, c, k, t0, tl, td=0.0):
        m = len(p)
        P.append(p); N.append(n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9))
        C.append(np.broadcast_to(np.asarray(c, float), p.shape)); K.append(np.full(m, k))
        T0.append(np.broadcast_to(np.asarray(t0, float), (m,)).copy()); TL.append(np.broadcast_to(np.asarray(tl, float), (m,)).copy())
        PH.append(rng.uniform(0, TAU, m)); SP.append(rng.uniform(1.0, 4.5, m))
        TD.append(np.broadcast_to(np.asarray(td, float), (m,)).copy())

    def sample_u(n):                                  # more points where the tree is wide
        out = []
        while len(out) < n:
            u = rng.uniform(0, 1, n * 2)
            out.extend(u[rng.uniform(0, 1, n * 2) < (1 - u) ** 0.6])
        return np.array(out[:n])

    # needles (a thick shell with a little volume)
    n = 17000
    u = sample_u(n); th = rng.uniform(0, TAU, n)
    rho = envelope(u) * (1 - 0.5 * rng.uniform(0, 1, n) ** 2.2)
    y = Y0 + (Y1 - Y0) * u - 0.18 * (rho / (envelope(u) + 1e-6)) * 0 + rng.normal(0, 0.02, n)
    p = np.stack([rho * np.cos(th), y, rho * np.sin(th)], 1)
    nrm = np.stack([np.cos(th), 0.45 + 0 * th, np.sin(th)], 1)
    green = np.array((46, 128, 62)) * rng.uniform(0.7, 1.3, (n, 1))
    add(p, nrm, green, 0, 1.0 + 3.0 * u + rng.uniform(0, 0.35, n), 3.6 + 4.0 * u)

    # fairy lights (many, tiny): sit on the surface of the tiers
    n = 4200
    u = sample_u(n); th = rng.uniform(0, TAU, n)
    rho = envelope(u) * rng.uniform(0.86, 1.03, n)
    y = Y0 + (Y1 - Y0) * u
    p = np.stack([rho * np.cos(th), y, rho * np.sin(th)], 1)
    add(p, np.stack([np.cos(th), 0 * th, np.sin(th)], 1), WARM * rng.uniform(0.85, 1.1, (n, 1)), 1,
        3.6 + 4.0 * u + rng.uniform(0, 0.35, n), 3.6 + 4.0 * u)

    # baubles
    for i, (uu, colr) in enumerate(zip(ORN_U, ORN_COLORS)):
        ang = i * 2.399 + 0.6
        rho = envelope(uu) * 0.96
        centre = np.array([rho * np.cos(ang), Y0 + (Y1 - Y0) * uu - 0.04, rho * np.sin(ang)])
        v = rng.normal(size=(140, 3)); v /= np.linalg.norm(v, axis=1, keepdims=True)
        add(centre + v * ORN_R, v, colr, 2, 7.6 + i * 0.2, 0.0, td=7.6 + i * 0.2)

    # wicker basket
    n = 2600
    th = rng.uniform(0, TAU, n); y = rng.uniform(0.0, 0.38, n)
    rr = 1.12 + 0.12 * (y / 0.38)
    p = np.stack([rr * np.cos(th), y, rr * np.sin(th)], 1)
    weave = ((np.floor(th * 9) + np.floor(y * 18)) % 2)[:, None]
    col = np.where(weave > 0, np.array((158, 108, 56)), np.array((112, 72, 36)))
    add(p, np.stack([np.cos(th), 0 * th, np.sin(th)], 1), col, 3, 0.2 + 1.0 * (y / 0.38) + 0.3 * th / TAU, 3.6)

    cat = lambda a: np.concatenate(a)
    return dict(P=cat(P), N=cat(N), C=cat(C), K=cat(K), T0=cat(T0), TL=cat(TL), PH=cat(PH), SP=cat(SP), TD=cat(TD))


TREE = build_tree()
_rn = np.random.default_rng(11)
CELL_NOISE = _rn.uniform(0, 1, (ROWS, COLS))
NEEDLE_CH = "^&%^*#"
MOTES = [(_rn.uniform(0, 1), _rn.uniform(0.03, 0.08), _rn.uniform(-1, 1), _rn.uniform(0, TAU)) for _ in range(46)]
FLAMES = [(_rn.uniform(0, 1), _rn.uniform(0.7, 1.5), _rn.choice([17, 23, 29]) + _rn.normal(0, 1.2), _rn.uniform(0, TAU),
           _rn.uniform(7, 13)) for _ in range(110)]
CANDLES = [(13, 8), (17, 6), (21, 9), (25, 7), (29, 10), (33, 6), (37, 8)]   # (col, height of the red wax)
MANTEL_ROW = 50


# --------------------------------------------------------------- static room
def build_static(font):
    surf = pygame.Surface((W, H))
    surf.fill(BG)
    rng = np.random.default_rng(2)
    cache = {}

    def put(c, r, ch, col):
        if 0 <= c < COLS and 0 <= r < ROWS:
            col = tuple(int(np.clip(v, 0, 255)) // 8 * 8 for v in col)
            g = cache.get((ch, col))
            if g is None:
                g = cache[(ch, col)] = font.render(ch, True, col)
            surf.blit(g, (c * CW, r * CH))

    # ceiling: dim gold-green foliage pattern, darker toward the wall
    for r in range(0, 10):
        for c in range(COLS):
            v = 0.45 + 0.55 * (1 - r / 10)
            if rng.uniform() < 0.8:
                put(c, r, rng.choice(list("&%8@#o")), (60 * v + rng.integers(0, 20), 52 * v + rng.integers(0, 16), 28 * v))
    for c in range(COLS):
        put(c, 10, "=", (70, 56, 28))
    # dark velvet curtain behind the tree
    for r in range(11, 50):
        for c in range(52, 72):
            if (c + (r // 7)) % 3 == 0:
                put(c, r, "|", (10, 30, 24))
            elif rng.uniform() < 0.25:
                put(c, r, ":", (7, 20, 16))
    for r in range(11, 50):                                   # wall texture
        for c in range(COLS):
            if rng.uniform() < 0.04:
                put(c, r, ".", (12, 30, 24))
    # mantel
    for c in range(0, 52):
        put(c, MANTEL_ROW, "=", (122, 94, 44)); put(c, MANTEL_ROW + 1, "#", (44, 36, 24)); put(c, MANTEL_ROW + 2, "-", (96, 74, 34))
    # felt-ball garland with tinsel
    pastel = [(240, 120, 150), (120, 210, 150), (250, 200, 100), (120, 170, 240), (240, 240, 230), (240, 140, 80)]
    for c in range(1, 50):
        sag = 5.0 * np.sin(np.pi * ((c - 1) % 24) / 23.0)
        r = int(round(MANTEL_ROW + 3 + sag * 0.55))
        if c % 2 == 0:
            put(c, r, "O", pastel[(c // 2) % 6])
        else:
            put(c, r, "~", (176, 180, 190))
    # brick fireplace
    for r in range(56, 84):
        for c in range(0, 46):
            inside = 6 <= c <= 38 and 62 <= r <= 81
            if inside:
                continue
            seam = (r % 3 == 0) or ((c + (3 if (r // 3) % 2 else 0)) % 6 == 0)
            put(c, r, "-" if seam else "#", (96, 90, 78) if seam else (150, 140, 120) if rng.uniform() < 0.85 else (110, 98, 86))
    for r in range(62, 82):                                   # brass screen frame
        put(5, r, "|", (170, 134, 56)); put(39, r, "|", (170, 134, 56))
    for c in range(5, 40):
        put(c, 61, "_", (170, 134, 56)); put(c, 81, "_", (170, 134, 56))
    for c in range(8, 38):                                    # logs
        put(c, 80, "=", (74, 46, 24)); put(c, 79, "-", (50, 30, 16))
    # hearth and floor
    for r in range(83, 86):
        for c in range(0, 54):
            put(c, r, "#" if (c + r) % 3 else "-", (170, 160, 140))
    for r in range(84, ROWS):
        t = (r - 84) / 8
        for c in range(54 if r < 86 else 0, COLS):
            if (r + 2) % 3 == 0:
                put(c, r, "=", (70 - 14 * t, 40 - 8 * t, 18))
            else:
                put(c, r, rng.choice(["-", ".", "~"]), (52 - 10 * t, 30 - 6 * t, 14))
    return surf


# --------------------------------------------------------------- rendering
class Renderer:
    def __init__(self):
        self.font = pygame.font.SysFont(MONO, FONT_PX)
        self.small = pygame.font.SysFont(MONO, 12)
        self.cache = {}
        self.static = build_static(self.font)

    def g(self, ch, col):
        a, b, c = col
        k = (ch, 0 if a < 0 else 21 if a > 255 else int(a) // 12, 0 if b < 0 else 21 if b > 255 else int(b) // 12,
             0 if c < 0 else 21 if c > 255 else int(c) // 12)
        s = self.cache.get(k)
        if s is None:
            s = self.cache[k] = self.font.render(ch, True, (min(255, k[1] * 12 + 6), min(255, k[2] * 12 + 6), min(255, k[3] * 12 + 6)))
        return s

    def frame(self, surf, t):
        surf.blit(self.static, (0, 0))
        B = []                                         # (surface, pos) to blit
        add = lambda c, r, ch, col: B.append((self.g(ch, col), (int(c) * CW, int(r) * CH))) if 0 <= c < COLS and 0 <= r < ROWS else None
        T = TREE
        ft = 1 - smooth((t - 13.2) / 0.8)              # the tree fades out near the loop end
        lights_on = smooth((t - 3.6) / 4.4) * ft
        breath = 1 + 0.07 * np.sin(1.3 * t) * smooth((t - 8) / 2)

        # ---- soft warm glow: fire, candles, tree, floor reflection
        yy, xx = np.mgrid[0:ROWS, 0:COLS]
        fl = 0.85 + 0.15 * np.sin(t * 9) + 0.08 * np.sin(t * 17 + 1)
        G = np.exp(-(((xx - 22) / 20.0) ** 2 + ((yy - 72) / 15.0) ** 2)) * 0.75 * fl
        for col_, hgt in CANDLES:
            top = MANTEL_ROW - 4 - hgt
            G += np.exp(-(((xx - col_) / 3.5) ** 2 + ((yy - top) / 3.0) ** 2)) * 0.45 * (0.8 + 0.2 * np.sin(t * 7 + col_))
        G += np.exp(-(((xx - TREE_CX) / 34.0) ** 2 + ((yy - 58) / 30.0) ** 2)) * 0.75 * lights_on * breath
        G += np.exp(-(((xx - TREE_CX) / 32.0) ** 2 + ((yy - 88) / 3.8) ** 2)) * 0.8 * lights_on * breath
        G += np.exp(-(((xx - 22) / 22.0) ** 2 + ((yy - 88) / 3.0) ** 2)) * 0.35 * fl
        draw = (CELL_NOISE < G * 0.9) & (G > 0.05)
        for r_, c_ in zip(*np.nonzero(draw)):
            v = min(1.0, G[r_, c_] * 1.3)
            add(c_, r_, "." if v < 0.5 else ":", (200 * v + 20, 98 * v + 12, 40 * v + 8))

        # ---- tree
        if ft > 0.01:
            vis = T["T0"] <= t
            Q = T["P"][vis].copy(); Nn = T["N"][vis]; Cc = T["C"][vis]; Kk = T["K"][vis]
            tau = t - T["TD"][vis]
            orn = Kk == 2
            drop = np.where(tau < 0.55, 1.8 * (1 - tau / 0.55) ** 2,
                            np.where(tau < 0.95, 0.10 * np.sin(np.pi * (tau - 0.55) / 0.4), 0.0))
            Q[:, 1] += np.where(orn, drop, 0.0)
            sway = np.where(orn, 0.012 * np.sin(2.2 * t + T["PH"][vis]) * np.clip(tau - 1.0, 0, 1), 0.0)
            Q[:, 0] += sway
            M = rot_y(0.30 * np.sin(0.33 * t))
            Qr = Q @ M.T; Nr = Nn @ M.T
            f = CAM / (CAM - Qr[:, 2])
            px = CX_PX + Qr[:, 0] * SCALE * f
            py = BASE_PX - Qr[:, 1] * SCALE * f
            col = (px // CW).astype(int); row = (py // CH).astype(int)
            ok = (col >= 0) & (col < COLS) & (row >= 0) & (row < ROWS)
            z = Qr[:, 2]
            shade = np.clip(Nr[:, 2] * 0.8 + 0.25, 0, 1)
            lit = smooth((t - T["TL"][vis]) / 0.9) * ft

            main = (Kk != 1) & ok
            idx_m = (row * COLS + col)[main]
            zm = z[main]
            order = np.argsort(zm)
            io = idx_m[order]
            zb = np.full(ROWS * COLS, -9.0); zb[io] = zm[order]
            kind_c = np.full(ROWS * COLS, -1); kind_c[io] = Kk[main][order]
            rgb_main = np.zeros((ROWS * COLS, 3)); lum_c = np.zeros(ROWS * COLS)
            base = Cc[main][order]; sh = shade[main][order]; lt = lit[main][order]; kd = Kk[main][order]
            # needles: dark green, warmed where the lights are on; baubles & basket: lit by the glow
            rgb_n = base * (0.62 + 0.7 * sh)[:, None] + np.array((90, 84, 30)) * (lt * sh * 0.9)[:, None]
            spec = (sh > 0.93) & (kd == 2)
            rgb_o = base * (0.38 + 0.8 * sh)[:, None] * (0.6 + 0.5 * lights_on) + np.array((255, 250, 235)) * spec[:, None] * 0.7
            rgb_c = base * (0.35 + 0.6 * sh)[:, None] * (0.5 + 0.9 * lights_on)
            rgb_s = np.where((kd == 0)[:, None], rgb_n, np.where((kd == 2)[:, None], rgb_o, rgb_c))
            rgb_main[io] = rgb_s * (breath if t > 8 else 1.0)
            cnt_m = np.bincount(idx_m, minlength=ROWS * COLS)

            # lights: only those not hidden behind the front layer of needles
            li = (Kk == 1) & ok
            idx_l = (row * COLS + col)[li]
            zl = z[li]
            seen = zl >= zb[idx_l] - 0.20
            idx_l = idx_l[seen]
            age = (t - T["T0"][vis][li])[seen]
            w = (0.55 + 0.45 * np.sin(t * T["SP"][vis][li][seen] + T["PH"][vis][li][seen])) * (1 + 1.6 * np.exp(-np.clip(age, 0, None) * 5)) * ft * breath
            cnt_l = np.bincount(idx_l, minlength=ROWS * COLS)
            sum_l = np.bincount(idx_l, weights=w, minlength=ROWS * COLS)

            occ = np.nonzero((cnt_m > 0) | (cnt_l > 0))[0]
            for i in occ:
                r_, c_ = divmod(int(i), COLS)
                k = kind_c[i]
                if k in (2, 3) and cnt_m[i] >= 2:
                    rg = rgb_main[i]
                    add(c_, r_, ("@" if rg.max() > 190 else "O" if rg.max() > 110 else "o") if k == 2 else "#%"[(r_ + c_) % 2], rg)
                elif cnt_l[i] > 0:
                    n = cnt_l[i]; lv = float(np.clip(sum_l[i] * 0.42, 0, 1))
                    if kind_c[i] == 0 and cnt_m[i] >= 2 and CELL_NOISE[r_, c_] > 0.28 + 0.62 * lv:
                        add(c_, r_, NEEDLE_CH[int(CELL_NOISE[r_, c_] * 6) % 6], rgb_main[i] + WARM * 0.22 * lv)     # needles show between the bulbs
                    else:
                        ch = "." if n == 1 else ":" if n == 2 else "*" if n == 3 else "+" if n <= 5 else "#"
                        colr = WARM * (0.4 + 0.6 * lv) + (np.array((255, 245, 215)) - WARM) * max(0, lv - 0.75) * 2
                        if kind_c[i] == 0: colr = colr * 0.85 + rgb_main[i] * 0.3
                        add(c_, r_, ch, colr)
                elif k == 0 and cnt_m[i] >= 2:
                    rg = rgb_main[i]
                    add(c_, r_, NEEDLE_CH[int(CELL_NOISE[r_, c_] * 6)], rg)

            # top of the tree: a burst of light when the last bulb comes on
            if 7.6 < t < 8.5:
                tx = CX_PX / CW; ty = (BASE_PX - Y1 * SCALE) / CH
                k = (t - 7.6) / 0.9
                for a in range(10):
                    ang = a * TAU / 10 + 0.3
                    for s in range(1, 9):
                        if s / 8 < k:
                            v = (1 - k) * (1 - s / 9)
                            add(tx + np.cos(ang) * s * 1.8, ty + np.sin(ang) * s * 1.1, "*" if s < 3 else "+" if s < 6 else ".",
                                (255 * v + 10, 235 * v + 10, 190 * v + 10))

        # ---- fireplace flames
        for ph, sp, x0, wph, hgt in FLAMES:
            p = (t * sp * 0.6 + ph) % 1.0
            x = x0 + 1.4 * np.sin(p * 6 + wph) * p + 0.6 * np.sin(t * 5 + wph)
            r = 79 - p * hgt * (0.8 + 0.2 * np.sin(t * 6 + ph * 9))
            if p < 0.18: ch, colr = "#", (255, 236, 160)
            elif p < 0.5: ch, colr = "*", (255, 170, 60)
            elif p < 0.8: ch, colr = "^", (232, 90, 28)
            else: ch, colr = ".", (150, 48, 16)
            add(x, r, ch, colr)
        for c in range(10, 36):                                  # embers on the logs
            if CELL_NOISE[79, c] < 0.35 + 0.25 * np.sin(t * 4 + c):
                add(c, 80, "*", (230, 80 + 40 * np.sin(t * 3 + c), 20))

        # ---- candles
        for j, (c0, hgt) in enumerate(CANDLES):
            top = MANTEL_ROW - 4 - hgt
            for r in range(MANTEL_ROW - 3, MANTEL_ROW):                 # brass holder
                add(c0, r, "|", (180, 140, 56))
            add(c0, MANTEL_ROW - 1, "_", (180, 140, 56)); add(c0 - 1, MANTEL_ROW - 1, "_", (180, 140, 56)); add(c0 + 1, MANTEL_ROW - 1, "_", (180, 140, 56))
            for r in range(top, MANTEL_ROW - 3):                        # red wax
                add(c0, r, "|" if (r + j) % 5 else "!", (200, 26, 40) if (r + j) % 3 else (166, 18, 34))
            fk = 0.5 + 0.5 * np.sin(t * (8 + j) + j * 1.9) + 0.25 * np.sin(t * 23 + j)
            dx = int(round(0.8 * np.sin(t * 2.7 + j * 2.1)))
            add(c0, top - 1, "*", (255, 240, 170)); add(c0 + dx, top - 2, "^" if fk > 0.3 else ".", (255, 160, 50))
            if fk > 1.0: add(c0 + dx, top - 3, ".", (255, 120, 40))

        # ---- floating warm motes around the tree
        for ph, sp, off, wp in MOTES:
            yph = 1 - ((t * sp + ph) % 1.0)
            c_ = TREE_CX + off * 30 + 3 * np.sin(t * 0.8 + wp)
            r_ = BASE_ROW - 4 - yph * 52
            v = (0.5 + 0.5 * np.sin(t * 2 + wp)) * smooth((t - 6) / 2) * ft * 0.7
            if v > 0.05:
                add(c_, r_, ".", (255 * v, 200 * v, 120 * v))

        surf.blits(B, False)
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
