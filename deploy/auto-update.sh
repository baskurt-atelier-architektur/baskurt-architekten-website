#!/bin/bash
# Laeuft alle 5 Minuten (baskurt-update.timer): gibt es auf GitHub eine neue
# Version der Webseite, wird sie mit install.sh installiert. Sonst passiert nichts.
set -uo pipefail
GH=baskurt-atelier-architektur/baskurt-architekten-website
DIR=/var/lib/baskurt-update; mkdir -p "$DIR"
SHA=$(curl -fsS --max-time 20 -H 'Accept: application/vnd.github.sha' "https://api.github.com/repos/$GH/commits/main") || exit 0
[[ "$SHA" =~ ^[0-9a-f]{40}$ ]] || exit 0
[ "$SHA" = "$(cat "$DIR/sha" 2>/dev/null)" ] && exit 0
[ "$SHA" = "$(cat "$DIR/fehler" 2>/dev/null)" ] && exit 0
TMP=$(mktemp)
curl -fsSL --max-time 60 -o "$TMP" "https://raw.githubusercontent.com/$GH/$SHA/deploy/install.sh" || { rm -f "$TMP"; exit 0; }
echo "$(date '+%F %T') neue Version $SHA" >> /var/log/baskurt-update.log
if REPO_REF=$SHA bash "$TMP" >> /var/log/baskurt-update.log 2>&1; then
  echo "$SHA" > "$DIR/sha"; echo "$(date '+%F %T') installiert" >> /var/log/baskurt-update.log
else
  echo "$SHA" > "$DIR/fehler"; echo "$(date '+%F %T') FEHLER, alte Version bleibt online" >> /var/log/baskurt-update.log
fi
rm -f "$TMP"
