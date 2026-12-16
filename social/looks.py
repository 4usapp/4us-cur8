"""4Us daily looks (Radha's picks, Dec 15; "roll call" retired 12/16 -> Hidden Gems / gem spots): 16 covers and 10 Story templates, filled with the day's real events.

Each look is drawn at its design size (cover 270x338, Story 216x384) and scaled up 4x / 5x by the browser, so the
posts match the approved board exactly. One cover and one Story look per day, rotating; looks that need more events
than the day has are skipped (a one-event day only gets looks made for a single event).
"""
import html, random

GOLD, ICE, NAVY = "#FFC65A", "#9CD9FF", "#080F1E"
FONT = "A, 'Archivo', system-ui, sans-serif"
pad = "position:absolute;"

def four(h, extra=""):
    w = round(h * 66 / 64)
    return (f'<svg aria-hidden="true" width="{w}" height="{h}" viewBox="-2 -2 70 68" style="display:inline-block;vertical-align:-{round(h*0.12)}px;overflow:visible{extra}">'
            '<defs><linearGradient id="g4us" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFE7A8"/><stop offset="0.5" stop-color="#FFD477"/><stop offset="1" stop-color="#E8A93A"/></linearGradient></defs>'
            '<g fill="none" stroke="url(#g4us)" stroke-linecap="round" stroke-linejoin="round"><path stroke-width="3.4" d="M63 9 C46 2 25 34 7 45 C2 48 2 48 9 45 C25 37 55 48 50 32 Q49 30 49 30"/><path stroke-width="5.4" d="M49 15 C44 24 29 39 23 57"/></g></svg>')

def LOGO(s=1):
    return (f'<span style="display:inline-flex;align-items:baseline;gap:1px">{four(round(24*s), ";margin-right:-2px")}'
            f'<span style="font-weight:800;font-size:{18*s}px;line-height:1;color:#fff">us</span>'
            f'<span aria-hidden="true" style="display:inline-block;width:{5*s}px;height:{5*s}px;background:{GOLD};transform:rotate(45deg);margin-left:{2*s}px"></span></span>')

GLASS = ''   # the main logo (glass blue + yellow 4U), set by render.py; the cursive 4us is only the sub-logo

def MAIN_LOGO(px=34):
    return f'<img src="{GLASS}" style="height:{px}px;display:block;filter:drop-shadow(0 3px 8px rgba(0,0,0,.6))">' if GLASS else LOGO(0.8)

def D(px):
    return f'<span aria-hidden="true" style="display:inline-block;width:{px}px;height:{px}px;background:{GOLD};transform:rotate(45deg);margin-left:{max(2,px//3)}px;vertical-align:{px//4}px"></span>'

def esc(t):
    return html.escape(t or "")

def net(w, h, seed, n=22):
    r = random.Random(seed); pts = [(r.random()*w, r.random()*h) for _ in range(n)]
    lines = []
    for a in pts:
        near = sorted(range(n), key=lambda j: (a[0]-pts[j][0])**2+(a[1]-pts[j][1])**2)[1:3]
        for j in near:
            lines.append(f'<line data-a="{pts.index(a)}" data-b="{j}" x1="{a[0]:.0f}" y1="{a[1]:.0f}" x2="{pts[j][0]:.0f}" y2="{pts[j][1]:.0f}" stroke="{ICE}" stroke-opacity="0.22" stroke-width="0.8"/>')
    dots = "".join(f'<circle data-i="{i}" cx="{x:.0f}" cy="{y:.0f}" r="{2.2 if i%5==0 else 1.4}" fill="{GOLD if i%5==0 else ICE}" fill-opacity="{0.9 if i%5==0 else 0.55}"/>' for i, (x, y) in enumerate(pts))
    return f'<svg id="net" aria-hidden="true" width="{w}" height="{h}" style="position:absolute;inset:0" viewBox="0 0 {w} {h}">{"".join(lines)}{dots}</svg>'

def frame(w, h, seed, inner, bg=None):
    bg = bg or f"radial-gradient(120% 70% at 20% 0%, rgba(103,77,24,0.45), rgba(8,15,30,0) 60%), {NAVY}"
    return (f'<div style="position:relative;width:{w}px;height:{h}px;overflow:hidden;background:{bg};font-family:{FONT};color:#fff">'
            f'{net(w, h, seed)}<div id="in" style="position:absolute;inset:0">{inner}</div></div>')

class Day:
    """What a look needs to know about the day."""
    def __init__(self, day, items, night):
        self.day, self.items, self.n, self.night = day, items, len(items), night
        self.name = day.strftime("%A")                        # Tuesday
        self.short = day.strftime("%a")                       # Tue
        self.date = f"{day.strftime('%b')} {day.day}"         # Dec 15
        self.when = "tonight" if night else "today"
        self.When = self.when.capitalize()
        self.count = f"{self.n} events {self.when}" if self.n > 1 else f"{self.When}'s pick"
        self.more = max(0, self.n - 5)

    def art(self, i):
        return self.items[i % self.n]["art"]

    def fly(self, i, w, h, extra="", label=True):
        it = self.items[i % self.n]
        t = f'<span style="font-weight:800;font-size:{max(7, w//11)}px;line-height:1.05;color:#fff;text-shadow:0 1px 3px rgba(0,0,0,.8)">{esc(short(it["title"], 28))}</span>' if label and w >= 90 and h >= 90 else ""
        return (f'<div class="in" style="position:relative;width:{w}px;height:{h}px;border-radius:8px;overflow:hidden;background:#17283D url(\'{it["art"]}\') center/cover;'
                f'box-shadow:0 6px 16px rgba(0,0,0,0.45);display:flex;align-items:flex-end;padding:6px;box-sizing:border-box;flex:none;{extra}">{t}</div>')

    def whole(self, i, x, y, w, h):
        """A flyer shown whole (never cropped), on a blurred copy of itself."""
        a = self.art(i)
        return (f'<div style="{pad}left:{x}px;top:{y}px;width:{w}px;height:{h}px;overflow:hidden;border-radius:10px">'
                f'<div style="{pad}inset:-20px;background:url(\'{a}\') center/cover;filter:blur(14px) brightness(.45)"></div>'
                f'<img src="{a}" style="position:relative;display:block;width:100%;height:100%;object-fit:contain"></div>')

def short(t, n):
    t = (t or "").strip()
    return t if len(t) <= n else t[: n - 1].rstrip(" -—·,") + "…"

def day_split(name):
    up = name.upper()
    return (up[:-3], "DAY") if up.endswith("DAY") else (up, "")

# ---------------- 16 covers (270x338) ----------------
W, H = 270, 338

def c_stack(d):
    a, b = day_split(d.name)
    fs = min(74, int(236 / (max(len(a), len(b)) * 0.62)))
    k = min(3, d.n)
    return f'''<div style="{pad}top:14px;left:16px">{LOGO()}</div>
<div style="{pad}top:52px;left:16px;font-weight:800;font-size:{fs}px;line-height:0.85;letter-spacing:-2px">{a}<br>{b}{D(12)}</div>
<div style="{pad}top:206px;left:18px;font-size:13px;font-weight:600;color:{ICE}">{d.date} · {d.count}</div>
<div style="{pad}bottom:-18px;left:16px;display:flex;gap:6px">{''.join(d.fly(i, 74, 92, f'transform:rotate({(-6,2,-3)[i]}deg)') for i in range(k))}</div>'''

def c_mosaic(d):
    k = 9 if d.n >= 9 else 6 if d.n >= 6 else 4
    cols = 3 if k != 4 else 2
    return f'''<div style="{pad}inset:10px;display:grid;grid-template-columns:repeat({cols},1fr);gap:5px">{''.join(d.fly(i, 80 if cols == 3 else 122, 102 if k == 9 else 155, label=False) for i in range(k))}</div>
<div class="in" style="{pad}top:50%;left:50%;transform:translate(-50%,-50%);background:{GOLD};color:{NAVY};border-radius:999px;padding:10px 16px;font-weight:800;font-size:15px;box-shadow:0 8px 22px rgba(0,0,0,0.5);white-space:nowrap">{d.name}'s Hidden Gems</div>'''

def rows(d, k=5):
    return [(it["time"], short(it["title"], 26)) for it in d.items[:k]]

def c_board(d):
    return f'''<div style="{pad}top:14px;left:16px;right:16px;display:flex;justify-content:space-between;align-items:center">{LOGO()}<span style="font-size:11px;color:{ICE};font-weight:600">{d.short.upper()} · {d.date.upper()}</span></div>
<div style="{pad}top:52px;left:16px;font-weight:800;font-size:30px">{d.When} in LA{D(8)}</div>
<div style="{pad}top:100px;left:12px;right:12px;display:flex;flex-direction:column;gap:6px">{''.join(f'<div class="in" style="display:flex;gap:8px;align-items:center;background:rgba(23,44,67,0.9);border:1px solid rgba(156,217,255,0.35);border-radius:8px;padding:8px 10px"><span style="font-family:monospace;font-weight:700;color:{GOLD};font-size:12px;width:52px;flex:none">{esc(t)}</span><span style="font-size:12px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{esc(e)}</span></div>' for t, e in rows(d))}</div>
{f'<div style="{pad}bottom:14px;left:16px;font-size:11px;color:{ICE}">+ {d.more} more inside · swipe</div>' if d.more else f'<div style="{pad}bottom:14px;left:16px;font-size:11px;color:{ICE}">swipe for the flyers</div>'}'''

def c_hero(d):
    head = f"{d.n} ways to pull up" if d.n > 1 else short(d.items[0]["title"], 40)
    return f'''<div style="{pad}top:18px;left:40px;transform:rotate(-4deg)">{d.fly(0, 190, 236, label=False)}</div>
<div class="in" style="{pad}bottom:16px;left:14px;right:14px;background:rgba(23,44,67,0.86);border:1px solid rgba(202,232,255,0.6);border-radius:14px;padding:12px 14px">
<div style="font-size:10px;letter-spacing:0.12em;color:{ICE};font-weight:600">{d.when.upper()} · {d.short.upper()} {d.date.upper()}</div>
<div style="font-weight:800;font-size:20px;line-height:1.1">{esc(head)}{D(7)}</div></div>
<div style="{pad}top:12px;right:14px">{LOGO(0.8)}</div>'''

def places(d):
    seen = []
    for it in d.items:
        c = (it.get("area") or "").strip()
        if c and c not in seen:
            seen.append(c)
    return seen

SPOTS = [(40, 120), (150, 90), (190, 170), (70, 200), (140, 262), (110, 50)]
def c_map(d):
    ps = places(d)[:6]
    return f'''<div style="{pad}top:14px;left:16px">{LOGO()}</div>
{''.join(f'<div class="in" style="{pad}left:{x}px;top:{y}px;display:flex;align-items:center;gap:5px"><span style="width:10px;height:10px;background:{GOLD};transform:rotate(45deg);box-shadow:0 0 12px {GOLD}"></span><span style="font-size:11px;font-weight:700">{esc(n)}</span></div>' for n, (x, y) in zip(ps, SPOTS))}
<div style="{pad}bottom:14px;left:16px;right:16px;font-weight:800;font-size:22px;line-height:1.05">{d.name} across LA{D(7)}</div>'''

def c_week(d):
    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    return f'''<div style="{pad}top:14px;left:16px">{LOGO()}</div>
<div style="{pad}top:14px;right:14px;display:flex;flex-direction:column;gap:5px">{''.join(f'<div class="in" style="width:46px;padding:6px 0;text-align:center;border-radius:10px;font-weight:800;font-size:12px;{"background:"+GOLD+";color:"+NAVY if x == d.short else "background:rgba(23,44,67,0.85);border:1px solid rgba(156,217,255,0.35)"}">{x}</div>' for x in days)}</div>
<div style="{pad}bottom:18px;left:16px;width:180px"><div style="font-size:12px;color:{ICE};font-weight:600">{d.date} · {d.count}</div><div style="font-weight:800;font-size:40px;line-height:0.95">{"Today's gem spots" if d.n > 1 else d.When + "'s pick"}{D(9)}</div></div>'''

def c_ticket(d):
    a = f"{d.name.upper()}<br>GEMS" if d.n > 1 else f"{d.name.upper()}<br>PICK"
    sub = f"{d.date.upper()} · {d.n} EVENTS · LA" if d.n > 1 else f"{d.date.upper()} · {esc(d.items[0]['time'])} · LA"
    return f'''<div class="in" style="{pad}top:60px;left:22px;right:22px;height:200px;background:linear-gradient(150deg,#FFE9B0,#F6C863 40%,#DE9E36);border-radius:14px;color:{NAVY};padding:16px;box-sizing:border-box;box-shadow:0 12px 30px rgba(0,0,0,0.5)">
<div style="font-size:10px;letter-spacing:0.16em;font-weight:700">ADMIT · YOU</div>
<div style="font-weight:800;font-size:34px;line-height:0.95;margin-top:8px">{a}</div>
<div style="position:absolute;left:16px;right:16px;bottom:44px;border-top:2px dashed rgba(8,15,30,0.4)"></div>
<div style="position:absolute;left:16px;bottom:14px;font-weight:700;font-size:12px">{sub}</div></div>
<div style="{pad}top:16px;left:16px">{LOGO()}</div>'''

def c_polaroid(d):
    spots = [(18, 40, -8, d.when), (130, 70, 7, "pull up"), (70, 128, -2, "lock in")][: min(3, d.n)]
    return f'''{''.join(f'<div class="in" style="{pad}left:{x}px;top:{y}px;transform:rotate({r}deg);background:#F4F1EA;padding:6px 6px 22px;border-radius:3px;box-shadow:0 10px 22px rgba(0,0,0,0.55)">{d.fly(i, 110, 120, label=False)}<div style="font-family:P,cursive;color:{NAVY};font-size:11px;margin-top:4px">{c}</div></div>' for i, (x, y, r, c) in enumerate(spots))}
<div style="{pad}top:12px;right:14px">{LOGO(0.8)}</div>
<div style="{pad}bottom:12px;left:16px;font-weight:800;font-size:18px">{d.short} · {d.date}{D(6)}</div>'''

def c_number(d):
    fs = 200 if d.n < 10 else 170
    return f'''<div style="{pad}top:14px;left:16px">{LOGO()}</div>
<div class="in" style="{pad}top:40px;left:10px;font-weight:800;font-size:{fs}px;line-height:1;color:{GOLD};letter-spacing:-8px">{d.n}</div>
<div style="{pad}top:236px;left:18px;font-weight:800;font-size:22px;line-height:1.05">events {d.when}<br>in Black LA{D(7)}</div>
<div style="{pad}bottom:14px;left:18px;font-size:11px;color:{ICE};font-weight:600">{d.name.upper()} · {d.date.upper()}</div>'''

def c_pillars(d):
    pill = ["Nightlife", "Wellness", "Food", "Culture", "Community"]
    return f'''<div class="in" style="{pad}top:150px;left:120px;width:30px;height:30px;background:{GOLD};transform:rotate(45deg);box-shadow:0 0 30px {GOLD}"></div>
{''.join(f'<div class="in" style="{pad}left:{x}px;top:{y}px;padding:6px 11px;border-radius:999px;background:rgba(23,44,67,0.9);border:1px solid rgba(202,232,255,0.6);font-size:11px;font-weight:700">{p}</div>' for p, x, y in zip(pill, [24, 160, 180, 22, 96], [96, 90, 220, 224, 262]))}
<div style="{pad}top:14px;left:16px">{LOGO()}</div>
<div style="{pad}top:44px;left:16px;font-weight:800;font-size:24px">{d.name}, every lane{D(7)}</div>
<div style="{pad}bottom:14px;left:16px;font-size:11px;color:{ICE};font-weight:600">{d.date} · {d.count}</div>'''

def c_split(d):
    return f'''<div style="{pad}left:0;top:0;bottom:0;width:128px">{d.fly(0, 128, 338, 'border-radius:0', label=False)}</div>
<div style="{pad}left:140px;top:16px;right:12px;display:flex;flex-direction:column;gap:9px">{LOGO(0.8)}<div style="font-weight:800;font-size:24px;line-height:0.95">{d.short}<br>{d.date}{D(7)}</div>
{''.join(f'<div class="in" style="font-size:11px;line-height:1.25;border-left:2px solid {GOLD};padding-left:6px"><b>{esc(short(it["title"], 34))}</b></div>' for it in d.items[:5])}
{f'<div style="font-size:10px;color:{ICE}">+{d.more} more · swipe</div>' if d.more else ''}</div>'''

def c_mag(d):
    if d.n == 1:
        line = short(d.items[0]["title"], 44)
    else:
        line = f"{d.name}'s hidden gems"
    sub = f"{d.n} events {d.when}" if d.n > 1 else f"{d.items[0]['time']} · {short(d.items[0]['venue'], 30)}"
    return f'''<div style="{pad}inset:0;background:linear-gradient(180deg,rgba(8,15,30,0.85),rgba(8,15,30,0) 26%,rgba(8,15,30,0) 45%,rgba(8,15,30,0.94)),url('{d.art(0)}') center/cover"></div>
<div style="{pad}top:10px;left:14px;right:14px;display:flex;justify-content:space-between;align-items:baseline"><span style="font-weight:800;font-size:34px;letter-spacing:-1px;text-shadow:0 2px 8px rgba(0,0,0,.6)">GEM SPOTS</span><span style="font-size:10px;font-weight:700">NO. {d.day.timetuple().tm_yday}</span></div>
<div style="{pad}top:52px;left:16px">{LOGO(0.8)}</div>
<div class="in" style="{pad}bottom:16px;left:16px;right:16px;display:flex;flex-direction:column;gap:5px">
<div style="font-size:10px;font-weight:700;color:{GOLD};letter-spacing:0.12em">{d.name.upper()} · {d.date.upper()}</div>
<div style="font-weight:800;font-size:20px;line-height:1.05">{esc(line)}{D(6)}</div>
<div style="font-size:11px;color:#E6EEF6">{esc(sub)}</div></div>'''

def c_phone(d):
    k = min(3, d.n)
    return f'''<div class="in" style="{pad}top:22px;left:66px;width:138px;height:290px;border-radius:24px;background:#0B1628;border:3px solid #2C4B6B;box-shadow:0 18px 40px rgba(0,0,0,0.6);transform:rotate(-6deg);overflow:hidden">
<div style="padding:10px 8px 0;font-size:9px;font-weight:700;color:{GOLD}">{d.short} {d.day.day}</div>
<div style="padding:4px 8px;display:flex;flex-direction:column;gap:6px">{''.join(d.fly(i, 120, 74 if k > 1 else 220, label=False) for i in range(k))}</div></div>
<div style="{pad}top:14px;left:14px">{LOGO(0.8)}</div>
<div style="{pad}bottom:14px;left:14px;font-weight:800;font-size:18px">Open {d.when}{D(6)}</div>'''

def c_marquee(d):
    bulbs = "".join(f'<span style="position:absolute;left:{x}px;top:{y}px;width:6px;height:6px;border-radius:50%;background:{GOLD};box-shadow:0 0 8px {GOLD}"></span>' for x, y in [(i*13+10, 92) for i in range(20)] + [(i*13+10, 216) for i in range(20)])
    foot = f"{d.n} events · swipe" if d.n > 1 else short(d.items[0]["title"], 34)
    return f'''<div class="in">{bulbs}</div>
<div class="in" style="{pad}top:108px;left:0;right:0;text-align:center;font-weight:800;font-size:{46 if d.night else 54}px;letter-spacing:1px;color:#FFF3D6;text-shadow:0 0 18px {GOLD}">{d.when.upper()}</div>
<div style="{pad}top:176px;left:0;right:0;text-align:center;font-size:12px;font-weight:700;letter-spacing:0.2em;color:{ICE}">{d.name.upper()} · {d.date.upper()} · LA</div>
<div style="{pad}top:16px;left:0;right:0;text-align:center">{LOGO()}</div>
<div style="{pad}bottom:16px;left:12px;right:12px;text-align:center;font-size:13px;font-weight:700">{esc(foot)}{D(5)}</div>'''

def c_cursive(d):
    return f'''<div class="in" style="{pad}top:90px;left:0;right:0;text-align:center;font-family:P,cursive;font-size:{58 if len(d.name) < 9 else 50}px;color:{GOLD};line-height:1.1">{d.name}</div>
<div style="{pad}top:170px;left:0;right:0;text-align:center;font-weight:800;font-size:18px">in Black LA{D(6)}</div>
<div style="{pad}top:200px;left:0;right:0;text-align:center;font-size:11px;color:{ICE};font-weight:600">{d.date.upper()} · {d.count.upper()}</div>
<div style="{pad}bottom:16px;left:0;right:0;display:flex;justify-content:center">{LOGO()}</div>'''

def c_strips(d):
    return f'''<div style="{pad}left:-40px;right:-40px;top:40px;display:flex;flex-direction:column;gap:8px;transform:rotate(-12deg)">{''.join('<div class="in" style="display:flex;gap:8px">' + ''.join(d.fly(i+k*2, 70, 70, label=False) for i in range(5)) + '</div>' for k in range(3))}</div>
<div style="{pad}bottom:0;left:0;right:0;height:120px;background:linear-gradient(180deg,rgba(8,15,30,0),{NAVY} 55%)"></div>
<div style="{pad}bottom:16px;left:16px"><div style="font-weight:800;font-size:30px;line-height:0.95">{d.name}<br>gems{D(8)}</div></div>
<div style="{pad}bottom:20px;right:16px">{LOGO(0.8)}</div>'''

# (name, function, fewest events it needs, needs places)
COVERS = [("Big day stack", c_stack, 2), ("Flyer mosaic", c_mosaic, 4), ("Departure board", c_board, 2),
          ("Hero flyer + glass card", c_hero, 1), ("Living network map", c_map, 3), ("Week strip", c_week, 1),
          ("Ticket stub", c_ticket, 1), ("Polaroid stack", c_polaroid, 2), ("Big number", c_number, 2),
          ("Five pillars", c_pillars, 4), ("Split screen", c_split, 2), ("Magazine cover", c_mag, 1),
          ("Phone screen", c_phone, 1), ("Marquee lights", c_marquee, 1), ("Cursive day", c_cursive, 1),
          ("Diagonal strips", c_strips, 5)]
# Radha 12/15: always the bigger event card. Only looks where the flyers themselves are big stay in rotation
# (the text-only and tiny-thumbnail looks are kept in the code but not used).
BIG_COVERS = ("Hero flyer + glass card", "Magazine cover", "Split screen", "Polaroid stack", "Phone screen", "Flyer mosaic")
COVERS = [c for c in COVERS if c[0] in BIG_COVERS]
COVER_BG = {"Cursive day": f"radial-gradient(80% 60% at 50% 40%, rgba(255,198,90,0.18), rgba(8,15,30,0) 70%), {NAVY}"}

def fits(name, need, d):
    if d.n < need:
        return False
    if name in ("Living network map", "Map pins"):
        return len(places(d)) >= 3
    if name == "Neighborhood spotlight":
        return spotlight(d) is not None
    if name == "Three ways in":
        return len({it["way"] for it in d.items}) >= 2
    return True

def pick(looks, d, offset=0):
    """The day's look: rotates by date, skipping looks this day can't fill."""
    start = (d.day.toordinal() + offset) % len(looks)
    for k in range(len(looks)):
        name, fn, need = looks[(start + k) % len(looks)]
        if fits(name, need, d):
            return name, fn
    return looks[0][0], looks[0][1]

def cover(d):
    name, fn = pick(COVERS, d)
    return name, frame(W, H, d.day.toordinal(), fn(d), COVER_BG.get(name))

# ---------------- 10 Story templates (216x384) ----------------
SW, SH = 216, 384

def s_top3(d):
    return f'''<div style="{pad}top:14px;left:14px">{LOGO(0.8)}</div><div style="{pad}top:48px;left:14px;font-weight:800;font-size:22px;line-height:1;white-space:nowrap">{d.When}'s top 3{D(7)}</div>
{''.join(f'<div class="in" style="{pad}left:10px;right:10px;top:{84+i*98}px;display:flex;gap:7px;align-items:center"><span style="font-weight:800;font-size:30px;color:{GOLD};width:20px;flex:none">{3-i}</span>{d.fly(i, 84, 92, label=False)}<span style="font-size:11px;font-weight:700;line-height:1.2">{esc(short(d.items[i]["title"], 40))}<br><span style="color:{ICE};font-weight:600">{esc(d.items[i]["time"])}</span></span></div>' for i in range(3))}'''

def s_stack(d):
    k = min(3, d.n)
    return f'''{''.join(f'<div style="{pad}left:{28+i*6}px;top:{70+i*10}px;transform:rotate({(-6,3,-1)[i]}deg)">{d.fly(k-1-i, 150, 200, label=False)}</div>' for i in range(k))}
<div style="{pad}top:14px;left:14px">{LOGO(0.8)}</div>
<div class="in" style="{pad}bottom:30px;left:14px;right:14px;font-weight:800;font-size:20px">{"Tap through " + d.when if d.n > 1 else d.When + "'s pick"}{D(6)}<div style="font-size:11px;color:{ICE};font-weight:600;margin-top:4px">{d.name} · {d.date}</div></div>'''

def s_pins(d):
    ps = places(d)[:6]
    return f'''{''.join(f'<div class="in" style="{pad}left:{x*0.8:.0f}px;top:{y*1.05:.0f}px;display:flex;align-items:center;gap:4px"><span style="width:9px;height:9px;background:{GOLD};transform:rotate(45deg);box-shadow:0 0 10px {GOLD}"></span><span style="font-size:10px;font-weight:700">{esc(n)}</span></div>' for n, (x, y) in zip(ps, SPOTS))}
<div style="{pad}top:14px;left:14px">{LOGO(0.8)}</div><div style="{pad}bottom:24px;left:14px;font-weight:800;font-size:20px">Where it's moving{D(6)}</div>'''

def s_timeline(d):
    rs = rows(d, 5)
    return f'''<div style="{pad}top:14px;left:14px">{LOGO(0.8)}</div><div style="{pad}top:44px;left:14px;font-weight:800;font-size:18px">{d.When}, hour by hour{D(6)}</div>
<div style="{pad}left:30px;top:92px;bottom:30px;width:2px;background:{GOLD}"></div>
{''.join(f'<div class="in" style="{pad}left:24px;right:10px;top:{100+i*52}px;display:flex;align-items:center;gap:10px"><span style="width:14px;height:14px;background:{GOLD};transform:rotate(45deg);flex:none"></span><span style="font-size:11px;line-height:1.25"><b style="color:{GOLD}">{esc(t)}</b> {esc(e)}</span></div>' for i, (t, e) in enumerate(rs))}'''

def s_poll(d):
    return f'''<div style="{pad}top:14px;left:14px">{LOGO(0.8)}</div>
<div class="in" style="{pad}top:110px;left:18px;right:18px;background:#fff;color:{NAVY};border-radius:16px;padding:14px;box-shadow:0 10px 26px rgba(0,0,0,0.5)"><div style="font-weight:800;font-size:16px;text-align:center">Where you pulling up {d.when}?</div>
{''.join(f'<div style="margin-top:8px;border:1px solid #D7DEE8;border-radius:10px;padding:8px;font-size:12px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{esc(short(it["title"], 30))}</div>' for it in d.items[:3])}</div>
<div style="{pad}bottom:22px;left:14px;font-size:11px;color:{ICE}">All {d.n} on 4Us · link in bio</div>'''

def spotlight(d):
    from collections import Counter
    c = Counter((it.get("area") or "").strip() for it in d.items if (it.get("area") or "").strip())
    top = c.most_common(1)
    return top[0] if top and top[0][1] >= 2 else None

def s_hood(d):
    area, k = spotlight(d)
    evs = [i for i, it in enumerate(d.items) if (it.get("area") or "").strip() == area][:3]
    words = area.upper().split()
    return f'''<div style="{pad}top:14px;left:14px">{LOGO(0.8)}</div>
<div class="in" style="{pad}top:60px;left:12px;right:12px;font-weight:800;font-size:{44 if max(len(w) for w in words) < 9 else 32}px;line-height:0.9;letter-spacing:-1px">{"<br>".join(esc(w) for w in words[:2])}{D(9)}</div>
<div style="{pad}top:168px;left:12px;font-size:11px;color:{ICE};font-weight:700">{k} EVENTS {d.when.upper()}</div>
<div style="{pad}top:192px;left:12px;right:12px;display:flex;flex-direction:column;gap:6px">{''.join(d.fly(i, 192, 52) for i in evs)}</div>'''

def s_ways(d):
    lanes = [w for w in ("Pull up", "RSVP", "Get tickets") if any(it["way"] == w for it in d.items)]
    wid = 192 // len(lanes) - 6
    def lane(i, w):
        idx = [j for j, it in enumerate(d.items) if it["way"] == w][:3]
        return (f'<div class="in" style="{pad}left:{12+i*(wid+6)}px;top:96px;width:{wid}px;bottom:30px;border-radius:12px;background:rgba(23,44,67,0.85);border:1px solid rgba(202,232,255,0.5);display:flex;flex-direction:column;align-items:center;gap:6px;padding-top:10px">'
                f'<span style="font-weight:800;font-size:11px;color:{GOLD}">{"Tickets" if w == "Get tickets" else w}</span>{"".join(d.fly(j, wid - 10, 70, label=False) for j in idx)}</div>')
    return f'''<div style="{pad}top:14px;left:14px">{LOGO(0.8)}</div><div style="{pad}top:44px;left:14px;font-weight:800;font-size:22px">Pick your way in{D(6)}</div>
{''.join(lane(i, w) for i, w in enumerate(lanes))}'''

def s_doors(d):
    it = d.items[0]
    return f'''<div style="{pad}top:14px;left:14px">{LOGO(0.8)}</div>
<div style="{pad}top:52px;left:0;right:0;text-align:center;font-size:10px;font-weight:700;color:{ICE};letter-spacing:0.16em">{d.when.upper()} · DOORS AT</div>
<div class="in" style="{pad}top:66px;left:0;right:0;text-align:center;font-family:monospace;font-weight:800;font-size:40px;color:{GOLD}">{esc(it["time"])}</div>
<div class="in">{d.whole(0, 18, 146, 180, 196)}</div>
<div style="{pad}bottom:10px;left:10px;right:10px;text-align:center;font-weight:800;font-size:13px;line-height:1.15;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden">{esc(short(it["title"], 44))}{D(5)}</div>'''

def s_grid(d):
    k = 4
    return f'''<div style="{pad}top:14px;left:14px">{LOGO(0.8)}</div><div style="{pad}top:44px;left:14px;font-weight:800;font-size:19px;white-space:nowrap">{d.When}'s lineup{D(6)}</div>
<div style="{pad}top:70px;left:8px;right:8px;display:grid;grid-template-columns:1fr 1fr;gap:6px">{''.join(f'<div class="in" style="position:relative">{d.fly(i, 97, 140, label=False)}<span style="position:absolute;top:6px;left:6px;background:{GOLD};color:{NAVY};border-radius:6px;padding:2px 6px;font-size:10px;font-weight:800">{esc(d.items[i]["time"])}</span></div>' for i in range(k))}</div>
{f'<div style="{pad}bottom:20px;left:14px;font-size:11px;color:{ICE}">+{d.n - 4} more on 4Us</div>' if d.n > 4 else ''}'''

# The day's opening Story rotates through these (the flyer + caption look is used for every event Story).
# Radha 12/15: flyer cards should be the biggest thing in Stories, so the text-led Timeline and Poll looks are left out.
STORIES = [("Top 3 countdown", s_top3, 3), ("Swipe stack", s_stack, 1), ("Map pins", s_pins, 3),
           ("Neighborhood spotlight", s_hood, 2), ("Three ways in", s_ways, 3),
           ("Doors countdown", s_doors, 1), ("Weekend preview grid", s_grid, 4)]

BIG_STORIES = ("Top 3 countdown", "Swipe stack", "Doors countdown", "Weekend preview grid")
STORIES = [x for x in STORIES if x[0] in BIG_STORIES]

def story_opener(d):
    name, fn = pick(STORIES, d, offset=3)
    return name, frame(SW, SH, d.day.toordinal() + 50, fn(d))

def story_event(d, i):
    """Event Story: the flyer card is the hero (about three quarters of the screen); a slim glass strip under it."""
    it = d.items[i]
    tag = f'<span style="color:{GOLD};font-weight:800"> · {esc(it["handle"])}</span>' if it.get("handle") else ""
    inner = f'''<div style="{pad}top:10px;left:10px">{LOGO(0.7)}</div>
<div style="{pad}top:13px;right:10px;font-size:8px;font-weight:800;letter-spacing:.14em;color:{ICE}">{d.when.upper()} · {d.short.upper()} {d.date.upper()}</div>
<div class="in" style="{pad}left:6px;top:32px;width:204px;height:272px;border-radius:12px;box-shadow:0 10px 26px rgba(0,0,0,.55),0 0 0 1px rgba(202,232,255,.45)">{d.whole(i, 0, 0, 204, 272)}</div>
<div class="in" style="{pad}left:6px;right:6px;bottom:8px;height:66px;background:rgba(23,44,67,0.88);border:1px solid rgba(202,232,255,0.55);border-radius:12px;padding:7px 9px;display:flex;align-items:center;gap:8px">
<div style="flex:1;min-width:0"><div style="font-weight:800;font-size:11.5px;line-height:1.12;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden">{esc(it["title"])}</div>
<div style="font-size:8.5px;color:{ICE};font-weight:700;margin-top:3px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{esc(it["time"])} · {esc(it["venue"])}{tag}</div></div>
<div style="flex:none;background:linear-gradient(180deg,#FFE7A8,#FFD477 55%,#E8A93A);color:#2A1A04;border-radius:999px;padding:5px 9px;font-size:9px;font-weight:800">{esc(it["way"])}</div></div>'''
    return frame(SW, SH, d.day.toordinal() + 100 + i, inner, NAVY)


# ---------------- Moving collage (Radha 12/16): the first slide / first Story is ALWAYS a video montage of that
# day's flyers only (repeats allowed). The motion style and the gem headline change every day; never "roll call". ----------------
GEM_HEADS = ["{name}'s Hidden Gems", 'Gem Spots · {name}', '{name} Gems', 'Where the Gems Are', "Today's Gems", '{name} Spotlight', 'Gems of the Day', 'The Gem List', "{name}'s Gem Drop", 'Hidden Gems · LA', 'Today in the Spotlight', 'Polished for {name}', 'Fresh Gems', "{name}'s Shine List", 'Gems Near You', 'The Daily Gem', '{name} Picks', 'Gems Worth the Drive', "Today's Spotlight", 'Gem Season', 'Shine Tonight', "{name}'s Treasure Map", 'The Gem Report', 'Pull Up, Gems Inside', "{name}'s Brightest", 'Spotlight · {name}', 'Gem Hunt · {name}', 'Rare Finds', "LA's Hidden Gems", '{name} Sparkle', 'Gems on the Map', "Today's Rare Finds", 'The Culture Gems', "{name}'s Gem Set", 'Mined for You', 'Certified Gems', 'Gems & Good Vibes', '{name} Night Gems', 'Hand-Picked Gems', 'The Gem Edit', "{name}'s Spotlight Set", 'Diamonds Out Tonight', 'Gems of the City', "Today's Gem Spots", 'Glow List · {name}', "{name}'s Hidden Picks", 'Gems, Not Basics', 'The Shine Sheet', 'Our Gem Picks', '{name} Gem Run', 'Gems Are Out', "Today's Treasures", 'The {name} Edit', 'Gems for the Culture', 'Spotlight Finds', "{name}'s Crown Jewels", 'Gem Night · {name}', 'Under the Spotlight', 'The Gem Lineup', "Gems You'll Love"]   # Radha 12/16: ~60 gem/spotlight lines, one per day, recycle every ~2 months
COLLAGE_STYLES = ["columns", "quickcuts", "ring", "rows", "polaroids", "filmstrip", "spotlight", "tilted", "phone", "split", "pulse", "cascade"]

def collage(d, w, h, head_px, seed=0):
    """Radha 12/16: the day's first slide/Story is ALWAYS a moving montage of that day's flyers only (repeats are fine).
    12 very different templates rotate by date, so the grid never looks the same two days running."""
    k = d.day.toordinal() + seed * 5
    style = COLLAGE_STYLES[k % len(COLLAGE_STYLES)]
    head = GEM_HEADS[(d.day.toordinal() + seed * 7) % len(GEM_HEADS)].format(name=d.name)
    gap = 5
    A = lambda i: d.art(i % d.n)
    def tile(i, tw, th, extra="", cls="ctile"):
        return (f'<div class="{cls}" style="width:{tw:.1f}px;height:{th:.1f}px;flex:none;border-radius:9px;overflow:hidden;'
                f'background:#17283D url(\'{A(i)}\') center/cover;box-shadow:0 6px 16px rgba(0,0,0,.45);{extra}"></div>')
    title_pos = "center"      # where the gem headline sits: center | top | bottom
    js = ""
    if style in ("columns", "tilted", "cascade"):
        cols = {"columns": 3, "tilted": 4, "cascade": 2}[style]
        ww = w * (1.45 if style == "tilted" else 1)
        tw = (ww - gap * (cols + 1)) / cols; th = tw * 1.25
        per = max(3, int(h * 1.4 // (th + gap)) + 2)
        lanes = "".join(
            f'<div class="clane" data-axis="y" data-dir="{(1 if c % 2 else -1) if style != "cascade" else 1}" data-speed="{14 if style != "cascade" else 9 + c * 5}" data-loop="{per * (th + gap):.1f}" '
            f'style="{pad}left:{gap + c * (tw + gap):.1f}px;top:{-(th / 2 if c % 2 else 0):.1f}px;display:flex;flex-direction:column;gap:{gap}px">'
            f'{"".join(tile(c * 2 + j, tw, th) for j in range(per * 2))}</div>' for c in range(cols))
        wall = (f'<div style="{pad}left:{(w - ww) / 2:.1f}px;top:{-h * .2:.1f}px;width:{ww:.1f}px;height:{h * 1.4:.1f}px;'
                f'{"transform:rotate(-9deg);" if style == "tilted" else ""}">{lanes}</div>')
        if style == "cascade": title_pos = "bottom"
    elif style == "rows":
        rows = 3 if h < w * 1.4 else 5
        th = (h - gap * (rows + 1)) / rows; tw = th * .8
        per = max(3, int(w // (tw + gap)) + 2)
        wall = "".join(
            f'<div class="clane" data-axis="x" data-dir="{1 if r % 2 else -1}" data-speed="14" data-loop="{per * (tw + gap):.1f}" '
            f'style="{pad}top:{gap + r * (th + gap):.1f}px;left:{-(tw / 2 if r % 2 else 0):.1f}px;display:flex;gap:{gap}px">'
            f'{"".join(tile(r * 2 + j, tw, th) for j in range(per * 2))}</div>' for r in range(rows))
    elif style == "filmstrip":
        th = h * .42; tw = th * .8
        per = max(3, int(w // (tw + 8)) + 2)
        holes = "".join(f'<div style="width:7px;height:5px;border-radius:1px;background:rgba(255,255,255,.75);flex:none"></div>' for _ in range(60))
        wall = (f'<div style="{pad}left:0;right:0;top:{(h - th) / 2 - 16:.1f}px;height:{th + 32:.1f}px;background:#05080f;box-shadow:0 0 30px rgba(0,0,0,.7);overflow:hidden">'
                f'<div class="clane" data-axis="x" data-dir="-1" data-speed="22" data-loop="{60 * 12:.0f}" style="{pad}top:5px;left:0;display:flex;gap:5px">{holes}</div>'
                f'<div class="clane" data-axis="x" data-dir="-1" data-speed="22" data-loop="{60 * 12:.0f}" style="{pad}bottom:5px;left:0;display:flex;gap:5px">{holes}</div>'
                f'<div class="clane" data-axis="x" data-dir="-1" data-speed="22" data-loop="{per * (tw + 8):.1f}" style="{pad}top:16px;left:0;display:flex;gap:8px">'
                f'{"".join(tile(j, tw, th, "border-radius:3px") for j in range(per * 2))}</div></div>'
                f'<div style="{pad}inset:0;background:url(\'{A(0)}\') center/cover;filter:blur(18px) brightness(.35);z-index:-1"></div>')
        title_pos = "top"
    elif style == "quickcuts":
        n = max(d.n, 4)
        layers = "".join(f'<div class="ccut" style="{pad}inset:0;opacity:{1 if i == 0 else 0}">'
                         f'<div style="{pad}inset:-20px;background:url(\'{A(i)}\') center/cover;filter:blur(16px) brightness(.4)"></div>'
                         f'<div class="ckb" style="{pad}left:12%;right:12%;top:13%;bottom:22%;background:url(\'{A(i)}\') center/contain no-repeat"></div></div>' for i in range(n))
        strip = "".join(tile(i, w / 6.6, w / 6.6 * 1.25, "border-radius:6px") for i in range(min(d.n, 6)))
        wall = layers + f'<div style="{pad}left:0;right:0;bottom:8px;display:flex;justify-content:center;gap:4px">{strip}</div>'
        js = 'var C=document.querySelectorAll(".ccut");var i=Math.floor(t/0.7)%C.length;C.forEach(function(e,j){e.style.opacity=j===i?1:0;var kb=e.querySelector(".ckb");if(kb)kb.style.transform="scale("+(1+((t%0.7)/0.7)*.06).toFixed(3)+")";});'
        title_pos = "top"
    elif style == "ring":
        n = min(max(d.n, 6), 10); tw = w * .26; th = tw * 1.25
        cards = "".join(f'<div class="cring" data-i="{i}" data-n="{n}" style="{pad}left:{(w - tw) / 2:.1f}px;top:{(h - th) / 2:.1f}px">{tile(i, tw, th)}</div>' for i in range(n))
        wall = f'<div style="{pad}inset:0;perspective:600px"><div style="{pad}inset:0;transform-style:preserve-3d">{cards}</div></div>'
        js = ('document.querySelectorAll(".cring").forEach(function(e){var i=+e.dataset.i,n=+e.dataset.n,a=(i/n)*Math.PI*2+t*0.55;'
              f'var x=Math.sin(a)*{w * .36:.1f},z=Math.cos(a)*{w * .3:.1f},y=Math.cos(a)*{h * .06:.1f};'
              'e.style.transform="translate3d("+x.toFixed(1)+"px,"+y.toFixed(1)+"px,"+z.toFixed(1)+"px) rotateY("+(a*57.3).toFixed(1)+"deg)";e.style.zIndex=Math.round(z+500);e.style.opacity=(0.45+0.55*(z+'
              f'{w * .3:.1f})/{w * .6:.1f}).toFixed(2);}});')
        title_pos = "bottom"
    elif style == "polaroids":
        import random as _r
        R = _r.Random(k); n = min(max(d.n, 6), 9); tw = w * .34; th = tw * 1.2
        cards = "".join(
            f'<div class="cpol" data-r="{R.uniform(-14, 14):.1f}" data-p="{i * .9:.1f}" style="{pad}left:{R.uniform(0, w - tw - 8):.1f}px;top:{R.uniform(0, h - th - 18):.1f}px;'
            f'background:#fff;padding:5px 5px 16px;border-radius:3px;box-shadow:0 10px 22px rgba(0,0,0,.55)">{tile(i, tw - 10, th - 21, "border-radius:1px;box-shadow:none")}</div>' for i in range(n))
        wall = cards
        js = 'document.querySelectorAll(".cpol").forEach(function(e,i){var r=+e.dataset.r,p=+e.dataset.p;e.style.transform="rotate("+(r+Math.sin(t*1.1+p)*3).toFixed(2)+"deg) translateY("+(Math.cos(t*0.9+p)*4).toFixed(1)+"px)";});'
    elif style == "spotlight":
        cols = 3; rows = 3 if h < w * 1.4 else 5
        tw = (w - gap * (cols + 1)) / cols; th = (h - gap * (rows + 1)) / rows
        wall = (f'<div style="{pad}inset:{gap}px;display:grid;grid-template-columns:repeat({cols},1fr);gap:{gap}px">'
                f'{"".join(tile(i, tw, th, "filter:brightness(.45) saturate(.6);transition:none", "cspot") for i in range(cols * rows))}</div>')
        js = ('var S=document.querySelectorAll(".cspot");var i=Math.floor(t/0.6)%S.length;S.forEach(function(e,j){var on=j===i;'
              'e.style.filter=on?"none":"brightness(.45) saturate(.6)";e.style.transform=on?"scale(1.12)":"none";e.style.zIndex=on?3:1;e.style.boxShadow=on?"0 0 0 2px #FFC65A,0 14px 30px rgba(0,0,0,.7)":"none";});')
        title_pos = "bottom"
    elif style == "phone":
        pw = w * .58; ph = pw * 2.05
        if ph > h * .9: ph = h * .9; pw = ph / 2.05
        tw = pw - 16; th = tw * 1.25
        cards = "".join(tile(i, tw, th, "border-radius:10px") for i in range(max(d.n, 4) * 2))
        sl = "".join(tile(i + 1, w * .2, w * .25, "opacity:.55") for i in range(2))
        sr = "".join(tile(i + 3, w * .2, w * .25, "opacity:.55") for i in range(2))
        wall = (f'<div style="{pad}left:6px;top:0;bottom:0;display:flex;flex-direction:column;justify-content:space-around">{sl}</div>'
                f'<div style="{pad}right:6px;top:0;bottom:0;display:flex;flex-direction:column;justify-content:space-around">{sr}</div>'
                f'<div style="{pad}left:{(w - pw) / 2:.1f}px;top:{(h - ph) / 2:.1f}px;width:{pw:.1f}px;height:{ph:.1f}px;border-radius:24px;background:#05080f;border:3px solid #2a3a52;overflow:hidden;box-shadow:0 18px 40px rgba(0,0,0,.7)">'
                f'<div style="{pad}left:50%;top:6px;width:34%;height:9px;transform:translateX(-50%);background:#000;border-radius:9px;z-index:3"></div>'
                f'<div class="clane" data-axis="y" data-dir="-1" data-speed="16" data-loop="{max(d.n, 4) * (th + 8):.1f}" style="{pad}left:8px;top:22px;display:flex;flex-direction:column;gap:8px">{cards}</div></div>')
        title_pos = "top"
    elif style == "split":
        n = max(d.n, 2)
        L = "".join(f'<div class="csl" style="{pad}inset:0;opacity:{1 if i == 0 else 0};background:url(\'{A(i * 2)}\') center/cover"></div>' for i in range(n))
        Rr = "".join(f'<div class="csr" style="{pad}inset:0;opacity:{1 if i == 0 else 0};background:url(\'{A(i * 2 + 1)}\') center/cover"></div>' for i in range(n))
        wall = (f'<div style="{pad}left:0;top:0;bottom:0;width:{w / 2 - 2:.1f}px;overflow:hidden">{L}</div>'
                f'<div style="{pad}right:0;top:0;bottom:0;width:{w / 2 - 2:.1f}px;overflow:hidden">{Rr}</div>'
                f'<div style="{pad}left:{w / 2 - 2:.1f}px;top:0;bottom:0;width:4px;background:{GOLD}"></div>')
        js = ('var a=document.querySelectorAll(".csl"),b=document.querySelectorAll(".csr");var i=Math.floor(t/0.9)%a.length,j=Math.floor((t+0.45)/0.9)%b.length;'
              'a.forEach(function(e,q){e.style.opacity=q===i?1:0;e.style.transform="scale("+(1.04+0.04*Math.sin(t))+")";});b.forEach(function(e,q){e.style.opacity=q===j?1:0;});')
    else:  # pulse: a still grid where every flyer breathes in turn
        cols = 3; rows = 3 if h < w * 1.4 else 5
        tw = (w - gap * (cols + 1)) / cols; th = (h - gap * (rows + 1)) / rows
        wall = (f'<div style="{pad}inset:{gap}px;display:grid;grid-template-columns:repeat({cols},1fr);gap:{gap}px">'
                f'{"".join(tile(i, tw, th, "", "cpulse") for i in range(cols * rows))}</div>')
        js = ('document.querySelectorAll(".cpulse").forEach(function(e,i){var p=Math.max(0,Math.sin(t*2.2-i*.7));e.style.transform="scale("+(1+.07*p).toFixed(3)+")";e.style.zIndex=p>.6?2:1;'
              'e.style.boxShadow=p>.6?"0 0 0 2px #FFC65A,0 10px 24px rgba(0,0,0,.6)":"0 6px 16px rgba(0,0,0,.45)";});')
    lane_js = ('document.querySelectorAll(".clane").forEach(function(c){var L=+c.dataset.loop,dir=+c.dataset.dir,sp=+(c.dataset.speed||14),v=((t*sp)%L),o=(dir>0?(v-L):(-v)).toFixed(2);'
               'c.style.transform=c.dataset.axis==="x"?"translateX("+o+"px)":"translateY("+o+"px)";});')
    pos = {"center": "top:50%;transform:translate(-50%,-50%)", "top": "top:13%;transform:translateX(-50%)", "bottom": "bottom:9%;transform:translateX(-50%)"}[title_pos]
    shade = {"center": "radial-gradient(70% 45% at 50% 50%,rgba(8,15,30,.78),rgba(8,15,30,.15) 70%)",
             "top": "linear-gradient(180deg,rgba(8,15,30,.85),rgba(8,15,30,0) 38%)",
             "bottom": "linear-gradient(0deg,rgba(8,15,30,.88),rgba(8,15,30,0) 38%)"}[title_pos]
    return (f'<div style="{pad}inset:0;overflow:hidden">{wall}</div>'
            f'<div style="{pad}inset:0;background:{shade};pointer-events:none"></div>'
            f'<div style="{pad}left:0;right:0;top:0;height:{h * .16:.0f}px;background:linear-gradient(180deg,rgba(8,15,30,.85),rgba(8,15,30,0))"></div>'
            f'<div style="{pad}top:10px;left:12px;z-index:900">{MAIN_LOGO(round(h * .1))}</div>'
            f'<div style="{pad}left:50%;{pos};text-align:center;white-space:nowrap;z-index:900">'
            f'<div style="display:inline-block;background:{GOLD};color:{NAVY};border-radius:999px;padding:9px 16px;font-weight:800;font-size:{head_px}px;box-shadow:0 10px 26px rgba(0,0,0,.55)">{esc(head)}</div>'
            f'<div style="margin-top:8px;font-weight:800;font-size:{head_px * .8:.0f}px;color:#fff;text-shadow:0 2px 8px rgba(0,0,0,.9)">{esc(d.date)} · {getattr(d, "n_all", d.n)} {"events" if getattr(d, "n_all", d.n) != 1 else "event"}{D(7)}</div></div>'
            '<script>window.EXTRA=function(t){' + lane_js + js + '};</script>')

def cover_collage(d, part=1):
    return "Moving collage", frame(W, H, d.day.toordinal(), collage(d, W, H, 15, seed=(part - 1) * 2), NAVY)

def story_collage(d):
    return "Moving collage", frame(SW, SH, d.day.toordinal() + 50, collage(d, SW, SH, 13, seed=1), NAVY)

# Entrance motion for the cover video: pieces rise in one after another while the living network drifts.
MOTION = """<script>
const root=document.getElementById('in');const seen=new Set();const parts=[];
[...root.children,...root.querySelectorAll('.in')].forEach(e=>{if(!seen.has(e)){seen.add(e);parts.push(e)}});
parts.sort((a,b)=>a.compareDocumentPosition(b)&Node.DOCUMENT_POSITION_FOLLOWING?-1:1);
parts.forEach(e=>{e.dataset.t=getComputedStyle(e).transform==='none'?'':getComputedStyle(e).transform});
const step=Math.min(.22,2.2/Math.max(1,parts.length));
window.draw=function(t){
  parts.forEach((e,i)=>{let p=window.HOLD?1:Math.max(0,Math.min(1,(t-.2-i*step)/.45));p=1-Math.pow(1-p,3);
    e.style.opacity=p.toFixed(3);e.style.transform=`translateY(${((1-p)*18).toFixed(2)}px) ${e.dataset.t}`;});
  // the living network: every dot drifts on its own slow loop, its lines follow, gold dots breathe
  P.forEach((q,i)=>{const x=q.x+Math.sin(t*q.s+q.p)*q.r, y=q.y+Math.cos(t*q.s*.8+q.p)*q.r;q.c.setAttribute('cx',x.toFixed(1));q.c.setAttribute('cy',y.toFixed(1));q.cx=x;q.cy=y;
    if(q.g)q.c.setAttribute('r',(2.2+Math.max(0,Math.sin(t*1.6+q.p))*1.2).toFixed(2));});
  L.forEach(l=>{const a=P[l.a],b=P[l.b];l.e.setAttribute('x1',a.cx.toFixed(1));l.e.setAttribute('y1',a.cy.toFixed(1));l.e.setAttribute('x2',b.cx.toFixed(1));l.e.setAttribute('y2',b.cy.toFixed(1));
    l.e.setAttribute('stroke-opacity',(.14+.14*(.5+.5*Math.sin(t*.9+l.a))).toFixed(3));});
  if(window.EXTRA)window.EXTRA(t);
};
const P=[...document.querySelectorAll('#net circle')].map((c,i)=>({c,x:+c.getAttribute('cx'),y:+c.getAttribute('cy'),p:i*1.7,s:.5+(i%5)*.12,r:6+(i%4)*2,g:c.getAttribute('fill')==='#FFC65A'}));
const L=[...document.querySelectorAll('#net line')].map(e=>({e,a:+e.dataset.a,b:+e.dataset.b}));
window.draw(99);
</script>"""

def page(fonts_css, w, h, scale, body, motion=False, hold=False):
    return (f"<!doctype html><html><head><meta charset='utf-8'><style>{fonts_css}*{{box-sizing:border-box}}html,body{{margin:0;width:{w*scale}px;height:{h*scale}px;overflow:hidden;background:{NAVY}}}"
            f"#z{{zoom:{scale}}}</style></head><body><div id='z'>{body}</div>{'<script>window.HOLD=1</script>' if hold else ''}{MOTION if motion else ''}</body></html>")
