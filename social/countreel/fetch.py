# Radha 12/26: "N events in N seconds" Reel when a day has more than 20 events. Gets tonight's events + flyers.
import json, re, io, sys, os, urllib.request, urllib.parse, datetime as dt, zoneinfo
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__)); from crop import screenshot_crop
LA = zoneinfo.ZoneInfo("America/Los_Angeles")
day = dt.date.fromisoformat(sys.argv[1]); since = sys.argv[2] if len(sys.argv) > 2 else "00:00"
h, m = map(int, since.split(":"))
lo = dt.datetime.combine(day, dt.time(h, m), LA).astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")
hi = dt.datetime.combine(day + dt.timedelta(days=1), dt.time(4), LA).astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")
q = urllib.parse.urlencode([("select", "id,title,venue,starts_at,image_url,description"), ("status", "eq.published"), ("visibility", "eq.public"),
                            ("starts_at", "gte." + lo), ("starts_at", "lt." + hi), ("order", "starts_at"), ("limit", "300")])
req = urllib.request.Request("https://gcjzdqdzbodxauoafsib.supabase.co/rest/v1/events?" + q, headers={"apikey": os.environ["SUPABASE_PUBLIC_KEY"]})
ev = json.loads(urllib.request.urlopen(req, timeout=30).read())
BLOCK = re.compile(r"\b(topless|strip ?club|stripper|gentlem[ae]n.?s club|xxx|nude|twerk|male revue|exotic)", re.I)
skip = [s.strip().lower() for s in os.environ.get("SKIP", "").split(";") if s.strip()]
# Organizer handles from that day's Stories plan (the robot's handle list); tagged events go first (Radha 12/26)
hmap = {}
try:
    man = json.loads(urllib.request.urlopen(f"https://cur8.4us.co/social/preview/{day.isoformat()}/manifest.json", timeout=30).read())
    for e in man.get("events", []):
        if e.get("handle"): hmap[re.sub(r"[^a-z0-9]", "", e["title"].lower())[:18]] = e["handle"]
except Exception as err:
    print("no handle list:", err)
seen, out = set(), []
for e in ev:
    k = re.sub(r"[^a-z0-9]", "", e["title"].lower())[:18]
    if k in seen or not e.get("image_url") or BLOCK.search(e["title"] + " " + (e.get("description") or "")):
        continue
    if any(s in e["title"].lower() for s in skip):
        continue
    try:
        data = urllib.request.urlopen(urllib.request.Request(e["image_url"], headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read()
    except Exception as err:
        print("no flyer", e["title"][:40], err); continue
    data, note = screenshot_crop(data)
    if note == "text-only":
        print("text-only screenshot, left out:", e["title"]); continue
    seen.add(k); fn = f"g{len(out):03d}.jpg"; Image.open(io.BytesIO(data)).convert("RGB").save(fn, quality=92)
    t = re.split(r"\s+[@|\[(]|\s+[-–—~]\s+", e["title"])[0].strip()
    out.append({"title": t, "venue": e["venue"], "starts_at": e["starts_at"], "file": fn, "handle": hmap.get(k, "")})
first = [x.strip().lower() for x in os.environ.get("FIRST", "").split(";") if x.strip()]   # Radha picks who leads
def rank(e):
    t = e["title"].lower()
    for i, f in enumerate(first):
        if f in t: return (0, i)
    return (1 if e["handle"] else 2, 0)
out.sort(key=rank)
for i, e in enumerate(out):
    new = f"g{i:03d}.jpg"; os.rename(e["file"], new + ".tmp"); e["file"] = new + ".tmp"
for e in out:
    os.rename(e["file"], e["file"][:-4]); e["file"] = e["file"][:-4]
json.dump(out, open("reel.json", "w"), indent=1)
print("events:", len(out))
