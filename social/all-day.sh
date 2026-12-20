#!/usr/bin/env bash
# Posts the day's Stories (6 to 9 AM, Radha 12/20) and the carousel (after Radha's Approve, or at 11 AM) on time, checking every 10 minutes.
# Stops after $1 minutes (GitHub's job limit) or at 9 PM LA. Safe to overlap: the robot never double-posts.
LIMIT_MIN=${1:-340}; START=$(date +%s)
cd "$(dirname "$0")/.."
while :; do
  H=$(TZ=America/Los_Angeles date +%-H)
  [ "$H" -ge 21 ] && { echo "Day done."; exit 0; }
  if [ "$H" -ge 6 ]; then
    git pull -q --ff-only 2>/dev/null || true          # picks up a PAUSE_DAILY or fixes pushed during the day
    echo "== $(TZ=America/Los_Angeles date '+%-I:%M %p')"
    python social/post.py story || echo "this round failed, trying again next round"
    # Radha 12/15: Thursday noon = the presenter Reel (it never double-posts)
    # Radha 12/17: one try per run, and never once social/reels/<day>/POSTED exists (it reposted 6 times after a delete)
    if [ -z "$REEL_TRIED" ] && [ "$(TZ=America/Los_Angeles date +%u)" = 4 ] && [ "$H" -ge 12 ] && [ -f "social/reels/$(TZ=America/Los_Angeles date +%F)/reel.json" ] && [ ! -f "social/reels/$(TZ=America/Los_Angeles date +%F)/POSTED" ]; then
      REEL_TRIED=1
      python social/post.py weekend || echo "reel failed; not retrying this run"
    fi
  fi
  [ $(( ($(date +%s) - START) / 60 + 10 )) -ge "$LIMIT_MIN" ] && { echo "Handing over to the next part."; exit 0; }
  sleep 600
done
