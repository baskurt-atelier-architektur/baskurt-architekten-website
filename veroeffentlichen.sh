#!/bin/bash
# Baut die Webseite aus dieser Quelle und legt sie in den main-Zweig.
# Aufruf:  bash veroeffentlichen.sh /pfad/zum/main-checkout "Was geaendert wurde"
# Der Server holt neue Versionen innerhalb von 5 Minuten selbst (baskurt-update.timer).
set -euo pipefail
Q=$(cd "$(dirname "$0")" && pwd); MAIN=${1:?Pfad zum main-Checkout}; MSG=${2:-Webseite aktualisiert}
cd "$Q"
[ -d out/img ] && [ -n "$(ls out/img)" ] || python3 make_images.py
python3 build.py
cd "$MAIN"
find . -mindepth 1 -maxdepth 1 ! -name .git ! -name README.md -exec rm -rf {} +
cp -a "$Q/out/." .
mkdir -p deploy && cp -a "$Q/deploy/." deploy/
git add -A
git diff --cached --quiet && { echo "Keine Aenderung."; exit 0; }
git commit -qm "$MSG" && git push -q origin HEAD:main && echo "Veroeffentlicht: $(git rev-parse --short HEAD)"
