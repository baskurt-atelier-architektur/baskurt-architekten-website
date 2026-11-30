# Quelle von baskurt-architekten.de

Dieser Zweig (`quelle`) enthaelt alles, woraus die Webseite gebaut wird.
Der Zweig `main` enthaelt die fertige Webseite, die der Server ausliefert.

| Datei | Inhalt |
|---|---|
| `content.py` | Alle Texte: Leistungen, Projekte, Staedte, FAQ, Wissen, Ueber uns |
| `images.py` | Welche Bilder zu welchem Projekt gehoeren, mit Alt-Texten |
| `build.py` | Erzeugt aus Texten und Bildern alle Seiten, Schema, Sitemap, llms.txt |
| `make_images.py` | Rechnet die Bilder aus `medien/` in WebP-Groessen um |
| `static/` | CSS, JavaScript, Schriften, Logo |
| `deploy/` | Server: Caddy-Block, Formular-Dienst, install.sh, automatisches Update |
| `medien/` | Originalbilder (nur freigegebene, bereits veroeffentlichte Motive) |

## Aendern und veroeffentlichen

```bash
git clone -b quelle https://github.com/baskurt-atelier-architektur/baskurt-architekten-website quelle
git clone -b main   https://github.com/baskurt-atelier-architektur/baskurt-architekten-website site
# Texte/Bilder aendern, dann:
python3 quelle/make_images.py     # nur wenn Bilder neu sind oder images.py geaendert wurde (vorher quelle/out/img leeren)
bash quelle/veroeffentlichen.sh "$PWD/site" "Kurzbeschreibung"
git -C quelle add -A && git -C quelle commit -m "Kurzbeschreibung" && git -C quelle push origin quelle
```

Der Server (IONOS-VPS) prueft alle 5 Minuten, ob `main` eine neue Version hat,
und installiert sie selbst. Protokoll auf dem Server: `/var/log/baskurt-update.log`.
Manuell: `bash /root/b.sh`.

## Regeln
- Keine Preise fuer Bauleitung und Aufteilungsplan, keine Kundennamen, keine Adressen.
- Visualisierungen bleiben als solche gekennzeichnet (Alt-Text beginnt mit "Visualisierung").
- Keine Plaene mit Studentenversion-Wasserzeichen, keine Superlative oder Garantien.
