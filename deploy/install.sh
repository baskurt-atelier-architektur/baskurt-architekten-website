#!/bin/bash
# Installiert oder aktualisiert baskurt-architekten.de auf dem IONOS-VPS.
# leuchtseite.de und mein-ki-architekt.de werden nicht verändert.
set -euo pipefail
REPO=https://codeload.github.com/baskurt-atelier-architektur/baskurt-architekten-website/tar.gz/refs/heads/main
WEB=/var/www/baskurt-architekten
CF=/etc/caddy/Caddyfile
TS=$(date +%Y%m%d-%H%M%S)
echo "== 1/6 Sicherung der Caddy-Einstellungen nach /root/caddy-backup-$TS"
cp -a /etc/caddy "/root/caddy-backup-$TS"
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
if [ ! -f /etc/baskurt-anfrage.env ]; then
  read -rp "E-Mail-Adresse des Postfachs fuer Anfragen: " M </dev/tty
  echo "Passwort dieses Postfachs (es erscheinen keine Zeichen):"
  read -rs P </dev/tty; echo
  umask 077
  printf 'SMTP_HOST=smtp.ionos.de\nSMTP_PORT=587\nSMTP_USER=%s\nSMTP_PASS=%s\nMAIL_TO=%s\n' "$M" "$P" "$M" > /etc/baskurt-anfrage.env
  chmod 600 /etc/baskurt-anfrage.env; unset P
fi
systemctl daemon-reload
systemctl enable baskurt-anfrage >/dev/null 2>&1
systemctl restart baskurt-anfrage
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
echo "FERTIG $TS"
rm -rf "$TMP"
