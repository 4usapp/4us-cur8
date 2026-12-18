# 4Us promo studio: the designs a host can choose from. Every design = a layout x a color x a mood x a title font,
# all drawn by plain code (free, runs on the Pi). Words are always measured first, so nothing overlaps or gets cut off.
import math, os, re, unicodedata
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
import applook as L
HERE = os.path.dirname(os.path.abspath(__file__)); A = f'{HERE}/assets'
F_COND, F_8, F_6 = f'{A}/ArchivoCond-800.ttf', f'{A}/Archivo-800.ttf', f'{A}/Archivo-600.ttf'
FONTS = {'bold': (F_COND, 1.0), 'elegant': (f'{A}/Playfair-800i.ttf', .86), 'retro': (f'{A}/Shrikhand.ttf', .82), 'street': (f'{A}/Marker.ttf', .82), 'future': (f'{A}/Unbounded-800.ttf', .66), 'sweet': (f'{A}/Pacifico.ttf', .8), 'groove': (f'{A}/Righteous.ttf', .8), 'clean': (F_8, .78)}
STYLES = {  # background, deep, accent, ink
    'gold': ((14, 12, 10), (40, 30, 12), (245, 196, 81), (250, 246, 236)), 'ice': ((8, 18, 40), (16, 40, 78), (156, 217, 255), (240, 248, 255)),
    'rose': ((34, 12, 38), (70, 20, 62), (255, 126, 182), (255, 240, 248)), 'emerald': ((6, 26, 22), (8, 62, 48), (96, 224, 164), (238, 252, 245)),
    'sunset': ((40, 12, 22), (104, 34, 30), (255, 150, 84), (255, 244, 234)), 'violet': ((20, 12, 46), (54, 30, 112), (184, 150, 255), (245, 240, 255)),
    'ruby': ((30, 6, 10), (92, 12, 24), (255, 96, 92), (255, 240, 238)), 'cream': ((250, 243, 230), (240, 214, 178), (196, 98, 44), (58, 34, 24)),
    'blush': ((253, 238, 238), (246, 200, 204), (206, 66, 108), (66, 22, 44)), 'sage': ((238, 243, 230), (196, 214, 180), (72, 118, 76), (28, 46, 34)),
    'sky': ((232, 242, 252), (184, 212, 240), (34, 98, 176), (16, 38, 70)), 'lemon': ((255, 248, 214), (250, 222, 128), (176, 104, 8), (62, 42, 8)),
    'midnight': ((10, 10, 22), (44, 36, 70), (247, 206, 110), (252, 248, 236)), 'dream': ((12, 22, 52), (30, 56, 112), (236, 200, 120), (246, 248, 255)), 'heritage': ((16, 14, 12), (86, 24, 18), (245, 196, 81), (252, 246, 232)),
    'valentine': ((60, 8, 28), (132, 20, 52), (255, 148, 172), (255, 240, 244)), 'turf': ((8, 44, 26), (18, 84, 46), (255, 222, 120), (244, 255, 246)), 'gala': ((14, 11, 8), (62, 44, 14), (240, 200, 110), (255, 250, 236)),
    'mardi': ((36, 12, 62), (84, 30, 128), (248, 202, 84), (250, 244, 255)), 'clover': ((6, 42, 26), (14, 92, 50), (156, 236, 130), (242, 255, 240)), 'spring': ((250, 246, 255), (212, 226, 252), (140, 84, 190), (54, 34, 84)),
    'freedom': ((20, 12, 10), (108, 20, 16), (246, 198, 82), (255, 248, 236)), 'pride': ((24, 18, 52), (78, 40, 122), (255, 190, 120), (255, 248, 252)), 'liberty': ((10, 20, 54), (26, 52, 118), (255, 120, 110), (246, 250, 255)),
    'carnival': ((4, 44, 58), (8, 100, 112), (255, 188, 66), (244, 255, 252)), 'crimson': ((44, 8, 18), (110, 18, 38), (244, 204, 110), (255, 246, 238)), 'tropic': ((255, 246, 222), (255, 204, 150), (206, 74, 40), (62, 30, 18)),
    'spooky': ((18, 10, 30), (62, 26, 88), (255, 148, 48), (255, 244, 232)), 'pinkribbon': ((255, 240, 246), (252, 206, 224), (206, 50, 120), (74, 18, 48)), 'harvest': ((46, 20, 10), (116, 48, 18), (248, 178, 84), (255, 246, 232)),
    'noel': ((8, 38, 28), (122, 20, 28), (250, 208, 116), (255, 250, 240)), 'kwanzaa': ((16, 16, 16), (14, 84, 46), (236, 84, 66), (252, 248, 240)), 'mocha': ((34, 22, 16), (78, 50, 34), (226, 178, 132), (252, 244, 236)), 'mono': ((12, 12, 14), (44, 44, 50), (236, 236, 240), (250, 250, 252))}
LAYOUTS = ('explore', 'deck', 'ticket', 'bigdate', 'invite', 'marquee', 'spotlight', 'polaroid', 'magazine', 'neon', 'film', 'arch')
# the ready-made designs a host sees (name -> layout, color, mood, font)
DESIGNS = {
    'Explore': ('explore', 'ice', 'network', 'bold'), 'Golden Hour': ('explore', 'gold', 'bokeh', 'elegant'), 'Lights Low': ('spotlight', 'ruby', 'bokeh', 'bold'),
    'You Are Invited': ('invite', 'cream', 'petals', 'elegant'), 'Garden': ('invite', 'sage', 'petals', 'sweet'), 'Admit One': ('ticket', 'gold', 'network', 'bold'),
    'Boarding': ('ticket', 'emerald', 'waves', 'future'), 'Save the Date': ('bigdate', 'violet', 'network', 'future'), 'Countdown': ('bigdate', 'sunset', 'rays', 'bold'),
    'Block Party': ('marquee', 'sunset', 'confetti', 'street'), 'Ticker': ('marquee', 'rose', 'disco', 'bold'), 'Throwback': ('polaroid', 'cream', 'rays', 'retro'),
    'Photo Dump': ('polaroid', 'blush', 'confetti', 'street'), 'Dance Floor': ('spotlight', 'violet', 'disco', 'retro'), 'Shuffle': ('deck', 'rose', 'confetti', 'retro'),
    'Tide': ('deck', 'ice', 'waves', 'sweet'), 'Cover Story': ('magazine', 'mono', 'network', 'bold'), 'Front Row': ('magazine', 'blush', 'network', 'elegant'),
    'After Hours': ('neon', 'violet', 'bokeh', 'groove'), 'Open Late': ('neon', 'emerald', 'network', 'groove'), 'Reel Night': ('film', 'mocha', 'network', 'retro'),
    'Matinee': ('film', 'lemon', 'rays', 'groove'), 'Sanctuary': ('arch', 'sage', 'petals', 'elegant'), 'Sunday Best': ('arch', 'sky', 'network', 'elegant')}
# holidays: name -> design, (month, day) it lands near. No protected names: Awards Night and Game Day on purpose
HOLIDAYS = {
    "New Year's Day": ('arch', 'midnight', 'fireworks', 'elegant', (1, 1)), 'Dream Day': ('spotlight', 'dream', 'network', 'elegant', (1, 18)), 'Black History': ('polaroid', 'heritage', 'heritage', 'bold', (2, 1)),
    'Awards Night': ('spotlight', 'gala', 'notes', 'elegant', (2, 7)), 'Mardi Gras': ('deck', 'mardi', 'beads', 'retro', (2, 9)), 'Game Day': ('ticket', 'turf', 'football', 'bold', (2, 14)), "Valentine's": ('invite', 'valentine', 'hearts', 'sweet', (2, 14)),
    "Women's Month": ('magazine', 'violet', 'flowers', 'elegant', (3, 8)), "St. Patrick's": ('explore', 'clover', 'clovers', 'retro', (3, 17)), 'Easter': ('arch', 'spring', 'eggs', 'sweet', (3, 28)),
    "Mother's Day": ('invite', 'blush', 'flowers', 'elegant', (5, 9)), 'Pride': ('deck', 'pride', 'rainbow', 'future', (6, 12)), 'Juneteenth': ('marquee', 'freedom', 'freedom', 'bold', (6, 19)), "Father's Day": ('film', 'ice', 'ties', 'clean', (6, 20)),
    'Fourth of July': ('bigdate', 'liberty', 'liberty', 'bold', (7, 4)), 'Carnival': ('marquee', 'carnival', 'feathers', 'retro', (8, 1)), 'Last of Summer': ('explore', 'tropic', 'summer', 'groove', (9, 6)),
    'Pink Ribbon': ('arch', 'pinkribbon', 'ribbons', 'elegant', (10, 1)), 'Homecoming': ('magazine', 'crimson', 'pennants', 'bold', (10, 16)), 'Halloween': ('neon', 'spooky', 'spooky', 'street', (10, 31)), 'Friendsgiving': ('invite', 'harvest', 'leaves', 'retro', (11, 25)),
    'Christmas': ('explore', 'noel', 'snow', 'sweet', (12, 25)), 'Kwanzaa': ('bigdate', 'kwanzaa', 'candles', 'bold', (12, 26)), "New Year's Eve": ('spotlight', 'midnight', 'fireworks', 'bold', (12, 31))}
DESIGNS.update({k: v[:4] for k, v in HOLIDAYS.items()})

def font(p, s): return ImageFont.truetype(p, int(s))
def fit(img, w, h):
    s = min(w / img.width, h / img.height); return img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))), Image.LANCZOS)
def cover(img, w, h):
    s = max(w / img.width, h / img.height); a = img.resize((int(img.width * s) + 1, int(img.height * s) + 1), Image.LANCZOS); x, y = (a.width - w) // 2, (a.height - h) // 2; return a.crop((x, y, x + w, y + h))
def clean(t, n=160):
    """plain printable words only: no emoji boxes, no hidden characters"""
    t = unicodedata.normalize('NFC', str(t or ''))[:n * 2]; t = ''.join(c if c == ' ' or (unicodedata.category(c)[0] in 'LNPS' and unicodedata.category(c) not in ('So', 'Sk') and ord(c) < 0x2E80) else ' ' for c in t)
    return re.sub(r'\s+', ' ', t).strip()[:n]
def wrap(txt, f, w):
    out, cur = [], ''
    for wd in txt.split():
        t = (cur + ' ' + wd).strip()
        if f.getlength(t) > w and cur: out.append(cur); cur = wd
        else: cur = t
    return out + [cur]
def fit_font(p, txt, size, w, lines=2, least=26):
    f = font(p, size)
    while size > least and (len(wrap(txt, f, w)) > lines or max(f.getlength(l) for l in wrap(txt, f, w)) > w): size -= 2; f = font(p, size)
    return f
def tfont(a, txt, size, w, lines=2): p, k = FONTS[a.font]; return fit_font(p, txt, size * k, w, lines)
def lh(f): return int(sum(f.getmetrics()) * (.98 if f.path.endswith(('Marker.ttf', 'ArchivoCond-800.ttf')) else .92))
def write(d, txt, f, x, y, w, fill, align='left', draw=True):
    for ln in wrap(txt, f, w):
        if draw: d.text((x + (w / 2 if align == 'mid' else 0), y), ln, font=f, fill=fill, anchor='ma' if align == 'mid' else 'la')
        y += lh(f)
    return y
def tilt(im, lay, cx, cy, deg):
    r = lay.rotate(deg, Image.BICUBIC, expand=True) if deg else lay; x, y = int(cx - r.width / 2), int(cy - r.height / 2)
    l, t, R, B = max(0, -x), max(0, -y), min(r.width, im.width - x), min(r.height, im.height - y)
    if R > l and B > t: im.alpha_composite(r.crop((l, t, R, B)), (x + l, y + t))
def card(im, cx, cy, art, w, h, st, deg=0, pad=16, r=50, dim=0):
    """flyer/photo in a glass card, at any angle"""
    if dim: art = Image.blend(art.convert('RGB'), Image.new('RGB', art.size, st[0]), dim)
    lay = Image.new('RGBA', (w + 160, h + 160)); L.glass(lay, 80, 80, w, h, st, r=r, art=art, pad=pad); tilt(im, lay, cx, cy, deg)

# ---------------------------------------------------------------- the picture area of each layout. box = (x0, y0, x1, y1)
def size_in(raw, w, h, pad=16): f = fit(raw, w - 2 * pad, h - 2 * pad); return f.width + 2 * pad, f.height + 2 * pad
def hero(im, a, st, box, raw, near):
    x0, y0, x1, y1 = box; W, H = x1 - x0, y1 - y0; w = im.width; cx, cy = w // 2, (y0 + y1) // 2; bg, deep, acc, ink = st; d = ImageDraw.Draw(im); lay = a.layout
    if lay in ('explore', 'invite', 'marquee'):
        if lay == 'marquee':                                       # two tilted bands of the title running behind the flyer
            f = font(FONTS[a.font][0], 64 * FONTS[a.font][1]); txt = (a.title.upper() + '   /   '); n = int(w * 1.5 / max(1, f.getlength(txt))) + 2
            for dy, deg, on in ((-H * .33, -7, 1), (H * .33, 5, 0)):
                b = Image.new('RGBA', (int(w * 1.4), 104), (acc if on else L.mix(deep, acc, .25)) + (255,)); ImageDraw.Draw(b).text((20, 52), txt * n, font=f, fill=L.ink_on(acc) if on else ink, anchor='lm'); tilt(im, b, cx, cy + dy, deg)
            cw, ch = size_in(raw, int(w * .70), int(H * .92))
        else: cw, ch = size_in(raw, int(w * .82), H)
        if lay == 'explore':
            ph = int(ch * .93); pw = min(cw, int(ph * .72))
            for sd, i in ((1, 0), (-1, -1)): L.peek(im, cx - cw // 2 - 26 - pw if sd > 0 else cx + cw // 2 + 26, cy - ph // 2 + 10, pw, ph, st, sd, near[i] if near else None)
        card(im, cx, cy, raw, cw, ch, st)
    elif lay == 'deck':
        cw, ch = size_in(raw, int(w * .66), int(H * .9)); arts = (near * 2)[:2] or [None, None]
        for art, deg, dx in ((arts[0], 11, -.17), (arts[1], -11, .17)): card(im, cx + dx * w, cy + 24, cover(art, cw - 32, ch - 32) if art else None, cw, ch, st, deg, dim=.25 if art else 0)
        card(im, cx, cy, raw, cw, ch, st, 0)
    elif lay == 'ticket':                                          # the app's ticket: flyer on top, notched tear line, date stub
        stub = 190; cw, ch = size_in(raw, int(w * .80), H - stub); tw, th = cw, ch + stub; tx, ty = cx - tw // 2, cy - th // 2; m = 60
        dd = np.maximum(L.sdf(tw + 2 * m, th + 2 * m, m, m, m + tw, m + th, 46), -np.minimum(*[np.hypot(np.arange(tw + 2 * m)[None] - x, np.arange(th + 2 * m)[:, None] - (m + ch)) - 30 for x in (m, m + tw)]))
        L.over(im, (0, 0, 0), np.clip(1 - (dd - 4) / 48, 0, 1) ** 2 * .4, tx - m, ty - m + 10); L.over(im, (255, 255, 255) if L.light(st) else L.mix(deep, (30, 44, 70), .35), L.fill_m(dd) * .94, tx - m, ty - m)
        L.over(im, L.mix(acc, ink, .3), L.line_m(dd, 2.6, 1.5) * .9, tx - m, ty - m)
        art = raw.resize((cw - 32, ch - 32), Image.LANCZOS); L.over(im, np.array(art), L.fill_m(L.sdf(art.width, art.height, 0, 0, art.width, art.height, 32)), tx + 16, ty + 16)
        for x in range(tx + 48, tx + tw - 40, 26): d.line((x, ty + ch, x + 13, ty + ch), fill=L.mix(acc, deep, .3), width=4)
        bits = ((a.dow, 'DAY'), (a.mon_day, 'DATE'), (a.time.split('–')[0].split(' - ')[0].strip(), 'TIME'))
        for i, (big, small) in enumerate(bits):
            x = tx + tw * (i * 2 + 1) / 6; d.text((x, ty + ch + 48), small, font=font(F_6, 24), fill=L.mix(ink, deep, .4), anchor='mm'); d.text((x, ty + ch + 108), big, font=fit_font(F_COND, big, 64, tw / 3 - 26, 1), fill=acc if i == 1 else ink, anchor='mm')
    elif lay == 'bigdate':                                         # huge date numeral, flyer leaning over it
        num = str(a.day); top = y0 + 60; H2 = y1 - top; best = None   # flyer beside the number or below it, whichever makes the flyer bigger; the number always stays readable
        for k, below in ((.72, 0), (.44, 1), (.36, 1)):
            f = fit_font(F_COND, num, H2 * k / .74, w * .56, 1); bb = f.getbbox(num); nw, nh = bb[2] - bb[0], bb[3] - bb[1]
            cw, ch = size_in(raw, int(w * .74), int(H2 - nh * .9)) if below else size_in(raw, int(w - 56 - 60 - nw * .95), int(H2 * .86))
            if best is None or cw * ch > best[3] * best[4] * 1.1: best = (f, bb, below, cw, ch)
        f, bb, below, cw, ch = best; d.text((56 - bb[0], top - bb[1]), num, font=f, fill=acc); d.text((60, y0), f'{a.dow} / {a.mon}', font=font(F_8, 46), fill=ink, anchor='la')
        card(im, w - cw // 2 - 60, y1 - ch // 2 - 10, raw, cw, ch, st, -3)
    elif lay == 'spotlight':                                       # stage beams and a soft mirror floor under the flyer
        bm = np.zeros((im.height // 8, w // 8), np.uint8)
        for sx, tx_ in ((.02, .62), (.98, .38), (.5, .5)):
            p = np.array([(sx * w, -60), ((tx_ - .22) * w, y1 + 60), ((tx_ + .22) * w, y1 + 60)]) / 8; one = np.zeros_like(bm); cv2.fillConvexPoly(one, (p * 16).astype(np.int32), 70, cv2.LINE_AA, 4); bm = cv2.add(bm, one)
        bm = cv2.resize(cv2.GaussianBlur(bm, (0, 0), 3), (w, im.height)).astype(np.float32) / 255; bm *= np.linspace(1, .25, im.height)[:, None]; L.over(im, L.mix(acc, (255, 255, 255), .35), bm * .8)
        cw, ch = size_in(raw, int(w * .80), int(H * .9)); y = y0 + ch // 2; flr = ImageOps.flip(fit(raw, cw - 32, ch - 32)); fh = min(flr.height, H - ch + 10)
        if fh > 20:
            g = np.linspace(.4, 0, fh)[:, None] * np.ones((1, flr.width)); L.over(im, np.array(flr)[:fh], g.astype(np.float32), cx - flr.width // 2, y0 + ch + 4)
        card(im, cx, y, raw, cw, ch, st)
    elif lay == 'magazine':                                        # a cover: thin rules and a big flyer
        cw, ch = size_in(raw, int(w * .86), H); card(im, cx, cy, raw, cw, ch, st, pad=12, r=26)
    elif lay == 'neon':                                            # glowing tube frames
        cw, ch = size_in(raw, int(w * .74), int(H * .88)); hot = L.mix(acc, (255, 255, 255), .55)
        for k, al in ((0, 1), (38, .55)):
            e = L.sdf(w, im.height, cx - cw / 2 - 16 - k, cy - ch / 2 - 16 - k, cx + cw / 2 + 16 + k, cy + ch / 2 + 16 + k, 58 + k); L.over(im, acc, np.exp(-np.abs(e) / 17) * .75 * al); L.over(im, hot if not L.light(st) else acc, L.line_m(e, 6 if not k else 4) * al)
        card(im, cx, cy, raw, cw, ch, st, pad=10)
    elif lay == 'film':                                            # a strip of film, their photos above and below
        cw, ch = size_in(raw, int(w * .66), int(H * .78), 0); sw = cw + 190; x = cx - sw // 2; a0, a1 = y0 - 30, y1 + 22; lay_ = Image.new('RGBA', (sw, a1 - a0), (16, 14, 16, 255)); dd = ImageDraw.Draw(lay_); top = (a1 - a0 - ch) // 2
        for y in range(14, a1 - a0, 62):
            for hx in (24, sw - 66): dd.rounded_rectangle((hx, y, hx + 42, y + 34), 8, fill=L.mix(bg, (255, 255, 255), .16 if not L.light(st) else .3) + (255,))
        for i, yy in ((0, top - 18 - ch), (-1, top + ch + 18)):
            fr = Image.blend(cover(near[i], cw, ch), Image.new('RGB', (cw, ch), (16, 14, 16)), .3) if near else Image.new('RGB', (cw, ch), L.mix(deep, acc, .3)); lay_.paste(fr, (95, yy))
        lay_.paste(raw.resize((cw, ch), Image.LANCZOS), (95, top)); g = np.clip(np.minimum(np.arange(a1 - a0), np.arange(a1 - a0)[::-1]) / 70, 0, 1) * 255; lay_.putalpha(Image.fromarray(np.repeat(g[:, None], sw, 1).astype(np.uint8))); im.alpha_composite(lay_, (x, max(0, a0)))
    elif lay == 'arch':                                            # nested arches rising behind the flyer
        cw, ch = size_in(raw, int(w * .68), int(H * .84)); bot = y1 + 6; aw = min(w * .92, cw + 190)
        for k, c in enumerate((L.mix(deep, acc, .30), L.mix(deep, acc, .55), L.mix(bg, acc, .12))):
            ww = aw - k * 74; hh = (y1 - y0) - k * 37; e = L.sdf(w, im.height, cx - ww / 2, bot - hh, cx + ww / 2, bot + ww, ww / 2); m = L.fill_m(e); m[int(bot):] = 0; L.over(im, c, m * (.85 if not L.light(st) else .95))
        card(im, cx, y1 - ch // 2 - 14, raw, cw, ch, st)
    elif lay == 'polaroid':                                        # taped prints
        def prnt(art, pw, ph, deg, x, y):
            p = Image.new('RGBA', (pw + 120, ph + 160)); L.over(p, (0, 0, 0), np.clip(1 - (L.sdf(pw + 120, ph + 160, 60, 60, 60 + pw, 100 + ph, 8) - 2) / 40, 0, 1) ** 2 * .35, 0, 8)
            L.over(p, (253, 251, 246), L.fill_m(L.sdf(pw + 120, ph + 160, 60, 60, 60 + pw, 100 + ph, 8))); p.paste(art, (82, 82)); t = Image.new('RGBA', (170, 46), L.mix(acc, (255, 255, 255), .45) + (205,)); tilt(p, t, 60 + pw / 2, 62, 3); tilt(im, p, x, y, deg)
        fl = fit(raw, int(w * .62), int(H * .80)); pw, ph = fl.width + 44, fl.height + 44
        for art, deg, dx in zip(near[:2], (9, -10), (-.27, .27)): prnt(cover(art, int(pw * .8), int(ph * .8)), int(pw * .8) + 44, int(ph * .8) + 44, deg, cx + dx * w, cy - 10)
        prnt(fl, pw, ph, -3 if near else 2, cx, cy + 6)

def layer(a, st, w, h, label=None, qr=None):
    """everything except the moving background, on a clear layer"""
    bg, deep, acc, ink = st; im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); calm = []; soft = L.mix(ink, deep, .22)
    story = h / w > 1.6; m = 64; top = 150 if story else 48; foot = (250 if label else 200) if story else 64
    if a.mood in L.SHAPES and L.SHAPES[a.mood][1]: im.alpha_composite(L.garland(a.mood, w), (0, 0)); top += 0 if story else 78
    lg = fit(a.logo_im, int(w * .34), 104) if a.logo_im else None
    if lg: im.alpha_composite(lg, ((w - lg.width) // 2, top)); top += lg.height + 26
    elif a.host: L.chip(im, w // 2, top + 34, a.host, fit_font(F_8, a.host, 34, w - 260, 1, 20), st, hgt=68); top += 94
    if label and label in TABS:                                  # the app's day tabs with today's lit
        f = font(F_6, 34); ws = [f.getlength(t) + 68 for t in TABS.values()]; x = (w - sum(ws) - 36) / 2
        for (k, t), tw in zip(TABS.items(), ws): L.chip(im, x + tw / 2, top + 36, t, f, st, on=k == label); x += tw + 18
        top += 98
    if label: f = fit_font(F_COND, label, 170, w - 2 * m, 1); d.text((w // 2, top), label, font=f, fill=ink, anchor='mt'); top += int(f.size * .97)
    mid = a.layout not in ('explore', 'bigdate', 'marquee', 'magazine') and not qr; al = 'mid' if mid else 'left'; bh = 96; side = qr.width + 70 if qr else 0; tw = w - 2 * m - side
    when = f'{a.nice_date} · {a.time}'
    if a.layout == 'invite' and not label and not qr:             # the title sits on top, like an invitation
        f = font(FONTS['sweet'][0], 44); d.text((w // 2, top), "You're invited to", font=f, fill=acc if not L.light(st) else L.mix(acc, ink, .2), anchor='ma'); y = top + lh(f) + 4; ft = tfont(a, a.title, 104, w - 2 * m); y1 = write(d, a.title, ft, m, y, w - 2 * m, ink, 'mid'); calm.append((m, top, w - m, y1)); top = y1 + 22; rows = []
    elif a.layout == 'magazine' and not label and not qr:         # masthead
        ft = tfont(a, a.title.upper(), 190, w - 2 * m); y1 = write(d, a.title.upper(), ft, m, top - 6, w - 2 * m, ink if not L.light(st) else acc, 'mid'); d.line((m, y1 + 8, w - m, y1 + 8), fill=acc, width=4); calm.append((m, top, w - m, y1)); top = y1 + 30; rows = []
    else: rows = [(a.title, tfont(a, a.title, 86, tw), ink, 10)]
    if a.layout != 'ticket' or qr or label: rows.append((when, fit_font(F_8, when, 40, tw, 1, 22), acc if not L.light(st) else L.mix(acc, ink, .15), 5))
    if a.venue: rows.append((a.venue, fit_font(F_6, a.venue, 35, tw, 2, 22), soft, 0))
    words = sum(len(wrap(t, f, tw)) * lh(f) + g for t, f, _, g in rows); block = max(words + 24 + bh, qr.height + 90 if qr else 0); ytop = h - foot - block
    box = (m, top, w - m, ytop - 30); raw = a.flyer_im; near = a.near
    hero(im, a, st, box, raw, near); d = ImageDraw.Draw(im); y = ytop
    for t, f, c, g in rows: y = write(d, t, f, m, y, tw, c, al) + g
    calm.append((m - 10, ytop - 6, m + tw, ytop + words + 16)); btn = L.button(im, m, ytop + block - bh, tw, bh, a.way, font(F_8, 42), st); d = ImageDraw.Draw(im)
    if qr:
        p = 18; qx = w - m - qr.width - p; L.glass(im, qx - p, ytop, qr.width + 2 * p, qr.height + 2 * p, st, r=34, double=False); im.paste(qr, (qx, ytop + p))
        say = {'get tickets': 'Scan to get tickets', 'rsvp': 'Scan to RSVP'}.get(a.way.strip().lower(), 'Scan for details'); d.text((qx + qr.width // 2, ytop + qr.height + 2 * p + 30), say, font=font(F_8, 28), fill=ink, anchor='mm')
    c = story or qr; d.text((w // 2 if c else w - m, h - (foot - 46 if story else 26)), 'on 4Us', font=font(F_6, 26), fill=L.mix(ink, deep, .35), anchor='mm' if c else 'rm')
    return im, btn, calm
TABS = {'3 DAYS': '3 days', 'TOMORROW': 'Tomorrow', 'TONIGHT': 'Tonight'}

def poster(a, st, w, h, seed=4, **k):
    im, _, calm = layer(a, st, w, h, **k); b = Image.fromarray(L.Backdrop(w, h, st, seed=seed, calm=calm, mood=a.mood).frame(1.3)[..., ::-1]).convert('RGBA'); b.alpha_composite(im); return b.convert('RGB')

# ---------------------------------------------------------------- cards other people share
def lineup_card(a, st, w, h, name, role='', photo=None):
    """one per DJ, artist, host or vendor, for them to repost"""
    bg, deep, acc, ink = st; im = Image.new('RGBA', (w, h)); story = h / w > 1.6; top = 170 if story else 56; m = 64; cx = w // 2
    if a.mood in L.SHAPES and L.SHAPES[a.mood][1]: im.alpha_composite(L.garland(a.mood, w), (0, 0)); top += 0 if story else 78
    d = ImageDraw.Draw(im)
    L.chip(im, cx, top + 34, 'Catch me at', font(F_8, 34), st, hgt=68); top += 98; ft = tfont(a, a.title, 58, w - 2 * m); y = write(d, a.title, ft, m, top, w - 2 * m, ink, 'mid'); calm = [(m, top, w - m, y)]; top = y + 16
    fn = tfont(a, name, 150, w - 2 * m, 2); nh = len(wrap(name, fn, w - 2 * m)) * lh(fn); foot = 210 if story else 60; wh = f'{a.nice_date} · {a.time}'; bot = h - foot - (nh + (58 if role else 0) + 60 + 48); H = bot - top - 24
    if photo is not None:
        s = min(H, int(w * .74)); pw, ph = (s, H) if H <= s * 1.3 else (s, int(s * 1.3)); card(im, cx, top + H // 2, cover(photo, pw - 32, ph - 32), pw, ph, st, r=60)
    else:                                                          # no photo yet: the flyer, with spotlight rings
        cw, ch = size_in(a.flyer_im, int(w * .6), H)
        for k in (1, 2, 3): L.over(im, acc, L.line_m(L.sdf(w, h, cx - cw / 2 - 34 * k, top + H / 2 - ch / 2 - 34 * k, cx + cw / 2 + 34 * k, top + H / 2 + ch / 2 + 34 * k, 50 + 34 * k), 3) * (.6 / k))
        card(im, cx, top + H // 2, a.flyer_im, cw, ch, st)
    d = ImageDraw.Draw(im); y = write(d, name, fn, m, bot, w - 2 * m, ink, 'mid')
    if role: f = fit_font(F_8, role, 40, w - 2 * m, 1); L.chip(im, cx, y + 30, role, f, st, on=True, hgt=62); y += 70
    d = ImageDraw.Draw(im); f = fit_font(F_8, wh, 38, w - 2 * m, 1, 22); d.text((cx, y + 10), wh, font=f, fill=acc if not L.light(st) else L.mix(acc, ink, .15), anchor='ma'); f = fit_font(F_6, a.venue or ' ', 31, w - 2 * m, 1, 18); d.text((cx, y + 60), a.venue, font=f, fill=L.mix(ink, deep, .22), anchor='ma'); calm.append((m, bot, w - m, y + 100))
    d.text((cx, h - (foot - 56 if story else 24)), 'on 4Us', font=font(F_6, 26), fill=L.mix(ink, deep, .35), anchor='mm'); b = Image.fromarray(L.Backdrop(w, h, st, calm=calm, mood=a.mood, seed=len(name) + 3).frame(1.3)[..., ::-1]).convert('RGBA'); b.alpha_composite(im); return b.convert('RGB')

def going_card(a, st, w, h, who=''):
    """for guests to share once they lock in"""
    bg, deep, acc, ink = st; im = Image.new('RGBA', (w, h)); story = h / w > 1.6; top = 190 if story else 60; m = 64; cx = w // 2
    if a.mood in L.SHAPES and L.SHAPES[a.mood][1]: im.alpha_composite(L.garland(a.mood, w), (0, 0)); top += 0 if story else 78
    d = ImageDraw.Draw(im)
    if who: L.chip(im, cx, top + 34, who, fit_font(F_8, who, 34, w - 260, 1, 20), st, hgt=68); top += 96
    big = tfont(a, "I'm locked in", 168, w - 2 * m, 1); d = ImageDraw.Draw(im); d.text((cx, top), "I'm locked in", font=big, fill=ink, anchor='ma'); y = top + lh(big); dia = Image.open(f'{A}/diamond.png').convert('RGBA'); calm = [(m, top, w - m, y)]
    f = font(F_8, 38); d.text((cx, y + 6), 'See you there?', font=f, fill=acc if not L.light(st) else L.mix(acc, ink, .15), anchor='ma'); top = y + 74
    foot = 210 if story else 64; tf = tfont(a, a.title, 62, w - 2 * m); wh = f'{a.nice_date} · {a.time}'; blk = len(wrap(a.title, tf, w - 2 * m)) * lh(tf) + 50; bot = h - foot - blk; H = bot - top - 30
    cw, ch = size_in(a.flyer_im, int(w * .74), H); cy = top + H // 2; card(im, cx, cy, a.flyer_im, cw, ch, st, -3); g = fit(dia, 170, 170); im.alpha_composite(g, (min(w - g.width - 20, cx + cw // 2 - 90), cy - ch // 2 - 50)); d = ImageDraw.Draw(im)
    y = write(d, a.title, tf, m, bot, w - 2 * m, ink, 'mid'); d.text((cx, y + 2), wh, font=fit_font(F_8, wh, 36, w - 2 * m, 1, 22), fill=acc if not L.light(st) else L.mix(acc, ink, .15), anchor='ma'); calm.append((m, bot, w - m, y + 50))
    d.text((cx, h - (foot - 60 if story else 26)), 'Get yours on 4Us', font=font(F_6, 28), fill=L.mix(ink, deep, .3), anchor='mm'); b = Image.fromarray(L.Backdrop(w, h, st, calm=calm, mood=a.mood, seed=8).frame(1.3)[..., ::-1]).convert('RGBA'); b.alpha_composite(im); return b.convert('RGB')
