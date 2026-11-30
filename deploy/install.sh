#!/bin/bash
# Installiert oder aktualisiert baskurt-architekten.de auf dem IONOS-VPS.
# leuchtseite.de und mein-ki-architekt.de werden nicht verändert.
set -euo pipefail
GH=baskurt-atelier-architektur/baskurt-architekten-website
# Version: vom automatischen Update uebergeben, sonst aktuellen Stand von GitHub holen
SHA=${REPO_REF:-$(curl -fsS -H 'Accept: application/vnd.github.sha' "https://api.github.com/repos/$GH/commits/main" || echo main)}
REPO=https://codeload.github.com/$GH/tar.gz/$SHA
WEB=/var/www/baskurt-architekten
CF=/etc/caddy/Caddyfile
TS=$(date +%Y%m%d-%H%M%S)
echo "== 1/6 Sicherung der Caddy-Einstellungen nach /root/caddy-backup-$TS"
cp -a /etc/caddy "/root/caddy-backup-$TS"
ls -1dt /root/caddy-backup-* 2>/dev/null | tail -n +11 | xargs -r rm -rf
echo "== 2/6 Webseite laden"
TMP=$(mktemp -d)
curl -fsSL "$REPO" | tar xz -C "$TMP"
SRC=$(find "$TMP" -mindepth 1 -maxdepth 1 -type d | head -1)
rm -rf "$WEB.neu"; mkdir -p "$WEB.neu"
cp -a "$SRC"/. "$WEB.neu"/; rm -rf "$WEB.neu/deploy" "$WEB.neu/README.md"
chmod -R a+rX "$WEB.neu"
if [ -d "$WEB" ]; then rm -rf "$WEB.alt"; mv "$WEB" "$WEB.alt"; fi
mv "$WEB.neu" "$WEB"
echo "== 3/6 Caddy-Block einsetzen (nur baskurt-architekten.de)"
python3 - "$CF" "$SRC/deploy/Caddyfile" <<'PY'
import sys, re
cf, blk = sys.argv[1], open(sys.argv[2]).read().strip()
t = open(cf).read()
t = re.sub(r'\n?# BEGIN baskurt-architekten\n.*?# END baskurt-architekten\n?', '\n', t, flags=re.S)
t = t.rstrip() + '\n\n# BEGIN baskurt-architekten\n' + blk + '\n# END baskurt-architekten\n'
open(cf, 'w').write(t)
PY
if ! caddy validate --config "$CF" --adapter caddyfile >/tmp/caddy-validate.log 2>&1; then
  cat /tmp/caddy-validate.log; cp -a "/root/caddy-backup-$TS"/. /etc/caddy/
  echo "FEHLER: Caddy-Konfiguration ungueltig, alte Einstellungen wiederhergestellt."; exit 1
fi
echo "== 4/6 Formular-Dienst"
mkdir -p /opt/baskurt-architekten
cp "$SRC/deploy/anfrage.py" /opt/baskurt-architekten/anfrage.py
cp "$SRC/deploy/baskurt-anfrage.service" /etc/systemd/system/baskurt-anfrage.service
systemctl daemon-reload
if [ -f /etc/baskurt-anfrage.env ]; then
  systemctl enable baskurt-anfrage >/dev/null 2>&1; systemctl restart baskurt-anfrage
else
  echo "   Postfach noch nicht eingerichtet: spaeter mit  bash /root/mail.sh"
fi
echo "   Automatisches Update einrichten"
install -m 755 "$SRC/deploy/auto-update.sh" /usr/local/sbin/baskurt-update
cp "$SRC/deploy/baskurt-update.service" "$SRC/deploy/baskurt-update.timer" /etc/systemd/system/
systemctl daemon-reload; systemctl enable --now baskurt-update.timer >/dev/null 2>&1
mkdir -p /var/lib/baskurt-update
[[ "$SHA" =~ ^[0-9a-f]{40}$ ]] && echo "$SHA" > /var/lib/baskurt-update/sha
cp -f "$SRC/deploy/install.sh" /root/b.sh
curl -fsSL -o /root/mail.sh https://raw.githubusercontent.com/baskurt-atelier-architektur/baskurt-architekten-website/main/deploy/mail.sh || true
echo "== 5/6 Caddy neu laden"
systemctl reload caddy
sleep 2
echo "== 6/6 Pruefung"
code() { curl -s -o /dev/null -w '%{http_code}' "$@" || true; }
echo "baskurt Start (lokal):  $(code -k --resolve www.baskurt-architekten.de:443:127.0.0.1 https://www.baskurt-architekten.de/)"
echo "baskurt Unterseite:     $(code -k --resolve www.baskurt-architekten.de:443:127.0.0.1 https://www.baskurt-architekten.de/bauleitung)"
echo "Formular-Dienst:        $(systemctl is-active baskurt-anfrage || true)"
echo "leuchtseite.de:         $(code https://leuchtseite.de/)"
echo "mein-ki-architekt.de:   $(code https://mein-ki-architekt.de/)"
echo "Automatisches Update:   $(systemctl is-active baskurt-update.timer || true)"
echo "Version:                $SHA"
echo "FERTIG $TS"
rm -rf "$TMP"
