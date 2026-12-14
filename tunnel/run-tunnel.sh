#!/bin/sh
# Keep one tunnel process alive; only request a new URL after it exits.
set -u
child=""
stop() {
  if [ -n "$child" ]; then kill "$child" 2>/dev/null || true; wait "$child" 2>/dev/null || true; fi
  exit 0
}
trap stop TERM INT
# Back off instead of repeatedly requesting new quick tunnels on HTTP 429.
delay=30
while :; do
  started=$(date +%s)
  cloudflared tunnel --no-autoupdate --metrics 0.0.0.0:2000 --url http://gateway:8080 &
  child=$!
  wait "$child"
  code=$?
  child=""
  elapsed=$(( $(date +%s) - started ))
  if [ "$elapsed" -ge 600 ]; then delay=30; fi
  echo "DeckFlow tunnel exited (status $code). Retrying in ${delay}s." >&2
  sleep "$delay" &
  child=$!
  wait "$child"
  child=""
  delay=$((delay * 2))
  if [ "$delay" -gt 300 ]; then delay=300; fi
done
