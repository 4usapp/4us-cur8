"""4Us daily posts in the app's look (Radha 12/17): the flyer in a glass card with the next events peeking in, app lettering,
gold button, a hint of the living network behind; holiday lights + light snow Dec 1-25. Used by render.py for the daily carousel + Stories.
Every function draws from the day's items: title, time, venue, way, handle, art (data uri), hour."""
import base64, io, pathlib, re, subprocess, sys
from types import SimpleNamespace as N
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "app"))
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import applook as L
import studio as S
Image.MAX_IMAGE_PIXELS = 40_000_000            # an oversized "flyer" is refused instead of eating the machine

US = ((8, 18, 40), (18, 44, 92), (156, 217, 255), (240, 248, 255))
GOLD = S.STYLES["gold"]
LAYS = ("explore", "spotlight", "deck", "ticket")   # a different layout each day, always flyer-first
LOGO = Image.open(f"{S.A}/glass.png").convert("RGBA")
_button = L.button

def season(day):
    return "snow" if day.month == 12 and day.day <= 25 else "network"

def open_art(art):
    im = Image.open(io.BytesIO(base64.b64decode(art.split(",", 1)[1])))
    if im.width * im.height > Image.MAX_IMAGE_PIXELS:
        raise ValueError("flyer picture too large")
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA"); bg = Image.new("RGBA", im.size, (8, 15, 30, 255)); bg.alpha_composite(im); im = bg
    im = im.convert("RGB"); im.thumbnail((2000, 2000)); return im

def card_art(im, shape=.84, zoom=1.):
    """Wide banners sit whole on a blurred copy of themselves, so every card is full like in the app."""
    if im.width / im.height <= 1.05:
        return im
    w, h = 1080, int(1080 / shape)
    bg = S.cover(im, w, h).resize((w // 10, h // 10)).filter(ImageFilter.GaussianBlur(7)).resize((w, h), Image.BICUBIC)
    bg = Image.blend(bg, Image.new("RGB", (w, h), (8, 15, 30)), .42)
    f = S.fit(im, int(w * zoom), h); bg.paste(f, ((w - f.width) // 2, (h - f.height) // 2)); return bg

def data_uri(im):
    b = io.BytesIO(); m = im.copy(); m.thumbnail((760, 950)); m.save(b, "JPEG", quality=88)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()

def montage_art(art):
    try:
        return data_uri(card_art(open_art(art), .8, 1.35))
    except Exception as e:
        print("montage picture kept as is:", str(e)[:80]); return art

def short(t, n=58):
    t = S.clean(t)
    t = re.split(r"\s[|–—-]\s|\s@\s", t)[0] if len(t) > 42 else t
    t = re.sub(r"\s*\([^)]*\)$", "", t) if len(t) > 18 else t
    t = t.strip(" :-|")
    return (t if len(t) <= n else t[:n].rsplit(" ", 1)[0].rstrip(" ,&-:") + "…") or "Tonight's pick"

def piece(items, i, day, w, h):
    it, n, tall = items[i], len(items), h > 1500
    def peek(j):                                    # a neighbour's bad picture never spoils this event's slide
        try:
            return card_art(open_art(items[j % n]["art"]))
        except Exception:
            return card_art(open_art(it["art"]))
    near = [peek(i - 1), peek(i + 1)] if n > 1 else []
    a = N(title=short(it["title"]), host=("Tonight" if it.get("hour", 20) >= 17 else "Today") + " in LA", logo_im=None, near=near,
          flyer_im=card_art(open_art(it["art"]), .92 if tall else 1.28), time=it["time"], way=it["way"],
          venue=S.clean(it["venue"], 60) + (f"   {it['handle']}" if it.get("handle") else ""),
          nice_date=f"{day:%a}, {day:%b} {day.day}", dow=f"{day:%a}".upper(), mon=f"{day:%b}".upper(), day=day.day,
          mon_day=f"{day:%b} {day.day}".upper(), layout=LAYS[day.toordinal() % len(LAYS)], mood=season(day), font="bold")
    L.button = lambda im, x, y, bw, bh, t, f, st: _button(im, x, y, bw, bh, t, f, GOLD)
    try:
        lay, btn, calm = S.layer(a, US, w, h)
    finally:
        L.button = _button
    g = S.fit(LOGO, 104, 104); lay.alpha_composite(g, (w - g.width - 44, 146 if tall else 120 if a.mood != "network" else 34))
    calm.append((w // 2 - 110, h - 190, w // 2 + 110, h - 120) if tall else (w - 260, h - 70, w, h))
    calm.append((w - 160, 100, w - 30, 270))
    return a, lay, btn, calm

def split(im):
    la = np.array(im); al = cv2.cvtColor(la[..., 3], cv2.COLOR_GRAY2BGR)
    return cv2.multiply(cv2.cvtColor(la[..., :3], cv2.COLOR_RGB2BGR), al, scale=1 / 255), 255 - al

def lay_on(fr, pre, inv, dy=0.):
    if dy:
        h, w = pre.shape[:2]; m = np.float32([[1, 0, 0], [0, 1, dy]])
        pre = cv2.warpAffine(pre, m, (w, h)); inv = cv2.warpAffine(inv, m, (w, h), borderValue=(255, 255, 255))
    return cv2.add(cv2.multiply(fr, inv, scale=1 / 255), pre)

class Film:
    def __init__(s, out, w, h, secs):
        s.p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", "30", "-i", "-",
                                "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-t", str(secs), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                                "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    def add(s, fr):
        s.p.stdin.write(np.ascontiguousarray(fr).data)
    def done(s):
        s.p.stdin.close()
        if s.p.wait() != 0:
            raise RuntimeError("video failed")

def slide(items, i, day, dst):
    """One carousel slide (1080x1350)."""
    w, h = 1080, 1350; a, lay, _, calm = piece(items, i, day, w, h); pre, inv = split(lay)
    cv2.imwrite(str(dst), lay_on(L.Backdrop(w, h, US, seed=4 + i, calm=calm, mood=a.mood).frame(1.3), pre, inv), [cv2.IMWRITE_JPEG_QUALITY, 92])

def story(items, i, day, still, film=None, secs=6):
    """One event Story (1080x1920): the still (fallback) plus the moving version."""
    w, h = 1080, 1920; a, lay, (bx, by, bw, bh), calm = piece(items, i, day, w, h)
    back = L.Backdrop(w, h, US, seed=4 + i, calm=calm, mood=a.mood); pre, inv = split(lay)
    cv2.imwrite(str(still), lay_on(back.frame(1.3), pre, inv), [cv2.IMWRITE_JPEG_QUALITY, 92])
    if not film:
        return
    shine = np.zeros((bh, bw, 3), np.uint8); cv2.line(shine, (bw // 2 + 40, -20), (bw // 2 - 40, bh + 20), (90, 90, 90), 46); shine = cv2.GaussianBlur(shine, (0, 0), 14)
    keep = cv2.cvtColor((L.fill_m(L.sdf(bw, bh, 0, 0, bw, bh, bh / 2)) * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR); out = Film(film, w, h, secs)
    for k in range(int(secs * 30)):
        t = k / 30; dy = 6 * np.sin(t * 1.5); fr = lay_on(back.frame(t + i), pre, inv, dy); q = ((t - 1.2) % 2.6) / .8
        if 0 <= q < 1:
            y = by + int(round(dy)); move = cv2.warpAffine(shine, np.float32([[1, 0, (q * 1.3 - .65) * bw], [0, 1, 0]]), (bw, bh))
            fr[y:y + bh, bx:bx + bw] = cv2.add(fr[y:y + bh, bx:bx + bw], cv2.multiply(move, keep, scale=1 / 255))
        out.add(fr)
    out.done()

def ending(day, w, h, still, film=None, secs=6):
    """Closing slide: the glass 4U alone, the app line, both stores, the living network moving."""
    mood, cx, cy = season(day), w // 2, h // 2; im = Image.new("RGBA", (w, h))
    if mood in L.SHAPES and L.SHAPES[mood][1]:
        im.alpha_composite(L.garland(mood, w), (0, 0))
    g = S.fit(LOGO, 400, 400); im.alpha_composite(g, (cx - g.width // 2, cy - 430)); d = ImageDraw.Draw(im); y = cy + 10; f = S.font(S.F_COND, 104)
    for ln in ("Discover more", "on the app"):
        d.text((cx, y), ln, font=f, fill=US[3], anchor="mt"); y += 104
    x = cx + f.getlength("on the app") / 2 + 24; d.polygon([(x, y - 46), (x + 13, y - 63), (x + 26, y - 46), (x + 13, y - 29)], fill=(255, 198, 90)); y += 50
    for tx, dx in (("App Store", -1), ("Google Play", 1)):
        L.chip(im, cx + dx * 178, y + 50, tx, S.font(S.F_8, 38), US, px=50, hgt=96)
    ImageDraw.Draw(im).text((cx, y + 160), "explore.4us.co", font=S.font(S.F_6, 38), fill=US[2], anchor="mm")
    back = L.Backdrop(w, h, US, seed=day.toordinal() % 97, strength=.34, calm=[(120, cy - 10, w - 120, y + 190), (cx - 200, cy - 430, cx + 200, cy - 20)], mood=mood); pre, inv = split(im)
    cv2.imwrite(str(still), lay_on(back.frame(1), pre, inv), [cv2.IMWRITE_JPEG_QUALITY, 92])
    if film:
        out = Film(film, w, h, secs)
        for k in range(int(secs * 30)):
            out.add(lay_on(back.frame(k / 30), pre, inv))
        out.done()

def dress(body, w, px, day, part=""):
    """The moving montage keeps its 12 styles and gem headlines; this gives it the app's glass headline card and edges."""
    m = re.search(r'<div style="display:inline-block;background:#FFC65A;[^"]*">(.*?)</div><div style="margin-top:8px[^"]*">(.*?)</div></div>', body, re.S)
    if not m:
        return body
    head, sub = m[1], re.sub(r"<span aria-hidden.*", "", m[2]); px = min(px, (w * .92 - 50) / max(8, len(head)) / .80)
    dia = '<span style="display:inline-block;width:7px;height:7px;background:#FFC65A;transform:rotate(45deg);margin-left:4px;vertical-align:2px"></span>'
    body = body.replace(m[0], '<div class="headcard" style="display:inline-block;padding:12px 18px 13px;border-radius:16px;background:linear-gradient(140deg,rgba(255,255,255,.22),rgba(20,40,78,.86) 42%);border:1px solid rgba(205,228,255,.75);'
        'box-shadow:inset 0 0 0 3px rgba(8,15,30,.28),inset 0 0 0 3.6px rgba(205,228,255,.35),0 14px 34px rgba(0,0,0,.6)">'
        f'<div style="font:{px * 1.75:.1f}px/1 AC;color:#F0F8FF">{head}{dia}</div><div style="margin:8px auto 0;display:inline-block;background:linear-gradient(100deg,#FBE7B4,#F5C451 90%);color:#0e0e14;border-radius:99px;padding:5px 13px;font-weight:800;font-size:{max(10, px * .74):.0f}px">{sub}</div></div></div>')
    body = body.replace("border-radius:9px;overflow:hidden;background:#17283D", "border-radius:10px;overflow:hidden;outline:1px solid rgba(205,228,255,.6);outline-offset:-1px;background:#17283D")
    tall = w < 220; where = {"top:50%": "top:38%", "top:13%": ("bottom:13%" if tall else "bottom:18%") if 'class="ccut"' in body else "bottom:7%", "bottom:9%": "bottom:9%"}
    body = re.sub(r'<div style="position:absolute;left:50%;(top:50%|top:13%|bottom:9%);transform:[^"]*?text-align:center;white-space:nowrap',
                  lambda q: f'<div style="position:absolute;left:0;right:0;{where[q[1]]};text-align:center;white-space:nowrap', body)
    extra = f'<div style="position:absolute;right:12px;bottom:12px;z-index:901;background:rgba(14,30,62,.9);border:1px solid rgba(205,228,255,.7);color:#F0F8FF;border-radius:99px;padding:5px 11px;font:800 10px A">{part}</div>' if part else ""
    if season(day) == "snow":
        g = base64.b64encode((pathlib.Path(S.A) / "h" / "snow-top.png").read_bytes()).decode()
        extra += f'<img src="data:image/png;base64,{g}" style="position:absolute;left:0;top:0;width:{w}px;z-index:899">'
        body = body.replace("top:10px;left:12px;z-index:900", "top:26px;left:12px;z-index:900")
    return body.replace('<div id="in"', extra + '<div id="in"', 1)
