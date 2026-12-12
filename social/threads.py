#!/usr/bin/env python3
"""Posts today's Threads line from the 4Us Content Calendar (Google Sheet, Calendar tab, published as CSV).

Only rows whose "Threads status" is Ready are posted. Set a row to Hold in the sheet to skip that day.
Env: THREADS_TOKEN (secret), CALENDAR_CSV (published Calendar tab), LIVE_POSTING=1 to actually post.
"""
import csv, datetime as dt, io, json, os, sys, time, urllib.parse, urllib.request, zoneinfo

LA = zoneinfo.ZoneInfo("America/Los_Angeles")
TOKEN = os.environ.get("THREADS_TOKEN", "").strip().strip('"').strip("'")
CAL = os.environ.get("CALENDAR_CSV", "")
LIVE = os.environ.get("LIVE_POSTING") == "1"
API = "https://graph.threads.net/v1.0"

def call(method, path, **params):
    params["access_token"] = TOKEN
    data = urllib.parse.urlencode(params).encode()
    url = f"{API}/{path}" + ("" if method == "POST" else "?" + data.decode())
    req = urllib.request.Request(url, data=data if method == "POST" else None, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise SystemExit(f"Threads said no ({e.code}): {e.read().decode()[:300]}")

def todays_row(day):
    with urllib.request.urlopen(CAL + ("&" if "?" in CAL else "?") + f"t={int(time.time())}", timeout=30) as r:
        rows = list(csv.DictReader(io.StringIO(r.read().decode("utf-8"))))
    for row in rows:
        d = (row.get("Date") or "").strip()
        try:
            parsed = dt.date.fromisoformat(d) if "-" in d else dt.datetime.strptime(d, "%m/%d/%Y").date()
        except ValueError:
            continue
        if parsed == day:
            return row
    return None

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "post"
    if not TOKEN:
        print("No Threads key saved yet (THREADS_TOKEN). Skipping."); return
    me = call("GET", "me", fields="id,username")
    print("Threads account: @" + me.get("username", "?"))
    if mode == "check":
        return
    day = dt.datetime.now(LA).date()
    row = todays_row(day)
    if not row:
        print("No calendar row for", day); return
    text = (row.get("Threads post") or "").strip()
    status = (row.get("Threads status") or "").strip().lower()
    if not text or status != "ready":
        print("Nothing to post today (status:", status or "blank", ")"); return
    recent = call("GET", f"{me['id']}/threads", fields="text", limit="10").get("data", [])
    if any((t.get("text") or "").strip() == text for t in recent):
        print("Already posted today's line."); return
    if not LIVE:
        print("LIVE_POSTING is off: would post:\n" + text); return
    c = call("POST", f"{me['id']}/threads", media_type="TEXT", text=text[:500])
    time.sleep(5)
    pub = call("POST", f"{me['id']}/threads_publish", creation_id=c["id"])
    print("Posted to Threads:", pub.get("id"))

if __name__ == "__main__":
    main()
