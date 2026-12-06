# -*- coding: utf-8 -*-
"""Generator für baskurt-architekten.de
python3 build.py            -> out/   (Produktion, saubere URLs /leistungen)
python3 build.py --preview  -> out/   (relative Links, für Vorschau als Datei)
"""
import os, sys, json, shutil, html, re, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from content import SITE, NUMBERS, SERVICES, PROJECTS, LOCAL, ABOUT, PROCESS, CHECKS, JOURNAL, CITIES

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, 'out')
PREVIEW = '--preview' in sys.argv
META = json.load(open(os.path.join(ROOT, 'imgmeta.json')))
MED = os.path.join(ROOT, 'medien') if os.path.isdir(os.path.join(ROOT, 'medien')) else os.path.join(ROOT, '..')
WIX = json.load(open(os.path.join(MED, 'export', 'site.json')))['pages']
TODAY = datetime.date.today().isoformat()
D = SITE['domain']

SV = {s['slug']: s for s in SERVICES}
PJ = {p['key']: p for p in PROJECTS}
LC = {l['slug']: l for l in LOCAL}
e = html.escape

# ------------------------------------------------------------------ helpers
_depth = 0
def u(path):
    """Link auf eine Seite oder Datei. path beginnt mit /"""
    if not PREVIEW:
        return path
    p = path.lstrip('/')
    pre = '../' * _depth if _depth else './'
    if p == '':
        return pre + 'index.html'
    if '.' in p.split('/')[-1] or p.startswith('static') or p.startswith('img'):
        return pre + p
    anchor = ''
    if '#' in p:
        p, anchor = p.split('#', 1); anchor = '#' + anchor
    return pre + p.strip('/') + '/index.html' + anchor

def img(name, sizes='(max-width: 900px) 100vw, 50vw', cls='', eager=False, alt=None):
    m = META[name]
    w, h = m['w'], m['h']
    T = m['t']; W = T[-1]; H = round(h * W / w)
    a = e(alt if alt is not None else m['alt'])
    load = 'eager" fetchpriority="high' if eager else 'lazy'
    ss = ', '.join(f'{u("/img/"+name+"-"+str(t)+".webp")} {t}w' for t in T)
    return (f'<img class="{cls}" src="{u("/img/"+name+"-"+str(T[-1])+".webp")}" '
            f'srcset="{ss}" '
            f'sizes="{sizes}" width="{W}" height="{H}" alt="{a}" loading="{load}" decoding="async">')

def pname(p):
    return p['name'] + (', ' + p['city'] if p.get('city') else '')

def pmeta(p, status=False):
    parts = ([p['status']] if status else []) + ([p['city'].upper()] if p.get('city') else []) + [p['kind'].upper()]
    return ' · '.join(parts)

def og_jpg(key):
    from PIL import Image
    from images import IMG
    k, n = key.rsplit('-', 1)
    src = os.path.join(MED, IMG[k][int(n) - 1][0])
    os.makedirs(os.path.join(OUT, 'og'), exist_ok=True)
    dst = os.path.join(OUT, 'og', key + '.jpg')
    if not os.path.exists(dst):
        im = Image.open(src).convert('RGB'); w, h = im.size; r = 1200 / 630
        if w / h > r: nw = int(h * r); im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
        else: nh = int(w / r); im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
        im.resize((1200, 630), Image.LANCZOS).save(dst, 'JPEG', quality=82, optimize=True)
    return key + '.jpg'

def label(t, signal=False):
    return f'<span class="label{" label--signal" if signal else ""}">{e(t)}</span>'

def arrow():
    return '<svg class="arr" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12h14M13 6l6 6-6 6" fill="none" stroke="currentColor" stroke-width="2"/></svg>'

def btn(text, href, kind='dark'):
    return f'<a class="btn btn--{kind}" href="{href}"><span>{e(text)}</span>{arrow()}</a>'

def pimgs(key):
    return [k for k in META if k.startswith(key + '-')]

def proj_card(p, big=False):
    n = pimgs(p['key'])[0]
    sec = p.get('sec')
    secimg = ''
    if sec:
        secimg = (f'<div class="pcard__sec" aria-hidden="true">{img(sec, "(max-width: 900px) 100vw, 40vw", alt="")}'
                  f'<span class="label">{"3D-SCHNITT" if p["key"] == "fehmarn" else ("ANSICHT" if p["key"] == "huenxe" else "SCHNITT")}</span></div>')
    return (f'<a class="pcard{" pcard--big" if big else ""} rv" href="{u("/"+p["slug"])}" data-cats="{" ".join(p["cats"])}">'
            f'<div class="pcard__img">{img(n, "(max-width: 900px) 100vw, " + ("66vw" if big else "40vw"))}{secimg}<span class="pcard__st label">{e(p["status"])}</span><span class="pcard__vis mono">Visualisierung</span></div>'
            f'<div class="pcard__body"><span class="pcard__meta mono">{e(pmeta(p))}</span>'
            f'<h3>{e(p["name"])}</h3><p>{e(p["teaser"])}</p></div></a>')

# ------------------------------------------------------------------ layout
NAV = [('Projekte', '/projekte'), ('Leistungen', '/leistungen'), ('Checks', '/grundstucks-check'), ('Wissen', '/wissen'), ('Über uns', '/ueber-uns'), ('Kontakt', '/kontakt')]

def header(active):
    items = ''
    for t, h in NAV:
        cur = ' aria-current="page"' if active == h else ''
        if t == 'Leistungen':
            sub = ''.join(f'<a href="{u("/"+s["slug"])}"><b>{e(s["nav"])}</b><small>{e(s["card"])}</small></a>' for s in SERVICES)
            items += (f'<div class="nav__item nav__item--mega"><a href="{u(h)}"{cur}>{t}</a><button class="nav__tg" type="button" aria-expanded="false" aria-label="{t} aufklappen"></button>'
                      f'<div class="mega"><div class="mega__in">{sub}</div></div></div>')
        elif t == 'Projekte':
            sub = ''.join(f'<a href="{u("/"+p["slug"])}"><b>{e(pname(p))}</b><small>{e(p["status"].capitalize().replace(" umsetzung", " Umsetzung").replace(" ausführung", " Ausführung").replace(" stadt", " Stadt"))} · {e(p["kind"])}</small></a>' for p in PROJECTS)
            items += (f'<div class="nav__item nav__item--mega nav__item--proj"><a href="{u(h)}"{cur}>{t}</a><button class="nav__tg" type="button" aria-expanded="false" aria-label="{t} aufklappen"></button>'
                      f'<div class="mega"><div class="mega__in">{sub}<a href="{u(h)}" class="mega__all"><b>Alle Projekte ansehen →</b></a></div></div></div>')
        else:
            items += f'<div class="nav__item"><a href="{u(h)}"{cur}>{t}</a></div>'
    return f'''<a class="skip" href="#main">Zum Inhalt</a>
<header class="hd" id="hd"><div class="hd__in">
 <a class="hd__logo" href="{u("/")}" aria-label="Başkurt – Atelier für Architektur, zur Startseite"><img src="{u("/static/brand/logo-dark.svg")}" alt="Başkurt – Atelier für Architektur" width="170" height="40"></a>
 <nav class="nav" id="nav" aria-label="Hauptnavigation">{items}
  <a class="btn btn--signal nav__cta" href="{u("/kontakt")}"><span>Projekt anfragen</span>{arrow()}</a>
 </nav>
 <button class="burger" id="burger" aria-expanded="false" aria-controls="nav" aria-label="Menü öffnen"><span></span><span></span></button>
</div></header>'''

def footer():
    svc = ''.join(f'<li><a href="{u("/"+s["slug"])}">{e(s["nav"])}</a></li>' for s in SERVICES)
    loc = f'<li><a href="{u("/architekt-nrw")}">Architekt in NRW</a></li>' + ''.join(f'<li><a href="{u("/"+c["slug"])}">Architekt {e(c["city"])}</a></li>' for c in CITIES)
    more = ' · '.join([f'<a href="{u("/"+l["slug"])}">{e(l["h1"].rstrip("."))}</a>' for l in LOCAL] + [f'<a href="{u("/wissen/"+j["slug"])}">{e(j["title"].split(":")[0])}</a>' for j in JOURNAL])
    prj = ''.join(f'<li><a href="{u("/"+p["slug"])}">{e(pname(p))}</a></li>' for p in PROJECTS)
    return f'''<footer class="ft"><div class="wrap">
 <div class="ft__top">
  <div class="ft__brand"><img src="{u("/static/brand/logo-light.svg")}" alt="Başkurt – Atelier für Architektur" width="220" height="52" loading="lazy">
   <p class="ft__claim">{e(SITE["claim"])}</p><p class="mono">{e(SITE["line"]).upper()}</p></div>
  <div class="ft__contact"><h4 class="mono">Kontakt</h4><address>{e(SITE["owner"])}<br>{e(SITE["role"])}<br>{e(SITE["street"])}, {e(SITE["zip"])} {e(SITE["city"])}<br>
   <a class="nw" href="tel:{SITE["phone_href"]}">{e(SITE["phone"])}</a><br><a class="nw" href="mailto:{SITE["mail"]}">{e(SITE["mail"])}</a></address>
   <p class="ft__ki">Software für Architekturbüros: <a href="{SITE["ki"]}" rel="noopener" target="_blank">mein KI-Architekt</a></p>
   <p class="ft__social nw"><a href="{SITE["instagram"]}" rel="noopener" target="_blank">Instagram</a> · <a href="{SITE["linkedin"]}" rel="noopener" target="_blank">LinkedIn</a> · <a href="{SITE["linkedin_person"]}" rel="noopener" target="_blank">Kerim auf LinkedIn</a></p></div>
  <div class="ft__menus">
   <details class="ft__d"><summary>Leistungen</summary><ul>{svc}</ul></details>
   <details class="ft__d"><summary>Projekte</summary><ul>{prj}</ul></details>
   <details class="ft__d"><summary>Schwerpunkte &amp; Regionen</summary><ul>{loc}</ul><p class="ft__more">{more}</p></details>
  </div>
 </div>
 <div class="ft__bottom mono"><span>© {datetime.date.today().year} Başkurt – Atelier für Architektur · Kammer: AKNW</span>
  <span><a href="{u("/wissen")}">Wissen</a> · <a href="{u("/impressum")}">Impressum</a> · <a href="{u("/datenschutz")}">Datenschutz</a> · <a href="{u("/agb")}">AGB</a></span></div>
</div></footer>
<nav class="mbar" aria-label="Schnellkontakt"><a href="tel:{SITE["phone_href"]}">Anrufen</a><a class="mbar__go" href="{u("/kontakt")}">Projekt anfragen</a></nav>'''

def org_ld():
    return {
      "@context": "https://schema.org", "@type": ["ProfessionalService", "LocalBusiness"], "@id": D + "/#atelier",
      "name": SITE['name'], "alternateName": ["Baskurt Architekten", "Başkurt Atelier", "Baskurt – Atelier für Architektur"],
      "description": "Architekturbüro in NRW (Waltrop, Ruhrgebiet) für Neubau, Umbau, Nutzungsänderung, Bauantrag, Innenarchitektur, Aufteilungspläne und Bauleitung – für Investoren, Unternehmen und private Bauherren, deutschlandweit.",
      "url": D + "/", "logo": D + "/static/brand/signet.png", "image": D + "/img/essen-1-" + str(META["essen-1"]["t"][-1]) + ".webp",
      "telephone": SITE['phone'], "email": SITE['mail'], "vatID": SITE['vat'],
      "address": {"@type": "PostalAddress", "streetAddress": SITE['street'], "postalCode": SITE['zip'], "addressLocality": SITE['city'], "addressRegion": "Nordrhein-Westfalen", "addressCountry": "DE"},
      "geo": {"@type": "GeoCoordinates", "latitude": 51.6235, "longitude": 7.3994},
      "founder": {"@type": "Person", "@id": D + "/#kerim", "name": SITE['owner'], "jobTitle": "Architekt (AKNW)", "sameAs": [SITE['linkedin_person'], SITE['instagram_person']]},
      "areaServed": [{"@type": "Country", "name": "Deutschland"}, {"@type": "State", "name": "Nordrhein-Westfalen"}, {"@type": "Place", "name": "Ruhrgebiet"}] + [{"@type": "City", "name": c} for c in ["Waltrop", "Dortmund", "Essen", "Bochum", "Unna", "Recklinghausen", "Datteln", "Lünen", "Castrop-Rauxel", "Gelsenkirchen", "Herne", "Hamm", "Münster", "Ennepetal", "Hünxe"]],
      "knowsAbout": ["Nutzungsänderung", "Bauantrag", "Baugenehmigung", "Bauvoranfrage", "Neubau", "Umbau", "Anbau", "Bauen im Bestand", "Sanierung", "Gewerbebau", "Boardinghouse", "Geförderter Wohnungsbau", "Bauleitung", "Objektüberwachung", "Innenarchitektur", "Aufteilungsplan", "Abgeschlossenheitsbescheinigung", "Bau-Turbo § 246e BauGB"],
      "sameAs": [SITE['instagram'], SITE['linkedin']],
      "priceRange": "€€"
    }

def crumbs_ld(trail):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": D + p} for i, (n, p) in enumerate(trail)]}

def crumbs_html(trail):
    parts = []
    for i, (n, p) in enumerate(trail):
        parts.append(f'<a href="{u(p)}">{e(n)}</a>' if i < len(trail) - 1 else f'<span aria-current="page">{e(n)}</span>')
    return '<nav class="crumbs mono" aria-label="Brotkrumen">' + ' / '.join(parts) + '</nav>'

def page(path, title, meta, body, active='', ld=None, ogimg='ennepetal-1', robots='index,follow'):
    global _depth
    canonical = D + (path if path != '/' else '/')
    lds = [org_ld() if path in ('/', '/kontakt', '/ueber-uns', '/architekt-nrw') else {"@context": "https://schema.org", "@type": ["ProfessionalService", "LocalBusiness"], "@id": D + "/#atelier", "name": SITE['name'], "url": D + "/", "telephone": SITE['phone'], "address": {"@type": "PostalAddress", "streetAddress": SITE['street'], "postalCode": SITE['zip'], "addressLocality": SITE['city'], "addressCountry": "DE"}}] + (ld or [])
    ldtxt = '\n'.join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in lds)
    doc = f'''<!DOCTYPE html>
<html lang="de" class="no-js">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(meta)}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="website"><meta property="og:locale" content="de_DE">
<meta property="og:site_name" content="{e(SITE["name"])}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(meta)}">
<meta property="og:url" content="{canonical}"><meta property="og:image" content="{D}/og/{og_jpg(ogimg)}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#121212">
<link rel="icon" href="{u("/static/brand/favicon.svg")}" type="image/svg+xml">
<link rel="apple-touch-icon" href="{u("/static/brand/signet.png")}">
<link rel="preload" href="{u("/static/fonts/inter-latin-wght-normal.woff2")}" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{u("/static/css/site.css")}">
{ldtxt}
</head>
<body>
{header(active)}

<main id="main">
{body}
</main>
{footer()}
<script src="{u("/static/js/site.js")}" defer></script>
</body>
</html>'''
    rel = path.strip('/')
    target = os.path.join(OUT, rel, 'index.html') if rel else os.path.join(OUT, 'index.html')
    os.makedirs(os.path.dirname(target), exist_ok=True)
    open(target, 'w', encoding='utf-8').write(doc)
    PAGES.append(path)

PAGES = []

def setdepth(path):
    global _depth
    _depth = len([x for x in path.strip('/').split('/') if x])

# ------------------------------------------------------------------ bausteine
def sec_numbers():
    items = ''.join(f'<div class="num"><b><span data-count="{n}">{n}</span>{e(sx)}</b><span class="mono">{e(l)}</span><p>{e(t)}</p></div>' for n, sx, l, t in NUMBERS)
    return f'''<section class="band numbers" aria-label="Zahlen"><div class="wrap">
 <div class="head rv">{label("ERFAHRUNG IN ZAHLEN")}<h2 class="line">Vom ersten Strich bis zur Schlüsselübergabe.</h2></div>
 <div class="numbers__grid">{items}</div>
 <p class="numbers__foot mono">STAND {datetime.date.today().strftime("%m/%Y")} · PLANUNG UND BAULEITUNG VON KERIM BAŞKURT</p></div></section>'''

def sec_bbau():
    st = [('01', 'Prüfen', 'Baurecht, Bestand, Machbarkeit', 0), ('02', 'Planen', 'Entwurf und Innenarchitektur', 25), ('03', 'Genehmigen', 'Bauvoranfrage und Bauantrag', 50), ('04', 'Bauen', 'Ausführung und Bauleitung', 75)]
    stages = ''.join(f'<li data-at="{a}"><span class="mono">{n}</span><b>{t}</b><small>{d}</small></li>' for n, t, d, a in st)
    return f'''<section class="reel" id="fundament" aria-label="Vom Fundament zum Gebäude"><div class="reel__pin">
 <div class="wrap reel__grid">
  <div class="reel__txt">{label("VOM KLEINEN UMBAU BIS ZUM GROSSEN PROJEKT", True)}
   <h2>Jedes Projekt beginnt mit einem soliden Fundament.</h2>
   <p>Kosmetikstudio im Erdgeschoss, Anbau am Einfamilienhaus, Mehrfamilienhaus mit 24 Wohnungen oder Bürogebäude mit 56 Gästezimmern: Wir prüfen zuerst, was genehmigungsfähig ist – und bauen darauf auf. Ein Ansprechpartner von der ersten Skizze bis zur Schlüsselübergabe.</p>
   <ol class="reel__stages">{stages}</ol></div>
  <div class="reel__stage"><canvas class="reel__cv" aria-hidden="true"></canvas></div>
 </div>
 <div class="wrap reel__bar"><span class="mono">BAUFORTSCHRITT</span><div class="reel__track"><i></i></div><span class="mono reel__pct"><b>000</b> %</span></div>
</div></section>'''

def sec_marquee():
    words = ['Nutzungsänderung', 'Neubau', 'Umbau & Anbau', 'Aufteilungsplan', 'Bauvoranfrage', 'Bauantrag', 'Innenarchitektur', 'Ausführungsplanung', 'Bauleitung', 'Gewerbe', 'Geförderter Wohnungsbau']
    row = ''.join(f'<span>{e(w)}</span><i aria-hidden="true"></i>' for w in words)
    return f'<div class="marquee" aria-label="Leistungen: {e(", ".join(words))}"><div class="marquee__track" aria-hidden="true">{row}{row}</div></div>'

def sec_process(title='Vom ersten Check bis zur Abnahme.'):
    steps = ''.join(f'<li class="step rv"><span class="step__n mono">{n}</span><h3>{e(t)}</h3><p>{e(x)}</p></li>' for n, t, x in PROCESS)
    return f'''<section class="band"><div class="wrap">
 <div class="head rv">{label("ABLAUF")}<h2>{e(title)}</h2></div>
 <ol class="steps" data-line>{steps}</ol></div></section>'''

def sec_cta(h='Sprechen wir über Ihr Projekt.', t='Schildern Sie uns kurz Ihr Vorhaben und den aktuellen Stand. Sie erhalten eine erste Einschätzung, wie wir Sie unterstützen können.'):
    return f'''<section class="band band--dark cta"><div class="pattern pattern--soft" aria-hidden="true"></div><div class="wrap cta__in">
 <div class="rv">{label("KONTAKT")}<h2 class="line">{e(h)}</h2><p>{e(t)}</p></div>
 <div class="cta__act rv"><a class="btn btn--light" href="{u("/kontakt")}"><span>Projekt anfragen</span>{arrow()}</a>
  <p class="mono">ODER DIREKT · <a class="nw" href="tel:{SITE["phone_href"]}">{e(SITE["phone"])}</a></p></div></div></section>'''

def service_cards(exclude=None):
    out = ''
    for i, s in enumerate(SERVICES, 1):
        if s['slug'] == exclude: continue
        out += (f'<a class="scard rv" href="{u("/"+s["slug"])}"><span class="mono scard__n">{i:02d}</span>'
                f'<h3>{e(s["nav"])}</h3><p>{e(s["card"])}</p><span class="scard__go">{arrow()}</span></a>')
    return out

def checks_band():
    return f'''<section class="band band--signal checks"><div class="wrap checks__in">
 <div class="rv">{label("CHECKS · FESTPREIS", signal=True)}<h2>Erst prüfen, dann planen.</h2>
 <p>Grundstücks-Check ab 149 € und Gebäude-Check für 990 €: Sie wissen, was geht, bevor Sie kaufen, mieten oder planen. Bei Beauftragung voll angerechnet.</p></div>
 <div class="rv"><a class="btn btn--dark" href="{u("/grundstucks-check")}"><span>Checks ansehen</span>{arrow()}</a></div></div></section>'''

def faq_html(faq):
    items = ''.join(f'<details class="faq__i rv"><summary><span>{e(q)}</span><i aria-hidden="true"></i></summary><p>{e(a)}</p></details>' for q, a in faq)
    return f'<div class="faq">{items}</div>'

def faq_ld(faq):
    return {"@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}

# ------------------------------------------------------------------ seiten
def build_home():
    setdepth('/')
    featured = ''.join(proj_card(PJ[k], big=(i == 0)) for i, k in enumerate(['ennepetal', 'essen', 'bottrop', 'unna', 'efh', 'fehmarn', 'bochum']))
    slides = [('ennepetal-1', 'ENNEPETAL · 24 WOHNUNGEN', '50% 50%'), ('essen-1', 'ESSEN · BÜROGEBÄUDE WIRD BOARDINGHOUSE', '100% 50%'), ('bochum-1', 'BOCHUM · WOHNBAND AUS SECHS BAUKÖRPERN', '50% 50%'), ('unna-1', 'UNNA · BÜROGEBÄUDE MIT BETRIEBSLEITERHAUS', '45% 50%'), ('fehmarn-2', 'FEHMARN · WEITERBAUEN AM BESTAND', '50% 55%'), ('efh-1', 'EINFAMILIENHAUS · ARCHITEKTUR & INNENARCHITEKTUR', '50% 50%')]
    n = len(slides)
    sl = ''.join(f'<figure class="slide{" is-on" if i == 0 else ""}" style="--pos:{pos}">{img(k, "(max-width: 900px) 100vw, 58vw", eager=(i == 0))}<figcaption><span class="label">VISUALISIERUNG · {e(c)}</span></figcaption></figure>' for i, (k, c, pos) in enumerate(slides))
    body = f'''
<section class="hero"><div class="wrap">
 <h1 class="hero__h"><span class="hero__kw">Architekt in NRW und deutschlandweit – Başkurt Atelier für Architektur, Waltrop</span><span class="ln"><span>Wir planen,</span></span><span class="ln"><span>was morgen zählt.</span></span></h1>
 <div class="hero__grid">
  <div class="hero__text">
   <p class="hero__lead">Architekturbüro für Neubau, Umbau, Nutzungsänderung und Innenarchitektur – vom ersten Check über den Bauantrag bis zur Schlüsselübergabe. Für Investoren, Unternehmen und private Bauherren.</p>
   <div class="hero__act">{btn("Projekt anfragen", u("/kontakt"), "dark")}{btn("Projekte ansehen", u("/projekte"), "line")}</div>
   <dl class="hero__facts"><div><dt class="mono">NUTZUNGS&shy;ÄNDERUNGEN</dt><dd>20+</dd></div><div><dt class="mono">BAUANTRÄGE</dt><dd>50+</dd></div><div><dt class="mono">WE BAULEITUNG</dt><dd>80+</dd></div></dl>
  </div>
  <div class="hero__media"><div class="slides" data-slides>{sl}</div>
   <p class="slides__count mono" aria-live="polite"><b>01</b> / {n:02d}</p></div>
 </div></div></section>
{sec_marquee()}
{sec_bbau()}
{sec_routes()}
<section class="band"><div class="wrap">
 <div class="head head--split rv"><div>{label("PROJEKTE")}<h2>Ausgewählte Projekte.</h2></div>{btn("Alle Projekte", u("/projekte"), "line")}</div>
 <div class="pgrid">{featured}</div></div></section>
{sec_services_index()}
{sec_about_teaser()}
{sec_journal_teaser()}
{sec_cta()}'''
    page('/', 'Architekt in Waltrop & NRW | Başkurt – Atelier für Architektur',
         'Architekt AKNW aus Waltrop: Neubau, Umbau, Nutzungsänderung, Bauantrag, Innenarchitektur und Bauleitung in NRW. Über 50 Bauanträge, 80+ Wohneinheiten in der Bauleitung.',
         body, '/', ld=[{"@context": "https://schema.org", "@type": "WebSite", "name": SITE['name'], "url": D + "/", "inLanguage": "de-DE"}])

def sec_services_index():
    rows = ''
    for i, s in enumerate(SERVICES, 1):
        k = s.get('hero_img') or s.get('hero') or pimgs(s['projects'][0])[0]
        t = META[k]['t']; pv = u("/img/" + k + "-" + str(t[0]) + ".webp")
        rows += (f'<li><a class="sx__r" href="{u("/"+s["slug"])}" data-pv="{pv}"><span class="mono sx__n">{i:02d}</span>'
                 f'<span class="sx__t">{e(s["nav"])}</span><span class="sx__d">{e(s["card"])}</span><span class="sx__go">{arrow()}</span></a></li>')
    return f'''<section class="band band--paper sx"><div class="wrap">
 <div class="head head--split rv"><div>{label("LEISTUNGEN")}<h2>Alles aus einer Hand.</h2></div>
 <p>Zehn Leistungsbereiche, ein Ansprechpartner. Wir übernehmen das ganze Projekt – oder genau den Teil, der Ihnen fehlt.</p></div>
 <ol class="sx__list">{rows}</ol></div><figure class="sx__pv" aria-hidden="true"><img alt="" src="data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw=="></figure></section>'''

def sec_routes():
    return f'''<section class="band routes"><div class="wrap">
 <div class="head rv">{label("FÜR WEN WIR PLANEN")}<h2>Ein Büro. Zwei Wege zum Ziel.</h2></div>
 <div class="routes__g">
  <article class="route route--dark rv"><span class="mono">INVESTOREN · BAUTRÄGER · UNTERNEHMEN</span>
   <h3>Ihr Projekt muss sich rechnen – und genehmigt werden.</h3>
   <ul class="ticks"><li>Machbarkeit und Bauvoranfrage, bevor Sie kaufen oder finanzieren</li><li>Erfahrung mit Ausschüssen, Politik und Öffentlichkeit – etwa 24 Wohnungen in Ennepetal</li><li>Genehmigung, Aufteilungsplan und Abgeschlossenheit aus einer Hand</li><li>Bauleitung, auch als Monatspauschale – über 80 Wohneinheiten begleitet</li></ul>
   <div class="hero__act">{btn("Machbarkeit anfragen", u("/kontakt"), "light")}{btn("Projektentwicklung", u("/bauvoranfrage"), "ghost")}</div></article>
  <article class="route rv"><span class="mono">BAUHERREN · EIGENTÜMER · GEWERBETREIBENDE</span>
   <h3>Sie brauchen eine Genehmigung – schnell und vollständig.</h3>
   <ul class="ticks"><li>Nutzungsänderung für Studio, Praxis, Gastronomie oder Werkstatt</li><li>Gebäude-Check zum Festpreis: Klarheit vor Miet- oder Kaufvertrag</li><li>Anbau und Umbau – geplant, genehmigt und auf der Baustelle begleitet</li><li>Persönlich erreichbar: <a href="tel:{SITE["phone_href"]}">{e(SITE["phone"])}</a></li></ul>
   <div class="hero__act">{btn("Nutzungsänderung", u("/nutzungsaenderung"), "dark")}{btn("Gebäude-Check", u("/grundstucks-check"), "line")}</div></article>
 </div></div></section>'''

def sec_about_teaser():
    has = 'kerim-1' in META
    fig = img('kerim-1', "(max-width: 900px) 100vw, 40vw") if has else img('efh-3', "(max-width: 900px) 100vw, 40vw")
    return f'''<section class="band about-t"><div class="wrap about-t__grid">
 <figure class="about-t__fig rv{" about-t__fig--p" if has else ""}">{fig}</figure>
 <div class="about-t__txt rv">{label("WER DAHINTER STEHT")}<h2>Kerim Başkurt, Architekt.</h2>
  <p class="lead">Ich plane Ihr Projekt persönlich – vom ersten Gespräch über den Bauantrag bis zur Abnahme auf der Baustelle.</p>
  <p>Mitglied der Architektenkammer NRW, Atelier in Waltrop, Projekte von Fehmarn bis ins Ruhrgebiet. Über 20 Nutzungsänderungen, mehr als 50 Bauanträge und über 80 Wohneinheiten in der Bauleitung: Ich kenne beide Seiten – den Entwurf am Tisch und die Umsetzung auf der Baustelle.</p>
  <div class="hero__act">{btn("Über uns", u("/ueber-uns"), "dark")}<a class="tlink" href="{SITE["linkedin"]}" rel="noopener" target="_blank">LinkedIn</a><a class="tlink" href="{SITE["instagram"]}" rel="noopener" target="_blank">Instagram</a></div></div>
 </div></section>'''

def sec_journal_teaser():
    cards = ''.join(f'<a class="jcard rv" href="{u("/wissen/"+j["slug"])}"><span class="mono">{e(j["tag"])} · {e(j["date_h"])}</span><h3>{e(j["title"])}</h3><p>{e(j["teaser"])}</p><span class="jcard__go">Weiterlesen {arrow()}</span></a>' for j in JOURNAL[:3])
    return f'''<section class="band band--paper"><div class="wrap">
 <div class="head head--split rv"><div>{label("WISSEN")}<h2>Bauen verstehen.</h2></div>{btn("Alle Beiträge", u("/wissen"), "line")}</div>
 <div class="jgrid">{cards}</div></div></section>'''

def build_services_index():
    path = '/leistungen'; setdepth(path)
    body = f'''<section class="phead"><div class="wrap">{crumbs_html([("Start", "/"), ("Leistungen", path)])}
 {label("LEISTUNGEN")}<h1 class="line">Planung, Genehmigung und Umsetzung.</h1>
 <p class="lead">Wir begleiten Projekte von der ersten Prüfung bis zur Abnahme – oder übernehmen genau den Teil, der fehlt. Für Investoren, Unternehmen und private Bauherren, in NRW und deutschlandweit.</p></div></section>
<section class="band"><div class="wrap"><div class="sgrid">{service_cards()}</div></div></section>
{sec_process()}
<section class="band band--paper"><div class="wrap"><div class="head rv">{label("LEISTUNGSPHASEN")}<h2>Ganz oder in Teilen.</h2></div>
 <div class="lph rv">{''.join(f'<div><b class="mono">LPH {n}</b><span>{t}</span></div>' for n, t in [(1,'Grundlagenermittlung'),(2,'Vorplanung'),(3,'Entwurfsplanung'),(4,'Genehmigungsplanung'),(5,'Ausführungsplanung'),(6,'Vorbereitung der Vergabe'),(7,'Mitwirkung bei der Vergabe'),(8,'Objektüberwachung / Bauleitung'),(9,'Objektbetreuung')])}</div>
 <p class="note rv">Wir arbeiten nach den Leistungsphasen der HOAI – vom kompletten Auftrag bis zu einzelnen Phasen wie Bauantrag oder Bauleitung.</p></div></section>
{checks_band()}
{sec_cta()}'''
    page(path, 'Leistungen: Nutzungsänderung, Bauantrag, Bauleitung | Başkurt',
         'Leistungen von Başkurt – Atelier für Architektur: Nutzungsänderung, Neubau, Umbau und Anbau, Gewerbe, Bauvoranfrage, Bauantrag, Bauleitung und geförderter Wohnungsbau.',
         body, '/leistungen', ld=[crumbs_ld([("Start", "/"), ("Leistungen", path)])])

def build_service(s):
    path = '/' + s['slug']; setdepth(path)
    intro = ''.join(f'<div class="rv"><h2 class="h3">{e(h)}</h2><p>{e(t)}</p></div>' for h, t in s['intro'])
    checks = ''.join(f'<div class="chk rv"><h3>{e(h)}</h3><p>{e(t)}</p></div>' for h, t in s['checks'])
    cases = ''.join(f'<li>{e(c)}</li>' for c in s['cases'])
    projs = ''.join(proj_card(PJ[k]) for k in s['projects'])
    refs = ''
    if s.get('refs'):
        refs = '<div class="refs">' + ''.join(f'<div class="ref rv">{label(a)}<h3>{e(b)}</h3><p class="mono">{e(c).upper()}</p></div>' for a, b, c in s['refs']) + '</div>'
    local = ''
    if s.get('local'):
        local = '<p class="also rv"><span class="mono">AUCH INTERESSANT · </span>' + ' · '.join(f'<a href="{u("/"+l)}">{e(LC[l]["h1"].rstrip("."))}</a>' for l in s['local'] if l in LC) + '</p>'
    hero_key = s['projects'][0] if s['projects'] else 'essen'
    werk = ''
    if s.get('werk'):
        rows = ''.join(f'<li class="werk__r rv"><span class="mono werk__n">{i:02d}</span><span class="werk__a">{e(a)}</span><span class="werk__to" aria-hidden="true">→</span><b class="werk__b">{e(bb)}</b><span class="werk__c">{e(c)}</span></li>' for i, (a, bb, c) in enumerate(s['werk'], 1))
        werk = f'''<section class="band"><div class="wrap"><div class="head rv">{label("AUSWAHL AUS ÜBER 20 NUTZUNGSÄNDERUNGEN")}<h2>Vorher. Nachher.</h2></div>
 <ol class="werk">{rows}</ol><p class="note rv">Orte und Bauherren nennen wir nur mit deren Zustimmung.</p></div></section>'''
    hero_img = s.get('hero') or s.get('hero_img') or pimgs(hero_key)[0]
    refsec = (f'''<section class="band band--paper"><div class="wrap"><div class="head head--split rv"><div>{label("REFERENZEN")}<h2>Projekte aus diesem Bereich.</h2></div>{btn("Alle Projekte", u("/projekte"), "line")}</div>
 <div class="pgrid pgrid--3">{projs}</div></div></section>''') if projs else ''
    site_docs = ''
    if s['slug'] == 'bauleitung':
        def blk(key, tag, h, t, n):
            fig = ''.join(f'<figure class="bd__f bd__f--{i} rv-img">{img(f"{key}-{i}", "(max-width: 900px) 100vw, 50vw" if i == 1 else "(max-width: 900px) 50vw, 25vw")}</figure>' for i in range(1, n + 1))
            return f'<div class="bd" id="{key}"><div class="bd__t rv">{label(tag)}<h3>{e(h)}</h3><p>{e(t)}</p></div><div class="bd__g">{fig}</div></div>'
        site_docs = f'''<section class="band"><div class="wrap"><div class="head rv">{label("AUS DER BAULEITUNG · FOTOS VON DER BAUSTELLE")}<h2>Baustellen, die wir begleiten.</h2></div>
 {blk("schwerte", "SCHWERTE · KURZ VOR FERTIGSTELLUNG", "Mehrfamilienhaus mit 8 Wohneinheiten.", "Bauleitung vom Rohbau bis zur Übergabe: Gewerke koordinieren, Qualität prüfen, Termine halten. Die Wohnungen sind fertig ausgebaut, die Außenanlagen entstehen gerade.", 5)}
 {blk("ascheberg", "ASCHEBERG · IM ROHBAU", "Zwei Nachbarhäuser mit je 12 Wohneinheiten.", "Öffentlich geförderter Wohnungsbau, zwei Häuser parallel nebeneinander. Wir übernehmen die Bauleitung, die Planung stammt von einem anderen Büro.", 5)}
 <p class="note rv">Eigene Fotos von der Baustelle, keine Visualisierungen.</p></div></section>'''
    body = f'''<section class="phead phead--img"><div class="wrap phead__grid">
 <div>{crumbs_html([("Start", "/"), ("Leistungen", "/leistungen"), (s["nav"], path)])}
 {label(s["tag"])}<h1 class="line">{e(s["h1"])}</h1><p class="lead">{e(s["lead"])}</p>
 <div class="hero__act">{btn("Projekt anfragen", u("/kontakt"), "dark")}{btn(s.get("cta2", ("Check zum Festpreis", "/grundstucks-check"))[0], u(s.get("cta2", ("Check zum Festpreis", "/grundstucks-check"))[1]), "line")}</div></div>
 <figure class="phead__fig{" phead__fig--plan" if s.get("hero") else ""}" style="--pos:{s.get('hero_pos', '50% 50%')}">{img(hero_img, "(max-width: 900px) 100vw, 45vw", eager=True)}</figure></div></section>
<section class="band"><div class="wrap cols2">{intro}</div></section>
<section class="band band--paper"><div class="wrap"><div class="head rv">{label("WAS WIR PRÜFEN UND ÜBERNEHMEN")}<h2>Leistungsumfang.</h2></div>
 <div class="chks">{checks}</div></div></section>
{werk}{site_docs}<section class="band"><div class="wrap cols2">
 <div class="rv">{label("TYPISCHE VORHABEN")}<h2>Woran wir arbeiten.</h2><ul class="ticks ticks--big">{cases}</ul>{refs}{local}</div>
 <div class="rv">{label("HÄUFIGE FRAGEN")}<h2>Kurz beantwortet.</h2>{faq_html(s["faq"])}</div></div></section>
{refsec}
{sec_process()}
{sec_cta()}'''
    ld = [crumbs_ld([("Start", "/"), ("Leistungen", "/leistungen"), (s["nav"], path)]), faq_ld(s['faq']),
          {"@context": "https://schema.org", "@type": "Service", "name": s['nav'], "serviceType": s['nav'], "description": s['meta'],
           "provider": {"@id": D + "/#atelier"}, "areaServed": {"@type": "Country", "name": "Deutschland"}, "url": D + path}]
    page(path, s['title'], s['meta'], body, '/leistungen', ld=ld, ogimg=hero_img)

def build_projects_index():
    path = '/projekte'; setdepth(path)
    filters = [('alle', 'Alle'), ('nutzungsaenderung', 'Nutzungsänderung'), ('neubau', 'Neubau'), ('bestand', 'Umbau & Anbau'), ('gewerbe', 'Gewerbe'), ('gefoerdert', 'Gefördert'), ('innen', 'Innenarchitektur'), ('bauleitung', 'Bauleitung')]
    fb = ''.join(f'<button type="button" class="chip{" is-on" if k == "alle" else ""}" data-f="{k}">{t}</button>' for k, t in filters)
    cards = ''.join(proj_card(p) for p in PROJECTS)
    refs = ''.join(f'<a class="pcard rv" href="{u("/bauleitung")}#{k}"><div class="pcard__img">{img(k + "-1", "(max-width: 900px) 100vw, 40vw")}<span class="pcard__st label">{e(st)}</span><span class="pcard__vis mono">Foto</span></div><div class="pcard__body"><span class="pcard__meta mono">{e(m)}</span><h3>{e(t)}</h3><p>{e(x)}</p></div></a>' for k, st, m, t, x in [("schwerte", "KURZ VOR FERTIGSTELLUNG", "SCHWERTE · BAULEITUNG", "Mehrfamilienhaus mit 8 Wohneinheiten", "Bauleitung bis zur Übergabe – Wohnungen ausgebaut, Außenanlagen in Arbeit."), ("ascheberg", "IM ROHBAU", "ASCHEBERG · BAULEITUNG", "Zwei Nachbarhäuser, je 12 Wohneinheiten", "Öffentlich geförderter Wohnungsbau, zwei Häuser parallel. Bauleitung durch uns.")])
    body = f'''<section class="phead"><div class="wrap">{crumbs_html([("Start", "/"), ("Projekte", path)])}
 {label("PROJEKTE")}<h1 class="line">Projekte von <span class="nw">Essen</span> bis <span class="nw">Fehmarn.</span></h1>
 <p class="lead">Nutzungsänderungen, geförderter Wohnungsbau, Gewerbe und Umbauten im Bestand – mit Status und Leistungsumfang. Alle Visualisierungen sind als solche gekennzeichnet.</p></div></section>
<section class="band"><div class="wrap"><div class="chips rv" role="group" aria-label="Projekte filtern">{fb}</div>
 <div class="pgrid pgrid--3" id="plist">{cards}</div>
 <div class="head rv" style="margin-top:96px">{label("WEITERE REFERENZEN · BAULEITUNG")}<h2>Auf der Baustelle.</h2></div><div class="pgrid pgrid--3">{refs}</div>
 <p class="note rv">Dazu kommen über 20 Nutzungsänderungen, von Kosmetik- und Beautystudios über Friseursalons bis zu Werkstätten, sowie Bauanträge für Einfamilienhäuser. Diese Projekte zeigen wir aus Rücksicht auf unsere Bauherren nicht einzeln.</p></div></section>
{sec_cta("Sie planen ein ähnliches Projekt?")}'''
    page(path, 'Projekte: Wohnungsbau, Gewerbe, Umbau | Başkurt',
         'Projekte von Başkurt – Atelier für Architektur: Boardinghouse Essen, geförderte Mehrfamilienhäuser in Dortmund und Ennepetal, Bürogebäude Unna, Umbau Hünxe und Fehmarn.',
         body, '/projekte', ld=[crumbs_ld([("Start", "/"), ("Projekte", path)])])

def build_project(p, i):
    path = '/' + p['slug']; setdepth(path)
    ims = pimgs(p['key'])
    facts = ''.join(f'<div><dt class="mono">{e(k).upper()}</dt><dd>{e(v)}</dd></div>' for k, v in p['facts'])
    text = ''.join(f'<div class="rv"><h2 class="h3">{e(h)}</h2><p>{e(t)}</p></div>' for h, t in p['text'])
    gal = ''.join(f'<button type="button" class="gal__i rv" data-full="{u("/img/"+n+"-"+str(META[n]["t"][-1])+".webp")}" data-alt="{e(META[n]["alt"])}">{img(n, "(max-width: 900px) 100vw, 33vw")}</button>' for n in ims[1:])
    nxt = PROJECTS[(i + 1) % len(PROJECTS)]
    svc_links = [s for s in SERVICES if p['key'] in s['projects']]
    sl = ' · '.join(f'<a href="{u("/"+s["slug"])}">{e(s["nav"])}</a>' for s in svc_links)
    body = f'''<section class="phead phead--proj"><div class="wrap">{crumbs_html([("Start", "/"), ("Projekte", "/projekte"), (p["name"], path)])}
 {label(pmeta(p, True))}<h1 class="line">{e(pname(p))}.</h1></div>
 <figure class="proj__hero">{img(ims[0], "100vw", eager=True)}<figcaption>{label("VISUALISIERUNG")}</figcaption></figure></section>
<section class="band"><div class="wrap proj">
 <aside class="proj__side rv"><div class="proj__big"><b>{e(p["big"][0])}</b><span class="mono">{e(p["big"][1]).upper()}</span></div><dl class="facts">{facts}</dl>
  <p class="mono proj__svc">LEISTUNGSBEREICHE · {sl}</p></aside>
 <div class="proj__text">{text}</div></div></section>
<section class="band band--paper"><div class="wrap"><div class="head rv">{label("BILDER & PLÄNE")}<h2>Einblicke.</h2></div><div class="gal">{gal}</div></div></section>
<section class="band"><div class="wrap next rv"><span class="mono">NÄCHSTES PROJEKT</span><a href="{u("/"+nxt["slug"])}" class="next__a">{e(pname(nxt))} {arrow()}</a></div></section>
{sec_cta("Sie planen ein ähnliches Projekt?")}
<dialog class="lb" id="lb"><button class="lb__x" type="button" aria-label="Schließen">×</button><img alt="" src="data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw=="><p class="mono"></p></dialog>'''
    ld = [crumbs_ld([("Start", "/"), ("Projekte", "/projekte"), (p["name"], path)]),
          {"@context": "https://schema.org", "@type": "CreativeWork", "name": pname(p), "description": p['meta'],
           "creator": {"@id": D + "/#atelier"}, "image": D + f'/img/{ims[0]}-{META[ims[0]]["t"][-1]}.webp', "url": D + path}]
    page(path, p['title'], p['meta'], body, '/projekte', ld=ld, ogimg=ims[0])

def build_local(l):
    path = '/' + l['slug']; setdepth(path)
    s = SV[l['service']]
    checks = ''.join(f'<div class="chk rv"><h3>{e(h)}</h3><p>{e(t)}</p></div>' for h, t in s['checks'])
    projs = ''.join(proj_card(PJ[k]) for k in l['projects'])
    himg = l.get('img') or pimgs(l["projects"][0])[0]
    faq = l.get('faq') or s['faq'][:3]
    extra = ''.join(f'<div class="rv"><h2 class="h3">{e(h)}</h2><p>{e(t)}</p></div>' for h, t in l.get('extra', []))
    extra = f'<section class="band"><div class="wrap cols2">{extra}</div></section>' if extra else ''
    body = f'''<section class="phead phead--img"><div class="wrap phead__grid">
 <div>{crumbs_html([("Start", "/"), (s["nav"], "/" + s["slug"]), (l["h1"].rstrip("."), path)])}
 {label(l["tag"])}<h1 class="line">{e(l["h1"])}</h1><p class="lead">{e(l["lead"])}</p>
 <div class="hero__act">{btn("Projekt anfragen", u("/kontakt"), "dark")}{btn("Gebäude-Check", u("/grundstucks-check"), "line")}</div></div>
 <figure class="phead__fig" style="--pos:{l.get('pos', '50% 50%')}">{img(himg, "(max-width: 900px) 100vw, 45vw", eager=True)}</figure></div></section>
<section class="band"><div class="wrap narrow rv"><p class="big">{e(l["body"])}</p></div></section>
{extra}
<section class="band band--paper"><div class="wrap"><div class="head rv">{label("WAS WIR FÜR SIE KLÄREN")}<h2>Prüfpunkte.</h2></div><div class="chks">{checks}</div></div></section>
<section class="band"><div class="wrap cols2"><div class="rv">{label("HÄUFIGE FRAGEN")}<h2>Kurz beantwortet.</h2>{faq_html(faq)}</div>
 <div class="rv">{label("PROJEKT")}<h2>Aus unserer Praxis.</h2><div class="pgrid pgrid--1">{projs}</div></div></div></section>
{sec_process()}
{sec_cta()}'''
    page(path, l['title'], l['meta'], body, '/leistungen', ld=[crumbs_ld([("Start", "/"), (s["nav"], "/" + s["slug"]), (l["h1"].rstrip("."), path)]), faq_ld(faq)], ogimg=himg)

def build_checks():
    path = '/grundstucks-check'; setdepth(path)
    cards = ''
    for c in CHECKS:
        tiers = ''.join(f'<li><span>{e(a)}</span><b>{e(b)}</b></li>' for a, b in c['tiers'])
        items = ''.join(f'<li>{e(x)}</li>' for x in c['items'])
        cards += f'''<article class="ccard rv"><span class="mono">{e(c["for"]).upper()}</span><h2>{e(c["name"])}</h2><p class="ccard__p">{e(c["price"])}</p>
 <ul class="ticks">{items}</ul><ul class="tiers">{tiers}</ul><p class="note">{e(c["note"])}</p></article>'''
    opts = ''.join(f'<option>{e(a)} – {e(b)}</option>' for c in CHECKS for a, b in c['tiers'])
    faq = [('Ist das Ergebnis verbindlich?', 'Nein. Der Bericht ist eine fachliche Ersteinschätzung. Verbindlich entscheidet nur die Bauaufsicht, etwa über eine Bauvoranfrage.'),
           ('Wer prüft den Bericht?', 'Jeder Bericht wird von einem Architekten der Architektenkammer NRW geprüft und freigegeben.'),
           ('Muss ich den Bebauungsplan besorgen?', 'Nein. Die Adresse genügt; Unterlagen können Sie optional mitschicken.'),
           ('Was, wenn das Grundstück nicht geprüft werden kann?', 'Dann erfahren Sie das innerhalb von einem Werktag und erhalten den vollen Betrag zurück.')]
    body = f'''<section class="phead"><div class="wrap">{crumbs_html([("Start", "/"), ("Checks", path)])}
 {label("CHECKS · FESTPREIS", signal=True)}<h1 class="line">Erst prüfen, dann planen.</h1>
 <p class="lead">Bevor Sie ein Grundstück kaufen, eine Gewerbefläche mieten oder in Planung investieren: Wir prüfen Baurecht und Machbarkeit und geben Ihnen ein klares Ergebnis – zum Festpreis.</p></div></section>
<section class="band"><div class="wrap ccards">{cards}</div></section>
<section class="band band--paper"><div class="wrap cols2">
 <div class="rv">{label("BESTELLEN")}<h2>Check bestellen.</h2><p>Adresse und Vorhaben genügen. Sie erhalten eine Auftragsbestätigung per E-Mail; die Zahlung erfolgt per Rechnung.</p>{faq_html(faq)}</div>
 <form class="form rv" data-form="check" novalidate>
  <label>Check<select name="check" required>{opts}</select></label>
  <label>Adresse des Grundstücks oder Gebäudes<input name="adresse" required autocomplete="off"></label>
  <label>Ihr Vorhaben<textarea name="vorhaben" rows="4" required placeholder="z. B. Einfamilienhaus mit Einliegerwohnung, Laden zu Kosmetikstudio …"></textarea></label>
  <div class="form__2"><label>Name<input name="name" required autocomplete="name"></label><label>E-Mail<input name="email" type="email" required autocomplete="email"></label></div>
  <label>Telefon (optional)<input name="telefon" type="tel" autocomplete="tel"></label>
  <label class="cb"><input type="checkbox" name="agb" required><span>Ich akzeptiere die <a href="{u("/agb")}">AGB</a> inkl. Widerrufsbelehrung und verlange, dass die Prüfung vor Ablauf der Widerrufsfrist beginnt. Mein Widerrufsrecht erlischt mit vollständiger Leistung.</span></label>
  <label class="cb"><input type="checkbox" name="ds" required><span>Ich habe die <a href="{u("/datenschutz")}">Datenschutzhinweise</a> gelesen.</span></label>
  <button class="btn btn--dark" type="submit"><span>Kostenpflichtig bestellen</span>{arrow()}</button>
  <p class="form__msg mono" role="status"></p></form></div></section>
{sec_cta()}'''
    page(path, 'Grundstücks-Check & Gebäude-Check zum Festpreis | Başkurt',
         'Grundstücks-Check ab 149 € und Gebäude-Check für 990 €: Baurecht, Bebaubarkeit, Nutzungsänderung und Förderung prüfen – vom Architekten, Ergebnis in 3 bis 5 Werktagen.',
         body, '/grundstucks-check', ld=[crumbs_ld([("Start", "/"), ("Checks", path)]), faq_ld(faq)])

def build_about():
    path = '/ueber-uns'; setdepth(path)
    n, r, t = ABOUT['person']
    vals = ''.join(f'<div class="chk rv"><h3>{e(a)}</h3><p>{e(b)}</p></div>' for a, b in ABOUT['values'])
    paras = ''.join(f'<p>{e(x)}</p>' for x in ABOUT['paras'])
    body = f'''<section class="phead phead--img"><div class="wrap phead__grid">
 <div>{crumbs_html([("Start", "/"), ("Über uns", path)])}
 {label("ATELIER · WALTROP")}<h1 class="line">Architektur, die umgesetzt wird.</h1><p class="lead">{e(ABOUT["lead"])}</p>
 <div class="hero__act">{btn("Projekt anfragen", u("/kontakt"), "dark")}<a class="tlink" href="{SITE["linkedin_person"]}" rel="noopener" target="_blank">Kerim auf LinkedIn</a></div></div>
 <figure class="phead__fig phead__fig--person">{img("kerim-1", "(max-width: 900px) 100vw, 45vw", eager=True)}</figure></div></section>
<section class="band"><div class="wrap about">
 <aside class="about__card rv"><span class="label">STECKBRIEF</span>
  <h2 class="h3">{e(n)}</h2>
  <dl class="facts">
   <div><dt class="mono">BERUF</dt><dd>Architekt (B.Sc.)</dd></div>
   <div><dt class="mono">KAMMER</dt><dd>Architektenkammer Nordrhein-Westfalen, bauvorlageberechtigt</dd></div>
   <div><dt class="mono">ATELIER</dt><dd>{e(SITE["street"])}, {e(SITE["zip"])} {e(SITE["city"])}</dd></div>
   <div><dt class="mono">EINSATZGEBIET</dt><dd>NRW und deutschlandweit</dd></div>
   <div><dt class="mono">ERFAHRUNG</dt><dd>20+ Nutzungsänderungen · 50+ Bauanträge · 100+ Wohneinheiten geplant · 80+ in der Bauleitung</dd></div>
  </dl>
  <p class="about__ct"><a class="nw" href="tel:{SITE["phone_href"]}">{e(SITE["phone"])}</a><br><a class="nw" href="mailto:{SITE["mail"]}">{e(SITE["mail"])}</a></p>
  {btn("Projekt anfragen", u("/kontakt"), "light")}</aside>
 <div class="about__txt">{''.join(f'<div class="rv"><h3>{e(h)}</h3><p>{e(x)}</p></div>' for h, x in zip(["Schwerpunkt", "Arbeitsweise", "Planung und Baustelle", "Digital"], ABOUT["paras"]))}</div></div></section>
<section class="band band--paper"><div class="wrap"><div class="head rv">{label("HALTUNG")}<h2>Wie wir arbeiten.</h2></div><div class="chks chks--3">{vals}</div></div></section>
<section class="band"><div class="wrap"><div class="head head--split rv"><div>{label("AUF DER BAUSTELLE")}<h2>Vom Plan auf die Baustelle.</h2></div><p>Wir planen nicht nur am Tisch. In der Bauleitung begleiten wir Neubau und Kernsanierung bis zur Abnahme – über 80 Wohneinheiten bisher.</p></div>
 <div class="praxis rv">{''.join(f'<figure class="rv-img">{img(k, "(max-width: 760px) 100vw, 33vw")}</figure>' for k in ["kerim-3", "schwerte-1", "huenxe-5"])}</div></div></section>
{sec_numbers()}
{sec_cta("Sprechen wir über Ihr Vorhaben.")}'''
    page(path, 'Über uns | Architekt Kerim Başkurt, Waltrop | Başkurt',
         'Inhabergeführtes Architekturbüro in Waltrop: Kerim Başkurt, Architekt AKNW. Nutzungsänderung, Wohnungsbau, Gewerbe und Bauleitung – in NRW und deutschlandweit.',
         body, '/ueber-uns', ld=[crumbs_ld([("Start", "/"), ("Über uns", path)]), person_ld()], ogimg='kerim-1')

def person_ld():
    return {"@context": "https://schema.org", "@type": "Person", "@id": D + "/#kerim", "name": "Kerim Başkurt", "jobTitle": "Architekt (AKNW)",
            "worksFor": {"@id": D + "/#atelier"}, "image": D + "/img/kerim-1-" + str(META["kerim-1"]["t"][-1]) + ".webp",
            "memberOf": {"@type": "Organization", "name": "Architektenkammer Nordrhein-Westfalen"},
            "knowsAbout": ["Nutzungsänderung", "Bauantrag", "Neubau", "Wohnungsbau", "Innenarchitektur", "Bauleitung", "Aufteilungsplan", "Bau-Turbo § 246e BauGB", "Künstliche Intelligenz in der Architektur", "Digitalisierung im Planungsbüro"],
            "sameAs": [SITE['linkedin_person'], SITE['instagram_person'], SITE['linkedin'], SITE['instagram']], "url": D + "/ueber-uns"}

def build_contact():
    path = '/kontakt'; setdepth(path)
    kinds = ['Nutzungsänderung', 'Nutzungsänderung Gastronomie', 'Nutzungsänderung Kosmetik / Praxis', 'Neubau Einfamilienhaus', 'Neubau Mehrfamilienhaus', 'Umbau / Anbau / Sanierung', 'Gewerbe / Büro / Boardinghouse', 'Bauvoranfrage / Machbarkeit', 'Bauantrag', 'Aufteilungsplan / Abgeschlossenheit', 'Innenarchitektur', 'Bauleitung', 'Geförderter Wohnungsbau', 'Sonstiges']
    opts = ''.join(f'<option>{k}</option>' for k in kinds)
    body = f'''<section class="phead"><div class="wrap">{crumbs_html([("Start", "/"), ("Kontakt", path)])}
 {label("KONTAKT")}<h1 class="line">Erzählen Sie uns von Ihrem Projekt.</h1>
 <p class="lead">Ob Kosmetikstudio oder Bürogebäude, Anbau oder Mehrfamilienhaus: Schildern Sie kurz Ihr Vorhaben und den Stand. Sie erhalten eine erste Einschätzung und die nächsten Schritte.</p></div></section>
<section class="band"><div class="wrap cols2">
 <form class="form rv" data-form="kontakt" novalidate>
  <div class="form__2"><label>Name<input name="name" required autocomplete="name"></label><label>Telefon<input name="telefon" type="tel" autocomplete="tel"></label></div>
  <label>E-Mail<input name="email" type="email" required autocomplete="email"></label>
  <div class="form__2"><label>Projektstandort<input name="ort" required placeholder="Stadt"></label><label>Projektart<select name="art" required><option value="" disabled selected>Bitte wählen</option>{opts}</select></label></div><input class="hp" type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
  <label>Ihr Vorhaben<textarea name="nachricht" rows="6" required placeholder="Was ist geplant, wie ist der Stand, bis wann soll es fertig sein?"></textarea></label>
  <label class="cb"><input type="checkbox" name="mehrere"><span>Es geht um mehrere Standorte oder Gebäude.</span></label>
  <label class="cb"><input type="checkbox" name="ds" required><span>Ich habe die <a href="{u("/datenschutz")}">Datenschutzhinweise</a> gelesen.</span></label>
  <button class="btn btn--dark" type="submit"><span>Anfrage senden</span>{arrow()}</button>
  <p class="form__msg mono" role="status"></p></form>
 <div class="rv contact">
  <div class="contact__p"><figure>{img("kerim-1", "160px")}</figure><div><h2 class="h3">Ihr Ansprechpartner</h2><p><b>Kerim Başkurt</b><br>Architekt, Mitglied der Architektenkammer NRW</p></div></div>
  <div>{label("ATELIER")}<p class="big">{e(SITE["street"])}<br>{e(SITE["zip"])} {e(SITE["city"])}</p></div>
  <div>{label("TELEFON")}<p class="big"><a href="tel:{SITE["phone_href"]}">{e(SITE["phone"])}</a></p></div>
  <div>{label("E-MAIL")}<p class="big"><a href="mailto:{SITE["mail"]}">{e(SITE["mail"])}</a></p></div>
  <p>Büro in Waltrop, Projekte in Dortmund, Essen, Bochum, Unna, im Ruhrgebiet und deutschlandweit.</p></div></div></section>'''
    page(path, 'Kontakt | Architekt in Waltrop anfragen | Başkurt',
         'Kontakt zu Başkurt – Atelier für Architektur in Waltrop: Projektanfrage für Nutzungsänderung, Neubau, Umbau, Bauantrag und Bauleitung – Telefon, E-Mail oder Formular.',
         body, '/kontakt', ld=[crumbs_ld([("Start", "/"), ("Kontakt", path)])])

def legal_text_to_html(txt, heads):
    out = []
    for line in [x.strip() for x in txt.split('\n') if x.strip()]:
        if line in heads or (re.match(r'^\d+\.? [A-ZÄÖÜ]', line) and not re.match(r'^\d{5} ', line) and len(line) < 70):
            out.append(f'<h2 class="h3">{e(line)}</h2>')
        else:
            out.append(f'<p>{e(line)}</p>')
    return ''.join(out)

def build_legal():
    imp = WIX['/impressum']['text'].replace('IMPRESSUMAngaben', 'Angaben')
    imp = imp.replace('HDI Versicherung AG\nAngaben zum räumlichen Geltungsbereich des Versicherungsschutzes sind entsprechend dem bestehenden Versicherungsvertrag anzugeben.', 'HDI Versicherung AG, HDI-Platz 1, 30659 Hannover\nRäumlicher Geltungsbereich: Deutschland sowie berufliche Tätigkeit im Ausland (weltweit; für die USA, US-Territorien und Kanada mit Einschränkungen).')
    imp = imp.replace('Das Ministerium führt 2026 diese Bezeichnung.\n', '')
    imp = imp.replace('Berufsrechtliche Angaben\n', 'Umsatzsteuer\nUmsatzsteuer-Identifikationsnummer gemäß § 27a Umsatzsteuergesetz:\n' + SITE['vat'] + '\nBerufsrechtliche Angaben\n', 1)
    heads = {'Kontakt', 'Umsatzsteuer', 'Berufsrechtliche Angaben', 'Berufsrechtliche Regelungen', 'Aufsichtsbehörde', 'Berufshaftpflichtversicherung', 'Angaben gemäß § 5 Digitale-Dienste-Gesetz (DDG)'}
    pages_ = [('/impressum', 'Impressum', legal_text_to_html(imp, heads))]
    ds = f'''<h2 class="h3">1. Verantwortlicher</h2><p>Kerim Baskurt, Baskurt – Atelier für Architektur, {SITE["street"]}, {SITE["zip"]} {SITE["city"]}, Telefon {SITE["phone"]}, E-Mail {SITE["mail"]}</p>
<h2 class="h3">2. Hosting und Server-Logdateien</h2><p>Diese Website wird auf einem Server der IONOS SE, Elgendorfer Str. 57, 56410 Montabaur, Deutschland, betrieben. Beim Aufruf werden technisch notwendige Daten verarbeitet (IP-Adresse, Datum und Uhrzeit, aufgerufene Seite, Referrer, Browser und Betriebssystem). Rechtsgrundlage ist Art. 6 Abs. 1 lit. f DSGVO (sicherer und stabiler Betrieb). Die Logdateien werden nach spätestens 14 Tagen gelöscht. Mit IONOS besteht ein Vertrag zur Auftragsverarbeitung.</p>
<h2 class="h3">3. Keine Cookies, kein Tracking, keine externen Schriften</h2><p>Diese Website setzt keine Cookies und verwendet keine Analyse- oder Werbedienste. Schriften werden vom eigenen Server geladen; es wird keine Verbindung zu Google oder anderen Drittanbietern aufgebaut.</p>
<h2 class="h3">4. Kontakt- und Bestellformular, E-Mail, Telefon</h2><p>Wenn Sie uns über ein Formular, per E-Mail oder telefonisch kontaktieren oder einen Check bestellen, verarbeiten wir Ihre Angaben zur Bearbeitung der Anfrage bzw. zur Durchführung des Vertrags (Art. 6 Abs. 1 lit. b DSGVO). Die Daten werden gelöscht, sobald sie nicht mehr erforderlich sind und keine gesetzlichen Aufbewahrungspflichten entgegenstehen.</p>
<h2 class="h3">5. Links zu sozialen Netzwerken</h2><p>Auf Instagram und LinkedIn verweisen wir nur mit einfachen Links. Daten werden erst übertragen, wenn Sie den Link anklicken; dann gelten die Datenschutzbestimmungen des jeweiligen Anbieters.</p>
<h2 class="h3">6. Ihre Rechte</h2><p>Sie haben das Recht auf Auskunft, Berichtigung, Löschung, Einschränkung der Verarbeitung, Datenübertragbarkeit und Widerspruch gegen Verarbeitungen auf Grundlage von Art. 6 Abs. 1 lit. f DSGVO. Eine erteilte Einwilligung können Sie jederzeit widerrufen.</p>
<h2 class="h3">7. Beschwerderecht</h2><p>Sie können sich bei einer Aufsichtsbehörde beschweren, zum Beispiel bei der Landesbeauftragten für Datenschutz und Informationsfreiheit Nordrhein-Westfalen, www.ldi.nrw.de.</p>
<p class="note">Stand: {datetime.date.today().strftime("%m/%Y")}</p>'''
    pages_.append(('/datenschutz', 'Datenschutzerklärung', ds))
    A = SITE["mail"]
    agb_h = f"""<p class="mono">Stand: November 2026</p>
<h2 class="h3">1. Anbieter und Geltungsbereich</h2><p>Diese Bedingungen gelten für alle Bestellungen des Grundstücks-Checks und des Gebäude-Checks über diese Website. Anbieter ist Kerim Başkurt, Başkurt – Atelier für Architektur, {SITE["street"]}, {SITE["zip"]} {SITE["city"]}, E-Mail: {A}. Für Planungs- und Bauleitungsaufträge gelten gesonderte Verträge.</p>
<h2 class="h3">2. Leistung Grundstücks-Check</h2><p>Wir erstellen eine unverbindliche fachliche Ersteinschätzung der planungsrechtlichen Bebaubarkeit eines Grundstücks in Nordrhein-Westfalen. Grundlage sind digital öffentlich zugängliche Geobasis- und Planungsdaten sowie Ihre Angaben. Jeder Bericht wird von einem Architekten geprüft. Nicht geschuldet sind insbesondere Bauakteneinsicht, Auskünfte bei Behörden, Ortsbesichtigungen, Bauvoranfragen, Bauanträge und die Prüfung nicht genannter örtlicher Satzungen.</p>
<h2 class="h3">3. Leistung Gebäude-Check</h2><p>Wir erstellen eine unverbindliche fachliche Ersteinschätzung zu einem Bestandsgebäude: Baurecht und Genehmigungsfähigkeit der geplanten Nutzung, Machbarkeit von Umnutzung, Anbau oder Aufstockung, ein grober Kostenrahmen und ein Überblick über in Frage kommende Förderprogramme. Grundlage sind Ihre Angaben und Unterlagen sowie öffentlich zugängliche Daten. Sie erhalten einen PDF-Bericht und einen Ergebnistermin mit dem Architekten. Nicht geschuldet sind die unter Nr. 2 genannten Leistungen.</p>
<h2 class="h3">4. Unverbindlichkeit</h2><p>Die Ersteinschätzung ersetzt keinen Bauvorbescheid und keine Baugenehmigung. Verbindlich entscheidet allein die zuständige Bauaufsichtsbehörde. Empfiehlt der Bericht eine Bauvoranfrage, sollte eine Kauf- oder Mietentscheidung erst nach deren Ergebnis getroffen werden.</p>
<h2 class="h3">5. Vertragsschluss, Preise und Zahlung</h2><p>Mit dem Absenden des Bestellformulars geben Sie ein verbindliches Angebot ab. Der Vertrag kommt mit unserer Auftragsbestätigung per E-Mail zustande. Es gelten die zum Bestellzeitpunkt angegebenen Festpreise. Alle Preise sind Endpreise einschließlich Umsatzsteuer. Die Zahlung erfolgt per Rechnung, die Sie mit der Auftragsbestätigung erhalten.</p>
<h2 class="h3">6. Lieferung</h2><p>Der Bericht zum Grundstücks-Check wird innerhalb von 3 Werktagen, der Bericht zum Gebäude-Check innerhalb von 5 Werktagen nach Zahlungseingang als PDF per E-Mail übermittelt. Eine Rückfrage per E-Mail zum Bericht ist im Preis enthalten.</p>
<h2 class="h3">7. Erstattung</h2><p>Ist eine Prüfung mangels verfügbarer Unterlagen nicht möglich, teilen wir Ihnen das innerhalb von 1 Werktag mit, stornieren den Auftrag und erstatten einen bereits gezahlten Betrag vollständig.</p>
<h2 class="h3">8. Anrechnung</h2><p>Beauftragen Sie Başkurt – Atelier für Architektur im Anschluss mit der Planung für dasselbe Grundstück oder Gebäude, wird der Preis des Checks vollständig auf das Honorar angerechnet.</p>
<h2 class="h3">9. Haftung</h2><p>Wir haften unbeschränkt bei Vorsatz und grober Fahrlässigkeit sowie bei Verletzung von Leben, Körper oder Gesundheit. Bei leichter Fahrlässigkeit haften wir nur bei Verletzung wesentlicher Vertragspflichten, begrenzt auf den vertragstypisch vorhersehbaren Schaden.</p>
<h2 class="h3">10. Widerrufsbelehrung</h2><p><strong>Widerrufsrecht:</strong> Sie haben das Recht, binnen vierzehn Tagen ohne Angabe von Gründen diesen Vertrag zu widerrufen. Die Widerrufsfrist beträgt vierzehn Tage ab dem Tag des Vertragsabschlusses. Um Ihr Widerrufsrecht auszuüben, müssen Sie uns (Kerim Başkurt, Başkurt – Atelier für Architektur, {SITE["street"]}, {SITE["zip"]} {SITE["city"]}, E-Mail: {A}) mittels einer eindeutigen Erklärung (zum Beispiel per E-Mail oder Brief) über Ihren Entschluss, diesen Vertrag zu widerrufen, informieren. Sie können dafür das unten stehende Muster-Widerrufsformular verwenden, das jedoch nicht vorgeschrieben ist. Zur Wahrung der Widerrufsfrist reicht es aus, dass Sie die Mitteilung über die Ausübung des Widerrufsrechts vor Ablauf der Widerrufsfrist absenden.</p>
<p><strong>Folgen des Widerrufs:</strong> Wenn Sie diesen Vertrag widerrufen, haben wir Ihnen alle Zahlungen, die wir von Ihnen erhalten haben, unverzüglich und spätestens binnen vierzehn Tagen ab dem Tag zurückzuzahlen, an dem die Mitteilung über Ihren Widerruf dieses Vertrags bei uns eingegangen ist. Für diese Rückzahlung verwenden wir dasselbe Zahlungsmittel, das Sie bei der ursprünglichen Transaktion eingesetzt haben, es sei denn, mit Ihnen wurde ausdrücklich etwas anderes vereinbart; in keinem Fall werden Ihnen wegen dieser Rückzahlung Entgelte berechnet. Haben Sie verlangt, dass die Dienstleistung während der Widerrufsfrist beginnen soll, so haben Sie uns einen angemessenen Betrag zu zahlen, der dem Anteil der bis zu dem Zeitpunkt, zu dem Sie uns von der Ausübung des Widerrufsrechts hinsichtlich dieses Vertrags unterrichten, bereits erbrachten Dienstleistungen im Vergleich zum Gesamtumfang der im Vertrag vorgesehenen Dienstleistungen entspricht.</p>
<p><strong>Erlöschen des Widerrufsrechts:</strong> Das Widerrufsrecht erlischt, wenn wir die Dienstleistung vollständig erbracht haben und mit der Ausführung erst begonnen haben, nachdem Sie dazu Ihre ausdrückliche Zustimmung gegeben und gleichzeitig bestätigt haben, dass Sie Ihr Widerrufsrecht bei vollständiger Vertragserfüllung durch uns verlieren.</p>
<h2 class="h3">11. Muster-Widerrufsformular</h2><p>Wenn Sie den Vertrag widerrufen wollen, füllen Sie bitte dieses Formular aus und senden Sie es zurück.</p>
<p>An Kerim Başkurt, Başkurt – Atelier für Architektur, {SITE["street"]}, {SITE["zip"]} {SITE["city"]}, E-Mail: {A}:<br>Hiermit widerrufe(n) ich/wir (*) den von mir/uns (*) abgeschlossenen Vertrag über die Erbringung der folgenden Dienstleistung (*): Grundstücks-Check / Gebäude-Check<br>Bestellt am (*) / erhalten am (*)<br>Name des/der Verbraucher(s)<br>Anschrift des/der Verbraucher(s)<br>Unterschrift des/der Verbraucher(s) (nur bei Mitteilung auf Papier)<br>Datum<br>(*) Unzutreffendes streichen.</p>
<h2 class="h3">12. Schlussbestimmungen</h2><p>Es gilt deutsches Recht. Bei Verbrauchern gilt diese Rechtswahl nur, soweit dadurch nicht der Schutz durch zwingende Bestimmungen des Rechts des Staates, in dem der Verbraucher seinen gewöhnlichen Aufenthalt hat, entzogen wird. Wir sind nicht bereit und nicht verpflichtet, an Streitbeilegungsverfahren vor einer Verbraucherschlichtungsstelle teilzunehmen.</p>"""
    pages_.append(('/agb', 'Allgemeine Geschäftsbedingungen', agb_h))
    for path, t, h in pages_:
        setdepth(path)
        body = f'<section class="phead"><div class="wrap">{crumbs_html([("Start", "/"), (t, path)])}<h1 class="line">{e(t)}.</h1></div></section><section class="band"><div class="wrap narrow prose legal">{h}</div></section>'
        page(path, f'{t} | Başkurt – Atelier für Architektur', f'{t} von Başkurt – Atelier für Architektur, Waltrop.', body, robots='noindex,follow')

def mark_vis():
    import glob, re
    rx = re.compile(r'(<(figure|button)\b[^>]*>)(.*?)(</\2>)', re.S)
    def f(m):
        inner = m.group(3)
        if 'alt="Visualisierung' in inner and 'pcard__vis' not in inner and 'class="vis' not in inner:
            return m.group(1) + inner + '<span class="vis mono" aria-hidden="true">Visualisierung</span>' + m.group(4)
        return m.group(0)
    for fn in glob.glob(os.path.join(OUT, '**', '*.html'), recursive=True):
        t = open(fn).read(); t2 = rx.sub(f, t)
        if t2 != t: open(fn, 'w').write(t2)

def build_404():
    setdepth('/404')
    body = f'<section class="phead"><div class="wrap">{label("404")}<h1 class="line">Diese Seite gibt es nicht.</h1><p class="lead">Vielleicht hilft einer dieser Wege weiter.</p><div class="hero__act">{btn("Zur Startseite", u("/"), "dark")}{btn("Leistungen", u("/leistungen"), "line")}</div></div></section>'
    page('/404', 'Seite nicht gefunden | Başkurt', 'Seite nicht gefunden.', body, robots='noindex')
    if not PREVIEW:
        shutil.move(os.path.join(OUT, '404', 'index.html'), os.path.join(OUT, '404.html')); os.rmdir(os.path.join(OUT, '404'))

def build_area():
    path = '/architekt-nrw'; setdepth(path)
    faq = [('Wann brauche ich in NRW einen Architekten?', 'Für genehmigungspflichtige Vorhaben – Neubau, Anbau, viele Umbauten und die meisten Nutzungsänderungen – muss der Bauantrag in NRW von einer bauvorlageberechtigten Person aufgestellt werden, in der Regel von Architektinnen und Architekten. Als Mitglied der Architektenkammer NRW übernehmen wir das.'),
           ('Was kostet ein Architekt?', 'Das Honorar richtet sich nach Umfang und Leistungsphasen; die HOAI dient dabei als Orientierung. Nach einem ersten Gespräch erhalten Sie ein konkretes Angebot. Für eine schnelle Ersteinschätzung gibt es Checks zum Festpreis.'),
           ('Arbeiten Sie nur im Ruhrgebiet?', 'Nein. Unser Atelier ist in Waltrop, wir planen in ganz NRW und deutschlandweit – von Essen, Dortmund und Bochum bis Fehmarn.'),
           ('Übernehmen Sie auch nur einen Teil der Leistungen?', 'Ja. Vom kompletten Projekt bis zu einzelnen Leistungen wie Bauantrag, Aufteilungsplan, Innenarchitektur oder Bauleitung.')]
    places = [('Essen', 'Bürogebäude wird Boardinghouse', 'nutzungsanderung-boardinghouse-essen'), ('Ennepetal', '24 Wohnungen anstelle einer Gewerbebrache', 'mehrfamilienhaus-ennepetal'),
              ('Unna', 'Bürogebäude mit Betriebsleiterhaus', 'buerogebaeude-unna'), ('Dortmund', 'Mehrfamilienhaus in zweiter Reihe', 'mehrfamilienhaus-dortmund'),
              ('Bochum', 'Wohnband aus sechs Baukörpern', 'wohnungsbau-bochum'), ('Hünxe', 'Umbau und Erweiterung mit Bauleitung', 'umbau-einfamilienhaus-huenxe'),
              ('Waltrop', 'Atelier und Bauanträge vor Ort', 'architekt-waltrop'), ('Fehmarn', 'Weiterbauen am Bestand', 'umbau-erweiterung-fehmarn')]
    pl = ''.join(f'<li class="werk__r rv"><span class="mono werk__n">{i:02d}</span><b class="werk__b">{e(a)}</b><span class="werk__c"><a href="{u("/"+s)}">{e(t)}</a></span></li>' for i, (a, t, s) in enumerate(places, 1))
    body = f'''<section class="phead"><div class="wrap">{crumbs_html([("Start", "/"), ("Architekt NRW", path)])}
 {label("ARCHITEKT AKNW · NORDRHEIN-WESTFALEN")}<h1 class="line">Architekt in NRW – von Waltrop aus für das ganze Land.</h1>
 <p class="lead">Neubau, Umbau, Nutzungsänderung, Bauantrag, Innenarchitektur und Bauleitung: Başkurt – Atelier für Architektur plant für Investoren, Unternehmen und private Bauherren in Nordrhein-Westfalen und deutschlandweit. Inhaber Kerim Başkurt ist Mitglied der Architektenkammer NRW.</p>
 <div class="hero__act">{btn("Projekt anfragen", u("/kontakt"), "dark")}{btn("Leistungen", u("/leistungen"), "line")}</div></div></section>
<section class="band"><div class="wrap"><div class="head rv">{label("ORTE & PROJEKTE")}<h2>Wo wir geplant haben.</h2></div><ol class="werk werk--3">{pl}</ol>
 <p class="also rv"><span class="mono">ARCHITEKT IN IHRER STADT · </span>{" · ".join(f'<a href="{u("/"+c["slug"])}">{e(c["city"])}</a>' for c in CITIES)}</p>
 <p class="note rv">Außerdem haben wir unter anderem in Herne, Herten, Gladbeck, Oberhausen, Lünen, Schwerte, Ascheberg und Düsseldorf geplant oder Bauleitungen übernommen – und deutschlandweit, etwa auf Fehmarn.</p></div></section>
{sec_services_index()}
<section class="band"><div class="wrap cols2"><div class="rv">{label("HÄUFIGE FRAGEN")}<h2>Architekt in NRW: kurz beantwortet.</h2></div><div class="rv">{faq_html(faq)}</div></div></section>
{sec_cta()}'''
    page(path, 'Architekt NRW | Architekturbüro für Neubau & Umbau | Başkurt',
         'Architekt in NRW aus Waltrop: Neubau, Umbau, Nutzungsänderung, Bauantrag und Bauleitung in Essen, Dortmund, Bochum, Unna und deutschlandweit.',
         body, '', ld=[crumbs_ld([("Start", "/"), ("Architekt NRW", path)]), faq_ld(faq)])

def build_cities():
    for c in CITIES:
        path = '/' + c['slug']; setdepth(path); city = c['city']
        sv = [SV[k] for k in c['focus']]
        svc = ''.join(f'<a class="jcard rv" href="{u("/"+s["slug"])}"><span class="mono">{e(s["tag"])}</span><h3>{e(s["nav"])} in {e(city)}</h3><p>{e(s["card"])}</p><span class="jcard__go">Mehr erfahren {arrow()}</span></a>' for s in sv)
        projs = ''.join(proj_card(PJ[k]) for k in c['projects'])
        faq = [(f'Brauche ich für mein Vorhaben in {city} einen Architekten?', f'Für genehmigungspflichtige Vorhaben – Neubau, Anbau, viele Umbauten und die meisten Nutzungsänderungen – muss der Bauantrag von einer bauvorlageberechtigten Person bei der Bauaufsicht in {city} eingereicht werden. Als Mitglied der Architektenkammer NRW übernehmen wir das.'),
               (f'Wie schnell können Sie in {city} starten?', 'Nach einem ersten Gespräch und einer Ortsbesichtigung erhalten Sie ein Angebot. Für eine schnelle Einschätzung vorab gibt es unseren Grundstücks- oder Gebäude-Check zum Festpreis.'),
               (f'Planen Sie auch außerhalb von {city}?', f'Ja. Neben {city} arbeiten wir unter anderem in {", ".join(c["near"])} – und deutschlandweit, etwa auf Fehmarn.')]
        body = f'''<section class="phead"><div class="wrap">{crumbs_html([("Start", "/"), ("Architekt NRW", "/architekt-nrw"), ("Architekt " + city, path)])}
 {label("ARCHITEKT AKNW · " + city.upper() + " · " + c["kreis"].upper())}<h1 class="line">Architekt für {e(city)} – Planung, Bauantrag und Bauleitung.</h1>
 <p class="lead">{e(c["intro"])}</p>
 <div class="hero__act">{btn("Projekt anfragen", u("/kontakt"), "dark")}{btn("Gebäude-Check", u("/grundstucks-check"), "line")}<a class="tlink" href="tel:{SITE["phone_href"]}">{e(SITE["phone"])}</a></div></div></section>
<section class="band"><div class="wrap"><div class="head rv">{label("SCHWERPUNKTE IN " + city.upper())}<h2>Was wir in {e(city)} für Sie übernehmen.</h2></div><div class="jgrid">{svc}</div>
 <p class="also rv"><span class="mono">ALLE LEISTUNGEN · </span>{" · ".join(f'<a href="{u("/"+s["slug"])}">{e(s["nav"])}</a>' for s in SERVICES)}</p></div></section>
<section class="band"><div class="wrap cols2">{''.join(f'<div class="rv"><h2 class="h3">{e(h)}</h2><p>{e(t)}</p></div>' for h, t in c['local'])}</div></section>
<section class="band band--paper"><div class="wrap"><div class="head head--split rv"><div>{label("REFERENZEN")}<h2>Projekte aus der Region.</h2></div>{btn("Alle Projekte", u("/projekte"), "line")}</div><div class="pgrid pgrid--3">{projs}</div></div></section>
{sec_about_teaser()}
<section class="band"><div class="wrap cols2"><div class="rv">{label("HÄUFIGE FRAGEN")}<h2>Architekt in {e(city)}: kurz beantwortet.</h2></div><div class="rv">{faq_html(faq)}</div></div></section>
{sec_cta()}'''
        page(path, f'Architekt {city} | Bauantrag, Umbau & Nutzungsänderung',
             f'Architekt für {city}: Neubau, Umbau, Nutzungsänderung, Bauantrag und Bauleitung – Başkurt Atelier für Architektur, Architekt AKNW aus Waltrop.',
             body, '', ogimg=(pimgs(c['projects'][0])[0] if c['projects'] else 'schwerte-1'), ld=[crumbs_ld([("Start", "/"), ("Architekt NRW", "/architekt-nrw"), ("Architekt " + city, path)]), faq_ld(faq),
                           {"@context": "https://schema.org", "@type": "Service", "serviceType": "Architekturleistungen", "name": f"Architekt {city}", "provider": {"@id": D + "/#atelier"}, "areaServed": {"@type": "City", "name": city}, "url": D + path}])

def build_journal():
    path = '/wissen'; setdepth(path)
    cards = ''.join(f'<a class="jcard rv" href="{u("/wissen/"+j["slug"])}"><span class="mono">{e(j["tag"])} · {e(j["date_h"])}</span><h3>{e(j["title"])}</h3><p>{e(j["teaser"])}</p><span class="jcard__go">Weiterlesen {arrow()}</span></a>' for j in JOURNAL)
    body = f'''<section class="phead"><div class="wrap">{crumbs_html([("Start", "/"), ("Wissen", path)])}
 {label("WISSEN")}<h1 class="line">Bauen verstehen.</h1><p class="lead">Baurecht, Genehmigung und Planung verständlich erklärt – aus der Praxis eines Architekturbüros. Regelmäßig neue Beiträge.</p></div></section>
<section class="band"><div class="wrap"><div class="jgrid">{cards}</div></div></section>
{sec_cta()}'''
    page(path, 'Wissen: Baurecht & Bauantrag erklärt | Başkurt',
         'Fachbeiträge vom Architekten: Bau-Turbo § 246e BauGB, Nutzungsänderung in NRW, Aufteilungsplan und Abgeschlossenheitsbescheinigung – verständlich und aktuell.',
         body, '/wissen', ld=[crumbs_ld([("Start", "/"), ("Wissen", path)])])
    for j in JOURNAL:
        p = '/wissen/' + j['slug']; setdepth(p)
        secs = ''.join(f'<h2>{e(h)}</h2>' + ''.join(f'<p>{e(x)}</p>' for x in ps) for h, ps in j['body'])
        src = ''.join(f'<li><a href="{s_url}" rel="noopener" target="_blank">{e(s_t)}</a></li>' for s_t, s_url in j['sources'])
        sv = SV[j['service']]
        body = f'''<section class="phead"><div class="wrap art__head">{crumbs_html([("Start", "/"), ("Wissen", "/wissen"), (j["title"], p)])}
 {label(j["tag"] + " · " + j["date_h"])}<h1 class="line">{e(j["title"])}</h1><p class="lead">{e(j["teaser"])}</p>
 <p class="mono art__by">VON KERIM BAŞKURT · ARCHITEKT AKNW</p></div></section>
<section class="band"><div class="wrap art">
 <article class="prose art__body">{secs}<h2>Quellen</h2><ul class="art__src">{src}</ul>
  <p class="note">Dieser Beitrag gibt einen allgemeinen Überblick und ersetzt keine Prüfung im Einzelfall.</p></article>
 <aside class="art__side"><div class="art__box">{label("LEISTUNG")}<h3>{e(sv["nav"])}</h3><p>{e(sv["card"])}</p>{btn("Mehr erfahren", u("/"+sv["slug"]), "dark")}</div></aside></div></section>
{sec_cta("Sie haben ein konkretes Vorhaben?")}'''
        ld = [crumbs_ld([("Start", "/"), ("Wissen", "/wissen"), (j["title"], p)]),
              {"@context": "https://schema.org", "@type": "BlogPosting", "headline": j['title'], "description": j['meta'], "datePublished": j['date'], "dateModified": j['date'],
               "inLanguage": "de-DE", "url": D + p, "author": {"@type": "Person", "@id": D + "/#kerim", "name": SITE["owner"], "jobTitle": "Architekt (AKNW)", "url": D + "/ueber-uns"}, "publisher": {"@type": "Organization", "@id": D + "/#atelier", "name": SITE["name"], "url": D + "/"}, "image": D + "/og/" + og_jpg("kerim-1"), "mainEntityOfPage": D + p}]
        page(p, j.get('seo', j['title'] + ' | Başkurt'), j['meta'], body, '/wissen', ld=ld, ogimg='kerim-1')

def build_meta_files():
    urls = [p for p in PAGES if p not in ('/404', '/impressum', '/datenschutz', '/agb')]
    # llms.txt: kompakte, faktische Übersicht für KI-Suchsysteme
    L = [f"# {SITE['name']}", '', f"> Architekturbüro von {SITE['owner']} (Architekt, Architektenkammer NRW) in Waltrop. Planung, Genehmigung und Bauleitung deutschlandweit – für Investoren, Unternehmen und private Bauherren.", '',
         '## Fakten', f"- Inhaber: {SITE['owner']}, Architekt (AKNW)", '- Sitz: Waltrop, Nordrhein-Westfalen; tätig deutschlandweit',
         f"- Kontakt: {SITE['mail']}, {SITE['phone']}"]
    L += [f"- {n}{sx} {l} ({t})" for n, sx, l, t in NUMBERS]
    L += ['', '## Leistungen'] + [f"- [{s['nav']}]({D}/{s['slug']}): {s['card']}" for s in SERVICES]
    L += ['', '## Festpreis-Checks', '- Grundstücks-Check: 149 €, mit Wunschhaus 249 €, Mehrfamilienhaus-Check 449 € (inkl. MwSt.), Ergebnis als PDF 3 Werktage nach Zahlungseingang', '- Gebäude-Check für Bestandsgebäude: 990 € inkl. MwSt., Ergebnis 5 Werktage nach Zahlungseingang', f'- Details: {D}/grundstucks-check']
    L += ['', '## Schwerpunktseiten'] + [f"- [{l['h1'].rstrip('.')}]({D}/{l['slug']})" for l in LOCAL] + [f"- [Über uns]({D}/ueber-uns): Kerim Başkurt, Architekt (B.Sc.), Architektenkammer NRW, Sitz Waltrop"]
    L += ['', '## Bauleitung (Referenzen mit Fotos)', f'- Schwerte: Mehrfamilienhaus mit 8 Wohneinheiten, kurz vor Fertigstellung ({D}/bauleitung#schwerte)', f'- Ascheberg: zwei Nachbarhäuser mit je 12 öffentlich geförderten Wohneinheiten, im Rohbau; Planung durch ein anderes Büro ({D}/bauleitung#ascheberg)']
    L += ['', '## Projekte'] + [f"- [{pname(p)}]({D}/{p['slug']}): {p['teaser']} Status: {p['status'].capitalize().replace(' umsetzung', ' Umsetzung').replace(' ausführung', ' Ausführung').replace(' stadt', ' Stadt')}." for p in PROJECTS]
    L += ['', '## Wissen (Fachbeiträge)'] + [f"- [{j['title']}]({D}/wissen/{j['slug']}): {j['teaser']}" for j in JOURNAL]
    L += ['', '## Regionen', f"- [Architekt in NRW]({D}/architekt-nrw): Projekte in Essen, Dortmund, Bochum, Unna, Ennepetal, Hünxe, Waltrop und deutschlandweit (Fehmarn)."] + [f"- [Architekt {c['city']}]({D}/{c['slug']}): {c['intro']}" for c in CITIES]
    L += ['', '## Digital', f"- Kerim Başkurt entwickelt außerdem mein KI-Architekt, eine Bürosoftware für Architekturbüros (Grundstücksprüfung per Adresse, Vordrucke NRW, Bauherren-Fragebogen): {SITE['ki']}"]
    L += ['', '## Profile', f"- Kerim Başkurt auf LinkedIn: {SITE['linkedin_person']}", f"- Kerim Başkurt auf Instagram: {SITE['instagram_person']}", f"- Atelier auf Instagram: {SITE['instagram']}", f"- Atelier auf LinkedIn: {SITE['linkedin']}", '']
    open(os.path.join(OUT, 'llms.txt'), 'w').write('\n'.join(L))

    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    for p in urls:
        pr = '1.0' if p == '/' else ('0.9' if p.strip('/') in SV or p == '/leistungen' else '0.7')
        sm += f'<url><loc>{D}{p if p != "/" else "/"}</loc><lastmod>{TODAY}</lastmod><priority>{pr}</priority></url>\n'
    sm += '</urlset>\n'
    open(os.path.join(OUT, 'sitemap.xml'), 'w').write(sm)
    open(os.path.join(OUT, 'robots.txt'), 'w').write(f'User-agent: *\nAllow: /\nSitemap: {D}/sitemap.xml\n')
    # Weiterleitungen alter Wix-URLs (für Caddy)
    red = {'/projektentwicklung-planung-nrw': '/bauvoranfrage', '/genehmigungsplanung-nutzungsanderung-nrw': '/bauantrag', '/ausfuhrungsplanung-bauleitung-nrw': '/bauleitung', '/architekt-fur-bauantrag-genehmigungsplanung-in-nrw': '/bauantrag', '/architekt-leistungen': '/leistungen', '/bauantrag-waltrop': '/architekt-waltrop', '/checks': '/grundstucks-check', '/check': '/grundstucks-check', '/gebaeude-check': '/grundstucks-check', '/bauzaun': '/', '/baustelle': '/'}
    # Server-Konfiguration für den IONOS-VPS (Caddy): saubere URLs ohne Schrägstrich, 301 für alte Wix-Adressen
    os.makedirs(os.path.join(ROOT, 'deploy'), exist_ok=True)
    rl = '\n'.join(f'    redir {a} {D}{bz} permanent' for a, bz in red.items())
    open(os.path.join(ROOT, 'deploy', 'Caddyfile'), 'w').write(f"""baskurt-architekten.de {{
    redir https://www.baskurt-architekten.de{{uri}} permanent
}}

www.baskurt-architekten.de {{
    root * /var/www/baskurt-architekten
    encode zstd gzip
{rl}
    @slash path_regexp slash ^(.+)/$
    redir @slash {{re.slash.1}} permanent
    try_files {{path}} {{path}}/index.html
    file_server
    handle_errors {{
        rewrite * /404.html
        file_server
    }}
    @assets path /img/* /static/* /og/*
    header @assets Cache-Control "public, max-age=31536000, immutable"
    header X-Content-Type-Options nosniff
    header Referrer-Policy strict-origin-when-cross-origin
    # Formular: /api/anfrage an den Mail-Dienst weiterleiten (vor dem Livegang einrichten und testen)
    reverse_proxy /api/* 127.0.0.1:8787
}}
""")
    open(os.path.join(os.path.dirname(OUT), 'deploy', 'redirects.json'), 'w').write(json.dumps(red, indent=1))

def main():
    keep = os.path.join(OUT, 'img')
    for f in os.listdir(OUT) if os.path.isdir(OUT) else []:
        if f != 'img':
            p = os.path.join(OUT, f); shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    shutil.copytree(os.path.join(ROOT, 'static'), os.path.join(OUT, 'static'))
    build_home(); build_services_index()
    for s in SERVICES: build_service(s)
    build_projects_index()
    for i, p in enumerate(PROJECTS): build_project(p, i)
    for l in LOCAL: build_local(l)
    build_checks(); build_about(); build_area(); build_cities(); build_journal(); build_contact(); build_legal(); build_404(); build_meta_files(); mark_vis()
    print(len(PAGES), 'Seiten', 'Vorschau' if PREVIEW else 'Produktion')

main()
