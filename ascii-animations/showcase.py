"""Split-screen showcase: the animation on top, its own source code being typed out below it.

    python showcase.py sunset_bridge

Keys: Space pause · R replay · S screenshot · Esc quit.   Tweak CPS (typing speed) and PANEL_H below.
Test: python showcase.py christmas_room --shot 6.0 out.png
"""
import sys, os, re, importlib

NAMES = ["christmas_room", "lantern_ascii", "sky_lanterns", "racket_ascii", "sunset_bridge", "sunset_bridge_sparse"]
args = [a for a in sys.argv[1:] if not a.startswith("--")]
name = args[0].replace(".py", "") if args else "christmas_room"
if name not in NAMES:
    sys.exit("usage: python showcase.py [" + " | ".join(NAMES) + "]")
if "--shot" in sys.argv:
    os.environ["SDL_VIDEODRIVER"] = "dummy"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pygame

mod = importlib.import_module(name)
W, H = mod.W, mod.H
LOOP = getattr(mod, "LOOP", None)

CPS = 180            # characters typed per second
PANEL_H = 330
FONT_PX, LH = 14, 18
BG, GUTTER, TAB = (14, 17, 24), (84, 92, 110), (24, 28, 38)
BAR, BAR_EDGE, GUTTER_HI = (30, 37, 53), (98, 150, 255), (190, 200, 222)   # current-line band, its left accent, bright line number
C_TEXT, C_KW, C_STR = (212, 218, 230), (255, 123, 114), (126, 214, 140)
C_COM, C_NUM, C_DEF = (110, 120, 140), (255, 176, 96), (130, 190, 255)
KEYWORDS = set("""import from as def class return if elif else for while in not and or is None True False
with try except finally lambda pass break continue global yield raise assert del""".split())
TOKEN = re.compile(r'(#.*$)|("[^"]*"|\'[^\']*\')|(\b\d[\d_.]*\b)|([A-Za-z_]\w*)|(\s+)|(.)')


def load_lines():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), name + ".py")
    lines, in_doc = [], False
    for raw in open(path, encoding="utf-8").read().split("\n"):
        spans = []
        if in_doc or '"""' in raw:
            n = raw.count('"""')
            spans = [(raw, C_STR)]
            if n == 1: in_doc = not in_doc
        else:
            prev = ""
            for m in TOKEN.finditer(raw):
                s = m.group(0)
                if m.group(1): col = C_COM
                elif m.group(2): col = C_STR
                elif m.group(3): col = C_NUM
                elif m.group(4):
                    col = C_KW if s in KEYWORDS else C_DEF if prev in ("def", "class") else C_TEXT
                    prev = s
                else: col = C_TEXT
                spans.append((s, col))
        lines.append(spans)
    return lines


def main():
    pygame.init()
    font = pygame.font.SysFont("menlo,consolas,dejavusansmono,couriernew,monospace", FONT_PX)
    cw = font.size("M")[0]
    lines = load_lines()
    # cost of typing each line = its characters without the indent (the indent appears instantly)
    cost = [len("".join(s for s, _ in sp).lstrip()) + 1 for sp in lines]
    total = sum(cost)
    nvis = (PANEL_H - 30) // LH
    gut = cw * 4 + 14
    ren = mod.Renderer()
    anim = pygame.Surface((W, H))
    band = [None]                                              # y of the highlight band: it glides to the current line

    def draw_code(surf, elapsed):
        surf.fill(BG, (0, H, W, PANEL_H))
        surf.fill(TAB, (0, H, W, 24))
        surf.blit(font.render(f"  {name}.py", True, C_TEXT), (4, H + 4))
        pos = int(elapsed * CPS) % (total + CPS)             # a one-second pause at the end, then start over
        pos = min(pos, total)
        n = 0
        while n < len(lines) - 1 and pos >= cost[n]:
            pos -= cost[n]; n += 1
        first = max(0, n - nvis + 1)
        y = H + 28
        target = y + (n - first) * LH
        band[0] = target if band[0] is None else band[0] + (target - band[0]) * 0.35
        surf.fill(BAR, (0, int(band[0]) - 1, W, LH))                   # the highlight band: drawn BEFORE the text
        surf.fill(BAR_EDGE, (0, int(band[0]) - 1, 3, LH))              # accent bar on its left edge
        for i in range(first, n + 1):
            surf.blit(font.render(f"{i + 1:>3}", True, GUTTER_HI if i == n else GUTTER), (6, y))
            left = pos if i == n else 10 ** 9
            text = "".join(s for s, _ in lines[i])
            indent = len(text) - len(text.lstrip())
            x, used = gut, -indent                           # chars typed so far, indent is free
            for s, col in lines[i]:
                for ch in s:
                    if used >= left: break
                    if x < W - cw and ch != " ":
                        c2 = col
                        if i == n:                                      # the last few typed characters start white, then settle
                            k = max(0.0, 1 - (left - used) / 8.0)
                            c2 = tuple(int(c + (250 - c) * k) for c in col)
                        surf.blit(font.render(ch, True, c2), (x, y))
                    x += cw; used += 1
                else:
                    continue
                break
            if i == n and int(elapsed * 2) % 2 == 0:          # blinking cursor
                surf.fill((240, 240, 240), (min(x, W - cw), y + 1, cw // 2 + 1, LH - 4))
            y += LH

    if "--shot" in sys.argv:
        i = sys.argv.index("--shot")
        t = float(sys.argv[i + 1])
        screen = pygame.Surface((W, H + PANEL_H))
        ren.frame(anim, t); screen.blit(anim, (0, 0)); draw_code(screen, t * 3)
        pygame.image.save(screen, sys.argv[i + 2])
        return

    desktop_w, desktop_h = pygame.display.get_desktop_sizes()[0]
    full_h = H + PANEL_H
    zoom = min(1, (desktop_w - 48) / W, (desktop_h - 88) / full_h)
    window = pygame.display.set_mode((round(W * zoom), round(full_h * zoom)))
    screen = window if zoom == 1 else pygame.Surface((W, full_h))
    pygame.display.set_caption(f"{mod.TITLE} + code")
    clock = pygame.time.Clock()
    t = elapsed = 0.0
    paused, shots = False, 0
    while True:
        dt = clock.tick(30) / 1000.0
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                return
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_SPACE: paused = not paused
                elif e.key == pygame.K_r:
                    t = elapsed = dt = 0.0
                    paused = False
                    band[0] = None
                elif e.key == pygame.K_s:
                    shots += 1; pygame.image.save(screen, f"showcase_{shots}.png")
        if not paused:
            t += dt; elapsed += dt
            if LOOP and not getattr(mod, "HOLD", False): t %= LOOP
        ren.frame(anim, t)
        screen.blit(anim, (0, 0))
        draw_code(screen, elapsed)
        if screen is not window:
            window.blit(pygame.transform.smoothscale(screen, window.get_size()), (0, 0))
        pygame.display.flip()


if __name__ == "__main__":
    main()
