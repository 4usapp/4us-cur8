"""Radha 12/26: no silent Reels or promo Stories. Puts a song from her Story Beats folder under
  - today's count Reel  (python reel_music.py reel <day> <path/to/count-reel.mp4>)
  - one-off promo Stories that have no sound of their own  (python reel_music.py promos <day>)
Same song rules as the daily Stories: the song used longest ago (never-used first), never one already
playing today, skipping its slow intro. Every use goes in social/music-log.csv.
Writes <reel>-music.txt next to the Reel once it has sound: the robot only posts a Reel that has it."""
import csv, json, pathlib, subprocess, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import render


def has_audio(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True)
    return bool(r.stdout.strip())


def pick(day, label, length, beats, log):
    """(track, start) for `length` seconds. Reuses what this post got before (a rebuild)."""
    byname = {b.name: b for b in beats}
    for r in log:
        if r["date"] == day and r["post"] == label and r["song"] in byname:
            return byname[r["song"]], float(r["from_sec"])
    last = {}
    for r in log:
        last[r["song"]] = max(last.get(r["song"], ""), r["date"])
    today = {r["song"] for r in log if r["date"] == day}
    songs = sorted(beats, key=lambda b: (last.get(b.name, ""), b.name.lower()))
    for b in [b for b in songs if b.name not in today] + songs:
        at = float(render.intro_end(b))
        if at + length <= render.media_seconds(b) - 1:
            return b, at
        if length <= render.media_seconds(b) - 1:
            return b, 0.0
    return None, 0.0


def write_log(rows):
    log = render.music_log()
    keys = {(r["date"], r["post"], r["story"]) for r in rows}
    keep = [r for r in log if (r["date"], r["post"], r["story"]) not in keys]
    with render.MUSIC_LOG.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=render.MUSIC_COLS); w.writeheader(); w.writerows(keep + rows)


def mux(video, track, start, length, dst):
    fade = f"afade=t=in:d=0.3,afade=t=out:st={max(0.1, length - 1.2)}:d=1.2"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-ss", f"{start:.2f}", "-t", f"{length:.2f}", "-i", str(track),
                    "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-af", fade,
                    "-t", f"{length:.2f}", "-movflags", "+faststart", str(dst)], check=True)


def beats():
    return sorted(render.BEATS_CACHE.glob("*.m4a")) if render.BEATS_CACHE.exists() else []


# Radha 12/27: Kwanzaa posts get groovy, jazzy songs she picks. Any song in the Story Beats folder whose
# name starts with "Kwanzaa" is used for the Kwanzaa cards and for the daily Reel Dec 26 to Jan 1.
# No such songs yet: the usual rotation.
def is_kwanzaa_song(b):
    return b.name.lower().startswith("kwanzaa")


def kwanzaa_day(day):
    return day[5:] >= "12-26" or day[5:] == "01-01"


def for_kwanzaa(bs):
    ks = [b for b in bs if is_kwanzaa_song(b)]
    return ks or bs


def reel(day, path):
    path = pathlib.Path(path)
    ok = path.with_name(path.stem + "-music.txt")
    if not path.exists():
        return
    if has_audio(path):
        ok.write_text("ok"); return
    bs = beats()
    if not bs:
        print("reel music: no songs cached; the Reel stays unposted"); return
    length = render.media_seconds(path)
    if kwanzaa_day(day):
        bs = for_kwanzaa(bs)
    track, at = pick(day, "Daily Reel", length, bs, render.music_log())
    if not track:
        print("reel music: no song long enough"); return
    tmp = path.with_name(path.stem + ".tmp.mp4")
    mux(path, track, at, length, tmp)
    tmp.replace(path)
    ok.write_text(track.name)
    write_log([{"date": day, "post": "Daily Reel", "story": path.name, "song": track.name, "from_sec": f"{at:.0f}", "to_sec": f"{at + length:.0f}"}])
    print("reel music:", track.name, f"{at:.0f}-{at + length:.0f}s")


def promos(day):
    bs = beats()
    if not bs:
        print("promo music: no songs cached"); return
    rows = []
    for promo in sorted((HERE.parent / "promo").glob("*/promo.json")):
        d = promo.parent; p = json.loads(promo.read_text())
        if not p.get("stories_only") or (d / "STORIES_POSTED").exists():
            continue
        kw = d.name.startswith("kwanzaa")
        use = for_kwanzaa(bs) if kw else bs
        for s in p.get("stories", []):
            src = d / s["file"]; dst = d / s["file"].replace(".mp4", "-music.mp4")
            if dst.exists() and kw and any(is_kwanzaa_song(b) for b in use):
                had = [r["song"] for r in render.music_log() if r["post"] == "Promo " + d.name]
                if not had or not had[-1].lower().startswith("kwanzaa"):
                    dst.unlink()   # made before her Kwanzaa songs arrived: redo it with one of them
            if not src.exists() or dst.exists() or has_audio(src):
                continue
            length = render.media_seconds(src) or 7.0
            track, at = pick(day, "Promo " + d.name, length, use, render.music_log() + rows)
            if not track:
                continue
            mux(src, track, at, length, dst)
            rows.append({"date": day, "post": "Promo " + d.name, "story": s["file"], "song": track.name, "from_sec": f"{at:.0f}", "to_sec": f"{at + length:.0f}"})
            print("promo music:", d.name, s["file"], "->", track.name)
    if rows:
        write_log(rows)


def presenter(day):
    """Radha 12/30: a never-used instrumental under the presenter's voice (voice stays on top).
    Writes social/reels/<day>/reel-music.mp4 (served, not committed); the robot posts that one when it exists."""
    d = HERE.parent / "reels" / day; j = d / "reel.json"
    if not j.exists() or (d / "POSTED").exists():
        return
    r = json.loads(j.read_text()); src = d / r["video"]; dst = d / "reel-music.mp4"
    if r.get("music") == "added":   # the song is already under her voice
        return
    if not src.exists() or dst.exists():
        return
    bs = beats()
    tags = render.song_tags(bs) if bs else {}
    inst = [b for b in bs if tags.get(b.name) is False] or bs
    if not inst:
        print("presenter music: no songs cached"); return
    length = render.media_seconds(src)
    track, at = pick(day, "Presenter Reel", length, inst, render.music_log())
    if not track:
        print("presenter music: no song long enough"); return
    fc = (f"[1:a]atrim={at:.2f}:{at + length:.2f},asetpts=PTS-STARTPTS,volume=0.16,afade=t=in:d=0.8,"
          f"afade=t=out:st={max(0.1, length - 2.0):.2f}:d=2.0[m];[0:a][m]amix=inputs=2:duration=first:normalize=0[a]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-i", str(track), "-filter_complex", fc,
                    "-map", "0:v:0", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(dst)], check=True)
    write_log([{"date": day, "post": "Presenter Reel", "story": "reel.mp4", "song": track.name, "from_sec": f"{at:.0f}", "to_sec": f"{at + length:.0f}"}])
    print("presenter music:", track.name, f"{at:.0f}-{at + length:.0f}s")


if __name__ == "__main__":
    if sys.argv[1] == "presenter":
        presenter(sys.argv[2]); sys.exit()
    if sys.argv[1] == "reel":
        reel(sys.argv[2], sys.argv[3])
    else:
        promos(sys.argv[2])
