# Monday ad batch (Radha 12/15): renders the ads for the week that starts NEXT Monday, so she approves 1-2 weeks ahead.
# 14 pieces a week, rotating through every kept piece and mixing the looks; each ad gets a different song from the
# 4Us Story Beats folder (its strongest part), so the music rotates like the Stories.
#   python ads/kit/weekly.py [YYYY-MM-DD monday]   -> ads/out/<week>/ (videos, carousel slides, list.json)
import datetime as dt, json, os, pathlib, sys, tempfile, zoneinfo
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[1] / "social"))
import engine
PER_WEEK = 14
FIRST = dt.date(2026, 12, 21)

def batch_for(week_start):
    D, skip = engine.pieces()
    kept = [k for k in D if k not in skip]
    by_look = {}
    for k in kept:
        by_look.setdefault(D[k].get('l', ''), []).append(k)
    order, looks = [], list(by_look.values())          # deal one from each look in turn, so a week never looks the same
    while any(looks):
        for g in looks:
            if g: order.append(g.pop(0))
    i = max(0, (week_start - FIRST).days // 7) * PER_WEEK
    return [order[(i + j) % len(order)] for j in range(PER_WEEK)], D

def main():
    today = dt.datetime.now(zoneinfo.ZoneInfo("America/Los_Angeles")).date()
    week = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else today + dt.timedelta(days=7 - today.weekday())
    ids, D = batch_for(week)
    out = HERE.parent / "out" / week.isoformat(); out.mkdir(parents=True, exist_ok=True)
    songs = []
    try:
        import render
        songs = render.load_beats(tempfile.mkdtemp())
    except Exception as e:
        print("songs: none found, using the default bed", e)
    listing = []
    for j, k in enumerate(ids):
        P = D[k]; song = start = None
        if songs and P['f'] != 'CAROUSEL':
            song = songs[(week.toordinal() // 7 + j) % len(songs)]
            try: start = render.best_start(song, engine.DUR)
            except Exception: start = 0.0
        engine.render_piece(P, str(out), str(song) if song else None, start or 0.0)
        listing.append({"n": P['n'], "name": engine.slug(P), "size": P['f'], "hook": P.get('hook') or P.get('h'),
                        "song": pathlib.Path(song).stem if song else "default bed"})
        print("done", k, flush=True)
    (out / "list.json").write_text(json.dumps({"week_of": week.isoformat(), "ads": listing}, indent=1))

if __name__ == "__main__":
    main()
