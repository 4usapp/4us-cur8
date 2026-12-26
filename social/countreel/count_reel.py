# "N LA Christmas events in N seconds" Reel (Radha 12/24). One flyer per second, counter, clean 4U ending. No music (added in Instagram).
import json, math, random, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from datetime import datetime, timedelta

W, H, FPS = 1080, 1920, 30
BLUE = (94, 200, 255); GOLD = (255, 209, 110); CREAM = (255, 251, 239)
XB = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
B = '/usr/share/fonts/opentype/inter/Inter-Bold.otf'
SERIF = '/usr/share/fonts/truetype/freefont/FreeSerifBoldItalic.ttf'
f = lambda p, s: ImageFont.truetype(p, s)

import os, io, re, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
FONTDIR = os.environ.get('FONTDIR', '/usr/share/fonts/opentype/inter')
XB = FONTDIR + '/Inter-ExtraBold.otf'; B = FONTDIR + '/Inter-Bold.otf'
SERIF = os.environ.get('SERIF', '/usr/share/fonts/truetype/freefont/FreeSerifBoldItalic.ttf')
DROP0 = {'f019.jpg', 'f038.jpg', 'f040.jpg', 'f048.jpg', 'f067.jpg', 'f054.jpg', 'f071.jpg', 'f060.jpg', 'f063.jpg',
        'f033.jpg', 'f044.jpg', 'f051.jpg', 'f052.jpg'}   # v2 (Radha 12/24): 32 rodeo, 41 Eventbrite logo, 50/51 Chapter dupes
SWAP = {'f021.jpg': 'f021c.jpg', 'f035.jpg': 'f035c.jpg', 'f068.jpg': 'f068c.jpg'}   # screenshots cropped to the flyer
ev = json.load(open(os.environ.get('REEL_JSON', 'reel.json')))
N = len(ev)
INTRO, PER, OUTRO = 1.4, 1.0, 2.6

def bg():
    im = Image.new('RGB', (W, H), (6, 12, 34))
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(6 + 8 * t), int(12 + 20 * t), int(34 + 40 * t)))
    glow = Image.new('L', (W // 4, H // 4), 0); gd = ImageDraw.Draw(glow)
    gd.ellipse([W // 8 - 170, H // 8 - 200, W // 8 + 170, H // 8 + 200], fill=150)
    glow = glow.filter(ImageFilter.GaussianBlur(40)).resize((W, H))
    im = Image.composite(Image.new('RGB', (W, H), (40, 90, 170)), im, glow.point(lambda v: v * 0.55))
    return im

_rnd = random.Random(7)
NODES = [(_rnd.uniform(0, W), _rnd.uniform(0, H), _rnd.uniform(0, 6.28), _rnd.uniform(0.15, 0.4), _rnd.uniform(18, 46)) for _ in range(58)]
EDGES = []
for i, a in enumerate(NODES):
    for j in sorted(range(len(NODES)), key=lambda j: (NODES[j][0] - a[0]) ** 2 + (NODES[j][1] - a[1]) ** 2)[1:3]:
        if (j, i) not in EDGES: EDGES.append((i, j))

def network(im, t):   # the living network drifts slowly behind everything
    d = ImageDraw.Draw(im, 'RGBA')
    P = [(x + r * math.cos(ph + sp * t), y + r * math.sin(ph * 1.3 + sp * t * 0.8)) for x, y, ph, sp, r in NODES]
    for i, j in EDGES: d.line([P[i], P[j]], fill=(140, 190, 255, 40), width=2)
    for k, (x, y) in enumerate(P):
        c = GOLD if k % 5 == 0 else (150, 200, 255); rr = 4 + (1.5 * math.sin(t * 2 + k) if k % 5 == 0 else 0)
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=c + (160,))
    return im

BG = bg()
LOGO = Image.open(os.environ.get('LOGO', '/home/claude/lar/clean4u.png')).convert('RGBA')
def gift_sprite(size, col, rib, lid_off=0, lid_rot=0):
    im = Image.new('RGBA', (size * 2, size * 2)); d = ImageDraw.Draw(im); cx = size; base = size + size // 2
    w = size; h = int(size * 0.72); x0 = cx - w // 2
    d.rounded_rectangle([x0, base - h, x0 + w, base], radius=10, fill=col)
    d.rectangle([cx - size // 12, base - h, cx + size // 12, base], fill=rib)
    lid = Image.new('RGBA', (int(w * 1.12) + 4, int(size * 0.2) + int(size * 0.32)))
    ld = ImageDraw.Draw(lid); lw, lh = int(w * 1.12), int(size * 0.2)
    ld.rounded_rectangle([0, lid.height - lh, lw, lid.height], radius=8, fill=tuple(max(0, c - 25) for c in col))
    ld.rectangle([lw // 2 - size // 12, lid.height - lh, lw // 2 + size // 12, lid.height], fill=rib)
    bw = size // 3; by = lid.height - lh
    ld.ellipse([lw // 2 - bw, by - bw * 0.8, lw // 2, by + 4], outline=rib, width=max(4, size // 18))
    ld.ellipse([lw // 2, by - bw * 0.8, lw // 2 + bw, by + 4], outline=rib, width=max(4, size // 18))
    lid = lid.rotate(lid_rot, expand=True, resample=Image.BICUBIC)
    im.alpha_composite(lid, (cx - lid.width // 2, base - h - lid.height + 6 - int(lid_off)))
    return im
GIFTS = os.environ.get('GIFTS') == '1'
CONF_COLS = [GOLD, (255, 90, 90), BLUE, CREAM, (120, 230, 160)]
def gifts(im, t, t0, spots):
    # Boxing Day: gift boxes bounce up, the lids pop off and confetti bursts out
    for n, (x, y, size, col) in enumerate(spots):
        u = t - t0 - n * 0.12
        if u < 0: continue
        rise = ease(u / 0.35); bob = 8 * math.sin(u * 6)
        pop = max(0.0, u - 0.45)
        g = gift_sprite(size, col, GOLD, lid_off=min(1, pop / 0.25) * size * 0.9, lid_rot=min(1, pop / 0.25) * (25 if n % 2 else -25))
        gx = int(x - g.width / 2); gy = int(y - g.height / 2 + (1 - rise) * 500 + bob)
        im.paste(g, (gx, gy), g)
        if pop > 0:
            d = ImageDraw.Draw(im, 'RGBA'); rr = random.Random(n * 31)
            for k in range(46):
                ang = rr.uniform(-math.pi, 0); sp = rr.uniform(300, 900)
                px = x + math.cos(ang) * sp * pop; py = gy + size * 0.55 + math.sin(ang) * sp * pop + 700 * pop * pop
                if pop < 1.6: d.rectangle([px, py, px + 10, py + 18], fill=CONF_COLS[k % 5] + (int(255 * max(0, 1 - pop / 1.6)),))

def ctext(d, y, s, font, fill, stroke=0, sf=(0, 0, 0)):
    w = d.textlength(s, font=font); d.text(((W - w) / 2, y), s, font=font, fill=fill, stroke_width=stroke, stroke_fill=sf)

def wrap(d, s, font, maxw, lines=2):
    words, out, cur = s.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=font) <= maxw: cur = t
        else:
            out.append(cur); cur = w
            if len(out) == lines: break
    if len(out) < lines and cur: out.append(cur)
    if len(out) == lines and ' '.join(out) != s.strip():
        while d.textlength(out[-1] + '…', font=font) > maxw: out[-1] = out[-1][:-1]
        out[-1] = out[-1].rstrip(' |–-,') + '…'
    return out

def day(iso):
    t = datetime.fromisoformat(iso.replace('Z', '+00:00')) - timedelta(hours=8)
    return t.strftime('%a %b ') + str(t.day) + ' · ' + (t.strftime('%I:%M %p').lstrip('0').replace(':00', ''))

HEAD = f'{N} LA EVENTS · {N} SECONDS'

def base_event(i, e):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    ctext(d, 120, HEAD, f(XB, 38), CREAM)
    ctext(d, 178, f'{i + 1}', f(XB, 150), GOLD, 6, (6, 12, 34))
    pill = os.environ.get('PILL', 'TODAY IN LA'); pw = d.textlength(pill, font=f(XB, 32))
    d.rounded_rectangle([(W - pw) / 2 - 24, 372, (W + pw) / 2 + 24, 424], radius=26, fill=(214, 40, 48))
    ctext(d, 379, pill, f(XB, 32), CREAM)
    w = d.textlength(f'{i + 1}', font=f(XB, 150))
    d.text(((W + w) / 2 + 14, 268), f'/ {N}', font=f(B, 46), fill=(200, 220, 255))
    title = e['title'].replace('$', 'S') if 'ome $exy' in e['title'] else e['title']
    ty = 1560
    for ln in wrap(d, title.split(' | ')[0], f(XB, 54), 960):
        ctext(d, ty, ln, f(XB, 54), CREAM, 3, (6, 12, 34)); ty += 66
    v = (e['venue'] or '').split(',')[0][:38]
    ctext(d, ty + 10, (v + '  ·  ' if v else '') + day(e['starts_at']), f(B, 38), GOLD)
    if e.get('handle'): ctext(d, ty + 62, e['handle'], f(XB, 40), (150, 210, 255))
    return im

def card(e):
    fl = Image.open(e['file']).convert('RGB')
    s = min(780 / fl.width, 1040 / fl.height); fl = fl.resize((int(fl.width * s), int(fl.height * s)), Image.LANCZOS)
    pad = Image.new('RGBA', (fl.width + 16, fl.height + 16), (255, 255, 255, 40)); pad.paste(fl, (8, 8))
    return pad

def ease(t): t = max(0, min(1, t)); return 1 - (1 - t) ** 3

out = sys.argv[1] if len(sys.argv) > 1 else 'reel.mp4'
total = int(round((INTRO + N * PER + OUTRO) * FPS))
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                      '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
cards, texts = {}, {}
TOT = INTRO + N * PER + OUTRO
_P = [(0.05, INTRO * 0.95, 330), (INTRO + N * PER * 0.45, 1.8, 640), (TOT - OUTRO + 0.1, OUTRO * 0.85, 1380)]
CY = 470 + 540
for fr in range(total):
    t = fr / FPS
    if t < INTRO:
        im = network(BG.copy(), t); d = ImageDraw.Draw(im); u = t / INTRO
        a = ease(u / 0.25)
        ctext(d, 640 + 40 * (1 - a), f'{N} LA', f(XB, 150), GOLD, 6, (6, 12, 34))
        ctext(d, 810 + 40 * (1 - a), os.environ.get('INTRO_SUB', 'events today'), f(XB, 96), CREAM, 4, (6, 12, 34))
        if u > 0.25: ctext(d, 940, f'in {N} seconds', f(SERIF, 104), CREAM)
        if u > 0.25: ctext(d, 520, os.environ.get('INTRO_TOP', 'Today in LA'), f(SERIF, 96), GOLD, 4, (6, 12, 34))
        if u > 0.6: ctext(d, 1130, 'GO!', f(XB, 120), GOLD, 5, (6, 12, 34))
    elif t < INTRO + N * PER:
        k = int((t - INTRO) / PER); u = (t - INTRO - k * PER) / PER
        for kk in (k - 1, k, k + 1, k + 2):
            if 0 <= kk < N and kk not in cards: cards[kk] = card(ev[kk])
        for kk in list(cards):
            if kk < k - 1: del cards[kk]
        if k not in texts: texts[k] = base_event(k, ev[k])
        for q in list(texts):
            if q < k: del texts[q]
        im = network(BG.copy(), t)
        slide = ease((u - 0.80) / 0.20) if k < N - 1 else 0     # swipe to the next card, like the app
        STEP = 740
        for kk in sorted((k - 1, k, k + 1, k + 2), key=lambda q: -abs((q - k) - slide)):
            if not (0 <= kk < N): continue
            off = (kk - k) - slide                  # 0 = centre
            c = cards[kk]; sc = 1 - 0.12 * min(1, abs(off))
            if abs(off) > 1.6: continue
            cc = c.resize((max(1, int(c.width * sc)), max(1, int(c.height * sc))), Image.BILINEAR)
            if abs(off) > 0.05:
                dim = Image.new('RGBA', cc.size, (6, 12, 34, int(150 * min(1, abs(off)))))
                cc = Image.alpha_composite(cc, dim)
            x = int(W / 2 + off * STEP - cc.width / 2); y = int(CY - cc.height / 2)
            im.paste(cc, (x, y), cc)
        if slide > 0.5 and k + 1 < N:
            if (k + 1) not in texts: texts[k + 1] = base_event(k + 1, ev[k + 1])
            tl = texts[k + 1]
        else: tl = texts[k]
        im.paste(tl, (0, 0), tl)
    else:
        u = (t - INTRO - N * PER) / OUTRO
        im = network(BG.copy(), t); d = ImageDraw.Draw(im); a = ease(u / 0.3)
        lg = LOGO.resize((int(420 * (0.8 + 0.2 * a)), int(420 * (0.8 + 0.2 * a) * LOGO.height / LOGO.width)), Image.LANCZOS)
        if a > 0: im.paste(lg, ((W - lg.width) // 2, 640 - lg.height // 2), lg.point(lambda v: v) if False else lg)
        if u > 0.2: ctext(d, 980, f'All {N} are on the 4Us app', f(XB, 62), CREAM, 3, (6, 12, 34))
        if u > 0.35: ctext(d, 1070, os.environ.get('OUTRO_LINE', 'Today in LA'), f(SERIF, 72), GOLD)
        if u > 0.5: ctext(d, 1200, 'Save this · Send it to your crew', f(B, 46), (210, 225, 255))
    if GIFTS and t < INTRO + 0.4: gifts(im, t, 0.0, [(220, 1500, 190, (214, 40, 48)), (540, 1560, 230, (40, 120, 220)), (860, 1500, 190, (30, 150, 90))])
    if GIFTS and t > TOT - OUTRO: gifts(im, t, TOT - OUTRO + 0.2, [(260, 1560, 170, (214, 40, 48)), (820, 1560, 170, (40, 120, 220))])
    p.stdin.write(im.convert('RGB').tobytes())
p.stdin.close(); p.wait()
print('events', N, 'seconds', round(total / FPS, 1))
