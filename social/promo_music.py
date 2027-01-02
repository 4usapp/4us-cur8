"""Radha 12/17: one-off promo sets (social/promo/<name>/) get a song under each Story, like the daily Stories.
Runs in the site build, where the Story Beats are cached; writes <story>-music.mp4 next to each Story (served, not committed)."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import render

def main():
    beats = sorted(render.BEATS_CACHE.glob("*.m4a")) if render.BEATS_CACHE.exists() else []
    if not beats:
        print("promo music: no songs cached, Stories stay silent"); return
    for promo in sorted((pathlib.Path(__file__).parent / "promo").glob("*/promo.json")):
        d = promo.parent; p = json.loads(promo.read_text())
        if p.get("stories_only") and not p.get("add_music"):   # Radha 12/24: these Stories already carry their own songs
            continue
        # Radha 1/2/27: a set can name its song (a never-used one from the Story Beats folder)
        track = next((b for b in beats if b.name == p.get("song")), None) or beats[sum(map(ord, d.name)) % len(beats)]
        at = render.intro_end(track) if hasattr(render, "intro_end") else 0
        for name in p.get("stories", []):
            name = name["file"] if isinstance(name, dict) else name
            src = d / name; dst = d / name.replace(".mp4", "-music.mp4")
            if not src.exists() or dst.exists():
                continue
            length = max(3.0, render.media_seconds(src) or 6.0)
            if at + length > render.media_seconds(track) - 1:
                at = 0
            render.story_video(src, track, dst, at, length)
            print("promo music:", d.name, name, "->", track.name, f"{at:.0f}-{at+length:.0f}s")
            at += length

if __name__ == "__main__":
    main()
