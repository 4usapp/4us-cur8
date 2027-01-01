#!/usr/bin/env python3
"""4Us posting robot: publishes the day's slides (built by render.py, served on cur8.4us.co) to Instagram.

Modes:
  check     -> confirms the Instagram key works and prints the account name (posts nothing)
  carousel  -> posts today's carousel post(s); Part 1..N go out a few minutes apart
  story     -> posts the Story whose turn it is this hour (one per hour from STORY_START_HOUR)
Safety: nothing posts unless LIVE_POSTING=1. Each post is recorded in a "posted" marker on Instagram's
side by checking our own recent media captions/timestamps, so a repeated run doesn't double-post.
"""
import pathlib, datetime as dt, json, os, re, sys, time, urllib.parse, urllib.request, zoneinfo

LA = zoneinfo.ZoneInfo("America/Los_Angeles")
GRAPH = "https://graph.instagram.com/v23.0"
SITE = os.environ.get("SITE", "https://cur8.4us.co/social/preview")
TOKEN = os.environ.get("IG_ACCESS_TOKEN", "").strip().strip('"').strip("'").strip()
if TOKEN.startswith("EAA"):          # a Facebook-login key: use the Facebook Graph host + the linked IG account
    GRAPH = "https://graph.facebook.com/v23.0"
LIVE = os.environ.get("LIVE_POSTING") == "1"
STORY_START_HOUR = int(os.environ.get("STORY_START_HOUR", "10"))
IG_USER_ID = os.environ.get("IG_USER_ID", "17841466366017781")   # @made.4us.co (was @4us.app)
STORY_END_HOUR = int(os.environ.get("STORY_END_HOUR", "20"))

def api(method, path, **params):
    params["access_token"] = TOKEN
    data = urllib.parse.urlencode(params).encode()
    url = f"{GRAPH}/{path}"
    req = urllib.request.Request(url + ("?" + data.decode() if method == "GET" else ""), data=None if method == "GET" else data, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        raise SystemExit(f"Instagram said no ({e.code}): {body[:400]}")

def wait_ready(cid, tries=40):
    for _ in range(tries):
        st = api("GET", cid, fields="status_code,status").get("status_code")
        if st == "FINISHED":
            return
        if st in ("ERROR", "EXPIRED"):
            raise SystemExit(f"media {cid} failed: {st}")
        time.sleep(6)
    raise SystemExit(f"media {cid} never finished")

MIN_EVENTS = 1   # Radha 12/15: post every day, even a one-event day (it gets its own one-event looks)

def manifest(day):
    with urllib.request.urlopen(f"{SITE}/{day}/manifest.json?t={int(time.time())}", timeout=30) as r:
        return json.loads(r.read())

def already_posted(marker, me):
    """True if a recent post/story of ours already carries this marker in its caption (carousels only)."""
    media = api("GET", f"{me}/media", fields="caption,timestamp", limit="15").get("data", [])
    return any(marker in (m.get("caption") or "") for m in media)

APPROVE_URL = os.environ.get("APPROVE_URL", "https://script.google.com/macros/s/AKfycbzuC9xOXTgU1VC-r_2gywqym7rI1M189WLcGsRrhyF980_gMJ1RvA_Ar_MdHSawdqFY/exec")
FALLBACK_HOUR = int(os.environ.get("CAROUSEL_FALLBACK_HOUR", "11"))

def carousel_ok(day, now):
    if (pathlib.Path(__file__).parent / f"CAROUSEL_HOLD_{day}").exists():   # held while a rebuilt carousel is checked
        print("carousel held for", day); return False
    """Radha 12/16: the day's carousel posts once she taps Approve in the hub; with no tap it posts at 11 AM as built (was 2 PM until Dec 20)."""
    if now.hour >= FALLBACK_HOUR:
        return True
    try:
        with urllib.request.urlopen(f"{APPROVE_URL}?a=postok&d={day.isoformat()}&t={int(time.time())}", timeout=30) as r:
            ok = bool(json.loads(r.read().decode()).get("approved"))
    except Exception as e:
        print("could not check approval:", str(e)[:120]); ok = False
    if not ok:
        print(f"carousel waiting for approval (posts by itself at {FALLBACK_HOUR}:00)")
    return ok

# Radha 12/20: words the flyer reader sometimes mistakes for an Instagram name ("SUNSET ROOFTOP @property").
NOT_HANDLES = {"property", "context", "type", "media", "import", "venue", "location", "tba", "tbd", "rsvp", "tickets", "ticket", "link", "linkinbio", "bio",
               "everyone", "here", "instagram", "ig", "dm", "info", "events", "event", "party", "la", "losangeles"}

def good_handle(h):
    h = (h or "").strip().lstrip("@").lower()
    return h if re.fullmatch(r"[a-z0-9._]{2,30}", h) and h not in NOT_HANDLES and not h.startswith("4us") and "made.4us" not in h else ""

def slide_handle(name, post, handles):
    """postN-0K.jpg is the K-th event of that post."""
    m = re.match(r"post\d+-(\d+)\.jpg$", name)
    if not m or int(m.group(1)) < 1 or int(m.group(1)) > len(post.get("events", [])):
        return ""
    return good_handle(handles.get(post["events"][int(m.group(1)) - 1], ""))

def post_carousels(day, man, me, folder=None):
    folder = folder or str(day)
    posted = 0
    for post in man.get("posts", []):
        marker = post["caption"].split("\n")[0]       # e.g. "Today in LA ✦ Saturday, December 12 · Part 1 of 2"
        # Radha 12/19: match on the date + part only, so a new headline style can never post the same day twice
        key = marker.split("✦", 1)[-1].strip()
        done = pathlib.Path(f"/tmp/4us-posted-{folder}-{post['part']}-of-{post['of']}")
        if done.exists():                             # Radha 12/19: posted once in this run: a delete or archive never brings it back
            print("already posted this run:", key)
            continue
        if already_posted(key, me):
            print("already posted:", marker)
            continue
        children = []
        handles = {e["id"]: e.get("handle", "") for e in man.get("events", [])}
        for name in post["slides"]:
            url = f"{SITE}/{folder}/{name}"
            if name.endswith(".mp4"):
                c = api("POST", f"{me}/media", media_type="VIDEO", video_url=url, is_carousel_item="true")
            else:
                c = None
                h = slide_handle(name, post, handles)
                if h:   # Radha 12/20: tag the host right on their event's slide, so the post shows on their profile too
                    try:
                        c = api("POST", f"{me}/media", image_url=url, is_carousel_item="true",
                                user_tags=json.dumps([{"username": h, "x": 0.5, "y": 0.85}]))
                        print("tagged", "@" + h, "on", name)
                    except SystemExit as e:
                        print("tag skipped for", "@" + h, "(", str(e)[:120], ")")
                if c is None:
                    c = api("POST", f"{me}/media", image_url=url, is_carousel_item="true")
            children.append(c["id"])
        for cid in children:
            wait_ready(cid)
        car = api("POST", f"{me}/media", media_type="CAROUSEL", children=",".join(children), caption=post["caption"])
        wait_ready(car["id"])
        pub = api("POST", f"{me}/media_publish", creation_id=car["id"])
        print("posted carousel part", post["part"], "of", post["of"], pub.get("id"))
        if pub.get("id"):
            done.write_text(pub["id"])
        if post.get("comment") and pub.get("id"):     # Radha 12/19: tag the hosts in our own first comment
            try:
                print("tag comment", api("POST", f"{pub['id']}/comments", message=post["comment"]).get("id"))
            except BaseException as e:       # api() exits on an Instagram error; a failed comment must not stop the posts
                print("tag comment skipped:", e)
        posted += 1
        time.sleep(90)
    return posted

# Radha 12/29: promo / Kwanzaa / coming-up Stories are not part of the day's event Stories. They used to be counted as if
# they were, so the robot thought one event Story was already up and skipped it (Monday Night Vibes went missing).
def extra_file(day):
    return pathlib.Path(f"/tmp/4us-extra-stories-{day}")

def note_extra(pub, day=None):
    sid = (pub or {}).get("id") if isinstance(pub, dict) else pub
    if sid:
        with open(extra_file(day or dt.datetime.now(LA).date()), "a") as f:
            f.write(str(sid) + "\n")

def stories_posted_today(me, day):
    """How many of the day's event Stories @made.4us.co has up from today (LA time), leaving out promo / extra Stories.
    GitHub sometimes skips a scheduled run, so each run catches up."""
    try:
        data = api("GET", f"{me}/stories", fields="id,timestamp").get("data", [])
    except SystemExit as e:
        print("could not read today's Stories:", str(e)[:150]); return None
    extra = set(extra_file(day).read_text().split()) if extra_file(day).exists() else set()
    n = 0
    for x in data:
        ts = dt.datetime.strptime(x["timestamp"][:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc).astimezone(LA)
        n += ts.date() == day and str(x.get("id")) not in extra
    return n

STORY_CAP = int(os.environ.get("STORY_CAP", "18"))
def publish_room(me, reserve=0):
    """Radha 1/1: Instagram allows a fixed number of robot posts per 24 hours (Stories count). True if there is room
    beyond `reserve` posts. If Instagram won't say, assume there is room."""
    try:
        r = api("GET", f"{me}/content_publishing_limit", fields="quota_usage,config")
        d = (r.get("data") or [{}])[0]
        used = int(d.get("quota_usage") or 0); total = int((d.get("config") or {}).get("quota_total") or 50)
        print(f"Instagram posts in the last 24h: {used} of {total}")
        return used < total - reserve
    except SystemExit as e:
        print("could not read the posting limit:", str(e)[:120]); return True

def post_story(day, man, me, hour):
    if (pathlib.Path(__file__).parent / f"STORIES_HOLD_{day}").exists():   # Radha 12/16: today's Stories stay as they are
        print("Stories held for", day); return
    stories = man.get("stories", [])[:STORY_CAP]       # Radha 1/1: cap Stories so Instagram's daily post limit never blocks the feed
    if not publish_room(me, reserve=8):
        print("Stories paused: keeping room under Instagram's daily post limit for feed posts"); return
    slots = STORY_END_HOUR - STORY_START_HOUR + 1
    per = max(1, -(-len(stories) // slots))          # busy days: a few Stories per hour so all fit
    slot = hour - STORY_START_HOUR
    if slot < 0:
        print("too early for Stories"); return
    due = min(len(stories), (min(slot, slots - 1) + 1) * per)
    # Running behind (late start, skipped runs): one Story per run, so they go out ~20 minutes apart instead of all at once.
    due_now = due
    done = stories_posted_today(me, day)
    if done is None:
        return
    # Radha 12/20: Instagram's list can lag behind (and leaves out Stories she deleted), which made the robot re-post the
    # same Stories. Count what THIS run already posted too, and never post one twice.
    mark = pathlib.Path(f"/tmp/4us-stories-{day}")
    done = max(done, int(mark.read_text() or 0) if mark.exists() else 0)
    if done >= due:
        print(f"Stories up to date ({done} of {len(stories)})"); return
    step = 1 if due - done > per else per
    if hour > STORY_END_HOUR:        # Radha 12/20: running late (GitHub started late), catch up 3 at a time
        step = max(step, 3)
    for idx in range(done, min(due, done + step)):
        try:
            post_one_story(day, man, me, idx)
            mark.write_text(str(idx + 1))
        except SystemExit as e:                     # one bad Story must not block the rest
            name = stories[idx]
            print("Story failed:", name, str(e)[:200])
            still = name.replace("-music.mp4", ".jpg").replace("-story.mp4", ".jpg").replace(".mp4", ".jpg").replace("-live.jpg", ".jpg")
            if still != name:
                print("posting its still picture instead:", still)
                man["stories"][idx] = still
                post_one_story(day, man, me, idx)
                mark.write_text(str(idx + 1))

def post_one_story(day, man, me, idx, folder=None):
    stories = man.get("stories", [])
    name = stories[idx]
    url = f"{SITE}/{folder or day}/{name}"
    params = {"media_type": "STORIES", ("video_url" if name.endswith(".mp4") else "image_url"): url}
    tags = man.get("story_tags", [])
    if idx < len(tags) and tags[idx]:
        params["user_tags"] = json.dumps([{"username": tags[idx].lstrip("@")}])
    try:
        c = api("POST", f"{me}/media", **params)
    except SystemExit as e:
        if "user_tags" in params:           # if a tag is rejected (private/unknown account), post without it
            print("tag refused, posting without it:", e)
            params.pop("user_tags")
            c = api("POST", f"{me}/media", **params)
        else:
            raise
    wait_ready(c["id"])
    pub = api("POST", f"{me}/media_publish", creation_id=c["id"])
    if folder:                        # the weekend / coming-up cover Story is extra, not one of the day's event Stories
        note_extra(pub)
    print("posted story", name, pub.get("id"))

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "check"
    if not TOKEN:
        raise SystemExit("No Instagram key saved yet (IG_ACCESS_TOKEN).")
    kind = "Instagram-login" if TOKEN.startswith("IG") else "Facebook-login" if TOKEN.startswith("EAA") else "unknown"
    print(f"Key type: {kind}, {len(TOKEN)} characters")
    if GRAPH.startswith("https://graph.facebook.com") and IG_USER_ID:
        try:
            info = api("GET", IG_USER_ID, fields="username")
            me = {"user_id": IG_USER_ID, "username": info.get("username", "?")}
            print("Instagram account:", "@" + me["username"])
            return me if mode == "_me" else finish(mode, me)
        except SystemExit as e:
            print("direct account lookup failed:", str(e)[:200])
    if GRAPH.startswith("https://graph.facebook.com"):
        pages = api("GET", "me/accounts", fields="name,instagram_business_account{id,username}").get("data", [])
        ig = next((p["instagram_business_account"] for p in pages if p.get("instagram_business_account")), None)
        if not ig:
            raise SystemExit("This Facebook key has no Instagram business account linked.")
        me = {"user_id": ig["id"], "username": ig.get("username", "?")}
    else:
        me = api("GET", "me", fields="user_id,username")
    print("Instagram account:", "@" + me.get("username", "?"))
    finish(mode, me)

def finish(mode, me):
    if mode == "check":
        return
    if mode == "prepare":   # proves posting permission: builds a Story draft and does NOT publish it
        day = dt.datetime.now(LA).date()
        man = manifest(day.isoformat())
        first = man['stories'][0]
        c = api("POST", f"{me['user_id']}/media", media_type="STORIES", **{("video_url" if first.endswith(".mp4") else "image_url"): f"{SITE}/{day}/{first}"})
        wait_ready(c["id"])
        print("Draft ready (not published): posting permission works")
        return
    if mode.startswith("discover:"):      # Radha 12/29: read-only test: can we read an organizer's public posts / a hashtag?
        who = mode.split(":", 1)[1]
        if who.startswith("#"):
            try:
                h = api("GET", "ig_hashtag_search", user_id=me["user_id"], q=who[1:]).get("data", [{}])[0].get("id")
                r = api("GET", f"{h}/recent_media", user_id=me["user_id"], fields="caption,permalink,timestamp", limit="5")
                print("hashtag OK:", len(r.get("data", [])), "posts;", [x.get("permalink") for x in r.get("data", [])][:3])
            except SystemExit as e:
                print("hashtag NOT allowed:", str(e)[:300])
            return
        try:
            r = api("GET", me["user_id"], fields=f"business_discovery.username({who}){{username,media.limit(5){{caption,permalink,timestamp}}}}")
            m = r.get("business_discovery", {}).get("media", {}).get("data", [])
            print("discovery OK:", who, len(m), "posts;", [(x.get("timestamp"), (x.get("caption") or "")[:60]) for x in m][:3])
        except SystemExit as e:
            print("discovery NOT allowed:", str(e)[:300])
        return
    if mode in ("cleanup", "cleanup-today"):     # Radha 12/31: daily feed posts come off the grid once their day is over
        return cleanup_feed(me["user_id"], include_today=(mode == "cleanup-today"))
    if mode.startswith("promo:"):
        return post_promo(mode.split(":", 1)[1], me["user_id"])
    now = dt.datetime.now(LA)
    day = now.date()
    if mode in ("weekend", "ahead"):
        if (pathlib.Path(__file__).parent / "PAUSE_DAILY").exists():
            print("Paused (social/PAUSE_DAILY). Skipping", mode); return
        return post_extra(mode, day, me)
    man = manifest(day.isoformat())
    # Radha 12/15: new looks are in, daily carousel + Stories publish automatically (PAUSE_DAILY file pauses them again)
    if (pathlib.Path(__file__).parent / "PAUSE_DAILY").exists():
        print("Daily posts are paused (social/PAUSE_DAILY). Skipping", mode); return
    if len(man.get("events", [])) < MIN_EVENTS:
        print(f"Only {len(man.get('events', []))} events today (minimum {MIN_EVENTS}). Skipping", mode); return
    if not LIVE:
        print("LIVE_POSTING is off: would post", mode, "for", day)
        return
    if mode == "carousel":
        if carousel_ok(day, now):
            post_carousels(day, man, me["user_id"])
    elif mode == "story":
        # Radha 12/26: no more daily carousels. The day's events go out as ONE Reel (on the grid too since 12/28),
        # after her Approve in the hub or at 11 AM, and as single-event Stories tagging each organizer.
        if now.hour >= 9 and carousel_ok(day, now):
            post_daily_reel(day, me["user_id"])
        post_story(day, man, me["user_id"], now.hour)

def post_daily_reel(day, me):
    if (pathlib.Path(__file__).parent / "DAILY_REEL_HOLD").exists():   # Radha 12/26: hold until she decides Reels vs carousel
        print("daily Reel on hold (social/DAILY_REEL_HOLD)"); return
    mark = pathlib.Path(f"/tmp/4us-daily-reel-{day}")
    if mark.exists():
        return
    try:
        evs = json.loads(urllib.request.urlopen(f"{SITE}/{day}/count-reel.json?t={int(time.time())}", timeout=30).read())
    except Exception as e:
        print("no daily Reel built for", day, str(e)[:100]); return
    try:   # Radha 12/26: never post a silent Reel
        urllib.request.urlopen(f"{SITE}/{day}/count-reel-music.txt?t={int(time.time())}", timeout=30).read()
    except Exception:
        print("daily Reel has no song yet: not posting"); return
    n = len(evs)
    head = f"{n} LA events today in {n} seconds"
    if (pathlib.Path(__file__).parent / "newera" / f"{day}.mp4").exists():   # Radha 12/30: New Era daily Reels, Dec 31 - Jan 3
        head = f"Welcome to the New Era: {n} LA events today"
    if already_posted(head[:60], me):
        mark.write_text("1"); print("daily Reel already posted"); return
    lines = [f"🔸 {x['title']} {x['handle']}".rstrip() for x in evs if x.get("handle")][:20]
    cap = (f"{head} ✨\nEvery one is on the 4Us app. Save this and send it to your crew 👇\n\n" + "\n".join(lines) +
           "\n\nThrowing something? Drop it in the Box: link in bio.\n\n#Made4Us #WhereCultureConnects #LAevents #BlackLA")
    c = api("POST", f"{me}/media", media_type="REELS", video_url=f"{SITE}/{day}/count-reel.mp4", caption=cap,
            share_to_feed="true", thumb_offset="900")   # Radha 12/28: daily Reel shows on the grid too
    wait_ready(c["id"], tries=80)
    print("posted daily Reel", api("POST", f"{me}/media_publish", creation_id=c["id"]).get("id"))
    mark.write_text("1")

PROMO_SITE = os.environ.get("PROMO_SITE", "https://cur8.4us.co/social/promo")

def post_promo(name, me):
    """Radha 12/17: a one-off promo set (social/promo/<name>/promo.json): the carousel, then its Stories in order
    (with the song the site build put under each one, else the silent video). Run by hand: post.yml, mode promo:<name>."""
    if not re.fullmatch(r"[a-z0-9-]{1,40}", name):
        raise SystemExit("bad promo name")
    d = pathlib.Path(__file__).parent / "promo" / name
    p = json.loads((d / "promo.json").read_text())
    if p.get("hold"):                                   # Radha 12/17: sets she hasn't approved never post
        raise SystemExit(f"promo {name} is on hold: {p['hold']}")
    if not LIVE:
        print("LIVE_POSTING is off: would post promo", name); return
    site = f"{PROMO_SITE}/{name}"
    if p.get("reel"):                                    # Radha 12/21: a one-off ad posted as a regular (unpaid) Reel
        if (d / "POSTED").exists():
            print("promo reel already went out (POSTED file)"); return
        marker = p["caption"].split("\n")[0][:60]
        if already_posted(marker, me):
            print("promo reel already posted"); return
        c = api("POST", f"{me}/media", media_type="REELS", video_url=f"{site}/{p['reel']}", caption=p["caption"], share_to_feed="true")
        wait_ready(c["id"], tries=80)
        print("posted promo reel", api("POST", f"{me}/media_publish", creation_id=c["id"]).get("id"))
        return
    if p.get("video_carousel"):                          # Radha 12/26: carousel of video slides, each with its own tags
        if (d / "POSTED").exists():
            print("promo carousel already went out (POSTED file)"); return
        marker = p["caption"].split("\n")[0][:60]
        if already_posted(marker, me):
            print("promo carousel already posted"); return
        kids = []
        for sl in p["slides"]:
            base = {"media_type": "VIDEO", "video_url": f"{site}/{sl['file']}", "is_carousel_item": "true"}
            tags = [{"username": h.lstrip("@")} for h in sl.get("tags", [])]   # video slides: no tag position
            try:
                c = api("POST", f"{me}/media", **base, user_tags=json.dumps(tags)) if tags else api("POST", f"{me}/media", **base)
            except SystemExit as e:
                print("tag refused, slide without it:", str(e)[:200]); c = api("POST", f"{me}/media", **base)
            kids.append(c["id"])
        for k in kids:
            wait_ready(k, tries=80)
        car = api("POST", f"{me}/media", media_type="CAROUSEL", children=",".join(kids), caption=p["caption"])
        wait_ready(car["id"])
        print("posted promo carousel", api("POST", f"{me}/media_publish", creation_id=car["id"]).get("id"))
        return
    if p.get("stories_only"):                            # Radha 12/24: a Stories-only set, each Story with its own tags
        if (d / "STORIES_POSTED").exists():
            print("promo Stories already went out"); return
        for s in p["stories"]:
            f = s["file"]; fm = f.replace(".mp4", "-music.mp4")   # Radha 12/26: no silent Stories: the song version when the build made one
            if (d / fm).exists() or (d / f).exists():
                try:
                    urllib.request.urlopen(urllib.request.Request(f"{site}/{fm}", method="HEAD"), timeout=30); f = fm
                except Exception:
                    pass
            base = {"media_type": "STORIES", "video_url": f"{site}/{f}"}
            tags = [{"username": h.lstrip("@")} for h in s.get("tags", [])]
            try:
                c = api("POST", f"{me}/media", **base, user_tags=json.dumps(tags)) if tags else api("POST", f"{me}/media", **base)
            except SystemExit as e:
                print("tags rejected, posting without them:", str(e)[:200])
                c = api("POST", f"{me}/media", **base)
            wait_ready(c["id"], tries=80)
            pub = api("POST", f"{me}/media_publish", creation_id=c["id"]); note_extra(pub)
            print("posted promo story", s["file"], pub.get("id"))
            time.sleep(20)
        return
    marker = p["caption"].split("\n")[0][:60]
    if already_posted(marker, me):
        print("promo carousel already posted")
    else:
        kids = [api("POST", f"{me}/media", image_url=f"{site}/{s}", is_carousel_item="true")["id"] for s in p["slides"]]
        for k in kids:
            wait_ready(k)
        car = api("POST", f"{me}/media", media_type="CAROUSEL", children=",".join(kids), caption=p["caption"])
        wait_ready(car["id"])
        print("posted promo carousel", api("POST", f"{me}/media_publish", creation_id=car["id"]).get("id"))
    if (d / "STORIES_POSTED").exists():
        print("promo Stories already went out"); return
    for s in p.get("stories", []):
        name_m = s.replace(".mp4", "-music.mp4")
        try:
            urllib.request.urlopen(urllib.request.Request(f"{site}/{name_m}", method="HEAD"), timeout=30); s = name_m
        except Exception:
            print("no music version for", s, "(posting the silent one)")
        c = api("POST", f"{me}/media", media_type="STORIES", video_url=f"{site}/{s}")
        wait_ready(c["id"])
        pub = api("POST", f"{me}/media_publish", creation_id=c["id"]); note_extra(pub)
        print("posted promo story", s, pub.get("id"))
        time.sleep(20)

DAILY_HEADS = ("Today in LA ✦", "The weekend ✦", "Coming up in LA ✦", "Welcome to the New Era:", "Habari gani?", "Kwanzaa day ")
DAILY_RE = re.compile(r"^\d+ LA (Christmas )?events( today| tonight)? in \d+ seconds")
def is_daily(cap):
    first = (cap or "").split("\n")[0].strip()
    return first.startswith(DAILY_HEADS) or bool(DAILY_RE.match(first))
def cleanup_feed(me, include_today=False):
    """Radha 12/31: delete the robot's daily grid posts (daily carousels, countdown Reels, Kwanzaa cards) from past days.
    Presenter videos, pinned/brand posts and anything else are never touched."""
    today = dt.datetime.now(LA).date()
    after, gone, kept = None, 0, 0
    while True:
        q = dict(fields="id,caption,timestamp,media_product_type", limit="50")
        if after: q["after"] = after
        r = api("GET", f"{me}/media", **q)
        for m in r.get("data", []):
            d = dt.datetime.strptime(m["timestamp"][:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc).astimezone(LA).date()
            old = d < today or (include_today and d <= today)
            if is_daily(m.get("caption")) and old:
                try:
                    api("DELETE", m["id"]); gone += 1
                    print("deleted", d, (m.get("caption") or "").split("\n")[0][:60])
                except SystemExit as e:
                    print("could not delete", m["id"], str(e)[:200])
                    if gone == 0: return
                time.sleep(2)
            else:
                kept += 1
        after = r.get("paging", {}).get("cursors", {}).get("after")
        if not after or not r.get("paging", {}).get("next"): break
    print(f"clean-up done: {gone} deleted, {kept} kept")

REELS_SITE = os.environ.get("REELS_SITE", "https://cur8.4us.co/social/reels")

def post_reel(day, me):
    """Radha 12/15: on Thursdays the approved presenter video (social/reels/<date>/) goes out as a Reel
    with its own cover and caption, and a collab invite to the presenter. It replaces the auto weekend carousel."""
    d = pathlib.Path(__file__).parent / "reels" / str(day)
    if not (d / "reel.json").exists():
        return False
    if (d / "POSTED").exists():          # Radha 12/17: once out, never again (even if it is deleted from Instagram)
        print("reel already went out today (POSTED file)"); return True
    r = json.loads((d / "reel.json").read_text())
    if str(r.get("approved_by", "")).upper().startswith("PENDING"):   # Radha 12/26: nothing goes out before she approves it
        print("presenter Reel waiting for Radha's approval"); return True
    marker = r["caption"].split("\n")[1][:60]
    if already_posted(marker, me):
        print("reel already posted"); return True
    vid = r["video"]
    try:   # Radha 12/30: the version with a song under her voice, when the site has it
        urllib.request.urlopen(f"{REELS_SITE}/{day}/reel-music.mp4", timeout=30).close(); vid = "reel-music.mp4"
    except Exception:
        pass
    params = dict(media_type="REELS", video_url=f"{REELS_SITE}/{day}/{vid}", caption=r["caption"], share_to_feed="true")
    if r.get("cover"): params["cover_url"] = f"{REELS_SITE}/{day}/{r['cover']}"
    if r.get("collaborators"): params["collaborators"] = json.dumps(r["collaborators"])
    if r.get("user_tags"):               # Radha 12/30: everyone in the Reel gets tagged
        params["user_tags"] = json.dumps([{"username": h.lstrip("@")} for h in r["user_tags"][:20]])
    c = None
    for drop in (None, "user_tags", "collaborators"):   # a refused tag or collab invite never stops the Reel
        if drop: params.pop(drop, None)
        try:
            c = api("POST", f"{me}/media", **params); break
        except SystemExit as e:
            print("Reel create refused" + (f" (without {drop})" if drop else "") + ":", str(e)[:200])
    if c is None:
        raise SystemExit("Reel could not be created")
    wait_ready(c["id"], tries=80)
    pub = api("POST", f"{me}/media_publish", creation_id=c["id"])
    print("posted reel", pub.get("id"))
    (d / "POSTED").write_text(str(pub.get("id")))
    for s in r.get("stories", []):       # Radha 12/30: Story version, one per event, each tagging its own people
        base = {"media_type": "STORIES", "video_url": f"{REELS_SITE}/{day}/{s['file']}"}
        tags = [{"username": h.lstrip("@")} for h in s.get("tags", [])]
        try:
            c = api("POST", f"{me}/media", **base, user_tags=json.dumps(tags)) if tags else api("POST", f"{me}/media", **base)
        except SystemExit as e:
            print("story tags refused, posting without them:", str(e)[:200]); c = api("POST", f"{me}/media", **base)
        wait_ready(c["id"], tries=80)
        p2 = api("POST", f"{me}/media_publish", creation_id=c["id"]); note_extra(p2)
        print("posted presenter story", s["file"], p2.get("id"))
        time.sleep(20)
    return True

def post_extra(kind, day, me):
    """Weekend roll call (Thursdays) and Coming up (Mondays): carousel(s), then the animated cover as one Story."""
    if kind == "weekend" and (pathlib.Path(__file__).parent / "reels" / str(day) / "reel.json").exists():
        if not LIVE:
            print("LIVE_POSTING is off: would post the presenter Reel for", day); return
        post_reel(day, me["user_id"]); return
    folder = f"{day}-{kind}"
    man = manifest(folder)
    if not man.get("posts"):
        print("no events for", kind); return
    if not LIVE:
        print("LIVE_POSTING is off: would post", kind, "for", day); return
    if post_carousels(day, man, me["user_id"], folder) and man.get("stories"):
        post_one_story(day, man, me["user_id"], 0, folder)

if __name__ == "__main__":
    main()
