# Livegang baskurt-architekten.de auf dem vorhandenen IONOS-VPS (31.70.169.81, Caddy)

Auf dem Server laufen bereits leuchtseite.de und mein-ki-architekt.de. Diese dürfen nicht verändert werden.
Die Caddyfile aus diesem Paket wird deshalb ANGEHÄNGT und ersetzt die bestehende NICHT.

1. Sichern: `cp -a /etc/caddy /root/caddy-backup-$(date +%Y%m%d-%H%M)`
2. Website: Inhalt von `baskurt-webseite-fertig.zip` (ohne den Ordner `deploy`) nach `/var/www/baskurt-architekten/` entpacken,
   sodass `/var/www/baskurt-architekten/index.html` existiert. Rechte: lesbar für den Caddy-Benutzer.
3. Caddy: Die beiden Blöcke aus `deploy/Caddyfile` ans Ende von `/etc/caddy/Caddyfile` anhängen.
   Dann `caddy validate --config /etc/caddy/Caddyfile` und nur bei Erfolg `systemctl reload caddy`.
4. Formular-Dienst:
   - `deploy/anfrage.py` nach `/opt/baskurt-architekten/anfrage.py`
   - `deploy/baskurt-anfrage.service` nach `/etc/systemd/system/`
   - Datei `/etc/baskurt-anfrage.env` (Rechte 600) mit:
     SMTP_HOST=smtp.ionos.de
     SMTP_PORT=587
     SMTP_USER=info@baskurt-architekten.de
     SMTP_PASS=<Postfach-Passwort – trägt Kerim selbst ein>
     MAIL_TO=info@baskurt-architekten.de
   - `systemctl daemon-reload && systemctl enable --now baskurt-anfrage`
5. Lokal testen, bevor DNS umgestellt wird:
   `curl -sk --resolve www.baskurt-architekten.de:443:127.0.0.1 https://www.baskurt-architekten.de/ | head -5`
   (Zertifikat kommt erst nach DNS; -k ist für diesen Vortest in Ordnung.)
   Gegencheck: leuchtseite.de und mein-ki-architekt.de antworten weiter mit 200.
6. DNS (erst jetzt, bei IONOS unter Domains & SSL → baskurt-architekten.de → DNS):
   - A  @    → 31.70.169.81
   - A  www  → 31.70.169.81 (bisheriger CNAME auf Wix für www vorher löschen)
   - alte A/AAAA/CNAME-Einträge, die auf Wix zeigen, entfernen
   - MX-, SPF/TXT- und alle E-Mail-Einträge NICHT anfassen
   Falls die Domain nicht bei IONOS, sondern bei Wix verwaltet wird: stoppen und Kerim fragen.
7. Nach der Umstellung prüfen: https://baskurt-architekten.de → Weiterleitung auf https://www.baskurt-architekten.de (200),
   alte Wix-Adressen leiten weiter, Testanfrage über /kontakt kommt im Postfach an, leuchtseite.de und mein-ki-architekt.de laufen.
8. Google Search Console: Domain bestätigen, /sitemap.xml einreichen.
9. Wix-Abo erst kündigen, wenn alles eine Woche stabil läuft.

Cookies: Die Seite setzt keine Cookies und lädt keine Fremddienste. Kein Cookie-Banner nötig (§ 25 TDDDG).
