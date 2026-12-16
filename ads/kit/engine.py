# 4Us ad pieces v3: one data-driven motion engine in the current brand (navy, ice blue, gold diamond, glass 4U,
# living network, gold cursive 4Us). Each kept piece becomes a 7 s video (9:16 or 4:5); carousels become 3 slides.
#   python3 engine.py render N [N...]   |   python3 engine.py stills N t1,t2
import sys, os, json, math, subprocess, random
import numpy as np, cv2, cairocffi as cairo
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ADS = HERE
REPO = os.path.dirname(os.path.dirname(HERE))
FPS, DUR = 30, 7.0
GOLD = (255, 198, 90); ICE = (156, 217, 255); NAVY = (8, 15, 30); CREAM = (245, 248, 255)
F_COND = f'{ADS}/assets/ArchivoCond-800.ttf'; F_8 = f'{ADS}/assets/Archivo-800.ttf'; F_6 = f'{ADS}/assets/Archivo-600.ttf'
F_MONO = f'{ADS}/assets/GeistMono-Medium.ttf'
GLASS = Image.open(f'{ADS}/assets/glass.png').convert('RGBA')
DIAMOND = Image.open(f'{ADS}/assets/diamond.png').convert('RGBA')
FLYERS = [f'{REPO}/social/assets/flyers/{n}.png' for n in ['rnb', 'brunch', 'comedy', 'day-party', 'run-club', 'sound-bath', 'art-walk', 'vinyl']]
PILLARS = ['Nightlife', 'Wellness', 'Food & Drink', 'Culture', 'Community']
WRITE_MOV = f'{ADS}/assets/write.mov'

clamp = lambda x, a=0., b=1.: max(a, min(b, x))
seg = lambda t, a, b: clamp((t - a) / (b - a))
eo = lambda x: 1 - (1 - clamp(x)) ** 3
def back(x, k=1.6):
    x = clamp(x) - 1; return 1 + (k + 1) * x ** 3 + k * x ** 2

# ---------------------------------------------------------------- drawing helpers (RGBA uint8 layers, BGR frame)
def blend(dst, rgba, cx, cy, alpha=1.0):
    if alpha <= 0.01 or rgba is None: return
    H, W = dst.shape[:2]; h, w = rgba.shape[:2]; x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + w, W), min(y0 + h, H)
    if X1 <= X0 or Y1 <= Y0: return
    s = rgba[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]; a = s[..., 3:4].astype(np.float32) * (alpha / 255)
    r = dst[Y0:Y1, X0:X1].astype(np.float32); dst[Y0:Y1, X0:X1] = (r + (s[..., 2::-1].astype(np.float32) - r) * a).astype(np.uint8)
def scaled(rgba, s, sx=None):
    sx = s if sx is None else sx
    h, w = rgba.shape[:2]; nw, nh = max(2, int(w * sx)), max(2, int(h * s))
    return cv2.resize(rgba, (nw, nh), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
def pil(im): return np.array(im.convert('RGBA'))
def surf_rgba(S):
    a = np.ndarray((S.get_height(), S.get_width(), 4), np.uint8, S.get_data(), strides=(S.get_stride(), 4, 1)).copy()
    al = a[..., 3:4].astype(np.float32); rgb = np.where(al > 0, a[..., :3] * 255. / np.maximum(al, 1), 0)
    return np.dstack([rgb[..., 2], rgb[..., 1], rgb[..., 0], al[..., 0]]).clip(0, 255).astype(np.uint8)
def rrect(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

def glass_card(img_path, w, h, r=26, hud=False):
    """flyer crop inside a translucent blue/gold glass ticket with a soft glow"""
    art = Image.open(img_path).convert('RGB'); aw, ah = art.size; s = max(w / aw, h / ah)
    art = art.resize((int(aw * s) + 1, int(ah * s) + 1), Image.LANCZOS); ox, oy = (art.width - w) // 2, (art.height - h) // 2
    art = np.array(art.crop((ox, oy, ox + w, oy + h)))
    pad = 40; W, H = w + 2 * pad, h + 2 * pad
    S = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(S)
    argb = bytearray(np.dstack([art[..., 2], art[..., 1], art[..., 0], np.full(art.shape[:2], 255, np.uint8)]).tobytes())
    a = cairo.ImageSurface.create_for_data(argb, cairo.FORMAT_ARGB32, w, h, w * 4)
    c.save(); rrect(c, pad, pad, w, h, r); c.clip(); c.set_source_surface(a, pad, pad); c.paint(); c.restore()
    g = cairo.LinearGradient(pad, pad, pad + w, pad + h); g.add_color_stop_rgba(0, .61, .85, 1, 1); g.add_color_stop_rgba(1, 1, .78, .35, 1)
    rrect(c, pad + 1.5, pad + 1.5, w - 3, h - 3, r); c.set_source(g); c.set_line_width(3); c.stroke()
    sheen = cairo.LinearGradient(pad, pad, pad + w * .6, pad + h * .5); sheen.add_color_stop_rgba(0, 1, 1, 1, .16); sheen.add_color_stop_rgba(1, 1, 1, 1, 0)
    rrect(c, pad, pad, w, h, r); c.set_source(sheen); c.fill()
    if hud:
        c.set_source_rgba(1, .78, .35, .95); c.set_line_width(3); c.set_line_cap(cairo.LINE_CAP_ROUND); L = 30; o = 12
        for x, y, sx, sy in [(pad - o, pad - o, 1, 1), (pad + w + o, pad - o, -1, 1), (pad - o, pad + h + o, 1, -1), (pad + w + o, pad + h + o, -1, -1)]:
            c.move_to(x, y + sy * L); c.line_to(x, y); c.line_to(x + sx * L, y); c.stroke()
    S.flush(); rgba = surf_rgba(S)
    q = cv2.GaussianBlur(cv2.resize(rgba[..., 3], (W // 4, H // 4)), (0, 0), 6); gl = cv2.resize(q, (W, H)).astype(np.float32)[..., None] / 255 * .6
    col = np.array(ICE, np.float32) * (1 - np.linspace(0, 1, W)[None, :, None]) + np.array(GOLD, np.float32) * np.linspace(0, 1, W)[None, :, None]
    a0 = rgba[..., 3:4] / 255.; oa = a0 + gl * (1 - a0); orgb = (rgba[..., :3] * a0 + col * gl * (1 - a0)) / np.maximum(oa, 1e-4)
    return np.dstack([orgb, oa * 255]).clip(0, 255).astype(np.uint8)

def text_img(lines, size, font=F_COND, fill=CREAM, upper=True, stroke=0, gap=1.02, gold_words=(), diamonds=True, align='center', maxw=960):
    """headline: periods become gold diamonds (brand rule), chosen words in gold"""
    f = ImageFont.truetype(font, size)
    if isinstance(lines, str):   # wrap
        words = (lines.upper() if upper else lines).split(); out = []; cur = ''
        for wd in words:
            test = (cur + ' ' + wd).strip()
            if f.getlength(test.replace('.', '')) + size * 0.3 > maxw and cur: out.append(cur); cur = wd
            else: cur = test
        out.append(cur); lines = out
    dia = size * 0.22
    def wlen(s): return f.getlength(s.replace('.', '')) + s.count('.') * dia * 1.6
    Wd = int(max(wlen(l) for l in lines) + 40); Hd = int(len(lines) * size * gap + size * 0.35)
    im = Image.new('RGBA', (Wd, Hd)); d = ImageDraw.Draw(im)
    gw = {g.upper() if upper else g for g in gold_words}
    for li, ln in enumerate(lines):
        x = (Wd - wlen(ln)) / 2 if align == 'center' else 20; y = 10 + li * size * gap
        for wi, wd in enumerate(ln.split(' ')):
            core = wd.rstrip('.!?,'); col = GOLD if core.strip('.,!?') in gw else fill
            for ch in wd:
                if ch == '.' and diamonds:
                    cx, cy = x + dia * .8, y + size * 0.78
                    d.polygon([(cx, cy - dia), (cx + dia * .7, cy), (cx, cy + dia), (cx - dia * .7, cy)], fill=GOLD + (255,)); x += dia * 1.6
                else:
                    d.text((x, y), ch, font=f, fill=col + (255,), stroke_width=stroke, stroke_fill=(5, 10, 22, 255)); x += f.getlength(ch)
            x += f.getlength(' ')
    sh = im.split()[3].filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * .5))
    base = Image.new('RGBA', im.size, (0, 0, 0, 0)); base.putalpha(sh)
    return np.array(Image.alpha_composite(base, im))

def pill(text, size=46, gold=True):
    f = ImageFont.truetype(F_8, size); tw = f.getlength(text); w, h = int(tw + size * 1.8), int(size * 2.1)
    S = cairo.ImageSurface(cairo.FORMAT_ARGB32, w + 60, h + 60); c = cairo.Context(S)
    g = cairo.LinearGradient(0, 30, 0, 30 + h); g.add_color_stop_rgba(0, 1, .88, .63, 1); g.add_color_stop_rgba(1, 1, .78, .35, 1)
    rrect(c, 30, 30, w, h, h / 2); c.set_source(g) if gold else c.set_source_rgba(.08, .14, .28, .85); c.fill()
    S.flush(); im = Image.fromarray(surf_rgba(S)); d = ImageDraw.Draw(im)
    d.text((30 + w / 2, 30 + h / 2), text, font=f, anchor='mm', fill=(26, 18, 5, 255) if gold else CREAM + (255,))
    glow = im.split()[3].filter(ImageFilter.GaussianBlur(16)).point(lambda v: int(v * .45)); base = Image.new('RGBA', im.size, GOLD + (0,)); base.putalpha(glow)
    return np.array(Image.alpha_composite(base, im))

def label(text, size=44):
    f = ImageFont.truetype(F_6, size); tw = f.getlength(text); w, h = int(tw + size * 1.3), int(size * 1.9)
    S = cairo.ImageSurface(cairo.FORMAT_ARGB32, w + 20, h + 20); c = cairo.Context(S)
    rrect(c, 10, 10, w, h, h / 2); c.set_source_rgba(.05, .1, .22, .82); c.fill_preserve(); c.set_source_rgba(.61, .85, 1, .55); c.set_line_width(2); c.stroke()
    S.flush(); im = Image.fromarray(surf_rgba(S)); ImageDraw.Draw(im).text((10 + w / 2, 10 + h / 2), text, font=f, anchor='mm', fill=CREAM + (255,))
    return np.array(im)

# ---------------------------------------------------------------- background: navy + glows + the living network
class BG:
    def __init__(s, W, H, seed):
        s.W, s.H = W, H; rng = random.Random(seed)
        g = np.zeros((H // 8, W // 8, 3), np.uint8)
        cv2.circle(g, (int(W / 8 * .2), int(H / 8 * .18)), int(W / 8 * .7), (150, 90, 30), -1)
        cv2.circle(g, (int(W / 8 * .85), int(H / 8 * .8)), int(W / 8 * .6), (40, 120, 190), -1)
        s.base = cv2.add((cv2.resize(cv2.GaussianBlur(g, (0, 0), 22), (W, H)) * .38).astype(np.uint8), np.full((H, W, 3), (30, 15, 8), np.uint8))
        s.pts = [(rng.random() * W, rng.random() * H, rng.random() * 6.28, .5 + rng.random()) for _ in range(int(46 * H / 1920 + 10))]
        s.nb = [sorted(range(len(s.pts)), key=lambda j: (s.pts[i][0] - s.pts[j][0]) ** 2 + (s.pts[i][1] - s.pts[j][1]) ** 2)[1:3] for i in range(len(s.pts))]
    def frame(s, t, strength=1.0):
        img = s.base.copy(); lay = img.copy()
        P = [(x + math.sin(t * v + p) * 30, y + math.cos(t * v * .8 + p) * 30) for x, y, p, v in s.pts]
        for i, nb in enumerate(s.nb):
            for j in nb: cv2.line(lay, tuple(map(int, P[i])), tuple(map(int, P[j])), (170, 145, 100), 2, cv2.LINE_AA)
        for i, (x, y) in enumerate(P):
            cv2.circle(lay, (int(x), int(y)), 7 if i % 5 == 0 else 4, (110, 209, 255) if i % 5 == 0 else (255, 217, 156), -1, cv2.LINE_AA)
        return cv2.addWeighted(lay, .55 * strength, img, 1 - .55 * strength, 0)

# ---------------------------------------------------------------- motifs (each draws into frame for t in [0, 5])
def motif_web(fr, t, L, P):
    cx, cy = L['cx'], L['my']; R = L['r']
    labels = P.get('labels') or PILLARS
    pts = [(cx + R * math.cos(-math.pi / 2 + i * 2 * math.pi / len(labels)), cy + R * .78 * math.sin(-math.pi / 2 + i * 2 * math.pi / len(labels))) for i in range(len(labels))]
    lay = fr.copy()
    for i, (x, y) in enumerate(pts):
        e = eo(seg(t, .7 + i * .22, 1.2 + i * .22))
        if e > 0: cv2.line(lay, (int(cx), int(cy)), (int(cx + (x - cx) * e), int(cy + (y - cy) * e)), (210, 190, 140), 3, cv2.LINE_AA)
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]; e = eo(seg(t, 2.0 + i * .1, 2.5 + i * .1))
        if e > 0: cv2.line(lay, tuple(map(int, a)), (int(a[0] + (b[0] - a[0]) * e), int(a[1] + (b[1] - a[1]) * e)), (170, 145, 100), 2, cv2.LINE_AA)
    np.copyto(fr, cv2.addWeighted(lay, .85, fr, .15, 0))
    for i, (x, y) in enumerate(pts):   # pings travelling out
        f = ((t - 1.4) * .7 + i * .2) % 1
        if t > 1.4: cv2.circle(fr, (int(cx + (x - cx) * f), int(cy + (y - cy) * f)), 7, (120, 215, 255), -1, cv2.LINE_AA)
    d = back(seg(t, .2, .8)); blend(fr, scaled(L['dia'], .4 + .6 * d), cx, cy - 120 * (1 - d), min(1, seg(t, .2, .4) * 3))
    for i, (x, y) in enumerate(pts):
        e = back(seg(t, 1.0 + i * .22, 1.4 + i * .22))
        if e > 0: blend(fr, scaled(L['labels'][i], .5 + .5 * e), x, y, min(1, e))

def motif_cards(fr, t, L, P):
    cx, cy = L['cx'], L['my']; n = 3
    for i in range(n):
        e = back(seg(t, .3 + i * .15, .9 + i * .15), 1.2); ang = (i - 1) * 13 * e
        card = L['cards'][i]
        glow = .5 + .5 * math.sin(max(0, t - 1.5 - i * .6) * 4) if 1.5 + i * .6 < t < 2.3 + i * .6 else 0
        h, w = card.shape[:2]; M = cv2.getRotationMatrix2D((w / 2, h / 2), -ang, .55 + .45 * e)
        c_, s_ = abs(M[0, 0]), abs(M[0, 1]); nw, nh = int(h * s_ + w * c_), int(h * c_ + w * s_); M[0, 2] += nw / 2 - w / 2; M[1, 2] += nh / 2 - h / 2
        r = cv2.warpAffine(card, M, (nw, nh), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
        x = cx + (i - 1) * L['spread'] * e; y = cy + abs(i - 1) * 40 * e + (1 - e) * 300
        blend(fr, r, x, y, min(1, e * 2))
        if glow > 0:
            g = r.copy(); g[..., :3] = GOLD; g[..., 3] = (g[..., 3] * .45 * glow).astype(np.uint8); blend(fr, cv2.GaussianBlur(g, (0, 0), 14), x, y)

def motif_phone(fr, t, L, P):
    cx, cy = L['cx'], L['my']; ph = L['phone']; h, w = ph.shape[:2]
    bob = 6 * math.sin(t * 2.2)
    e = eo(seg(t, .1, .7)); y = cy + (1 - e) * 500 + bob
    # screen content: cards scrolling inside the phone
    scr = L['screen'].copy(); sh, sw = scr.shape[:2]; off = int((t * 90) % (L['stripH']))
    strip = L['strip']; view = np.concatenate([strip, strip])[off:off + sh]
    scr[:view.shape[0]] = view[:, :sw]
    tabs = L['tabs']; scr[sh - tabs.shape[0]:] = tabs
    frame_img = ph.copy(); sx, sy = L['scr_off']
    sub = frame_img[sy:sy + sh, sx:sx + sw]; m = L['scr_mask'][..., None]
    sub[..., :3] = (sub[..., :3] * (1 - m) + scr[..., ::-1] * m).astype(np.uint8); sub[..., 3] = np.maximum(sub[..., 3], (m[..., 0] * 255).astype(np.uint8))
    blend(fr, frame_img, cx, y, e)

def motif_ticket(fr, t, L, P):
    cx, cy = L['cx'], L['my']; tk = L['ticket']; back_side = L['ticket_back']
    e = back(seg(t, .2, .8)); flip = seg(t, 1.5, 2.1); c = math.cos(flip * math.pi)
    img = tk if c > 0 else back_side
    sx = max(.02, abs(c)) * (.5 + .5 * e)
    blend(fr, scaled(img, .5 + .5 * e, sx), cx, cy + (1 - e) * 200, min(1, e * 2))
    if 2.1 < t < 3.1:   # gold ping ring
        k = seg(t, 2.1, 3.1); cv2.circle(fr, (int(cx), int(cy)), int(120 + 380 * k), (110, 209, 255), 3, cv2.LINE_AA) if False else None
        ov = fr.copy(); cv2.circle(ov, (int(cx), int(cy)), int(150 + 420 * k), (90, 198, 255), 6, cv2.LINE_AA)
        np.copyto(fr, cv2.addWeighted(ov, 1 - k, fr, k, 0))

def motif_gift(fr, t, L, P):
    cx, cy = L['cx'], L['my']; e = back(seg(t, .2, .9))
    turn = math.cos(t * 2.4); dia = scaled(L['dia_big'], .4 + .6 * e, (.4 + .6 * e) * max(.15, abs(turn)))
    for k in range(3):
        ph = ((t * .6) + k / 3) % 1
        ov = fr.copy(); cv2.circle(ov, (int(cx), int(cy)), int(120 + 360 * ph), (90, 198, 255), 4, cv2.LINE_AA)
        np.copyto(fr, cv2.addWeighted(ov, .6 * (1 - ph), fr, 1 - .6 * (1 - ph), 0))
    g = L['dia_glow']; blend(fr, g, cx, cy, .5 + .3 * math.sin(t * 3))
    blend(fr, dia, cx, cy + 10 * math.sin(t * 2), min(1, e * 2))
    for i in range(6):   # orbiting gold sparks
        a = t * 1.3 + i * math.pi / 3; blend(fr, L['spark'], cx + 300 * math.cos(a), cy + 110 * math.sin(a), min(1, e))

def motif_type(fr, t, L, P):
    # the headline itself is the motif: big kinetic words with an underline sweep and diamond
    cx, cy = L['cx'], L['my']; words = L['big_words']
    for i, (img, x, y) in enumerate(words):
        e = back(seg(t, .3 + i * .16, .75 + i * .16));
        if e <= 0: continue
        blend(fr, scaled(img, .6 + .4 * e), x, y + (1 - e) * 60, min(1, e * 1.5))
    u = eo(seg(t, 1.6, 2.3))
    if u > 0:
        y = L['type_bottom'] + 30; x0 = cx - L['type_w'] / 2; ov = fr.copy()
        cv2.line(ov, (int(x0), int(y)), (int(x0 + L['type_w'] * u), int(y)), (90, 198, 255), 6, cv2.LINE_AA)
        np.copyto(fr, cv2.addWeighted(ov, .9, fr, .1, 0)); blend(fr, L['spark'], x0 + L['type_w'] * u, y)

def motif_money(fr, t, L, P):
    """4Us never holds your money: the money line pauses at 4Us, the logo taps it on to the host"""
    cx, cy = L['cx'], L['my']; gx, hx = cx - 360, cx + 360
    blend(fr, L['guest'], gx, cy, eo(seg(t, .1, .5))); blend(fr, L['host'], hx, cy, eo(seg(t, .1, .5)))
    lg = scaled(L['logo_mid'], 1 + .12 * math.exp(-((t - 2.35) / .08) ** 2)); blend(fr, lg, cx, cy - 10, eo(seg(t, .3, .7)))
    a = eo(seg(t, .8, 1.7)); x_a = gx + 90 + (cx - 110 - gx - 90) * a
    b = eo(seg(t, 2.4, 3.2)); x_b = cx + 110 + (hx - 90 - cx - 110) * b
    ov = fr.copy()
    if a > 0: cv2.line(ov, (int(gx + 90), int(cy)), (int(x_a), int(cy)), (90, 198, 255), 8, cv2.LINE_AA)
    if b > 0: cv2.line(ov, (int(cx + 110), int(cy)), (int(x_b), int(cy)), (90, 198, 255), 8, cv2.LINE_AA)
    np.copyto(fr, cv2.addWeighted(ov, .95, fr, .05, 0))
    if a > 0 and b == 0: blend(fr, L['coin'], x_a, cy)                       # the dollar rides the line, stops at 4Us
    if b > 0: blend(fr, L['coin'], x_b, cy)
    if b >= 1: blend(fr, L['check'], hx, cy - 120, eo(seg(t, 3.2, 3.5)))
    blend(fr, L['cap_guest'], gx, cy + 130, eo(seg(t, .3, .7))); blend(fr, L['cap_host'], hx, cy + 130, eo(seg(t, .3, .7)))

MOTIFS = dict(web=motif_web, cards=motif_cards, phone=motif_phone, ticket=motif_ticket, gift=motif_gift, type=motif_type, money=motif_money)

# ---------------------------------------------------------------- per-piece layout + assets
def build(P, W, H):
    rng = random.Random(P['n'])
    K = 1.0 if H > 1500 else .74      # motif scale for the 4:5 feed size
    L = dict(cx=W / 2, my=H * (.33 if H > 1500 else .32), r=W * .36 * (1 if K == 1 else .8), spread=W * .27 * K)
    L['dia'] = pil(DIAMOND.resize((250, 238), Image.LANCZOS))
    L['dia_big'] = pil(DIAMOND.resize((int(380 * K), int(361 * K)), Image.LANCZOS))
    gl = np.zeros((500, 500, 4), np.uint8); cv2.circle(gl, (250, 250), 150, (255, 200, 90, 255), -1); gl = cv2.GaussianBlur(gl, (0, 0), 60); L['dia_glow'] = gl
    sp = np.zeros((40, 40, 4), np.uint8); cv2.circle(sp, (20, 20), 7, (255, 220, 140, 255), -1, cv2.LINE_AA); L['spark'] = cv2.GaussianBlur(sp, (0, 0), 2)
    labels = P.get('labels') or PILLARS; L['labels'] = [label(x) for x in labels]
    fl = FLYERS[:]; rng.shuffle(fl); cw = int(W * .3 * K); L['cards'] = [glass_card(f, cw, int(cw * 1.3), hud=(i == 1)) for i, f in enumerate(fl[:3])]
    # phone
    pw, phh = int(W * .42 * K), int(W * .42 * 2.05 * K)
    S = cairo.ImageSurface(cairo.FORMAT_ARGB32, pw + 40, phh + 40); c = cairo.Context(S)
    rrect(c, 20, 20, pw, phh, 62); g = cairo.LinearGradient(20, 0, 20 + pw, 0)
    for o, v in [(0, .25), (.2, .6), (.5, .3), (.8, .65), (1, .25)]: g.add_color_stop_rgba(o, v * .7, v * .75, v * .95, 1)
    c.set_source(g); c.fill(); rrect(c, 28, 28, pw - 16, phh - 16, 56); c.set_source_rgba(0, 0, 0, 1); c.fill()
    S.flush(); L['phone'] = surf_rgba(S); sw, sh = pw - 40, phh - 40; L['scr_off'] = (40, 40)
    m = np.zeros((sh, sw), np.float32); cv2.rectangle(m, (40, 0), (sw - 40, sh), 1, -1); cv2.rectangle(m, (0, 40), (sw, sh - 40), 1, -1)
    for q in [(40, 40), (sw - 40, 40), (40, sh - 40), (sw - 40, sh - 40)]: cv2.circle(m, q, 40, 1, -1, cv2.LINE_AA)
    L['scr_mask'] = m
    scr = np.zeros((sh, sw, 3), np.uint8); scr[:] = (14, 8, 6); L['screen'] = scr[..., ::-1].copy()
    tiles = []; tw = sw - 40
    for f in fl[:5]:
        a = Image.open(f).convert('RGB'); s = tw / a.width; a = a.resize((tw, int(a.height * s)), Image.LANCZOS).crop((0, 0, tw, int(tw * .78)))
        tile = np.full((a.height + 24, sw, 3), (6, 8, 14), np.uint8); tile[12:12 + a.height, 20:20 + tw] = np.array(a); tiles.append(tile)
    strip = np.concatenate(tiles); L['strip'] = strip; L['stripH'] = strip.shape[0]
    tabs = Image.new('RGB', (sw, 90), (12, 16, 30)); d = ImageDraw.Draw(tabs); f = ImageFont.truetype(F_6, max(14, int(sw * .05)))
    for i, n in enumerate(['Explore', 'Pocket', 'Hosting', 'You']): d.text((sw * (i + .5) / 4, 45), n, font=f, anchor='mm', fill=GOLD if i == 0 else (170, 180, 200))
    L['tabs'] = np.array(tabs)
    # ticket (front: flyer; back: the piece's stamp word)
    tk = glass_card(fl[3], int(W * .5 * K), int(W * .62 * K), hud=True); L['ticket'] = tk
    bk = np.zeros_like(tk); S2 = Image.fromarray(bk); d = ImageDraw.Draw(S2)
    d.rounded_rectangle((40, 40, tk.shape[1] - 40, tk.shape[0] - 40), 26, fill=(10, 20, 42, 235), outline=GOLD + (255,), width=4)
    word = P.get('stamp', 'LOCKED IN'); ft = ImageFont.truetype(F_COND, int(W * .1))
    d.text((tk.shape[1] / 2, tk.shape[0] / 2 - 30), word, font=ft, anchor='mm', fill=GOLD + (255,))
    d.text((tk.shape[1] / 2, tk.shape[0] / 2 + 70), P.get('stamp_sub', 'Saved in Pocket'), font=ImageFont.truetype(F_6, 34), anchor='mm', fill=CREAM + (255,))
    L['ticket_back'] = np.array(S2)
    # type motif: the headline big, word by word
    words = P['h'].upper().split(); big = []; y = L['my'] - 200; line = []; lines = []; f = ImageFont.truetype(F_COND, 150)
    for wd in words:
        test = line + [wd]
        if f.getlength(' '.join(test)) > W * .86 and line: lines.append(line); line = [wd]
        else: line = test
    lines.append(line); lh = 150
    y0 = L['my'] - lh * len(lines) / 2 + 40; tw_max = 0
    for li, ln in enumerate(lines):
        imgs = [text_img([w], 150, gold_words=P.get('gold', [words[-1].strip('.,!?')])) for w in ln]
        widths = [im.shape[1] - 30 for im in imgs]; tot = sum(widths); x = W / 2 - tot / 2; tw_max = max(tw_max, tot)
        for im, wd in zip(imgs, widths): big.append((im, x + wd / 2, y0 + li * lh)); x += wd
    L['big_words'] = big; L['type_bottom'] = y0 + len(lines) * lh - 40; L['type_w'] = tw_max
    # money motif
    def bubble(text, col):
        im = Image.new('RGBA', (200, 200)); d = ImageDraw.Draw(im); d.ellipse((10, 10, 190, 190), fill=(10, 20, 42, 240), outline=col + (255,), width=5)
        d.text((100, 100), text, font=ImageFont.truetype(F_8, 40), anchor='mm', fill=CREAM + (255,)); return np.array(im)
    L['guest'] = bubble('Guest', ICE); L['host'] = bubble('Host', GOLD)
    lg = GLASS.copy(); lg.thumbnail((240, 240), Image.LANCZOS); L['logo_mid'] = pil(lg)
    co = Image.new('RGBA', (90, 90)); d = ImageDraw.Draw(co); d.ellipse((5, 5, 85, 85), fill=GOLD + (255,)); d.text((45, 45), '$', font=ImageFont.truetype(F_8, 50), anchor='mm', fill=(26, 18, 5, 255)); L['coin'] = np.array(co)
    ck = Image.new('RGBA', (110, 110)); d = ImageDraw.Draw(ck); d.ellipse((5, 5, 105, 105), fill=(40, 170, 110, 255)); d.line([(30, 58), (48, 76), (82, 36)], fill=(255, 255, 255, 255), width=10); L['check'] = np.array(ck)
    L['cap_guest'] = text_img(['pays'], 40, font=F_6, upper=False, diamonds=False); L['cap_host'] = text_img(['gets paid'], 40, font=F_6, upper=False, diamonds=False)
    # copy block
    big_head = (P.get('motif') or P['l']) != 'type'
    L['head'] = text_img(P['h'], 104 if H > 1500 else 92, gold_words=P.get('gold', []), maxw=W * .86) if big_head else None
    L['sub'] = text_img(P['s'], 46, font=F_6, upper=False, diamonds=False, maxw=W * .8)
    L['cta'] = pill(P['c'])
    corner = GLASS.copy(); corner.thumbnail((150, 150), Image.LANCZOS); L['corner'] = pil(corner)
    endlogo = GLASS.copy(); endlogo.thumbnail((int(W * .42), int(W * .42)), Image.LANCZOS); L['endlogo'] = pil(endlogo)
    L['url'] = text_img(['made.4us.co'], 40, font=F_MONO, upper=False, diamonds=False, fill=ICE)
    return L

_WRITE = None
def write_frames():
    global _WRITE
    if _WRITE is None:
        raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', WRITE_MOV, '-f', 'rawvideo', '-pix_fmt', 'rgba', '-'])
        _WRITE = np.frombuffer(raw, np.uint8).reshape(-1, 280, 720, 4)
    return _WRITE

def render_frame(P, L, bg, t, W, H):
    fr = bg.frame(t)
    end = seg(t, 5.0, 5.5)   # motif + copy hand over to the end card
    motif = P.get('motif') or P['l']
    if end < 1:
        sub = fr.copy(); MOTIFS[motif](sub, t, L, P); fr = cv2.addWeighted(sub, 1 - end, fr, end, 0)
        hy = H * (.64 if H > 1500 else .64)
        if L['head'] is not None:
            e = eo(seg(t, .5, 1.0)); blend(fr, L['head'], W / 2, hy + 40 * (1 - e), e * (1 - end))
            hy2 = hy + L['head'].shape[0] / 2 + 30
        else: hy2 = L['type_bottom'] + 120
        e = eo(seg(t, 1.1, 1.6)); blend(fr, L['sub'], W / 2, hy2 + L['sub'].shape[0] / 2 + 20 * (1 - e), e * (1 - end))
        e = back(seg(t, 1.8, 2.3)); pulse = 1 + .04 * math.sin(max(0, t - 2.3) * 5)
        blend(fr, scaled(L['cta'], (.7 + .3 * e) * pulse), W / 2, H * (.86 if H > 1500 else .87), min(1, e * 2) * (1 - end))
        blend(fr, L['corner'], 120 if H > 1500 else W - 100, 300 if H > 1500 else 95, .95 * (1 - end))       # small glass logo, top corner
    if end > 0:   # end card: the cursive 4Us writes, then the glass 4U, the CTA and made.4us.co
        wf = write_frames(); k = int(min(len(wf) - 1, 108 + (t - 5.0) * FPS * 1.9))
        blend(fr, wf[k] if k >= 108 else None, W / 2, H * .36, 1 - seg(t, 6.0, 6.3))
        lg = back(seg(t, 6.0, 6.5)); blend(fr, scaled(L['endlogo'], .6 + .4 * lg), W / 2, H * .4, min(1, lg * 2))
        e = back(seg(t, 5.4, 5.9)); blend(fr, L['cta'], W / 2, H * .62, min(1, e * 2))
        blend(fr, L['url'], W / 2, H * .62 + 120, eo(seg(t, 5.6, 6.0)))
    return fr

SIZES = {'REEL 9:16': (1080, 1920), 'STORY AD': (1080, 1920), 'GIVEAWAY': (1080, 1920), 'FEED 4:5': (1080, 1350), 'CAROUSEL': (1080, 1350)}

def pieces():
    d = {p['n']: p for p in json.load(open(f'{HERE}/pieces.json'))}
    extra = json.load(open(f'{HERE}/overrides.json'))
    for k, v in extra.items():
        if k in ('skip',): continue
        n = int(k) if k.isdigit() else k
        d[n] = {**d.get(n, {}), **v}
    return d, set(extra.get('skip', []))

def slug(P): return f"{str(P['n']).zfill(2)}-{''.join(ch if ch.isalnum() else '-' for ch in P['h'].lower()).strip('-')[:40].rstrip('-')}"

def render_piece(P, outdir, song=None, start=0.0):
    W, H = SIZES[P['f']]; L = build(P, W, H); bg = BG(W, H, hash(str(P['n'])) % 1000)
    os.makedirs(outdir, exist_ok=True); name = slug(P)
    if P['f'] == 'CAROUSEL':
        for i, t in enumerate([2.6, 3.6, 6.8]):
            cv2.imwrite(f'{outdir}/{name}-slide{i + 1}.jpg', render_frame(P, L, bg, t, W, H), [cv2.IMWRITE_JPEG_QUALITY, 92])
        return
    tmp = f'{outdir}/{name}.part.mp4'
    enc = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            *(['-ss', f'{start:.2f}', '-i', song] if song else ['-i', f'{HERE}/bed.wav']), '-af', f'afade=t=in:d=0.3,afade=t=out:st={DUR-0.8}:d=0.8', '-shortest', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p',
                            '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', '-f', 'mp4', tmp], stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)): enc.stdin.write(render_frame(P, L, bg, i / FPS, W, H).tobytes())
    enc.stdin.close()
    if enc.wait() == 0: os.replace(tmp, f'{outdir}/{name}.mp4')

if __name__ == '__main__':
    D, skip = pieces()
    if sys.argv[1] == 'stills':
        n = int(sys.argv[2]) if sys.argv[2].isdigit() else sys.argv[2]; P = D[n]; W, H = SIZES[P['f']]; L = build(P, W, H); bg = BG(W, H, 3)
        for t in map(float, sys.argv[3].split(',')):
            cv2.imwrite(f'{HERE}/stills/{slug(P)}-{t}.jpg', cv2.resize(render_frame(P, L, bg, t, W, H), (W // 2, H // 2)), [cv2.IMWRITE_JPEG_QUALITY, 85])
    else:
        ids = sys.argv[2:] or [k for k in D if k not in skip]
        for k in ids:
            k = int(k) if str(k).isdigit() else k
            render_piece(D[k], f'{HERE}/out'); print('done', k, flush=True)
