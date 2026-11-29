#!/bin/bash
# Richtet das Postfach fuer das Kontaktformular ein. Vorher: loadkeys de
set -euo pipefail
read -rp "E-Mail-Adresse des Postfachs fuer Anfragen: " M </dev/tty
echo "Passwort dieses Postfachs (es erscheinen keine Zeichen):"
read -rs P </dev/tty; echo
umask 077
printf 'SMTP_HOST=smtp.ionos.de\nSMTP_PORT=587\nSMTP_USER=%s\nSMTP_PASS=%s\nMAIL_TO=%s\n' "$M" "$P" "$M" > /etc/baskurt-anfrage.env
chmod 600 /etc/baskurt-anfrage.env; unset P
systemctl daemon-reload; systemctl enable baskurt-anfrage >/dev/null 2>&1; systemctl restart baskurt-anfrage
sleep 1; echo "Formular-Dienst: $(systemctl is-active baskurt-anfrage)"
