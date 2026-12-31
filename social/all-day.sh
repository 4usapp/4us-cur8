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
    # Radha 12/22: timed posts run here (this job is started by the Pi at 4:05 AM and stays on all day), not on
    # GitHub's own timer, which can start hours late. One try per job; the robot itself never double-posts.
    NOW=$(TZ=America/Los_Angeles date +%H%M); DOW=$(TZ=America/Los_Angeles date +%u); TODAY=$(TZ=America/Los_Angeles date +%F)
    due() { [ "$NOW" -ge "$1" ] && [ "$NOW" -lt $(( $1 + 200 )) ]; }      # from the set time until 2 hours after
    if [ -z "$AHEAD_TRIED" ] && [ "$DOW" = 1 ] && due 1211; then AHEAD_TRIED=1; python social/post.py ahead || echo "coming-up post failed"; fi
    # Threads: every 3 days at 11:23 AM (same steady count as before)
    if [ -z "$THREADS_TRIED" ] && due 1123 && [ $(( $(date +%s) / 86400 % 3 )) = 0 ] && [ -n "$THREADS_KEY_PASS" ] && [ -f social/threads_token.enc ]; then
      THREADS_TRIED=1
      ( THREADS_TOKEN=$(openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -a -A -pass env:THREADS_KEY_PASS -in social/threads_token.enc) && echo "::add-mask::$THREADS_TOKEN" && export THREADS_TOKEN && python social/threads.py post ) || echo "Threads post failed"
    fi
    if [ -f social/timed-posts.txt ]; then
      while read -r D T M; do
        case "$D" in ''|\#*) continue ;; esac
        T=${T/:/}; K="TRIED_${M//[^a-zA-Z0-9]/_}"
        if [ "$D" = "$TODAY" ] && [ -z "${!K}" ] && due "$((10#$T))"; then eval "$K=1"; python social/post.py "$M" || echo "timed post $M failed"; fi
      done < social/timed-posts.txt
    fi
    # Radha 12/31: at the end of the day the robot's daily grid posts come down (presenter videos and brand posts stay)
    if [ -z "$CLEAN_TRIED" ] && due 2050; then CLEAN_TRIED=1; python social/post.py cleanup-today || echo "clean-up failed"; fi
    # Radha 12/15: Thursday noon = the presenter Reel, or the weekend carousel when there is no Reel (it never double-posts)
    # Radha 12/17: one try per run, and never once social/reels/<day>/POSTED exists (it reposted 6 times after a delete)
    if [ -z "$REEL_TRIED" ] && [ "$(TZ=America/Los_Angeles date +%u)" = 4 ] && due 1211 && [ ! -f "social/reels/$(TZ=America/Los_Angeles date +%F)/POSTED" ]; then
      REEL_TRIED=1
      python social/post.py weekend || echo "reel failed; not retrying this run"
    fi
  fi
  [ $(( ($(date +%s) - START) / 60 + 10 )) -ge "$LIMIT_MIN" ] && { echo "Handing over to the next part."; exit 0; }
  sleep 600
done
