#!/usr/bin/env python3
"""Original sample flyers for 4Us brand pieces (promos, ads, app art).

Invented events, our own designs, no real people: so brand pieces never copy anyone's flyer.
One for each pillar: day parties, brunch, wellness, comedy, R&B, art, run club, vinyl.
Writes social/assets/flyers/*.png (800x1000).  Usage: python social/flyers.py
"""
import base64, pathlib
HERE = pathlib.Path(__file__).resolve().parent
FONTS = HERE / "assets" / "flyerfonts"
OUT = HERE / "assets" / "flyers"

def font(name):
    return "data:font/woff2;base64," + base64.b64encode((FONTS / name).read_bytes()).decode()

GRAIN = ("<svg style='position:absolute;inset:0;width:100%;height:100%;opacity:.16;mix-blend-mode:overlay;pointer-events:none'>"
         "<filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='3' stitchTiles='stitch'/></filter>"
         "<rect width='100%' height='100%' filter='url(#n)'/></svg>")

def page(body, css=""):
    return f"""<!doctype html><html><head><meta charset='utf-8'><style>
@font-face{{font-family:Anton;src:url({font('anton.woff2')})}}
@font-face{{font-family:Play;src:url({font('playfair-it.woff2')})}}
@font-face{{font-family:DM;src:url({font('dmserif.woff2')})}}
@font-face{{font-family:Bebas;src:url({font('bebas.woff2')})}}
@font-face{{font-family:Grot;src:url({font('grotesk.woff2')})}}
@font-face{{font-family:Mono;src:url({font('monoton.woff2')})}}
@font-face{{font-family:Brush;src:url({font('brush.woff2')})}}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:800px;height:1000px;overflow:hidden}}
body{{position:relative;font-family:Grot,sans-serif}}
.abs{{position:absolute}}
{css}</style></head><body>{body}{GRAIN}</body></html>"""

F = {}

# 1. Day party: sunset blocks, huge condensed type
F["day-party"] = page("""
<div class='abs' style='inset:0;background:linear-gradient(180deg,#FF7A3D 0%,#FF4F7B 48%,#7A2BD9 100%)'></div>
<div class='abs' style='left:-120px;top:735px;width:1040px;height:1040px;border-radius:50%;background:radial-gradient(circle,#FFD15C 0 38%,transparent 39%)'></div>
<div class='abs' style='left:0;right:0;top:800px;height:230px;background:repeating-linear-gradient(180deg,#2B0F4A 0 26px,transparent 26px 52px);opacity:.55'></div>
<div class='abs' style='left:46px;top:46px;font:700 26px Grot;letter-spacing:.3em;color:#2B0F4A'>SAT · 2PM–8PM</div>
<div class='abs' style='left:40px;top:100px;font:400 200px/0.86 Anton;color:#FFF4E2;text-transform:uppercase;letter-spacing:-.01em'>Sun<br>Day<br>Fever</div>
<div class='abs' style='left:46px;top:640px;font:700 30px Grot;color:#FFF4E2'>Afrobeats · Amapiano · House</div>
<div class='abs' style='left:46px;top:690px;font:700 24px Grot;color:#2B0F4A;letter-spacing:.2em'>BACKYARD · CRENSHAW</div>
""")

# 2. Brunch: cream, elegant serif italic, gold
F["brunch"] = page("""
<div class='abs' style='inset:0;background:#F6EBDD'></div>
<div class='abs' style='inset:34px;border:3px solid #B8862F;border-radius:400px 400px 18px 18px'></div>
<div class='abs' style='left:0;right:0;top:170px;text-align:center;font:400 46px Brush;color:#B8862F'>the</div>
<div class='abs' style='left:0;right:0;top:220px;text-align:center;font:700 150px/0.95 Play;color:#3A1F12'>Sunday<br>Table</div>
<div class='abs' style='left:330px;top:560px;width:140px;height:2px;background:#B8862F'></div>
<div class='abs' style='left:0;right:0;top:600px;text-align:center;font:400 54px DM;color:#3A1F12'>Bottomless &amp; Bars</div>
<div class='abs' style='left:0;right:0;top:690px;text-align:center;font:700 26px Grot;letter-spacing:.32em;color:#8B5E1E'>LIVE DJ · SOUL FOOD</div>
<div class='abs' style='left:0;right:0;top:850px;text-align:center;font:700 24px Grot;letter-spacing:.3em;color:#3A1F12'>SUN · 11AM · INGLEWOOD</div>
""")

# 3. Wellness: soft gradient orbs
F["sound-bath"] = page("""
<div class='abs' style='inset:0;background:linear-gradient(160deg,#173D4C,#2F6E73 55%,#B9A2D9)'></div>
<div class='abs' style='left:120px;top:140px;width:560px;height:560px;border-radius:50%;background:radial-gradient(circle at 35% 35%,#FFE7C8,#F2B6A0 40%,rgba(242,182,160,0) 70%)'></div>
<div class='abs' style='left:200px;top:220px;width:400px;height:400px;border-radius:50%;border:2px solid rgba(255,255,255,.55)'></div>
<div class='abs' style='left:150px;top:170px;width:500px;height:500px;border-radius:50%;border:2px solid rgba(255,255,255,.3)'></div>
<div class='abs' style='left:0;right:0;top:740px;text-align:center;font:400 92px/1 DM;color:#FFF8EE'>Breathe Easy</div>
<div class='abs' style='left:0;right:0;top:850px;text-align:center;font:700 26px Grot;letter-spacing:.3em;color:#FFF8EE'>SOUND BATH + BREATHWORK</div>
<div class='abs' style='left:0;right:0;top:900px;text-align:center;font:700 22px Grot;letter-spacing:.3em;color:#E9DDF7'>SAT · 9AM · BALDWIN HILLS</div>
""")

# 4. Comedy: black + yellow, stamped type
F["comedy"] = page("""
<div class='abs' style='inset:0;background:#111'></div>
<div class='abs' style='left:-60px;top:380px;width:920px;height:250px;background:#FFD400;transform:rotate(-6deg)'></div>
<div class='abs' style='left:50px;top:90px;font:400 120px/0.9 Bebas;color:#FFD400;letter-spacing:.02em'>NO CHILL</div>
<div class='abs' style='left:50px;top:200px;font:400 120px/0.9 Bebas;color:#fff;letter-spacing:.02em'>COMEDY</div>
<div class='abs' style='left:40px;top:410px;font:400 170px/1 Anton;color:#111;transform:rotate(-6deg);letter-spacing:.01em'>AFTER DARK</div>
<div class='abs' style='left:50px;top:720px;font:700 34px Grot;color:#fff'>Open mic · Headliners · Late show</div>
<div class='abs' style='left:50px;top:780px;font:700 26px Grot;letter-spacing:.25em;color:#FFD400'>FRI · 9PM · DOWNTOWN</div>
<div class='abs' style='right:50px;bottom:50px;width:150px;height:150px;border-radius:50%;border:4px solid #FFD400;color:#FFD400;font:400 40px/1 Bebas;display:flex;align-items:center;justify-content:center;text-align:center;transform:rotate(12deg)'>18+<br>ONLY</div>
""")

# 5. R&B night: deep red, chrome type
F["rnb"] = page("""
<div class='abs' style='inset:0;background:radial-gradient(700px 600px at 50% 40%,#8E0F24,#2A0309 75%)'></div>
<div class='abs' style='left:0;right:0;top:120px;text-align:center;font:400 120px/1 Mono;color:#FFD3DA;text-shadow:0 0 30px rgba(255,80,110,.8)'>R&amp;B</div>
<div class='abs' style='left:0;right:0;top:300px;text-align:center;font:400 190px/0.9 Anton;text-transform:uppercase;
  background:linear-gradient(180deg,#fff 0%,#C9CCD3 45%,#6B6F78 52%,#F3F4F6 70%,#9DA1AA 100%);-webkit-background-clip:text;color:transparent'>Only<br>Night</div>
<div class='abs' style='left:0;right:0;top:720px;text-align:center;font:400 52px Play;color:#FFD3DA'>slow jams &amp; throwbacks</div>
<div class='abs' style='left:0;right:0;top:830px;text-align:center;font:700 26px Grot;letter-spacing:.3em;color:#fff'>THU · 10PM · HOLLYWOOD</div>
""")

# 6. Art walk: paper, geometric color blocks
F["art-walk"] = page("""
<div class='abs' style='inset:0;background:#EFE6D4'></div>
<div class='abs' style='left:60px;top:60px;width:300px;height:300px;background:#D8452B'></div>
<div class='abs' style='left:360px;top:60px;width:380px;height:150px;background:#1F4E8C'></div>
<div class='abs' style='left:360px;top:210px;width:190px;height:150px;background:#F2B233'></div>
<div class='abs' style='left:550px;top:210px;width:190px;height:150px;border-radius:0 0 0 190px;background:#1E7A4F'></div>
<div class='abs' style='left:60px;top:360px;width:680px;height:40px;background:repeating-linear-gradient(90deg,#111 0 40px,#F2B233 40px 80px,#D8452B 80px 120px,#1E7A4F 120px 160px)'></div>
<div class='abs' style='left:56px;top:450px;font:400 150px/0.9 DM;color:#111'>First<br>Friday</div>
<div class='abs' style='left:60px;top:740px;font:700 40px Grot;color:#111'>Black Artists Art Walk</div>
<div class='abs' style='left:60px;top:800px;font:700 26px Grot;letter-spacing:.25em;color:#D8452B'>FRI · 6PM · LEIMERT PARK</div>
<div class='abs' style='left:60px;top:860px;font:700 22px Grot;letter-spacing:.2em;color:#555'>FREE · ALL AGES · VENDORS</div>
""")

# 7. Run club: neon lime on black, motion lines
F["run-club"] = page("""
<div class='abs' style='inset:0;background:#0C0F0A'></div>
<div class='abs' style='left:-40px;top:520px;width:900px;height:300px;background:repeating-linear-gradient(-12deg,transparent 0 30px,rgba(198,255,61,.18) 30px 36px)'></div>
<div class='abs' style='left:50px;top:80px;font:700 28px Grot;letter-spacing:.35em;color:#C6FF3D'>EVERY SATURDAY</div>
<div class='abs' style='left:44px;top:130px;font:400 260px/0.82 Anton;color:#C6FF3D;font-style:italic;transform:skewX(-8deg)'>6AM</div>
<div class='abs' style='left:44px;top:360px;font:400 200px/0.85 Anton;color:#fff;transform:skewX(-8deg)'>RUN<br>CLUB</div>
<div class='abs' style='left:50px;top:820px;font:700 32px Grot;color:#fff'>3 miles · all paces · coffee after</div>
<div class='abs' style='left:50px;top:880px;font:700 24px Grot;letter-spacing:.3em;color:#C6FF3D'>EXPO PARK · FREE</div>
""")

# 8. Vinyl night: record, warm teal
F["vinyl"] = page("""
<div class='abs' style='inset:0;background:linear-gradient(180deg,#0E3B3F,#062224)'></div>
<div class='abs' style='left:150px;top:130px;width:500px;height:500px;border-radius:50%;
  background:repeating-radial-gradient(circle,#111 0 3px,#1c1c1c 3px 6px);box-shadow:0 30px 60px rgba(0,0,0,.5)'></div>
<div class='abs' style='left:310px;top:290px;width:180px;height:180px;border-radius:50%;background:#F28C28;display:flex;align-items:center;justify-content:center;font:400 34px Bebas;color:#0E3B3F;text-align:center'>SIDE A</div>
<div class='abs' style='left:0;right:0;top:680px;text-align:center;font:400 120px/1 Bebas;color:#F7E7CE;letter-spacing:.04em'>VINYL &amp; VIBES</div>
<div class='abs' style='left:0;right:0;top:800px;text-align:center;font:400 48px Brush;color:#F28C28'>soul, funk &amp; neo-soul all night</div>
<div class='abs' style='left:0;right:0;top:880px;text-align:center;font:700 24px Grot;letter-spacing:.3em;color:#F7E7CE'>WED · 8PM · LONG BEACH</div>
""")

def main():
    from playwright.sync_api import sync_playwright
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 800, "height": 1000})
        for name, html in F.items():
            pg.set_content(html, wait_until="load")
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(200)
            pg.screenshot(path=str(OUT / f"{name}.png"))
        b.close()
    print("made", len(F), "flyers in", OUT)

if __name__ == "__main__":
    main()
