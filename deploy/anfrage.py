#!/usr/bin/env python3
"""Kleiner Mail-Dienst für das Anfrageformular (POST /api/anfrage).

Läuft auf dem Server hinter Caddy auf 127.0.0.1:8787 und verschickt jede Anfrage
per SMTP an das Atelier. Zugangsdaten kommen aus Umgebungsvariablen, nie aus dem Code:
  SMTP_HOST=smtp.ionos.de  SMTP_PORT=587  SMTP_USER=info@baskurt-architekten.de
  SMTP_PASS=...  MAIL_TO=info@baskurt-architekten.de
"""
import json, os, smtplib, time
from email.message import EmailMessage
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SKIP = {'ds', 'agb', 'website'}
LAST = {}

class H(BaseHTTPRequestHandler):
    def _out(self, code, body):
        self.send_response(code); self.send_header('Content-Type', 'application/json'); self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def do_POST(self):
        if self.path != '/api/anfrage':
            return self._out(404, {'ok': False})
        ip = self.headers.get('X-Forwarded-For', self.client_address[0]).split(',')[0].strip()
        if time.time() - LAST.get(ip, 0) < 20:
            return self._out(429, {'ok': False})
        n = int(self.headers.get('Content-Length', 0) or 0)
        if n <= 0 or n > 20000:
            return self._out(400, {'ok': False})
        try:
            d = json.loads(self.rfile.read(n))
        except Exception:
            return self._out(400, {'ok': False})
        if d.get('website'):  # Honeypot: Bots füllen das versteckte Feld aus
            return self._out(200, {'ok': True})
        mail = str(d.get('email', '')).strip()
        if '@' not in mail or not str(d.get('name', '')).strip():
            return self._out(400, {'ok': False})
        LAST[ip] = time.time()
        m = EmailMessage()
        m['Subject'] = f"Website-Anfrage: {str(d.get('art', 'Projekt'))[:60]} – {str(d.get('ort', ''))[:40]}"
        m['From'] = os.environ['SMTP_USER']; m['To'] = os.environ.get('MAIL_TO', os.environ['SMTP_USER']); m['Reply-To'] = mail
        m.set_content('\n'.join(f"{k}: {str(v).strip()[:4000]}" for k, v in d.items() if k not in SKIP and str(v).strip()))
        try:
            with smtplib.SMTP(os.environ.get('SMTP_HOST', 'smtp.ionos.de'), int(os.environ.get('SMTP_PORT', 587)), timeout=20) as s:
                s.starttls(); s.login(os.environ['SMTP_USER'], os.environ['SMTP_PASS']); s.send_message(m)
        except Exception as ex:
            print('SMTP-Fehler:', ex, flush=True)
            return self._out(502, {'ok': False})
        return self._out(200, {'ok': True})

    def log_message(self, *a):
        pass

if __name__ == '__main__':
    ThreadingHTTPServer(('127.0.0.1', 8787), H).serve_forever()
