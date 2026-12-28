# "N LA events in N seconds" Reel. Radha 12/24, v2 12/26: flashier flyer moves that change at random,
# and a theme for the day (Kwanzaa week, New Year's Eve, New Year's Day, Black History Month, Valentine's,
# else one of the everyday looks by weekday). The song is added afterwards by reel_music.py.
import json, math, random, subprocess, sys, os
from datetime import datetime, timedelta, date
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
CREAM = (255, 251, 239)
FONTDIR = os.environ.get('FONTDIR', '/usr/share/fonts/opentype/inter')
XB = FONTDIR + '/Inter-ExtraBold.otf'; B = FONTDIR + '/Inter-Bold.otf'
SERIF = os.environ.get('SERIF', '/usr/share/fonts/truetype/freefont/FreeSerifBoldItalic.ttf')
f = lambda p, s: ImageFont.truetype(p, s)
ev = json.load(open(os.environ.get('REEL_JSON', 'reel.json')))
N = len(ev)
INTRO, PER, OUTRO = 1.4, 1.0, 2.6

def reel_day():
    if os.environ.get('REEL_DAY'):
        return date.fromisoformat(os.environ['REEL_DAY'])
    try:
        return (datetime.fromisoformat(ev[0]['starts_at'].replace('Z', '+00:00')) - timedelta(hours=8)).date()
    except Exception:
        return date.today()
DAY = reel_day()

# ---------- themes ----------
PRINCIPLES = ['Umoja', 'Kujichagulia', 'Ujima', 'Ujamaa', 'Nia', 'Kuumba', 'Imani']
def theme_for(d):
    if (d.month == 12 and d.day >= 26 and d.day != 31) or (d.month == 1 and d.day == 1 and False):
        k = d.day - 26
        return dict(name='kwanzaa', top=(18, 6, 6), bot=(6, 22, 10), glow=(200, 30, 40), accent=(255, 208, 90), line=(255, 200, 120),
                    pill=(200, 16, 46), pill_txt='KWANZAA · ' + PRINCIPLES[k].upper(), intro_top='Habari gani?',
                    outro='Happy Kwanzaa from 4Us', parts='kente', cols=[(200, 16, 46), (20, 20, 20), (30, 140, 69), (255, 208, 90)])
    if d.month == 12 and d.day == 31:
        return dict(name='nye', top=(10, 6, 20), bot=(30, 20, 6), glow=(255, 190, 80), accent=(255, 214, 120), line=(255, 214, 140),
                    pill=(150, 110, 30), pill_txt="NEW YEAR'S EVE IN LA", intro_top="New Year's Eve", outro='See you in 2027',
                    parts='fireworks', cols=[(255, 214, 120), (255, 245, 210), (255, 150, 200), (140, 200, 255)])
    if d.month == 1 and d.day == 1:
        return dict(name='newyear', top=(10, 6, 20), bot=(30, 20, 6), glow=(255, 190, 80), accent=(255, 214, 120), line=(255, 214, 140),
                    pill=(150, 110, 30), pill_txt='NEW YEAR · NEW ERA', intro_top='Happy New Year', outro='New era. Same culture.',
                    parts='glitter', cols=[(255, 214, 120), (255, 245, 210), (255, 255, 255)])
    if d.month == 2 and d.day == 14:
        return dict(name='valentine', top=(30, 4, 16), bot=(60, 8, 30), glow=(255, 80, 140), accent=(255, 170, 200), line=(255, 150, 190),
                    pill=(214, 30, 90), pill_txt="VALENTINE'S IN LA", intro_top="Valentine's Day", outro='Bring your person',
                    parts='hearts', cols=[(255, 90, 140), (255, 180, 200), (255, 255, 255)])
    if d.month == 2:
        return dict(name='bhm', top=(14, 10, 4), bot=(6, 18, 8), glow=(255, 190, 70), accent=(255, 198, 90), line=(255, 200, 120),
                    pill=(30, 120, 60), pill_txt='BLACK HISTORY MONTH', intro_top='Black History Month', outro='Celebrate with the culture',
                    parts='kente', cols=[(200, 16, 46), (20, 20, 20), (30, 140, 69), (255, 198, 90)])
    everyday = [   # Monday .. Sunday
        dict(name='neon', top=(10, 4, 30), bot=(4, 20, 40), glow=(180, 60, 255), accent=(120, 240, 255), line=(170, 120, 255), pill=(150, 40, 220), parts='neon', cols=[(120, 240, 255), (255, 80, 200), (180, 120, 255)]),
        dict(name='blue', top=(6, 12, 34), bot=(14, 32, 74), glow=(40, 90, 170), accent=(255, 209, 110), line=(140, 190, 255), pill=(214, 40, 48), parts='sparkle', cols=[(255, 209, 110), (150, 200, 255), CREAM]),
        dict(name='sunset', top=(30, 8, 20), bot=(60, 24, 10), glow=(255, 110, 60), accent=(255, 200, 110), line=(255, 160, 120), pill=(230, 80, 40), parts='bubbles', cols=[(255, 200, 110), (255, 120, 150), CREAM]),
        dict(name='gold', top=(10, 8, 6), bot=(34, 26, 8), glow=(255, 190, 80), accent=(255, 214, 120), line=(255, 214, 140), pill=(160, 110, 20), parts='glitter', cols=[(255, 214, 120), (255, 245, 210), CREAM]),
        dict(name='party', top=(14, 4, 30), bot=(40, 6, 40), glow=(255, 60, 160), accent=(255, 220, 90), line=(255, 120, 200), pill=(220, 30, 120), parts='confetti', cols=[(255, 220, 90), (255, 80, 160), (90, 200, 255), (120, 230, 160)]),
        dict(name='night', top=(4, 6, 16), bot=(10, 16, 40), glow=(90, 120, 255), accent=(255, 209, 110), line=(140, 170, 255), pill=(60, 90, 220), parts='fireworks', cols=[(255, 209, 110), (150, 200, 255), (255, 150, 200)]),
        dict(name='green', top=(4, 20, 14), bot=(8, 36, 30), glow=(40, 200, 140), accent=(255, 220, 120), line=(120, 230, 180), pill=(20, 140, 90), parts='bubbles', cols=[(255, 220, 120), (150, 240, 200), CREAM]),
    ]
    th = everyday[d.weekday()]
    th.update(pill_txt=os.environ.get('PILL', 'TODAY IN LA'), intro_top=os.environ.get('INTRO_TOP', 'Today in LA'), outro=os.environ.get('OUTRO_LINE', 'Today in LA'))
    return th
TH = theme_for(DAY)
if os.environ.get('PILL') and TH['name'] not in ('kwanzaa', 'nye', 'newyear', 'valentine', 'bhm'):
    TH['pill_txt'] = os.environ['PILL']
ACC = TH['accent']; NAVY = TH['top']

def ease(t): t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3
def back(t):
    t = max(0.0, min(1.0, t)); c = 1.7; t -= 1; return 1 + (c + 1) * t ** 3 + c * t ** 2
def clamp(x): return max(0.0, min(1.0, x))

def make_bg():
    import numpy as np
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    k = (yy / H)[..., None]
    base = np.array(TH['top'], np.float32) * (1 - k) + np.array(TH['bot'], np.float32) * k
    g = np.exp(-(((xx - 260) ** 2 + (yy - 420) ** 2) / (620 ** 2)))[..., None] * np.array(TH['glow'], np.float32) * .45
    g2 = np.exp(-(((xx - 860) ** 2 + (yy - 1560) ** 2) / (700 ** 2)))[..., None] * np.array(TH['glow'], np.float32) * .3
    im = Image.fromarray(np.clip(base + g + g2, 0, 255).astype('uint8'), 'RGB')
    if TH['parts'] == 'kente':   # kente stripes down both edges
        d = ImageDraw.Draw(im); cols = TH['cols']
        for side in (0, W - 44):
            for i, y in enumerate(range(0, H, 46)):
                d.rectangle([side, y, side + 44, y + 40], fill=cols[i % len(cols)])
                d.rectangle([side + 6, y + 16, side + 38, y + 24], fill=cols[(i + 2) % len(cols)])
    return im.convert('RGBA')
BG = make_bg()

_rnd = random.Random(7)
NODES = [(_rnd.uniform(0, W), _rnd.uniform(0, H), _rnd.uniform(0, 6.28), _rnd.uniform(0.15, 0.4), _rnd.uniform(18, 46)) for _ in range(54)]
EDGES = []
for i, a in enumerate(NODES):
    for j in sorted(range(len(NODES)), key=lambda j: (NODES[j][0] - a[0]) ** 2 + (NODES[j][1] - a[1]) ** 2)[1:3]:
        if (j, i) not in EDGES: EDGES.append((i, j))
PR = random.Random(DAY.toordinal())
PARTS = [(PR.uniform(0, W), PR.uniform(0, H), PR.uniform(40, 200), PR.uniform(0, 6.28), PR.choice(TH['cols']), PR.uniform(2, 5)) for _ in range(160)]

def sparkle(d, x, y, r, col, a):
    if r < 1: return
    d.line([x - r, y, x + r, y], fill=col + (a,), width=2); d.line([x, y - r, x, y + r], fill=col + (a,), width=2)
    d.ellipse([x - r * .25, y - r * .25, x + r * .25, y + r * .25], fill=(255, 255, 255, a))

def heart(d, x, y, s, col):
    d.ellipse([x - s, y - s * .6, x, y + s * .4], fill=col); d.ellipse([x, y - s * .6, x + s, y + s * .4], fill=col)
    d.polygon([(x - s * .96, y), (x + s * .96, y), (x, y + s * 1.1)], fill=col)

def scene(t):
    im = BG.copy(); d = ImageDraw.Draw(im, 'RGBA'); ln = TH['line']
    P = [(x + r * math.cos(ph + sp * t), y + r * math.sin(ph * 1.3 + sp * t * .8)) for x, y, ph, sp, r in NODES]
    for i, j in EDGES: d.line([P[i], P[j]], fill=ln + (42,), width=2)
    for k, (x, y) in enumerate(P):
        c = ACC if k % 5 == 0 else ln; rr = 4 + (1.5 * math.sin(t * 2 + k) if k % 5 == 0 else 0)
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=c + (150,))
    kind = TH['parts']
    for x, y, v, a, col, s in PARTS:
        if kind in ('glitter', 'sparkle', 'kente', 'neon'):
            tw = .3 + .7 * abs(math.sin(t * 4 + a * 3)); yy = (y + v * .35 * t) % H
            if kind == 'glitter': d.ellipse([x - s, yy - s, x + s, yy + s], fill=col + (int(220 * tw),))
            else: sparkle(d, x, yy, s * 3 * tw, col, int(200 * tw))
        elif kind == 'bubbles':
            yy = (y - v * t) % (H + 100) - 50; xx = x + 20 * math.sin(t * 1.5 + a)
            d.ellipse([xx - s * 3, yy - s * 3, xx + s * 3, yy + s * 3], outline=col + (150,), width=2)
        elif kind == 'confetti':
            yy = (y + v * 1.4 * t) % (H + 60) - 30; xx = x + 30 * math.sin(t * 2 + a); w = abs(math.sin(t * s + a)) * 12 + 3
            d.polygon([(xx - w, yy - 8), (xx + w, yy - 4), (xx + w, yy + 8), (xx - w, yy + 4)], fill=col + (220,))
        elif kind == 'hearts':
            yy = (y - v * .6 * t) % (H + 80) - 40; heart(d, x + 18 * math.sin(t + a), yy, s * 4, col + (150,))
    if kind == 'fireworks':
        for n in range(4):
            per = 2.2; t0 = n * .55; k = ((t - t0) % per) / per; cyc = int((t - t0) // per)
            r2 = random.Random(n * 97 + cyc); x0, y0 = r2.uniform(150, W - 150), r2.uniform(150, 700); col = r2.choice(TH['cols'])
            if t < t0: continue
            rad = 230 * ease(k / .6); al = int(255 * clamp(1.2 - k * 1.4))
            for m in range(28):
                ang = m * 6.283 / 28
                px, py = x0 + math.cos(ang) * rad, y0 + math.sin(ang) * rad + 50 * k * k
                d.line([x0 + math.cos(ang) * rad * .75, y0 + math.sin(ang) * rad * .75 + 50 * k * k, px, py], fill=col + (al,), width=3)
    if TH['name'] == 'kwanzaa':   # kinara glow at the bottom: today's candles lit
        k = DAY.day - 26; order = [3, 2, 4, 1, 5, 0, 6]; lit = set(order[:k + 1])
        cols = [(200, 16, 46)] * 3 + [(15, 15, 15)] + [(30, 140, 69)] * 3
        for i in range(7):
            cx = W / 2 + (i - 3) * 56; d.rounded_rectangle([cx - 12, H - 118, cx + 12, H - 44], radius=5, fill=cols[i] + (230,), outline=(255, 208, 90, 120))
            if i in lit:
                fl = 1 + .18 * math.sin(t * 9 + i * 2)
                d.ellipse([cx - 22, H - 160, cx + 22, H - 112], fill=(255, 200, 80, 45))
                d.polygon([(cx - 8, H - 124), (cx, H - 124 - 30 * fl), (cx + 8, H - 124)], fill=(255, 205, 90, 240))
                d.ellipse([cx - 8, H - 132, cx + 8, H - 118], fill=(255, 225, 140, 240))
        d.rounded_rectangle([W / 2 - 210, H - 46, W / 2 + 210, H - 32], radius=7, fill=(120, 80, 40, 230))
    return im

LOGO = Image.open(os.environ.get('LOGO', '/home/claude/lar/clean4u.png')).convert('RGBA')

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
    ctext(d, 178, f'{i + 1}', f(XB, 150), ACC, 6, NAVY)
    pill = TH['pill_txt']; pw = d.textlength(pill, font=f(XB, 32))
    d.rounded_rectangle([(W - pw) / 2 - 24, 372, (W + pw) / 2 + 24, 424], radius=26, fill=TH['pill'])
    ctext(d, 379, pill, f(XB, 32), CREAM)
    w = d.textlength(f'{i + 1}', font=f(XB, 150))
    d.text(((W + w) / 2 + 14, 268), f'/ {N}', font=f(B, 46), fill=(220, 225, 240))
    ty = 1470
    for ln in wrap(d, e['title'].split(' | ')[0], f(XB, 54), 940):
        ctext(d, ty, ln, f(XB, 54), CREAM, 3, NAVY); ty += 66
    v = (e['venue'] or '').split(',')[0][:38]
    ctext(d, ty + 10, (v + '  ·  ' if v else '') + day(e['starts_at']), f(B, 38), ACC)
    if e.get('handle'): ctext(d, ty + 62, e['handle'], f(XB, 40), (170, 215, 255))
    return im

def card(e):
    fl = Image.open(e['file']).convert('RGB')
    s = min(740 / fl.width, 900 / fl.height); fl = fl.resize((int(fl.width * s), int(fl.height * s)), Image.LANCZOS)
    pad = Image.new('RGBA', (fl.width + 20, fl.height + 20), ACC + (255,)); pad.paste(fl, (10, 10))
    return pad

# ---------- flyer moves: each flyer gets a random way in and a random way out ----------
ENTERS = ['punch', 'spin', 'drop', 'flip', 'swing', 'slide', 'zoomout', 'glitch']
EXITS = ['flyleft', 'flyright', 'up', 'shrink', 'spinout', 'down']
MR = random.Random(DAY.toordinal() * 13 + N)
MOVES = []
last = None
for i in range(N):
    en = MR.choice([m for m in ENTERS if m != last]); last = en
    MOVES.append((en, MR.choice(EXITS), MR.uniform(-6, 6)))

CY = 950
def place(im, c, cx, cy, sc=1.0, rot=0.0, alpha=1.0, sx=1.0):
    if sc <= 0.02 or alpha <= 0.01 or sx <= 0.02: return
    w, h = max(1, int(c.width * sc * sx)), max(1, int(c.height * sc))
    cc = c.resize((w, h), Image.BILINEAR)
    if abs(rot) > 0.3: cc = cc.rotate(rot, expand=True, resample=Image.BILINEAR)
    if alpha < 1: cc.putalpha(cc.split()[3].point(lambda v: int(v * alpha)))
    sh = Image.new('RGBA', cc.size, (0, 0, 0, 0)); sh.putalpha(cc.split()[3].point(lambda v: int(v * .45)))
    im.alpha_composite(sh, (int(cx - cc.width / 2 + 14), int(cy - cc.height / 2 + 24)))
    im.alpha_composite(cc, (int(cx - cc.width / 2), int(cy - cc.height / 2)))

def draw_card(im, c, k, u):
    en, ex, tilt = MOVES[k]
    IN, OUT = .26, .82
    cx, cy, sc, rot, al, sx = W / 2, CY, 1.0, tilt * .4, 1.0, 1.0
    if u < IN:
        p = u / IN; e = ease(p); b = back(p)
        if en == 'punch': sc = 1.7 - .7 * b; al = clamp(p * 3); rot = tilt * (1 - e)
        elif en == 'spin': sc = .2 + .8 * b; rot = -200 * (1 - e) + tilt * .4
        elif en == 'drop': cy = CY - 1500 * (1 - b); rot = tilt * 2 * (1 - e)
        elif en == 'flip': sx = abs(math.cos((1 - e) * math.pi / 2)) if e < 1 else 1; sx = max(.03, e)
        elif en == 'swing': rot = 35 * (1 - b) * (1 if k % 2 else -1); cx = W / 2 + 500 * (1 - e) * (1 if k % 2 else -1)
        elif en == 'slide': cy = CY + 1400 * (1 - b); rot = -12 * (1 - e)
        elif en == 'zoomout': sc = 3.0 - 2.0 * e; al = clamp(p * 2.5)
        elif en == 'glitch': cx = W / 2 + (MR.uniform(-40, 40) if p < .7 else 0); al = clamp(p * 4)
    elif u > OUT and k < N - 1:
        p = (u - OUT) / (1 - OUT); e = p * p
        if ex == 'flyleft': cx = W / 2 - 1400 * e; rot = tilt * .4 + 25 * e
        elif ex == 'flyright': cx = W / 2 + 1400 * e; rot = tilt * .4 - 25 * e
        elif ex == 'up': cy = CY - 1700 * e
        elif ex == 'down': cy = CY + 1700 * e; rot = tilt * .4 + 15 * e
        elif ex == 'shrink': sc = 1 - e; al = 1 - e
        elif ex == 'spinout': sc = 1 - .8 * e; rot = 260 * e; al = 1 - e
    else:   # hold: slow push-in
        sc = 1 + .04 * (u - IN)
    if en == 'glitch' and u < IN * .7:   # RGB split
        r, g, b, a = c.split()
        place(im, Image.merge('RGBA', (r, Image.new('L', c.size, 0), Image.new('L', c.size, 0), a)), cx - 18, cy, sc, rot, al * .6, sx)
        place(im, Image.merge('RGBA', (Image.new('L', c.size, 0), Image.new('L', c.size, 0), b, a)), cx + 18, cy, sc, rot, al * .6, sx)
    place(im, c, cx, cy, sc, rot, al, sx)
    if u < .2:   # flash + sparkle burst as it lands
        d = ImageDraw.Draw(im, 'RGBA'); q = u / .2
        rr = random.Random(k * 7)
        for m in range(22):
            ang = rr.uniform(0, 6.283); sp = rr.uniform(300, 700)
            sparkle(d, W / 2 + math.cos(ang) * sp * (q + .3), CY + math.sin(ang) * sp * (q + .3) * 1.2, 12, rr.choice(TH['cols']), int(255 * (1 - q)))

out = sys.argv[1] if len(sys.argv) > 1 else 'reel.mp4'
tmp = out + '.tmp.mp4'
total = int(round((INTRO + N * PER + OUTRO) * FPS))
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                      '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
cards, texts = {}, {}
TOT = INTRO + N * PER + OUTRO
for fr in range(total):
    t = fr / FPS
    im = scene(t)
    if t < INTRO:
        d = ImageDraw.Draw(im); u = t / INTRO; a = back(u / .3)
        big = f(XB, int(150 * (0.6 + .4 * a))) if a > 0 else f(XB, 90)
        ctext(d, 640 + 40 * (1 - clamp(a)), f'{N} LA', big, ACC, 6, NAVY)
        ctext(d, 810 + 40 * (1 - clamp(a)), os.environ.get('INTRO_SUB', 'events today'), f(XB, 96), CREAM, 4, NAVY)
        if u > .25: ctext(d, 940, f'in {N} seconds', f(SERIF, 104), CREAM)
        if u > .25: ctext(d, 520, TH['intro_top'], f(SERIF, 96), ACC, 4, NAVY)
        if u > .6: ctext(d, 1130, 'GO!', f(XB, int(120 + 30 * math.sin(clamp((u - .6) / .4) * math.pi))), ACC, 5, NAVY)
    elif t < INTRO + N * PER:
        k = int((t - INTRO) / PER); u = (t - INTRO - k * PER) / PER
        for kk in (k, k + 1):
            if 0 <= kk < N and kk not in cards: cards[kk] = card(ev[kk])
        for kk in list(cards):
            if kk < k: del cards[kk]
        if k not in texts: texts[k] = base_event(k, ev[k])
        for q in list(texts):
            if q < k: del texts[q]
        draw_card(im, cards[k], k, u)
        tl = texts[k]
        if u < .12:   # the number pops in
            tl = tl.copy(); tl.putalpha(tl.split()[3].point(lambda v: int(v * clamp(u / .12))))
        im.alpha_composite(tl)
    else:
        u = (t - INTRO - N * PER) / OUTRO
        d = ImageDraw.Draw(im); a = back(u / .3)
        s = max(.05, .8 + .2 * a)
        lg = LOGO.resize((int(420 * s), int(420 * s * LOGO.height / LOGO.width)), Image.LANCZOS)
        im.alpha_composite(lg, ((W - lg.width) // 2, 640 - lg.height // 2))
        if u > .2: ctext(d, 980, f'All {N} are on the 4Us app', f(XB, 62), CREAM, 3, NAVY)
        if u > .35: ctext(d, 1070, TH['outro'], f(SERIF, 72), ACC)
        if u > .5: ctext(d, 1200, 'Save this · Send it to your crew', f(B, 46), (225, 230, 245))
    p.stdin.write(im.convert('RGB').tobytes())
p.stdin.close(); p.wait()
if p.returncode == 0:
    os.replace(tmp, out)
print('events', N, 'seconds', round(total / FPS, 1), 'theme', TH['name'])

# Radha 12/27: during Kwanzaa (Dec 26 to Jan 1) the Reel opens on that day's principle card (first frame + cover)
def kwanzaa_card_day(d):
    if d.month == 12 and 26 <= d.day <= 31: return d.day - 25
    if d.month == 1 and d.day == 1: return 7
    return 0
kd = kwanzaa_card_day(DAY)
card_mp4 = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'promo', f'kwanzaa-d{kd}', 'story.mp4')
if kd and p.returncode == 0 and os.path.exists(card_mp4) and not os.environ.get('NO_KWANZAA_CARD'):
    enc = ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', str(FPS)]
    head, both, lst = out + '.card.mp4', out + '.both.mp4', out + '.list.txt'
    # the card fully drawn (its last second), held 2.5 s, fading into the countdown
    r1 = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-sseof', '-0.4', '-i', card_mp4, '-frames:v', '1', '-f', 'image2', out + '.card.png'])
    r2 = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', out + '.card.png', '-vf',
                         f'scale={W}:{H},format=yuv420p,loop=-1:1,trim=duration=2.5,fade=t=out:st=2.2:d=0.3', *enc, '-an', head])
    if r1.returncode == 0 and r2.returncode == 0:
        with open(lst, 'w') as fh:
            fh.write(f"file '{os.path.abspath(head)}'\nfile '{os.path.abspath(out)}'\n")
        r3 = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', '-movflags', '+faststart', both])
        if r3.returncode == 0:
            os.replace(both, out); print('Kwanzaa card day', kd, 'opens the Reel')
    for x in (head, lst, out + '.card.png'):
        if os.path.exists(x): os.remove(x)
