#!/usr/bin/env python3
"""4Us product promos: short animated videos (1080x1920, Reels/Stories/TikTok) in the Blue/Yellow Glass look.

  users      "Where's the function?"  real flyers from the feed, the three ways in, end card
  organizers "Throwing something?"    drop a flyer, 0% fees, perks, submit link

Usage: python social/promo.py users|organizers [--out DIR] [--still]
"""
import argparse, datetime as dt, json, pathlib, subprocess, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import render as R

W, H, FPS = 1080, 1920, 30

EASE = """
const cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x));
const k=(t,a,b)=>cl((t-a)/(b-a));                       // 0..1 progress between a and b
const eo=x=>1-Math.pow(1-x,3);                           // ease out
const eio=x=>x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2;        // ease in-out
const back=x=>{const c=1.7;return 1+(c+1)*Math.pow(x-1,3)+c*Math.pow(x-1,2)};
const $=id=>document.getElementById(id);
function set(id,css){const e=$(id);if(e)Object.assign(e.style,css);}
"""

def endcard(logo):
    return f"""
<div id='end' style='position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;opacity:0'>
  <img id='endLogo' class='logo' src='{logo}' style='width:420px'>
  <div class='brandword' style='font-size:64px;margin-top:56px'>Yours · Ours · <span style='white-space:nowrap'>{R.FOUR}Us</span><span id='endDia'>{R.DIA}</span></div>
  <div id='endSub' class='cond' style='font-size:60px;margin-top:40px;text-transform:uppercase;letter-spacing:.02em'>__SUB__</div>
  <div id='endBadges' style='display:flex;flex-direction:column;gap:22px;margin-top:56px;align-items:center'>__BADGES__</div>
</div>"""

def badges():
    return (f"<div class='glass badge' style='font-size:34px'>{R.APPLE}<div><small>Download on the</small>App Store</div></div>"
            f"<div class='glass badge' style='font-size:34px'>{R.PLAY}<div><small>Get it on</small>Google Play</div></div>")

def users_html(logo, flyers):
    cards = "".join(
        f"<div class='fc glass' id='c{i}' style='position:absolute;left:190px;top:520px;width:700px;height:875px;padding:16px;opacity:0'>"
        f"<div style='width:100%;height:100%;border-radius:18px;background:#0b1426 url({f}) center/cover no-repeat'></div></div>"
        for i, f in enumerate(flyers))
    ways = ["Get tickets", "RSVP", "Pull up", "Get tickets"]
    chips = "".join(f"<div class='cta' id='w{i}' style='position:absolute;left:50%;top:1440px;transform:translateX(-50%);opacity:0'>{ways[i % 4]}</div>"
                    for i in range(len(flyers)))
    body = f"""
<img class='logo' src='{logo}' style='position:absolute;top:90px;left:50%;transform:translateX(-50%);height:110px' id='topLogo'>
<div id='h1' style='position:absolute;left:0;right:0;top:250px;text-align:center'>
  <div class='pill' id='p1'>Tonight in LA</div>
  <div class='cond' style='font-size:118px;line-height:.95;margin-top:26px;text-transform:uppercase'>Where's the<br>function?</div>
</div>
{cards}{chips}
<div id='three' style='position:absolute;left:0;right:0;top:700px;text-align:center;opacity:0'>
  <div class='cond' style='font-size:96px;line-height:1;text-transform:uppercase'>Every event.<br><span style='color:#D7EEFF'>One tap.</span></div>
  <div style='display:flex;flex-direction:column;gap:30px;align-items:center;margin-top:70px'>
    <div class='cta' id='b0' style='font-size:44px;padding:24px 60px'>Get tickets</div>
    <div class='cta' id='b1' style='font-size:44px;padding:24px 60px'>RSVP</div>
    <div class='cta' id='b2' style='font-size:44px;padding:24px 60px'>Pull up</div>
  </div>
</div>
{endcard(logo).replace('__SUB__', 'Find your people tonight').replace('__BADGES__', badges())}
<script>{EASE}
const N={len(flyers)};
window.draw=function(t){{
  const a=k(t,.1,1.1), up=eio(k(t,1.2,1.8)); set('h1',{{opacity:a*(1-k(t,7,7.4)),transform:`translateY(${{(1-eo(a))*60 - up*20}}px) scale(${{1-up*.35}})`,transformOrigin:'50% 0'}});
  set('topLogo',{{opacity:1-k(t,9.2,9.6)}});
  for(let i=0;i<N;i++){{
    const s=1.6+i*1.35;                                   // each flyer: in, hold, swipe up
    const inn=eo(k(t,s,s+.45)), out=eio(k(t,s+1.15,s+1.6));
    set('c'+i,{{opacity:inn*(1-out),transform:`translateY(${{(1-inn)*420 - out*160}}px) rotate(${{(1-inn)*6 - out*3}}deg) scale(${{(.92+.08*inn)*(1-out*.08)}})`}});
    const w=eo(k(t,s+.3,s+.6));
    set('w'+i,{{opacity:w*(1-out),transform:`translateX(-50%) scale(${{.7+.3*back(w)}})`}});
  }}
  const th=k(t,7.2,7.6); set('three',{{opacity:th*(1-k(t,9.3,9.7))}});
  for(let i=0;i<3;i++){{const b=k(t,7.5+i*.25,7.9+i*.25); set('b'+i,{{transform:`scale(${{b?back(b):0}})`,opacity:b}});}}
  const e=k(t,9.6,10.2); set('end',{{opacity:e}}); set('endLogo',{{transform:`scale(${{.6+.4*back(eo(e))}})`}});
  set('endSub',{{opacity:k(t,10.3,10.7)}}); set('endBadges',{{opacity:k(t,10.6,11)}});
  const p=1+.25*Math.max(0,Math.sin((t-10)*Math.PI*2/1.4))**8; set('endDia',{{display:'inline-block',transform:`scale(${{p}})`}});
}};
draw(0);
</script>"""
    return body, 13.0

def orgs_html(logo, flyer):
    perks = ["Promo kit, done for you", "Spotlight on our page", "Tickets or RSVPs", "Paid straight to you"]
    chips = "".join(f"<div class='glass' id='k{i}' style='padding:26px 34px;font-size:42px;font-weight:800;opacity:0'>{p}</div>" for i, p in enumerate(perks))
    body = f"""
<img class='logo' src='{logo}' style='position:absolute;top:90px;left:50%;transform:translateX(-50%);height:110px' id='topLogo'>
<div id='h1' style='position:absolute;left:0;right:0;top:300px;text-align:center'>
  <div class='pill'>For organizers</div>
  <div class='cond' style='font-size:124px;line-height:.95;margin-top:26px;text-transform:uppercase'>Throwing<br>something?</div>
</div>
<div id='drop' style='position:absolute;left:0;right:0;top:0;bottom:0;opacity:0'>
  <div class='cond' style='position:absolute;left:0;right:0;top:300px;text-align:center;font-size:96px;line-height:1;text-transform:uppercase'>Drop your flyer.<br><span style='color:#D7EEFF'>That's it.</span></div>
  <div id='fl' class='glass' style='position:absolute;left:330px;top:620px;width:420px;height:525px;padding:12px'>
    <div style='width:100%;height:100%;border-radius:16px;background:#0b1426 url({flyer}) center/cover no-repeat'></div></div>
  <div id='box' style='position:absolute;left:240px;top:1180px;width:600px;height:330px'>
    <div style='position:absolute;inset:0;border-radius:30px;background:linear-gradient(160deg,rgba(38,123,228,.55),rgba(16,28,45,.95));border:2px solid rgba(137,189,226,.9);box-shadow:0 0 60px rgba(38,123,228,.5)'></div>
    <div id='lid' style='position:absolute;left:-20px;right:-20px;top:-26px;height:52px;border-radius:18px;background:linear-gradient(180deg,#FFE7A8,#E8A93A);transform-origin:0% 100%'></div>
    <div id='pop' style='position:absolute;left:50%;top:40%;transform:translate(-50%,-50%);font-size:150px;opacity:0'>{R.DIA}</div>
  </div>
  <div id='wait' class='pill' style='position:absolute;left:50%;top:1580px;transform:translateX(-50%);opacity:0;white-space:nowrap'>Your event is waiting for approval</div>
</div>
<div id='fees' style='position:absolute;left:0;right:0;top:560px;text-align:center;opacity:0'>
  <div style='position:relative;height:380px'>
    <div class='cond' id='ten' style='position:absolute;left:0;right:0;font-size:300px;line-height:1.2;color:#BDCEE1'>10%
      <div id='strike' style='position:absolute;left:24%;top:52%;height:22px;width:52%;background:#FF5A6E;border-radius:11px;transform-origin:0 50%;transform:rotate(-8deg) scaleX(0)'></div></div>
    <div class='cond' id='zero' style='position:absolute;left:0;right:0;font-size:420px;line-height:.9;color:#FFD477;text-shadow:0 0 50px rgba(255,212,119,.5);opacity:0'>0%</div>
  </div>
  <div class='cond' style='font-size:96px;text-transform:uppercase;margin-top:10px'>Platform fees</div>
</div>
<div id='perks' style='position:absolute;left:120px;right:120px;top:520px;display:flex;flex-direction:column;gap:30px;text-align:center;opacity:0'>
  <div class='cond' style='font-size:92px;text-transform:uppercase;margin-bottom:20px'>What you get</div>{chips}
</div>
{endcard(logo).replace('__SUB__', 'Host with 4Us').replace('__BADGES__', "<div class='cta' style='font-size:40px;padding:24px 48px'>cur8.4us.co/submit</div>")}
<script>{EASE}
window.draw=function(t){{
  const a=k(t,.1,1); set('h1',{{opacity:a*(1-k(t,2,2.4)),transform:`translateY(${{(1-eo(a))*60}}px)`}});
  set('topLogo',{{opacity:1-k(t,11.2,11.6)}});
  const d=k(t,2.3,2.7)*(1-k(t,5.6,6)); set('drop',{{opacity:d}});
  const fall=eio(k(t,2.9,4)); set('fl',{{transform:`translateY(${{fall*600}}px) scale(${{1-fall*.55}}) rotate(${{fall*-8}}deg)`,opacity:1-k(t,3.85,4.05)}});
  const lid=k(t,2.6,2.9)*(1-k(t,4,4.25)); set('lid',{{transform:`rotate(${{-lid*28}}deg)`}});
  const pp=k(t,4.15,4.6); set('pop',{{opacity:pp*(1-k(t,5.2,5.6)),transform:`translate(-50%,-50%) scale(${{.3+.9*back(pp)}})`}});
  set('wait',{{opacity:k(t,4.4,4.8)}});
  const f=k(t,6,6.4)*(1-k(t,8.6,9)); set('fees',{{opacity:f}});
  const st=eo(k(t,6.25,6.5)); $('strike').style.transform=`rotate(-8deg) scaleX(${{st}})`;
  const sw=k(t,6.7,6.95); set('ten',{{opacity:1-sw,transform:`scale(${{1-sw*.3}})`}});
  const z=k(t,6.8,7.15); set('zero',{{opacity:z,transform:`scale(${{z?.5+.5*back(z):.5}})`}});
  set('perks',{{opacity:k(t,9,9.3)*(1-k(t,11.4,11.8))}});
  for(let i=0;i<4;i++){{const c=k(t,9.2+i*.3,9.6+i*.3); set('k'+i,{{opacity:c,transform:`translateX(${{(1-eo(c))*-140}}px)`}});}}
  const e=k(t,11.8,12.4); set('end',{{opacity:e}}); set('endLogo',{{transform:`scale(${{.6+.4*back(eo(e))}})`}});
  set('endSub',{{opacity:k(t,12.5,12.9)}}); set('endBadges',{{opacity:k(t,12.8,13.2)}});
  const p=1+.25*Math.max(0,Math.sin((t-12)*Math.PI*2/1.4))**8; set('endDia',{{display:'inline-block',transform:`scale(${{p}})`}});
}};
draw(0);
</script>"""
    return body, 15.0

SAMPLES = R.ASSETS / "flyers"   # original flyers made by social/flyers.py (invented events, no real people)

def samples(names):
    return [R.uri(SAMPLES / f"{n}.png", "image/png") for n in names]

def flyers(n):
    feed = json.loads(R.get(R.FEED))
    out = []
    for e in feed.get("events", []):
        if R.BLOCK.search(" ".join(str(e.get(x) or "") for x in ("title", "venue", "description"))):
            continue
        if e.get("artwork"):
            try:
                out.append(R.uri(R.get("https://explore.4us.co" + e["artwork"]["url"]), "image/jpeg"))
            except Exception:
                pass
        if len(out) >= n:
            break
    return out

def make(kind, out, still=False):
    from playwright.sync_api import sync_playwright
    logo = R.uri(R.ASSETS / "glass-mark.png", "image/png")
    if kind == "users":
        body, dur = users_html(logo, samples(["day-party", "brunch", "sound-bath", "comedy"]))
    else:
        body, dur = orgs_html(logo, samples(["art-walk"])[0])
    day = dt.date.today()
    out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": W, "height": H})
        pg.set_content(R.doc(W, H, day, body), wait_until="load")
        pg.wait_for_timeout(500)
        if still:
            for s in ([1, 3, 8, 11.5] if kind == "users" else [1, 3.5, 4.8, 7.9, 10.5, 13.5]):
                pg.evaluate(f"draw({s})"); pg.screenshot(path=str(out / f"{kind}-{s}.jpg"), type="jpeg", quality=85)
        else:
            with tempfile.TemporaryDirectory() as td:
                for i in range(int(dur * FPS)):
                    pg.evaluate(f"draw({i / FPS})")
                    pg.screenshot(path=f"{td}/f{i:04d}.jpg", type="jpeg", quality=88)
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{td}/f%04d.jpg",
                                "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-shortest",
                                "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                                "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", str(out / f"promo-{kind}.mp4")], check=True)
        br.close()

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["users", "organizers"])
    ap.add_argument("--out", default=str(pathlib.Path(__file__).resolve().parent / "preview" / "promos"))
    ap.add_argument("--still", action="store_true")
    a = ap.parse_args()
    make(a.kind, pathlib.Path(a.out), a.still)
