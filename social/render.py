#!/usr/bin/env python3
"""4Us posting robot: renders the daily Instagram carousel (1080x1350) + Stories (1080x1920)
from the live Explore feed, in the "Blue/Yellow Glass" look of the 4Us app opening.

Test mode: writes images, a preview page and manifest.json (caption, tags). Posting is a separate,
approved step.

Usage: python social/render.py [--date YYYY-MM-DD] [--out DIR]
Env:   FEED_URL, HANDLES_CSV (published IG Handles tab), HANDLES_JSON (override for tests)
"""
import argparse, base64, csv, datetime as dt, html, io, json, os, pathlib, re, tempfile, urllib.parse, urllib.request, zoneinfo

LA = zoneinfo.ZoneInfo("America/Los_Angeles")
HERE = pathlib.Path(__file__).resolve().parent
ASSETS = HERE / "assets"
FEED = os.environ.get("FEED_URL", "https://explore.4us.co/api/public/events")
HANDLES_CSV = os.environ.get("HANDLES_CSV", "")
MAX_CAROUSEL_EVENTS = 8   # Instagram allows 10 items: cover + 8 events + end card (non-last posts: cover + 9 events)
VIDEO = os.environ.get("NO_VIDEO") != "1"
FPS, DURATION = 30, 9   # one full orbit, loops cleanly

KIND = os.environ.get("KIND", "today")   # today | weekend | ahead

def fmt_short(d):
    return f"{d.strftime('%a').upper()} {d.strftime('%b').upper()} {d.day}"

def fmt_range(a, b, upper=True):
    if a.month == b.month:
        t = f"{a.strftime('%b')} {a.day}–{b.day}"
    else:
        t = f"{a.strftime('%b')} {a.day} – {b.strftime('%b')} {b.day}"
    return t.upper() if upper else t

def window(day, kind):
    """Which dates each post type covers."""
    if kind == "weekend":   # posted Thursday: Fri–Sun
        fri = day + dt.timedelta(days=(4 - day.weekday()) % 7)
        return fri, fri + dt.timedelta(days=2)
    if kind == "ahead":     # posted Monday: the two weeks after this one, so people can plan
        return day + dt.timedelta(days=7), day + dt.timedelta(days=20)
    return day, day

def split_sizes(n):
    """Fewest posts that fit: non-last posts hold 9 events, the last holds 8 (it also carries the end card). Balanced."""
    if n <= 8:
        return [n]
    k = 2
    while 9 * (k - 1) + 8 < n:
        k += 1
    base, extra = divmod(n, k)
    sizes = [base + (1 if i < extra else 0) for i in range(k)]
    sizes.sort(reverse=True)
    if sizes[-1] > 8:
        sizes = [9] * (k - 1) + [n - 9 * (k - 1)]
    return sizes
BLOCK = re.compile(r"\b(topless|strip ?club|stripper|gentlem[ae]n'?s club|xxx|nude|nudity|adult entertainment|exotic danc|twerk contest|cabaret club|dames ?n'? ?games|onlyfans)\b", re.I)

SKIP_FILE = HERE / "skip-events.txt"   # events Radha said not to post: one event id per line (anything after # is a note)

def skipped():
    try:
        return {ln.split("#")[0].strip() for ln in SKIP_FILE.read_text().splitlines()} - {""}
    except FileNotFoundError:
        return set()

def get(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": "4Us-social/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()

def uri(path_or_bytes, mime):
    b = path_or_bytes if isinstance(path_or_bytes, bytes) else pathlib.Path(path_or_bytes).read_bytes()
    return f"data:{mime};base64,{base64.b64encode(b).decode()}"

BAD_HANDLES = ("property", "name", "content", "context", "type", "media", "import", "venue", "location", "tba", "tbd", "rsvp",
               "tickets", "linkinbio", "bio", "everyone", "here", "instagram", "events")

TAG_FIXES = {"@poompoomtuesdaysla": "@poompoomtuesdayla", "@poompoomtuesday": "@poompoomtuesdayla"}   # Radha 12/22
CARRY_ON = dt.datetime.now(LA).date() >= dt.date(2026, 12, 23)   # Radha 12/22: don't change anything posting today

# Radha 12/22: tags she confirmed for regulars; these always win
TAG_BY_NAME = [("motown on mondays", ["@mom_la", "@theshortstopechopark"]),
               ("monday night vibes", ["@mondaynightvibes"]),
               ("taco tuesday", ["@tasteofthecaribbeanla", "@chefbernardjames", "@thepartyminister"]),
               ("worth it wednesdays", ["@dellthedirty"]),
               ("poom poom tuesday", ["@poompoomtuesdayla", "@elcidsunset"]),
               ("r&b bingo tuesdays", ["@thekidponyboy"]), ("r&b rooftop thursdays", ["@thekidponyboy"])]
TURN = dt.datetime.now(LA).date().toordinal()   # Radha 12/22: rotate who we tag so every host, venue and DJ gets seen
def turn(tags):
    tags = [t for i, t in enumerate(tags) if t and t not in tags[:i]]
    return tags[TURN % len(tags)] if tags else ""

def series_key(name, link=""):
    """Same weekly/repeat event = same key, so a tag found once carries to every week (Radha 12/22: Pum Pum, DJ Pony Boy)."""
    m = re.search(r"eventbrite\.[a-z.]+/e/([a-z0-9-]+?)-(?:tickets-)?\d{6,}", link or "")
    if m:
        return "eb:" + m.group(1)
    n = re.sub(r"\(.*?\)|[\"'‘’“”]", " ", (name or "").lower())
    n = re.sub(r"\b(every|each|tuesdays?|nights?|the)\b|[^a-z0-9]+", " ", n)
    return "nm:" + " ".join(n.split()[:5])

HANDLES_BY_NAME = {}

def load_handles():
    if os.environ.get("HANDLES_JSON"):
        return json.loads(os.environ["HANDLES_JSON"])
    out = {}
    if not HANDLES_CSV:
        return out
    try:
        rows = list(csv.reader(io.StringIO(get(HANDLES_CSV).decode("utf-8"))))[1:]
        bad = BAD_HANDLES if CARRY_ON else tuple(x for x in BAD_HANDLES if x not in ("name", "content"))   # today: exactly as before
        good = lambda h: re.match(r"^@[A-Za-z0-9._]{2,30}$", h) and h[1:].lower() not in bad
        known = {}
        for r in rows:   # first good tag wins for a series; one typed in by Radha (column F empty or "typed") is never overridden
            if len(r) >= 5 and good(r[4].strip()):
                for k in {series_key(r[1], r[3] if len(r) > 3 else ""), series_key(r[1])}:
                    seen = known.setdefault(k, [])
                    if r[4].strip().lower() not in seen:
                        seen.append(r[4].strip().lower())
        for r in rows:
            if len(r) >= 2 and r[0].startswith("explore:"):
                h = r[4].strip() if len(r) >= 5 else ""
                pinned = next((turn(t) for k, t in TAG_BY_NAME if re.sub(r"[^a-z&]+", " ", r[1].lower()).strip().startswith(k)), "") if CARRY_ON else ""
                if pinned:
                    out[r[0][8:]] = pinned
                    continue
                if good(h):
                    out[r[0][8:]] = TAG_FIXES.get(h.lower(), h.lower()) if CARRY_ON else h.lower()
                elif CARRY_ON:
                    h = turn(known.get(series_key(r[1], r[3] if len(r) > 3 else "")) or known.get(series_key(r[1])) or [])
                    if h:
                        out[r[0][8:]] = TAG_FIXES.get(h, h)
        for k, tags in known.items():   # Radha 12/23: events read straight from the 4Us database carry no explore id
            h = turn(tags)
            if h:
                HANDLES_BY_NAME[k] = TAG_FIXES.get(h, h)
    except Exception as e:
        print("handles: skipped", e)
    return out

TICKET_SITES = (r"eventbrite\.|posh\.vip|dice\.fm|ra\.co|tixr\.|seetickets\.|shotgun\.|ticketmaster\.|axs\.com|"
                r"universe\.com|tix\.4us\.co|made\.4us\.co|4us\.co/e|stubsociety|opendate|givebutter|zeffy|ticketleap|"
                r"ticketweb|etix\.|showclix|feverup|tock|hopin|withjoy|sweatpals|splashthat|ourhouse48th")

def way_in(e):
    """One rule: Get tickets (paid), RSVP (free with a link), Pull up (walk-in, no link)."""
    kind = (e.get("kind") or e.get("admission") or "").lower()
    url = e.get("ticketUrl") or ""
    if kind in ("ticketed", "paid"):
        return "Get tickets"
    if kind in ("rsvp", "free"):
        return "RSVP" if url else "Pull up"
    if kind in ("free_entry", "walk_in", "pull_up") or not url:
        return "Pull up"
    if re.search(r"partiful\.com|lu\.ma|luma\.com|rsvp", url, re.I):
        return "RSVP"
    if re.search(r"opentable\.|resy\.com|sevenrooms\.|exploretock\.", url, re.I):   # Radha 12/22: backup links
        return "Reserve a table"
    if not re.search(TICKET_SITES, url, re.I):
        return "More info"
    return "Get tickets"

def clean(t):
    t = re.sub(r"[\U0001F000-\U0001FFFF☀-➿️]", "", t or "")
    return re.sub(r"\s+", " ", t).strip()

def hm(d):
    return d.strftime("%-I:%M %p").replace(":00 ", " ")

# Brand pieces: exact logo file; diamond + cursive 4 drawn from the brand's own pen paths.
FOUR = ('<svg class="four" viewBox="0 0 66 64"><g fill="none" stroke="#FFD477" stroke-linecap="round" stroke-linejoin="round">'
        '<path stroke-width="2.6" d="M63 9 C46 2 25 34 7 45 C2 48 2 48 9 45 C25 37 55 48 50 32 Q49 30 49 30"/>'
        '<path stroke-width="4.2" d="M49 15 C44 24 29 39 23 57"/></g></svg>')
DIA = ('<svg class="dia" viewBox="54 32 18 18"><defs><linearGradient id="dg" x2="1" y2="1"><stop stop-color="#fff5b5"/>'
       '<stop offset=".3" stop-color="#FFD477"/><stop offset=".62" stop-color="#e8a93a"/><stop offset="1" stop-color="#ffe7a8"/></linearGradient></defs>'
       '<path d="M63 33 Q64.76 39.24 71 41 Q64.76 42.76 63 49 Q61.24 42.76 55 41 Q61.24 39.24 63 33Z" fill="url(#dg)"/></svg>')
APPLE = '<svg viewBox="0 0 24 24" class="bi"><path fill="#F5F8FF" d="M16.4 12.6c0-2.5 2-3.6 2.1-3.7-1.2-1.7-3-1.9-3.6-1.9-1.5-.2-3 .9-3.7.9-.8 0-2-.9-3.2-.9-1.7 0-3.2 1-4.1 2.4-1.8 3-.5 7.5 1.2 10 .8 1.2 1.8 2.6 3.1 2.5 1.2 0 1.7-.8 3.2-.8 1.5 0 1.9.8 3.2.8 1.3 0 2.2-1.2 3-2.4.9-1.4 1.3-2.7 1.3-2.8-.1 0-2.5-1-2.5-4.1zM14 5.2c.7-.8 1.1-1.9 1-3-1 0-2.1.7-2.8 1.5-.6.7-1.2 1.8-1 2.9 1.1.1 2.1-.6 2.8-1.4z"/></svg>'
PLAY = '<svg viewBox="0 0 24 24" class="bi"><path fill="#89BDE2" d="M4 2.5 14.5 12 4 21.5c-.4-.2-.6-.6-.6-1.1V3.6c0-.5.2-.9.6-1.1z"/><path fill="#FFD477" d="M17.6 9.2 14.5 12l3.1 2.8 3.4-1.9c.9-.5.9-1.4 0-1.9z"/><path fill="#267BE4" d="M14.5 12 4 21.5c.4.2.9.2 1.4-.1l12.2-6.6z"/><path fill="#D7EEFF" d="M14.5 12 17.6 9.2 5.4 2.6C4.9 2.3 4.4 2.3 4 2.5z"/></svg>'


BEATS_URL = os.environ.get("BEATS_URL", "")   # Pi Bridge: lists/serves tracks from the "4Us Story Beats" Drive folder
STORY_SECONDS = 6

BEATS_CACHE = pathlib.Path(os.environ.get("BEATS_CACHE", os.path.expanduser("~/.4us-beats")))

def load_beats(tmp):
    """Gets the songs Radha drops in the Story Beats folder: song files or screen recordings.
    Big files come down in pieces; from a video only the sound is kept. Kept in a cache so each file is fetched once."""
    import subprocess
    if not BEATS_URL:
        return []
    sep = "&" if "?" in BEATS_URL else "?"
    try:
        files = json.loads(get(BEATS_URL + sep + "beats=1")).get("files", [])
    except Exception as e:
        print("beats: list failed", e); return []
    BEATS_CACHE.mkdir(parents=True, exist_ok=True)
    out, seen = [], set()
    for f in sorted(files, key=lambda f: str(f.get("modified") or f.get("created") or ""), reverse=True)[:80]:
        key = (f.get("name"), f.get("size"))
        if key in seen:                      # same recording dropped twice: use it once
            continue
        seen.add(key)
        stem = re.sub(r"[^A-Za-z0-9._-]", "_", pathlib.Path(f.get("name") or f["id"]).stem)
        done = BEATS_CACHE / f"{stem}-{f['id'][:8]}.m4a"
        if not done.exists():
            raw = pathlib.Path(tmp) / ("raw-" + f["id"])
            try:
                with raw.open("wb") as w:
                    part = 0
                    while True:
                        r = json.loads(get(BEATS_URL + sep + "beat=" + urllib.parse.quote(f["id"]) + f"&part={part}", timeout=180))
                        if not r.get("ok"):
                            raise RuntimeError(r.get("error", "not ok"))
                        w.write(base64.b64decode(r["b64"]))
                        part += 1
                        if not r.get("more"):
                            break
                res = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-vn", "-ac", "2", "-ar", "44100",
                                      "-c:a", "aac", "-b:a", "192k", str(done)], capture_output=True)
                if res.returncode != 0 or not done.exists():
                    done.unlink(missing_ok=True)
                    raise RuntimeError("no sound found: " + res.stderr.decode()[-200:])
                print("beats: ready", f.get("name"))
            except Exception as e:
                print("beats: skipped", f.get("name"), e)
                continue
            finally:
                raw.unlink(missing_ok=True)
        if f.get("name", "").startswith("Drop Box") and mostly_talking(done):   # Radha 12/22: Drop Box recordings that are talk, not music
            print("beats: skipped (mostly talking)", f.get("name"))
            continue
        out.append(done)
    return sorted(out)

_TALK = {}
def mostly_talking(track):
    """Music keeps going; talking has many quiet gaps. True if over a quarter of the clip is near-silent quarter-seconds."""
    import subprocess, array
    if str(track) in _TALK:
        return _TALK[str(track)]
    try:
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(track), "-ac", "1", "-ar", "4000", "-f", "s16le", "-"],
                             capture_output=True).stdout
        a = array.array("h", raw); n = 1000
        e = sorted(sum(x * x for x in a[k:k + n:4]) / (n // 4) for k in range(0, len(a) - n, n))
        talk = len(e) >= 20 and sum(1 for x in e if x < 0.05 * e[int(len(e) * .8)]) > len(e) / 4
    except Exception:
        talk = False
    _TALK[str(track)] = talk
    return talk

def best_start(track, seconds=STORY_SECONDS):
    """Start each song at its strongest part: the loudest stretch, skipping the intro and the fade-out."""
    import subprocess, array
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(track), "-ac", "1", "-ar", "4000", "-f", "s16le", "-"],
                         capture_output=True).stdout
    a = array.array("h", raw)
    sr = 4000
    secs = len(a) // sr
    if secs <= seconds + 2:
        return 0
    energy = []
    for k in range(secs):
        chunk = a[k * sr:(k + 1) * sr]
        energy.append(sum(x * x for x in chunk[::8]) / max(1, len(chunk) // 8))
    lo, hi = int(secs * .12), max(int(secs * .12) + 1, secs - seconds - int(secs * .08))
    best, at = -1, lo
    for k in range(lo, hi):
        e = sum(energy[k:k + seconds])
        if e > best:
            best, at = e, k
    return at

STORY_V = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30",
           "-profile:v", "high", "-level", "4.1", "-c:a", "aac", "-ar", "44100", "-b:a", "128k", "-movflags", "+faststart"]
FILL_916 = ("[0:v]split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=40:2,"
            "eq=brightness=-0.18[bg];[bg][b]overlay=0:(H-h)/2,setsar=1[v]")

def story_916(src, dst):
    """Instagram Stories want 9:16: the 4:5 orbit sits on a blurred copy of itself (silent)."""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                    "-filter_complex", FILL_916, "-map", "[v]", "-map", "1:a", "-shortest"] + STORY_V + [str(dst)], check=True)

def media_seconds(path):
    import subprocess
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0

def story_video(img, track, dst, start, length):
    """One Story with music: `length` seconds of `track` starting at `start` (the songs play straight through, Story after Story)."""
    import subprocess
    fade = f"afade=t=in:d=0.25,afade=t=out:st={max(0.1, length - 0.4)}:d=0.4"
    if str(img).endswith(".mp4"):   # the orbit opener: keep the picture (made 9:16), put the song under it
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(img), "-ss", str(start), "-t", str(length), "-i", str(track),
                        "-filter_complex", FILL_916, "-map", "[v]", "-map", "1:a", "-shortest", "-af", fade] + STORY_V + [str(dst)], check=True)
        return
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-framerate", "30", "-i", str(img),
                    "-ss", str(start), "-t", str(length), "-i", str(track), "-t", str(length), "-tune", "stillimage",
                    "-af", fade] + STORY_V + [str(dst)], check=True)

# ---- music log: songs play straight through across Stories, and every use is written down ----
MUSIC_LOG = pathlib.Path(__file__).resolve().parent / "music-log.csv"
MUSIC_COLS = ["date", "post", "story", "song", "from_sec", "to_sec"]
BIG_POSTS = ("weekend",)                                      # daily Stories and regular roll calls may reuse songs freely
BIG_LABELS = ("Weekend roll call", "Presenter Reel")          # presenter Reels are logged by hand when made

def music_log():
    if not MUSIC_LOG.exists():
        return []
    with MUSIC_LOG.open() as f:
        return list(csv.DictReader(f))

# ---- Radha 12/15: songs with vocals stay in Stories; weekend roll calls / Hidden Gems use instrumentals (the presenter talks) ----
MUSIC_TAGS = pathlib.Path(__file__).resolve().parent / "music-tags.json"   # delete a song's line to have it checked again

def has_vocals(track, start=0.0):
    """Listens to three 30 s stretches (the strongest part + two others). Clear words in any of them = vocals; None if it can't tell.
    Leans toward "vocals" on purpose: a singer under the presenter is worse than skipping an instrumental."""
    try:
        from faster_whisper import WhisperModel
    except Exception:
        return None
    global _WHISPER
    try:
        _WHISPER
    except NameError:
        _WHISPER = WhisperModel("base", device="cpu", compute_type="int8")
    import subprocess
    import numpy as np                     # the sound is decoded here, so a newer audio library can't break the check again
    secs, heard = media_seconds(track), []
    for at in (start, secs * .3, secs * .65):
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{max(0, at):.1f}", "-t", "30", "-i", str(track), "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                             capture_output=True, check=True, timeout=120).stdout
        sound = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
        if len(sound) < 16000 * 5:
            continue
        # no voice filter: it is made for talking and throws away singing over a beat
        segs, _ = _WHISPER.transcribe(sound, vad_filter=False, beam_size=1, temperature=0.0, condition_on_previous_text=False)
        words = set()
        for g in segs:
            if g.no_speech_prob < 0.6 and g.avg_logprob > -1.0 and g.compression_ratio < 2.4:      # skips the "la la la" loops it invents on pure beats
                words |= {w for w in re.findall(r"[^\W\d_]{2,}", g.text.lower())}
        heard.append(len(words))
    print("  different words heard:", heard)
    return max(heard) >= 8 if heard else None

def song_tags(beats):
    """{song file name: True (vocals) / False (instrumental)}, worked out once per song and kept in music-tags.json."""
    try:
        tags = json.loads(MUSIC_TAGS.read_text())
    except Exception:
        tags = {}
    changed = False
    for b in beats:
        if b.name in tags:
            continue
        try:
            v = has_vocals(b, best_start(b, 30))
        except Exception as e:
            print("vocals check failed", b.name, e); v = None
        if v is not None:
            tags[b.name] = v; changed = True
            print("song:", b.name, "vocals" if v else "instrumental")
    if changed:
        MUSIC_TAGS.write_text(json.dumps(tags, indent=1, sort_keys=True))
    return tags


_INTRO = {}
def intro_end(track):
    """Radha 12/16: skip a song's slow intro. First second where the song reaches its full energy
    (3-second average at 70% of its loud level), never past 40% of the song. Cached per run."""
    key = str(track)
    if key in _INTRO:
        return _INTRO[key]
    import subprocess, array
    at = 0
    try:
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", key, "-ac", "1", "-ar", "4000", "-f", "s16le", "-"],
                             capture_output=True, timeout=120).stdout
        a = array.array("h", raw); sr = 4000; secs = len(a) // sr
        if secs > 20:
            e = []
            for k in range(secs):
                ch = a[k * sr:(k + 1) * sr:8]
                e.append(sum(x * x for x in ch) / max(1, len(ch)))
            loud = sorted(e)[int(len(e) * .75)]
            for k in range(0, int(secs * .4)):
                if sum(e[k:k + 3]) / 3 >= .7 * loud:
                    at = k
                    break
    except Exception:
        at = 0
    _INTRO[key] = at
    return at

def plan_music(day, kind, names, beats):
    """Gives each Story the next slice of the playlist. Same date+post again (a rebuild) reuses what it got before."""
    log = music_log()
    label = {"today": "Daily Stories", "weekend": "Weekend roll call", "ahead": "Coming up"}.get(kind, kind)
    byname = {b.name: b for b in beats}
    if kind in BIG_POSTS:
        song_tags(beats)                 # listen to new songs early, so the weekend post always knows which are instrumental
    old = [r for r in log if r["date"] == day.isoformat() and r["post"] == label]
    if old and all(r["song"] in byname for r in old) and [r["story"] for r in old] == list(names):
        return [(byname[r["song"]], float(r["from_sec"]), float(r["to_sec"]) - float(r["from_sec"])) for r in old]
    if day > dt.datetime.now(LA).date() + dt.timedelta(days=1):
        return None                      # too far ahead: music is picked a day before, so songs stay in posting order
    order = sorted(beats, key=lambda b: b.name.lower())
    lens = {b.name: media_seconds(b) for b in order}
    i, pos = 0, 0.0
    if kind in BIG_POSTS:                # weekend roll call / Hidden Gems: instrumentals only (when the folder has any)
        tags = song_tags(order)
        inst = [b for b in order if tags.get(b.name) is False]
        if inst:
            order = inst
        else:
            print("WARN no instrumental songs found; using any song")
    if kind in BIG_POSTS:                # Radha 12/15: weekend roll call / Hidden Gems get a song no big post used in the last 4 weeks
        cut = (day - dt.timedelta(days=28)).isoformat()
        used = {r["song"] for r in log if r["post"] in BIG_LABELS and r["date"] >= cut}
        fresh = [b for b in order if b.name not in used]
        if fresh:
            order, log = fresh, []       # start the fresh song from its top (Story reuse is fine)
    if kind not in BIG_POSTS and order:   # Radha 12/26 rules: a song plays all the way through across as many Stories
        last_used = {}                    # as it takes, then it's done. Next song = the one used longest ago (never-used
        for r in log:                     # first). A song already played never comes back while unplayed ones are left.
            last_used[r["song"]] = r["date"]
        songs = sorted(order, key=lambda b: (last_used.get(b.name, ""), b.name.lower()))
        plan, rows, k = [], [], 0
        b = songs[0]; pos = float(intro_end(b))
        for n in names:
            need = 9.0 if n.endswith(".mp4") else float(STORY_SECONDS)
            for _ in range(len(songs) + 1):
                if pos + need <= lens[b.name]:
                    break
                k += 1; b = songs[k % len(songs)]; pos = float(intro_end(b))   # song finished: next unplayed song
            plan.append((b, pos, need))
            rows.append({"date": day.isoformat(), "post": label, "story": n, "song": b.name, "from_sec": f"{pos:.0f}", "to_sec": f"{pos + need:.0f}"})
            pos += need
        if k >= len(songs):
            print("WARN every song got used today: some songs played twice. Radha needs to send more songs.")
        keep = [r for r in log if not (r["date"] == day.isoformat() and r["post"] == label)]
        with MUSIC_LOG.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=MUSIC_COLS); w.writeheader(); w.writerows(keep + rows)
        music_status(day, beats, keep + rows)
        return plan
    if log:                              # pick up where the last Story left off
        last = log[-1]
        names_sorted = [b.name for b in order]
        if last["song"] in names_sorted:
            i, pos = names_sorted.index(last["song"]), float(last["to_sec"])
    if pos == 0.0 and order:
        pos = float(intro_end(order[i]))   # a song starting fresh skips its slow intro
    plan, rows = [], []
    for n in names:
        need = 9.0 if n.endswith(".mp4") else float(STORY_SECONDS)
        for _ in range(len(order) + 1):
            if pos + need <= lens[order[i].name]:
                break
            i = (i + 1) % len(order); pos = float(intro_end(order[i]))   # song finished: next song, after its slow intro
        b = order[i]
        plan.append((b, pos, need))
        rows.append({"date": day.isoformat(), "post": label, "story": n, "song": b.name, "from_sec": f"{pos:.0f}", "to_sec": f"{pos + need:.0f}"})
        pos += need
    keep = [r for r in log if not (r["date"] == day.isoformat() and r["post"] == label)]
    with MUSIC_LOG.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=MUSIC_COLS); w.writeheader(); w.writerows(keep + rows)
    music_status(day, beats, keep + rows)
    return plan

MUSIC_STATUS = pathlib.Path(__file__).resolve().parent / "music-status.json"

def music_status(day, beats, log):
    """Radha 12/22: tell her when we're running low on music so she can send more. Read by the hub (Needs You)."""
    try:
        names = {b.name for b in beats}
        tags = json.loads(MUSIC_TAGS.read_text()) if MUSIC_TAGS.exists() else {}
        recent = {r["song"] for r in log if r["date"] >= (day - dt.timedelta(days=14)).isoformat()}
        big = {r["song"] for r in log if r["post"] in BIG_LABELS and r["date"] >= (day - dt.timedelta(days=28)).isoformat()}
        never = names - {r["song"] for r in log}
        fresh = names - recent
        weekend = {n for n in names if tags.get(n) is False} - big
        low = len(fresh) < 7 or len(weekend) < 3
        MUSIC_STATUS.write_text(json.dumps({
            "checked": day.isoformat(), "songs": len(names), "never_used": len(never),
            "not_used_2_weeks": len(fresh), "weekend_instrumentals_left": len(weekend), "low": low,
            "message": (f"Send more music: {len(fresh)} songs not used in 2 weeks, "
                        f"{len(weekend)} fresh instrumentals for the weekend post") if low else ""}, indent=1))
    except Exception as e:
        print("music status: skipped", e)

def season_note(day):
    m, d = day.month, day.day
    if (m == 12 and d >= 26) or (m == 1 and d == 1): return "Kwanzaa"
    if m == 12 and d == 31: return "New Year's Eve"
    if m == 12: return "Holiday season"
    if m == 2: return "Black History Month"
    if m == 6 and d == 19: return "Juneteenth"
    if m in (6, 7, 8): return "Summer in LA"
    return ""

_FONTS = None
def fonts():
    global _FONTS
    if _FONTS is None:
        _FONTS = {n: uri(ASSETS / n, "font/ttf") for n in ("Archivo-600.ttf", "Archivo-800.ttf", "ArchivoCond-800.ttf")}
        _FONTS["gel"] = uri(ASSETS / "gelasio.woff2", "font/woff2")
    return _FONTS

def css(w, h, day):
    k = day.toordinal() % 4   # the light shifts a little each day; the logo never changes
    gold_pos = ["0% 0%", "100% 0%", "0% 18%", "85% 6%"][k]
    ice_pos = ["100% 100%", "0% 100%", "100% 82%", "15% 96%"][k]
    f = fonts()
    return f"""
@font-face{{font-family:A;src:url({f['Archivo-600.ttf']});font-weight:600}}
@font-face{{font-family:A;src:url({f['Archivo-800.ttf']});font-weight:800}}
@font-face{{font-family:AC;src:url({f['ArchivoCond-800.ttf']});font-weight:800}}
@font-face{{font-family:G;src:url({f['gel']})}}
:root{{--navy:#080F1D;--panel:#101C2D;--surface:#17283D;--raised:#243D59;--ice:#D7EEFF;--rim:#89BDE2;--blue:#267BE4;--white:#F5F8FF;--muted:#BDCEE1;--gold:#FFD477}}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:{w}px;height:{h}px;overflow:hidden}}
body{{font-family:A,sans-serif;font-weight:600;color:var(--white);position:relative;
  background:radial-gradient(760px 520px at {gold_pos}, rgba(255,212,119,.20), transparent 70%),
             radial-gradient(900px 700px at {ice_pos}, rgba(38,123,228,.34), transparent 70%),
             radial-gradient(700px 500px at 50% 45%, rgba(215,238,255,.07), transparent 70%),
             linear-gradient(160deg,#080F1D 0%,#0B1D44 100%)}}
.glass{{background:linear-gradient(135deg,rgba(38,123,228,.30),rgba(16,28,45,.85) 55%,rgba(237,183,71,.18));
  border:1px solid rgba(137,189,226,.7);border-radius:26px;box-shadow:inset 0 1px 0 rgba(255,255,255,.25),0 0 24px rgba(38,123,228,.25)}}
.cta{{display:inline-block;white-space:nowrap;background:linear-gradient(180deg,#FFE7A8,#FFD477 55%,#E8A93A);color:#211706;border-radius:26px;
  font-family:A;font-weight:800;padding:18px 34px;font-size:32px;box-shadow:0 0 22px rgba(255,212,119,.35)}}
.pill{{display:inline-block;font-family:A;font-weight:800;text-transform:uppercase;letter-spacing:.22em;font-size:22px;
  padding:12px 22px;border-radius:999px;background:rgba(8,15,29,.75);border:1px solid rgba(215,238,255,.45);color:var(--ice)}}
.brandword{{font-family:G,Georgia,serif;text-shadow:0 0 22px rgba(215,238,255,.45);color:var(--ice)}}
.cond{{font-family:AC,A,sans-serif;font-weight:800}}
.dia{{width:.9em;height:.9em;filter:drop-shadow(0 0 10px rgba(255,212,119,.95));vertical-align:-.06em;margin-left:.04em}}
.four{{width:.95em;height:.92em;vertical-align:-.1em}}
.logo{{filter:drop-shadow(0 0 26px rgba(38,123,228,.45))}}
.handle{{color:var(--gold);font-weight:800}}
.muted{{color:var(--muted)}}
.bi{{width:46px;height:46px}}
.badge{{display:flex;align-items:center;gap:16px;padding:18px 30px;font-size:30px;font-weight:800;text-align:left}}
.badge small{{display:block;font-size:17px;font-weight:600;color:var(--muted);letter-spacing:.04em}}
"""

def doc(w, h, day, body):
    return f"<!doctype html><html><head><meta charset='utf-8'><style>{css(w,h,day)}</style></head><body>{body}</body></html>"

def flyer(art, top, bottom, side=56):
    """The organizer's flyer is the hero: as large as possible, never cropped (contain)."""
    return (f"<div class='glass' style='position:absolute;left:{side}px;right:{side}px;top:{top}px;bottom:{bottom}px;overflow:hidden;padding:14px'>"
            f"<div style=\"position:absolute;inset:-40px;background:url('{art}') center/cover;filter:blur(36px) brightness(.38) saturate(1.1)\"></div>"
            f"<img src='{art}' style='position:relative;display:block;width:100%;height:100%;object-fit:contain;border-radius:16px'></div>")

def _key(t):
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())

def dedupe(items):
    """The same event sometimes comes in twice (two submissions, slightly different titles/times): keep the first."""
    out = []
    for it in items:
        words = re.findall(r"[a-z0-9&]+", it["title"].lower())[:2]
        dup = any(_key(o["venue"]) == _key(it["venue"]) and _key(it["venue"])
                  and re.findall(r"[a-z0-9&]+", o["title"].lower())[:2] == words for o in out)
        if dup:
            print("same event twice, keeping one:", it["title"])
        else:
            out.append(it)
    return out

def look_fonts():
    f = fonts()
    return (f"@font-face{{font-family:A;src:url({f['Archivo-600.ttf']});font-weight:400 600}}"
            f"@font-face{{font-family:A;src:url({f['Archivo-800.ttf']});font-weight:700 900}}"
            f"@font-face{{font-family:P;src:url({uri(ASSETS / 'Pacifico-400.ttf', 'font/ttf')})}}")

def logo_only(art_uri):
    """Radha 12/16: a 'flyer' that is really a site logo (e.g. the Eventbrite wordmark on white) stays out of the montage."""
    try:
        import base64, io
        from PIL import Image, ImageStat
        raw = base64.b64decode(art_uri.split(",", 1)[1])
        im = Image.open(io.BytesIO(raw)).convert("L").resize((64, 64))
        px = list(im.getdata())
        white = sum(1 for v in px if v > 225) / len(px)
        return white > 0.55 or ImageStat.Stat(im).stddev[0] < 18
    except Exception:
        return False


KEEP_CAPS = {"LA", "DTLA", "NYE", "RB", "DJ", "DJS", "OC", "IE", "MC", "VIP", "EP", "BBQ", "NYC", "USA", "HBCU", "TV", "AM", "PM", "LGBTQ", "AKA"}

def tame(title):
    """Radha 12/19: ALL-CAPS titles read as shouting in a caption. Turn them into normal Title Case; short
    acronyms (LA, NYE, R&B, DJ, DTLA) stay as they are."""
    letters = [c for c in title if c.isalpha()]
    if not letters or sum(c.isupper() for c in letters) / len(letters) < 0.6:
        return title
    out = []
    for w in title.split(" "):
        core = "".join(c for c in w if c.isalpha())
        out.append(w if core.upper() in KEEP_CAPS or len(core) <= 1 else w[:1].upper() + w[1:].lower() if w[:1].isalpha()
                   else w[:1] + w[1:2].upper() + w[2:].lower())
    return " ".join(out)



# --- Radha 12/26: screenshots must never post uncropped ---
def screenshot_crop(data):
    """Radha 12/26: phone screenshots (Instagram, Eventbrite...) keep only the flyer/photo block.
    Returns (bytes, note). note='text-only' means there is no picture block worth showing."""
    import numpy as np
    from PIL import Image
    im = Image.open(io.BytesIO(data)).convert("RGB")
    w, h = im.size
    if h / w < 1.9:                       # not phone-screenshot shaped: leave real flyers alone
        return data, ""
    a = np.asarray(im.resize((200, int(200 * h / w))), dtype=np.int16)
    rows = a.std(axis=(1, 2)) + np.abs(np.diff(a, axis=1)).mean(axis=(1, 2))
    busy = rows > 18
    runs, start, gap = [], None, 0
    for y, b in enumerate(busy):
        if b:
            if start is None: start = y
            gap = 0; end = y
        elif start is not None:
            gap += 1
            if gap > 4: runs.append((start, end)); start = None
    if start is not None: runs.append((start, end))
    if not runs: return data, "text-only"
    s, e = max(runs, key=lambda r: r[1] - r[0])
    H = a.shape[0]
    if (e - s) < 0.25 * H: return data, "text-only"
    if (e - s) > 0.9 * H: return data, ""
    k = h / H
    y0, y1 = int(s * k), int((e + 1) * k)
    col = a[s:e+1]
    cb = (col.std(axis=(0, 2)) + np.abs(np.diff(col, axis=0)).mean(axis=(0, 2))) > 18
    xs = np.where(cb)[0]
    x0, x1 = (int(xs[0] * w / 200), int((xs[-1] + 1) * w / 200)) if len(xs) else (0, w)
    out = im.crop((x0, y0, x1, y1)); buf = io.BytesIO(); out.save(buf, "JPEG", quality=92)
    return buf.getvalue(), "cropped"

def art_from(data, title=""):
    """Every flyer goes through here: phone screenshots are cut down to the flyer; text-only screenshots are left out."""
    try:
        data, note = screenshot_crop(data)
    except Exception as err:
        print("crop check failed, using as is:", title, err); note = ""
    if note == "text-only":
        print("left out (screenshot with no flyer in it):", title); return None
    if note:
        print("screenshot cropped:", title)
    return uri(data, "image/jpeg")

def render(day, out, events, handles):
    from playwright.sync_api import sync_playwright
    out.mkdir(parents=True, exist_ok=True)
    for old in list(out.glob("*.jpg")) + list(out.glob("*.mp4")):
        old.unlink()
    logo = uri(ASSETS / "glass-mark.png", "image/png")
    date_short = fmt_short(day)
    note = season_note(day)
    w0, w1 = window(day, KIND)
    if KIND == "weekend":
        top_pill, big, sub = "This weekend · LA", "This weekend", fmt_range(w0, w1)
        head0 = f"The weekend ✦ {fmt_range(w0, w1, False)}"
    elif KIND == "ahead":
        top_pill, big, sub = "Coming up in LA · Plan ahead", "Coming up", fmt_range(w0, w1)
        head0 = f"Coming up in LA ✦ {fmt_range(w0, w1, False)}"
    else:
        top_pill, big, sub = "Today in LA" + (" · " + note if note else ""), None, date_short
        head0 = f"Today in LA ✦ {day.strftime('%A, %B')} {day.day}"
    items = []
    skip = skipped()
    for e in events:
        if e.get("id") in skip:
            print("left out on request:", e.get("title")); continue
        if BLOCK.search(" ".join(str(e.get(k) or "") for k in ("title", "venue", "description"))):
            continue
        art = e.get("_art")
        local = HERE / "flyers" / f"{e.get('id', '')}.jpg"   # Radha 12/18: a flyer saved here is used when Explore doesn't have one yet
        if not art and not e.get("artwork") and e.get("id") and local.exists():
            art = art_from(local.read_bytes(), e.get("title"))
        if not art and e.get("_image"):   # Radha 12/23: flyer saved in 4Us storage (already auto-cropped)
            try:
                art = art_from(get(e["_image"]), e.get("title"))
            except Exception as err:
                print("no flyer:", e.get("title"), err)
        if not art and e.get("artwork"):
            try:
                art = art_from(get("https://explore.4us.co" + e["artwork"]["url"]), e.get("title"))
            except Exception as err:
                print("no flyer:", e.get("title"), err)
        if not art:
            continue
        items.append({"id": e.get("id", ""), "title": clean(e["title"]), "time": hm(e["_start"]), "day": fmt_short(e["_start"].date()),
                      "venue": clean(e.get("venue") or e.get("city") or ""), "way": way_in(e),
                      "handle": handles.get(e.get("id", ""), "") or HANDLES_BY_NAME.get(series_key(e.get("title"), e.get("ticketUrl") or ""), "") or HANDLES_BY_NAME.get(series_key(e.get("title")), ""), "art": art, "hour": e["_start"].hour})
    items = dedupe(items)
    if KIND == "ahead":   # Radha 1/1/2027: Coming up only promotes events with an organizer tag (Muse picks come with theirs)
        items = [it for it in items if it["handle"]]
        if not items:
            print("Coming up: no tagged events, nothing to post")
    man = {"date": day.isoformat(), "carousel": [], "stories": [], "events": []}
    with sync_playwright() as p:
        br = p.chromium.launch()
        def shot(w, h, body, name):
            pg = br.new_page(viewport={"width": w, "height": h})
            pg.set_content(doc(w, h, day, body), wait_until="load")
            pg.wait_for_timeout(300)
            pg.screenshot(path=str(out / name), type="jpeg", quality=92)
            pg.close()
            return name
        def net_end(w, h, body, name):
            """Radha 12/16: the closing slide gets the living network moving behind it (a video; the still is kept as fallback)."""
            shot(w, h, body, name)
            if not VIDEO:
                return name
            import subprocess, tempfile
            uw, sc = (270, 4) if h < 1600 else (216, 5)
            uh = round(h / sc)
            netsvg = looks.net(uw, uh, day.toordinal() + 777, n=26)
            layer = (f"<div style='position:absolute;left:0;top:0;width:{uw}px;height:{uh}px;transform:scale({sc});transform-origin:0 0;z-index:0'>{netsvg}</div>"
                     "<script>const P=[...document.querySelectorAll('#net circle')].map((c,i)=>({c,x:+c.getAttribute('cx'),y:+c.getAttribute('cy'),p:i*1.7,s:.5+(i%5)*.12,r:6+(i%4)*2,g:c.getAttribute('fill')==='#FFC65A'}));"
                     "const L=[...document.querySelectorAll('#net line')].map(e=>({e,a:+e.dataset.a,b:+e.dataset.b}));"
                     "window.draw=function(t){P.forEach(q=>{const x=q.x+Math.sin(t*q.s+q.p)*q.r,y=q.y+Math.cos(t*q.s*.8+q.p)*q.r;q.c.setAttribute('cx',x.toFixed(1));q.c.setAttribute('cy',y.toFixed(1));q.cx=x;q.cy=y;"
                     "if(q.g)q.c.setAttribute('r',(2.2+Math.max(0,Math.sin(t*1.6+q.p))*1.2).toFixed(2));});"
                     "L.forEach(l=>{const a=P[l.a],b=P[l.b];l.e.setAttribute('x1',a.cx.toFixed(1));l.e.setAttribute('y1',a.cy.toFixed(1));l.e.setAttribute('x2',b.cx.toFixed(1));l.e.setAttribute('y2',b.cy.toFixed(1));"
                     "l.e.setAttribute('stroke-opacity',(.18+.16*(.5+.5*Math.sin(t*.9+l.a))).toFixed(3));});};</script>")
            pg = br.new_page(viewport={"width": w, "height": h})
            pg.set_content(doc(w, h, day, layer + f"<div style='position:absolute;inset:0;z-index:1'>{body}</div>"), wait_until="load")
            pg.wait_for_timeout(300)
            mp4 = name.replace(".jpg", "-live.mp4")
            try:
                with tempfile.TemporaryDirectory() as td:
                    for k in range(int(FPS * STORY_SECONDS)):
                        pg.evaluate(f"draw({k / FPS})")
                        pg.screenshot(path=f"{td}/f{k:04d}.jpg", type="jpeg", quality=88)
                    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{td}/f%04d.jpg",
                                    "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-shortest",
                                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                                    "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", str(out / mp4)], check=True)
            except Exception as err:
                print("closing slide video failed, using the still:", err); pg.close(); return name
            pg.close()
            return mp4
        W, H = 1080, 1350
        n = len(items)
        night = sum(1 for e in events if e['_start'].hour >= 17) >= max(1, len(events) / 2)
        def opener_html(part, parts, thumbs):
            cards = "".join(f"<div class='orb glass' style='background-image:url({t})'></div>" for t in thumbs)
            part_pill = f"<div class='pill' style='margin-top:26px;color:#211706;background:linear-gradient(180deg,#FFE7A8,#FFD477 55%,#E8A93A);border:0'>Part {part} of {parts}</div>" if parts > 1 else ""
            return f"""
<style>.orb{{position:absolute;left:0;top:0;width:172px;height:215px;border-radius:20px;background-size:cover;background-position:center;will-change:transform}}</style>
<div id='orbit' style='position:absolute;inset:0'>{cards}</div>
<img id='mark' class='logo' src='{logo}' style='position:absolute;left:400px;top:330px;width:280px;z-index:90'>
<div style='position:absolute;left:0;right:0;top:790px;text-align:center;z-index:95'>
  <div class='pill'>{html.escape(top_pill)}</div>
  <div class='cond' style='font-size:{150 if big is None else 132}px;line-height:.92;margin-top:28px;text-transform:uppercase'>{big or ('Tonight' if night else 'Today')}</div>
  <div class='cond' style='font-size:104px;line-height:1;color:var(--ice)'>{sub}</div>
  {part_pill}
  <div class='brandword' style='font-size:46px;margin-top:30px'>Yours · Ours · <span style='white-space:nowrap'>{FOUR}Us</span><span id='dia'>{DIA}</span></div>
</div>
<script>
const cards=[...document.querySelectorAll('.orb')];const N=cards.length;
const CX=540,CY=440,RX=440,RY=135,PERIOD=9;
window.draw=function(t){{
  cards.forEach((c,i)=>{{
    const a=((i+.5)/N)*Math.PI*2 + (t/PERIOD)*Math.PI*2 - Math.PI/2;
    const depth=(Math.sin(a)+1)/2;            // 0 = back, 1 = front
    const x=CX+Math.cos(a)*RX, y=CY+Math.sin(a)*RY;
    const sc=.55+.45*depth;
    c.style.transform=`translate(${{x-86}}px,${{y-107}}px) scale(${{sc}}) rotate(${{Math.cos(a)*-8}}deg)`;
    c.style.opacity=(.45+.55*depth).toFixed(3);
    c.style.zIndex= depth>.5 ? 80 : 10;
    c.style.filter= depth<.5 ? `blur(${{((.5-depth)*4).toFixed(2)}}px)` : 'none';
  }});
  const pulse=1+.22*Math.max(0,Math.sin(t*Math.PI*2/3))**8;   // the diamond hit
  const d=document.getElementById('dia'); if(d) d.style.display='inline-block', d.style.transform=`scale(${{pulse}})`;
  const m=document.getElementById('mark'); m.style.transform=`translateY(${{Math.sin(t*Math.PI*2/PERIOD)*6}}px)`;
}};
window.fan=function(){{
  const spread = N>1 ? Math.min(118, 46 + 9*(N-1)) : 0; const m=document.getElementById('mark');
  m.style.top='120px'; m.style.left='435px'; m.style.width='210px'; m.style.transform='none';
  cards.forEach((c,i)=>{{
    const th = N>1 ? -spread/2 + i*spread/(N-1) : 0;
    c.style.width='250px'; c.style.height='313px';
    c.style.transformOrigin='50% 190%';
    c.style.transform=`translate(415px,${{350 + Math.abs(th)*0.1}}px) rotate(${{th}}deg)`;
    c.style.opacity='1'; c.style.filter='drop-shadow(0 18px 30px rgba(0,0,0,.45))'; c.style.zIndex=10+i;
  }});
}};
window.draw(0);
</script>"""

        def opener_video(part, parts, thumbs, base):
            body = opener_html(part, parts, thumbs)
            pg = br.new_page(viewport={"width": W, "height": H})
            pg.set_content(doc(W, H, day, body), wait_until="load")
            pg.wait_for_timeout(400)
            pg.evaluate("fan()")
            pg.screenshot(path=str(out / f"{base}.jpg"), type="jpeg", quality=92)   # still cover: fanned deck of this post's events
            if VIDEO:
                # Radha 12/29: a fresh page for the video. Loading the same page again kept the old script ("cards" was already
                # declared), so the orbit never moved and one flyer sat stuck in the top-left corner.
                pg.close(); pg = br.new_page(viewport={"width": W, "height": H})
                pg.set_content(doc(W, H, day, body), wait_until="load")
                pg.wait_for_timeout(300)
                import subprocess, tempfile
                with tempfile.TemporaryDirectory() as td:
                    frames = int(FPS * DURATION)
                    for k in range(frames):
                        pg.evaluate(f"draw({k / FPS})")
                        pg.screenshot(path=f"{td}/f{k:04d}.jpg", type="jpeg", quality=88)
                    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{td}/f%04d.jpg",
                                    "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-shortest",
                                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                                    "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", str(out / f"{base}.mp4")], check=True)
            pg.close()

        import looks
        looks.GLASS = logo   # Radha 12/16: glass 4U = the real logo on the montage
        dayinfo = looks.Day(day, items, night)
        montage = [it for it in items if not logo_only(it["art"])] or items
        monday = looks.Day(day, montage, night); monday.n_all = len(items)
        LF = look_fonts()
        # Radha 12/17: daily posts + Stories in the app's look (applook_posts.py). POST_LOOK=classic brings the old one back;
        # if anything in the new look fails, that one piece falls back to the old look so the day still goes out.
        AP = None
        if KIND == "today" and items and os.environ.get("POST_LOOK", "app") == "app":
            try:
                import applook_posts as AP
                monday = looks.Day(day, [dict(it, art=AP.montage_art(it["art"])) for it in montage], night); monday.n_all = len(items)
                LF += f"@font-face{{font-family:AC;src:url({fonts()['ArchivoCond-800.ttf']});font-weight:400 900}}"
            except Exception as err:
                print("WARN app look unavailable, using the classic look:", str(err)[:200]); AP = None
        def app_piece(fn, *a):
            if not AP:
                return False
            try:
                fn(*a); return True
            except Exception as err:
                print("WARN app look failed for one piece, classic used:", str(err)[:200]); return False
        def look_cover(part, parts, base):
            name, body = looks.cover_collage(monday, part)   # Radha 12/16: first slide = moving collage of all the day's flyers
            if AP:
                body = AP.dress(body, looks.W, 15, day, f"Part {part} of {parts}" if parts > 1 else "")
            elif parts > 1:
                body = body.replace("<div id=\"in\"", f"<div style=\"position:absolute;right:12px;bottom:12px;z-index:5;background:{looks.GOLD};color:{looks.NAVY};border-radius:999px;padding:4px 9px;font:800 10px A,sans-serif\">Part {part} of {parts}</div><div id=\"in\"", 1)
            man.setdefault("looks", {})["cover"] = name
            pg = br.new_page(viewport={"width": W, "height": H})
            pg.set_content(looks.page(LF, looks.W, looks.H, 4, body, motion=True, hold=True), wait_until="load")   # cover stays whole (first frame is the post's thumbnail); the network moves
            pg.wait_for_timeout(400)
            pg.screenshot(path=str(out / f"{base}.jpg"), type="jpeg", quality=92)
            if VIDEO:
                import subprocess, tempfile
                with tempfile.TemporaryDirectory() as td:
                    for k in range(int(FPS * 6)):
                        pg.evaluate(f"draw({k / FPS})")
                        pg.screenshot(path=f"{td}/f{k:04d}.jpg", type="jpeg", quality=88)
                    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{td}/f%04d.jpg",
                                    "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-shortest",
                                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                                    "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", str(out / f"{base}.mp4")], check=True)
            pg.close()
        def look_shot(body, name):
            """A Story: the still (fallback) plus a video with the living network moving behind it."""
            pg = br.new_page(viewport={"width": 1080, "height": 1920})
            pg.set_content(looks.page(LF, looks.SW, looks.SH, 5, body, motion=True, hold=True), wait_until="load")   # Radha 12/15: everything on screen at once, no build-up
            pg.wait_for_timeout(300)
            pg.screenshot(path=str(out / name), type="jpeg", quality=92)
            if not VIDEO:
                pg.close(); return name
            import subprocess, tempfile
            mp4 = name.replace(".jpg", "-live.mp4")
            with tempfile.TemporaryDirectory() as td:
                for k in range(int(FPS * STORY_SECONDS)):
                    pg.evaluate(f"draw({k / FPS})")
                    pg.screenshot(path=f"{td}/f{k:04d}.jpg", type="jpeg", quality=88)
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{td}/f%04d.jpg",
                                "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-an", str(out / mp4)], check=True)
            pg.close()
            return mp4

        end = f"""
<div style='position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:80px'>
  <img class='logo' src='{logo}' style='width:360px'>
  <div class='brandword' style='font-size:84px;line-height:1.05;margin-top:60px'>Discover more on the app{DIA}</div>
  <div style='display:flex;gap:26px;margin-top:70px'>
    <div class='glass badge'>{APPLE}<div><small>Download on the</small>App Store</div></div>
    <div class='glass badge'>{PLAY}<div><small>Get it on</small>Google Play</div></div>
  </div>
</div>"""
        # Split big days into several carousel posts: every post keeps the cover; the end card is only on the last one.
        sizes = split_sizes(len(items)) if items else []   # a day with no events: nothing to post, and the build carries on
        parts = len(sizes)
        man["posts"] = []
        start = 0
        for pi, size in enumerate(sizes, 1):
            chunk = items[start:start + size]
            start += size
            base = f"post{pi}-00-opener"
            if KIND == "today":
                look_cover(pi, parts, base)
            else:
                opener_video(pi, parts, [it["art"] for it in chunk[:9]], base)
            first = base + ".mp4" if KIND == "today" and (out / f"{base}.mp4").exists() else base + ".jpg"   # Radha 12/15: the roll call opens on the moving cover
            post = {"part": pi, "of": parts, "slides": [first], "cover": base + ".jpg", "events": []}
            man["carousel"].append(base + ".jpg")

            for i, it in enumerate(chunk, 1):
              tag = f"<span class='handle'>{html.escape(it['handle'])}</span>" if it["handle"] else ""
              body = f"""
  <div style='position:absolute;top:44px;left:56px;right:56px;display:flex;justify-content:space-between;align-items:center'>
    <div class='pill'>{'Today · ' + date_short if KIND == 'today' else it['day']}</div><img class='logo' src='{logo}' style='height:74px'>
  </div>
  {flyer(it['art'], 140, 300)}
  <div class='glass' style='position:absolute;left:56px;right:56px;bottom:46px;height:230px;padding:30px 34px;display:flex;align-items:center;gap:26px'>
    <div style='flex:1;min-width:0'>
      <div class='cond' style='font-size:54px;line-height:1.02;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden'>{html.escape(it['title'])}</div>
      <div style='font-size:28px;margin-top:12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis'><span class='muted'>{it['time']} · {html.escape(it['venue'])}</span></div>
      <div style='font-size:28px;margin-top:6px'>{tag}</div>
    </div>
    <span class='cta'>{it['way']}</span>
  </div>"""
              name = f"post{pi}-{i:02d}.jpg"
              if not app_piece(lambda: AP.slide(items, start - size + i - 1, day, out / name)):
                  shot(W, H, body, name)
              post["slides"].append(name); post["events"].append(it["id"]); man["carousel"].append(name)
            if pi == parts:
                name = f"post{pi}-99-end.jpg"
                if app_piece(lambda: AP.ending(day, W, H, out / name, out / f"post{pi}-99-end-live.mp4" if VIDEO else None)):
                    name = f"post{pi}-99-end-live.mp4" if VIDEO else name
                else:
                    name = net_end(W, H, end, name)
                post["slides"].append(name); man["carousel"].append(f"post{pi}-99-end.jpg")
            man["posts"].append(post)
        SW, SH = 1080, 1920
        if KIND == "today" and items:
            oname, obody = looks.story_collage(monday)   # Radha 12/16: first Story = moving collage too
            if AP:
                obody = AP.dress(obody, looks.SW, 13, day)
            man.setdefault("looks", {})["story"] = oname
            man["stories"].append(look_shot(obody, "story-00-open.jpg"))
            for i in range(len(items)):
                still, film = f"story-{i + 1:02d}.jpg", f"story-{i + 1:02d}-live.mp4"
                if app_piece(lambda: AP.story(items, i, day, out / still, out / film if VIDEO else None, STORY_SECONDS)):
                    man["stories"].append(film if VIDEO else still)
                else:
                    man["stories"].append(look_shot(looks.story_event(dayinfo, i), still))
        elif VIDEO and (out / "post1-00-opener.mp4").exists():
            man["stories"].append("post1-00-opener.mp4")     # animated orbit opens the weekend / coming-up Story
        for i, it in enumerate([], 1):
            tag = f"<div class='handle' style='font-size:40px;margin-top:12px'>{html.escape(it['handle'])}</div>" if it["handle"] else ""
            body = f"""
<div style='position:absolute;top:84px;left:64px;right:64px;display:flex;justify-content:space-between;align-items:center'>
  <div class='pill' style='font-size:24px'>Today · {date_short}</div><img class='logo' src='{logo}' style='height:84px'>
</div>
{flyer(it['art'], 210, 520, 64)}
<div class='glass' style='position:absolute;left:64px;right:64px;bottom:150px;height:330px;padding:36px;text-align:center;display:flex;flex-direction:column;justify-content:center;align-items:center'>
  <div class='cond' style='font-size:62px;line-height:1.02;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden'>{html.escape(it['title'])}</div>
  <div class='muted' style='font-size:34px;margin-top:12px'>{it['time']} · {html.escape(it['venue'])}</div>
  {tag}
  <div style='margin-top:22px'><span class='cta'>{it['way']}</span></div>
</div>"""
            man["stories"].append(shot(SW, SH, body, f"story-{i:02d}.jpg"))
        if items and KIND == "today":
            end_s = f"""
<div style='position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:90px'>
  <img class='logo' src='{logo}' style='width:420px'>
  <div class='brandword' style='font-size:96px;line-height:1.05;margin-top:70px'>Discover more on the app{DIA}</div>
  <div style='display:flex;flex-direction:column;gap:24px;margin-top:80px'>
    <div class='glass badge' style='font-size:36px'>{APPLE}<div><small>Download on the</small>App Store</div></div>
    <div class='glass badge' style='font-size:36px'>{PLAY}<div><small>Get it on</small>Google Play</div></div>
  </div>
</div>"""
            if app_piece(lambda: AP.ending(day, SW, SH, out / "story-99-end.jpg", out / "story-99-end-live.mp4" if VIDEO else None)):
                man["stories"].append("story-99-end-live.mp4" if VIDEO else "story-99-end.jpg")
            else:
                man["stories"].append(net_end(SW, SH, end_s, "story-99-end.jpg"))
        br.close()
    with tempfile.TemporaryDirectory() as td:
        beats = load_beats(td) if VIDEO else []
        plan = plan_music(day, KIND, man["stories"], beats) if beats else None
        if plan:
            vids = []
            for name, (track, start, length) in zip(man["stories"], plan):
                mp4 = name.replace(".jpg", ".mp4") if name.endswith(".jpg") else name.replace(".mp4", "-music.mp4")
                story_video(out / name, track, out / mp4, start, length)
                vids.append(mp4)
            man["story_music"] = [f"{t.name} {s:.0f}-{s + l:.0f}s" for t, s, l in plan]
            man["stories"] = vids
            print("stories with music:", len(vids))
        else:                            # no songs yet: Stories go out silent, the orbit still made 9:16
            for k, name in enumerate(man["stories"]):
                if name.endswith(".mp4"):
                    story_916(out / name, out / name.replace(".mp4", "-story.mp4"))
                    man["stories"][k] = name.replace(".mp4", "-story.mp4")
    for f in out.glob("*-live.mp4"):          # silent working copies: the posted Stories are the -music / -story versions
        if f.name not in man["stories"] and not any(f.name in p.get("slides", []) for p in man.get("posts", [])):
            f.unlink()
    byid = {it["id"]: it for it in items}
    for post in man["posts"]:
        head = head0 + (f" · Part {post['part']} of {post['of']}" if post["of"] > 1 else "")
        lines = [head, ""]
        for eid in post["events"]:      # Radha 12/15: diamond bullets, just the name and the organizer's tag
            it = byid[eid]
            lines.append(f"🔸 {tame(it['title'])}" + (f" {it['handle']}" if it["handle"] else ""))   # Radha 12/20: always the host's @ right next to their event
        lines += ["", "Every event is on the 4Us app. Link in bio." if post["part"] == post["of"] else "Swipe through, then catch the next part ✦",
                  "", "#Made4Us #LosAngeles #LAevents #BlackLA #4Us" + (" #LAweekend" if KIND == "weekend" else " #SaveTheDate" if KIND == "ahead" else "")]
        post["caption"] = "\n".join(lines)
        tags = [byid[eid]["handle"] for eid in post["events"] if byid[eid]["handle"]]
        post["comment"] = ""   # Radha 12/20: hosts are now in the caption itself (and tagged on their slide), no extra comment
    man["events"] = [{k: it[k] for k in ("id", "title", "day", "time", "venue", "way", "handle")} for it in items]
    man["caption"] = man["posts"][0]["caption"] if man["posts"] else ""
    man["story_tags"] = ([""] if man["stories"] else []) + ([it["handle"] for it in items] if KIND == "today" else [])
    man["kind"] = KIND
    (out / "manifest.json").write_text(json.dumps(man, indent=1))
    def media(x):
        return (f"<video src='{x}' autoplay muted loop playsinline></video>" if x.endswith(".mp4") else f"<img src='{x}' loading='lazy'>")
    posts_html = "".join(f"<h2>Carousel post {p['part']} of {p['of']} ({len(p['slides'])} slides)</h2><div class='row'>{''.join(media(x) for x in p['slides'])}</div>"
                         f"<pre>{html.escape(p['caption'])}</pre>" for p in man.get("posts", []))
    (out / "index.html").write_text(f"""<!doctype html><meta charset='utf-8'><meta name='robots' content='noindex'>
<meta name='viewport' content='width=device-width,initial-scale=1'><title>4Us posts · {day}</title>
<style>body{{background:#080F1D;color:#F5F8FF;font:16px system-ui;margin:0;padding:20px}}h2{{margin:28px 0 10px}}
.row{{display:flex;gap:12px;overflow-x:auto;padding-bottom:10px}}.row img,.row video{{height:440px;border-radius:12px}}
pre{{white-space:pre-wrap;background:#101C2D;padding:16px;border-radius:12px}}</style>
<h1>4Us posts preview · {day.strftime('%A %b')} {day.day}</h1><p>Test mode: nothing has been posted. The first slide of each post is the animated cover.</p>
{posts_html}
<h2>Stories ({len(man['stories'])})</h2><div class='row'>{''.join(media(x) for x in man['stories'])}</div>
<p>Organizers tagged: {html.escape(', '.join(h for h in man['story_tags'] if h) or 'none found yet')}</p>""")
    print(json.dumps({"date": day.isoformat(), "events": len(items), "carousel": len(man["carousel"]), "stories": len(man["stories"])}))
    return man

# Radha 12/23: the old explore.4us.co server went down and nothing posted. Events now come from the 4Us database
# (Supabase) when the old feed doesn't answer; only public, published events (same rule as the app).
SB_URL = "https://gcjzdqdzbodxauoafsib.supabase.co"
SB_KEY = os.environ.get("SUPABASE_PUBLIC_KEY", "")
FLYER_OK = re.compile(r"^https://(gcjzdqdzbodxauoafsib\.supabase\.co/storage/v1/object/public/|img\.evbuc\.com/|cdn\.evbuc\.com/|"
                      r"dice-media\.imgix\.net/|images\.discotech\.me/|([a-z0-9-]+\.)?posh\.vip/)")

def supabase_feed(a, b):
    lo = dt.datetime.combine(a, dt.time(0), LA).astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")
    hi = dt.datetime.combine(b + dt.timedelta(days=1), dt.time(4), LA).astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")
    q = urllib.parse.urlencode([("select", "id,title,venue,address,starts_at,ends_at,external_link,kind,free,description,image_url"),
                                ("status", "eq.published"), ("visibility", "eq.public"),
                                ("starts_at", "gte." + lo), ("starts_at", "lt." + hi), ("order", "starts_at"), ("limit", "500")])
    req = urllib.request.Request(f"{SB_URL}/rest/v1/events?{q}", headers={"apikey": SB_KEY, "User-Agent": "4Us-social/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        rows = json.loads(r.read())
    out = []
    for x in rows:
        img = x.get("image_url") or ""
        out.append({"id": "sb" + str(x["id"]), "title": x.get("title") or "", "startAt": x["starts_at"], "endAt": x.get("ends_at"),
                    "venue": x.get("venue") or "", "address": x.get("address") or "", "description": x.get("description") or "",
                    "ticketUrl": x.get("external_link") or "", "kind": "free" if x.get("free") else (x.get("kind") or ""),
                    "_image": img if FLYER_OK.match(img) else None})
    print("events from the 4Us database:", len(out))
    return {"events": out}

def events_for(day):
    a, b = window(day, KIND)
    try:
        feed = json.loads(get(FEED))
        if not feed.get("events"):
            raise ValueError("empty feed")
    except Exception as err:
        print("old Explore feed not answering (", err, "): using the 4Us database")
        feed = supabase_feed(a, b)
    evs = []
    for e in feed.get("events", []):
        try:
            s = dt.datetime.fromisoformat(e["startAt"].replace("Z", "+00:00")).astimezone(LA)
        except Exception:
            continue
        if a <= s.date() <= b:
            # Radha 12/23: when a day is built late, events that already ended are left out
            try:
                end = dt.datetime.fromisoformat((e.get("endAt") or "").replace("Z", "+00:00")) if e.get("endAt") else s + dt.timedelta(hours=4)
                if end < dt.datetime.now(LA):
                    continue
            except Exception:
                pass
            e["_start"] = s
            evs.append(e)
    return sorted(evs, key=lambda e: e["_start"])

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=dt.datetime.now(LA).date().isoformat())
    ap.add_argument("--out", default=str(HERE / "preview"))
    a = ap.parse_args()
    d = dt.date.fromisoformat(a.date)
    folder = d.isoformat() + ("" if KIND == "today" else "-" + KIND)
    render(d, pathlib.Path(a.out) / folder, events_for(d), load_handles())
