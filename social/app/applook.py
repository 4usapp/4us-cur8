# The 4Us app's look for anything we make: deep background with two soft corner glows, a faint living network, double-edged
# glass cards, glass pills, condensed titles and the gradient button. Colors come from the host's style, so it still feels like theirs.
import functools, json, math, os, random
import numpy as np, cv2
from PIL import Image, ImageDraw

def sdf(w, h, x0, y0, x1, y1, r):
    """distance to a rounded box's edge (negative inside): gives smooth edges at any size"""
    X = np.abs(np.arange(w, dtype=np.float32) + .5 - (x0 + x1) / 2)[None] - (x1 - x0) / 2 + r
    Y = np.abs(np.arange(h, dtype=np.float32) + .5 - (y0 + y1) / 2)[:, None] - (y1 - y0) / 2 + r
    return np.sqrt(np.maximum(X, 0) ** 2 + np.maximum(Y, 0) ** 2) + np.minimum(np.maximum(X, Y), 0) - r
fill_m = lambda d: np.clip(.5 - d, 0, 1)
line_m = lambda d, lw, at=0.: np.clip(lw / 2 + .5 - np.abs(d + at), 0, 1)
def mix(a, b, t): return tuple(int(x + (y - x) * t) for x, y in zip(a, b))
light = lambda st: sum(st[0]) / 3 > 150                             # a light color style (cream, blush)
def ink_on(c): return (14, 14, 20) if .3 * c[0] + .59 * c[1] + .11 * c[2] > 110 else (255, 255, 255)

def over(dst, rgb, alpha, x=0, y=0):
    """paint color/image `rgb` through float mask `alpha` (0..1) on a PIL RGBA image at x, y"""
    h, w = alpha.shape
    a = np.zeros((h, w, 4), np.uint8); a[..., :3] = rgb; a[..., 3] = (alpha * 255).astype(np.uint8)
    im = Image.fromarray(a); sx, sy = max(0, -x), max(0, -y)
    if sx or sy: im = im.crop((sx, sy, w, h))
    dst.alpha_composite(im, (max(0, x), max(0, y)))

HOL = f'{os.path.dirname(os.path.abspath(__file__))}/assets/h'; SHAPES = json.load(open(f'{HOL}/set.json'))      # holiday shapes: name -> [how many, has a garland]
RISE = ('hearts', 'rainbow', 'candles', 'notes'); BURST = ('fireworks', 'liberty')
MOODS = ('network', 'confetti', 'bokeh', 'rays', 'waves', 'petals', 'disco', *SHAPES)
@functools.lru_cache(64)
def shape(k, i, px):
    a = np.array(Image.open(f'{HOL}/{k}-{i}.png').convert('RGBA').resize((px, px), Image.LANCZOS)).astype(np.float32); a[..., :3] *= a[..., 3:] / 255; return a[..., [2, 1, 0, 3]]
@functools.lru_cache(8)
def garland(k, w): g = Image.open(f'{HOL}/{k}-top.png').convert('RGBA'); return g.resize((w, int(g.height * w / g.width)), Image.LANCZOS)
def stamp(fr, sp, cx, cy, deg, size, alpha):
    """one shape onto a BGR frame, turned and scaled, with soft edges"""
    n = sp.shape[0]; R = int(size * .75) + 2; x0, y0 = int(cx) - R, int(cy) - R; X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(fr.shape[1], x0 + 2 * R), min(fr.shape[0], y0 + 2 * R)
    if X1 - X0 < 2 or Y1 - Y0 < 2 or alpha < .02: return
    M = cv2.getRotationMatrix2D((n / 2, n / 2), deg, size / n); M[0, 2] += cx - X0 - n / 2; M[1, 2] += cy - Y0 - n / 2
    a = cv2.warpAffine(sp, M, (X1 - X0, Y1 - Y0)) * alpha; r = fr[Y0:Y1, X0:X1]; r[:] = np.clip(r * (1 - a[..., 3:] / 255) + a[..., :3], 0, 255).astype(np.uint8)
class Backdrop:
    """the app's background: two corner glows and a hint of the living network, plus an optional mood. frame(t) moves.
    calm = boxes where words sit: everything fades out behind them"""
    def __init__(s, w, h, st, seed=4, strength=.2, calm=(), mood='network'):
        bg, deep, acc, ink = st; s.w, s.h, s.mood, s.lt, s.st = w, h, mood, light(st), st
        base = np.array(bg if s.lt else mix(bg, (5, 9, 20), .45), np.float32)
        Y, X = np.mgrid[0:h // 8, 0:w // 8].astype(np.float32); Y *= 8 / h; X *= 8 / w; ar = h / w
        g = lambda cx, cy, r: np.exp(-(((X - cx) ** 2 + ((Y - cy) * ar) ** 2) / r ** 2))[..., None]
        f = base + (np.array(acc, np.float32) - base) * g(.2, .04, .42) * .34 + (np.array(deep if s.lt else mix(deep, acc, .22), np.float32) - base) * g(1.0, .84, .75) * .85
        f = cv2.resize(f, (w, h), interpolation=cv2.INTER_CUBIC); f += np.random.default_rng(1).uniform(-1.2, 1.2, (h, w, 1))    # no banding
        s.base = np.clip(f, 0, 255).astype(np.uint8)[..., ::-1].copy()
        m = np.ones((h // 8, w // 8), np.float32)
        for x0, y0, x1, y1 in calm: m[max(0, int(y0) // 8):int(y1) // 8, max(0, int(x0) // 8):int(x1) // 8] = .12
        m = cv2.resize(cv2.GaussianBlur(m, (0, 0), 5), (w, h))
        up = lambda k: cv2.cvtColor((m * k * 255).clip(0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
        s.mask = up(strength * (1 if mood == 'network' else .6)); s.mmask = up({'confetti': .62, 'petals': .5, 'bokeh': .5, 'rays': .3, 'waves': .5, 'disco': .55}.get(mood, 0) * (.75 if s.lt else 1))
        s.calm = m; s.black = np.zeros_like(s.base); rng = random.Random(seed); n = int(26 * h / 1920 + 12); s.pts = []
        for _ in range(4000):                                       # evenly spread, never clumped
            p = (rng.uniform(-.03, 1.03) * w, rng.uniform(-.02, 1.02) * h)
            if all(math.hypot(p[0] - q[0], p[1] - q[1]) > w * .15 for q in s.pts): s.pts.append((*p, rng.random() * 6.28, .35 + rng.random() * .5))
            if len(s.pts) >= n: break
        e = set()
        for i, p in enumerate(s.pts):
            for j in sorted(range(len(s.pts)), key=lambda j: math.hypot(p[0] - s.pts[j][0], p[1] - s.pts[j][1]))[1:4]: e.add((min(i, j), max(i, j)))
        neg = (lambda c: tuple(255 - v for v in c)) if s.lt else (lambda c: c)     # on light styles the network darkens instead of glowing
        s.edges = sorted(e); s.line = neg(mix(acc, (190, 215, 255), .0 if s.lt else .45))[::-1]; s.dot = neg(mix(acc, (255, 255, 255), .0 if s.lt else .25))[::-1]; s.pale = neg(mix(acc, ink, .4))[::-1]
        s.cols = [neg(c)[::-1] for c in (acc, mix(acc, ink, .6), mix(acc, deep, .45), mix(acc, (255, 255, 255), .4) if not s.lt else mix(acc, (0, 0, 0), .2))]
        s.bits = [(rng.random(), rng.random(), rng.random(), rng.random(), rng.randrange(4)) for _ in range(90)]
    def extra(s, t):
        w, h, q = s.w, s.h, 4; px = lambda *v: tuple(int(a * 16) for a in v)
        if s.mood in ('confetti', 'petals'):
            lay = s.black.copy(); pet = s.mood == 'petals'
            for x, y, r, v, c in s.bits[:46 if pet else 80]:
                Y = ((y + t * (.02 + .03 * v)) % 1.08 - .04) * h; X = x * w + math.sin(t * (.6 + v) + r * 6.28) * 34; a = r * 360 + t * (40 + 90 * v) * (1 if r > .5 else -1)
                if pet: cv2.ellipse(lay, px(X, Y), px(16 + 16 * r, 7 + 7 * r), a, 0, 360, s.cols[c], -1, cv2.LINE_AA, q)
                else:
                    box = cv2.boxPoints(((X, Y), (9 + 9 * r, 20 * abs(math.cos(t * (1 + 2 * v) + r * 6)) + 3), a)); cv2.fillConvexPoly(lay, (box * 16).astype(np.int32), s.cols[c], cv2.LINE_AA, q)
            return lay
        if s.mood == 'disco':
            lay = s.black.copy(); g = w // 12
            for r in range(h // g + 1):
                for k in range(13):
                    b = .5 + .5 * math.sin(t * 2.2 + r * .9 + k * 1.7 + math.sin(k * r)); b *= b
                    if b > .08: cv2.circle(lay, px((k + .5 * (r % 2)) * g, r * g), int((3 + 8 * b) * 16), tuple(int(v * b) for v in s.cols[(k + r) % 2]), -1, cv2.LINE_AA, q)
            return lay
        W, H = w // 8, h // 8; lay = np.zeros((H, W, 3), np.uint8)
        if s.mood == 'bokeh':
            for x, y, r, v, c in s.bits[:26]:
                one = np.zeros_like(lay); X, Y = (x + .05 * math.sin(t * .5 + r * 6)) * W, (y + .04 * math.cos(t * .4 + v * 6)) * H; R = W * (.04 + .09 * r); k = .35 + .35 * math.sin(t + v * 6) ** 2
                cv2.circle(one, px(X, Y), int(R * 16), tuple(int(z * k) for z in s.cols[c]), -1, cv2.LINE_AA, q); lay = cv2.add(lay, one)
            lay = cv2.GaussianBlur(lay, (0, 0), 1.6)
        elif s.mood == 'rays':
            cx, cy = W * .5, H * .36; R = H * 1.1
            for k in range(14):
                a = k * math.pi / 7 + t * .09; p = [(cx, cy)] + [(cx + R * math.cos(a + d), cy + R * math.sin(a + d)) for d in (-.11, .11)]
                cv2.fillConvexPoly(lay, (np.array(p) * 16).astype(np.int32), s.cols[0], cv2.LINE_AA, q)
            lay = cv2.GaussianBlur(lay, (0, 0), 1.2)
        elif s.mood == 'waves':
            lay = s.black.copy(); xs = np.arange(-20, w + 40, 20)
            for k in range(11):
                for y0, sg in ((h * .9, 1), (h * .07, -1)):
                    ys = y0 + sg * k * 17 + np.sin(xs / 170 + t * .9 + k * .28) * (34 + k * 3) + np.sin(xs / 90 - t * .6 + k * .2) * 12
                    cv2.polylines(lay, [(np.stack([xs, ys], 1) * 16).astype(np.int32)], False, s.cols[k % 3], 3, cv2.LINE_AA, q)
            return lay
        return cv2.resize(lay, (w, h), interpolation=cv2.INTER_CUBIC)
    def net(s, t=0.):
        """only the moving light, on black"""
        lay = s.black.copy(); q = 4
        P = [(int((x + math.sin(t * v + p) * 26) * 16), int((y + math.cos(t * v * .8 + p) * 26) * 16)) for x, y, p, v in s.pts]
        for i, j in s.edges: cv2.line(lay, P[i], P[j], s.line, 2, cv2.LINE_AA, q)
        for i, p in enumerate(P):
            big = i % 4 == 0; cv2.circle(lay, p, (8 if big else 5) * 16, s.dot if big else s.pale, -1, cv2.LINE_AA, q)
        for n in range(3):                                          # a few pulses travelling the lines
            f = (t * .5 + n * .33) % 1; i, j = s.edges[(n * 7 + int(t * .5 + n * .33)) % len(s.edges)]
            cv2.circle(lay, (int(P[i][0] + (P[j][0] - P[i][0]) * f), int(P[i][1] + (P[j][1] - P[i][1]) * f)), 6 * 16, (255, 255, 255), -1, cv2.LINE_AA, q)
        lay = cv2.multiply(lay, s.mask, scale=1 / 255)
        return lay if s.mood == 'network' or s.mood in SHAPES else cv2.add(lay, cv2.multiply(s.extra(t), s.mmask, scale=1 / 255))
    def dress(s, fr, t):
        """holiday shapes drifting (or bursting), faded where words sit"""
        k = s.mood; n = SHAPES[k][0]; u = s.w / 1080; N = 12 if k in BURST else 26
        for i, (x, y, r, v, c) in enumerate(s.bits[:N]):
            sp = shape(k, i % n, 160)
            if k in BURST and i % n < 3:
                p = (t * (.28 + .16 * v) + r) % 1; X, Y = (.06 + .88 * x) * s.w, (.03 + .9 * y) * s.h; size = (90 + 250 * r) * u * (.25 + .75 * (1 - (1 - p) ** 3)); al = min(1, p * 8) * (1 - p) ** .8 * .9; deg = r * 40
            else:
                d = -1 if k in RISE else 1; Y = ((y + d * t * (.018 + .022 * v)) % 1.12 - .06) * s.h; X = x * s.w + math.sin(t * (.5 + v) + r * 6.28) * 30 * u; size = (44 + 62 * r * r + 14 * v) * u; al = .5 + .45 * r; deg = math.sin(t * (.5 + v) + r * 9) * (16 if k in ('spooky', 'candles', 'ribbons', 'ties', 'notes', 'pennants', 'clovers', 'hearts', 'rainbow') else 40) + (0 if k in ('spooky', 'candles', 'ribbons', 'ties', 'notes', 'pennants', 'hearts', 'rainbow') else r * 360)
            h, w = s.calm.shape[:2]; cm = float(s.calm[min(h - 1, max(0, int(Y))), min(w - 1, max(0, int(X)))]); stamp(fr, sp, X, Y, deg, size, al * (.10 if cm < .5 else cm))
        return fr
    def frame(s, t=0.):
        fr = cv2.subtract(s.base, s.net(t)) if s.lt else cv2.add(s.base, s.net(t)); return s.dress(fr, t) if s.mood in SHAPES else fr

def glass(im, x, y, w, h, st, r=44, double=True, tint=.2, glow=True, art=None, pad=0):
    """a glass card like the app's event card: soft shadow, see-through body, sheen, light outer edge + thin inner edge"""
    bg, deep, acc, ink = st; m = 60; W, H = w + 2 * m, h + 2 * m; d = sdf(W, H, m, m, m + w, m + h, r); inside = fill_m(d)
    if glow: over(im, (0, 0, 0), np.clip(1 - (d - 4) / 48, 0, 1) ** 2 * (.2 if light(st) else .42), x - m, y - m + 10)
    gx = np.linspace(0, 1, W, dtype=np.float32)[None]; gy = np.linspace(0, 1, H, dtype=np.float32)[:, None]; dia = (gx + gy) / 2
    body = (np.array((255, 255, 255), np.float32) * (1 - dia[..., None] * .06) if light(st) else np.array(mix(deep, (30, 44, 70), .5), np.float32) * (1 - dia[..., None] * .35)) + 255 * .10 * np.clip(1 - dia * 2.4, 0, 1)[..., None]
    over(im, np.clip(body, 0, 255).astype(np.uint8), inside * (.55 + tint), x - m, y - m)
    if art is not None:
        a = art.convert('RGB').resize((w - 2 * pad, h - 2 * pad), Image.LANCZOS); aw, ah = a.size
        over(im, np.array(a), fill_m(sdf(aw, ah, 0, 0, aw, ah, max(4, r - pad))), x + pad, y + pad)
    edge = mix(acc, ink, .15) if light(st) else mix(acc, (205, 228, 255), .62); lit = .5 + .5 * np.abs(np.cos(dia * math.pi * 1.5))
    over(im, edge, line_m(d, 2.6, 1.5) * lit, x - m, y - m)
    if double: over(im, edge, line_m(d, 1.4, 9) * lit * .55, x - m, y - m)

def chip(im, cx, cy, txt, f, st, on=False, px=34, hgt=None):
    """a glass pill; on=True is the lit one (like the app's selected tab)"""
    bg, deep, acc, ink = st; w = int(f.getlength(txt) + px * 2); h = int(hgt or f.size * 2.05); x, y = int(cx - w / 2), int(cy - h / 2)
    glass(im, x, y, w, h, st, r=h // 2, double=False, tint=.3, glow=False)
    if on: over(im, acc, line_m(sdf(w, h, 0, 0, w, h, h / 2), 4, 2.4), x, y)
    ImageDraw.Draw(im).text((cx, cy), txt, font=f, fill=ink if on and light(st) else acc if on else mix(ink, deep, .12), anchor='mm'); return w

def button(im, x, y, w, h, txt, f, st):
    """the app's gradient button; returns its box so the video can run a shine across it"""
    acc = st[2]; d = sdf(w, h, 0, 0, w, h, h / 2); gx = np.linspace(0, 1, w, dtype=np.float32)[None, :, None]; gy = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    a, b = np.array(mix(acc, (255, 255, 255), .58), np.float32), np.array(mix(acc, (0, 0, 0), .04), np.float32)
    col = a + (b - a) * np.clip(gx * 1.15, 0, 1) - 22 * gy ** 2
    over(im, np.clip(np.repeat(col, 1, 0), 0, 255).astype(np.uint8), fill_m(d), x, y); over(im, (255, 255, 255), line_m(d, 2, 1.5) * .6, x, y)
    ImageDraw.Draw(im).text((x + w / 2, y + h / 2), txt, font=f, fill=ink_on(acc), anchor='mm'); return x, y, w, h

def peek(im, x, y, w, h, st, side, art=None):
    """the neighbour card peeking in from the edge, as when you swipe Explore"""
    lay = Image.new('RGBA', (w + 160, h + 160), (0, 0, 0, 0))
    if art is not None:
        s = max(w / art.width, h / art.height); a = art.convert('RGB').resize((int(art.width * s) + 1, int(art.height * s) + 1)); ox, oy = (a.width - w) // 2, (a.height - h) // 2
        art = Image.blend(a.crop((ox, oy, ox + w, oy + h)), Image.new('RGB', (w, h), st[0]), .35)
    glass(lay, 80, 80, w, h, st, art=art, pad=10 if art is not None else 0)
    lay = lay.rotate(-3.2 * side, Image.BICUBIC); px, py = x - 80, y - 80
    l, t = max(0, -px), max(0, -py); r = min(lay.width, im.width - px); b = min(lay.height, im.height - py)
    if r > l and b > t: im.alpha_composite(lay.crop((l, t, r, b)), (px + l, py + t))
