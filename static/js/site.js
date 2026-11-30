/* BAŞKURT · Interaktion
   Kopfzeile, Menü, Eintritt, Bildwechsel, 3D-Gebäude aus Doppel-B (an Scroll gekoppelt),
   Hochzählen der Zahlen, Faden „Baufortschritt", Projektfilter, Galerie, Formulare */
(() => {
  const d = document, root = d.documentElement;
  root.classList.remove('no-js');
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  requestAnimationFrame(() => requestAnimationFrame(() => root.classList.add('is-ready')));

  /* Kopfzeile */
  const hd = d.getElementById('hd');
  const onHead = () => hd && hd.classList.toggle('is-scrolled', scrollY > 12);
  onHead(); addEventListener('scroll', onHead, { passive: true });

  /* Untermenüs mobil aufklappen */
  d.querySelectorAll('.nav__tg').forEach(bt => bt.addEventListener('click', () => {
    const it = bt.parentElement, o = !it.classList.contains('is-open');
    if (o) it.parentElement.querySelectorAll(':scope > .is-open').forEach(x => { if (x !== it) { x.classList.remove('is-open'); const t = x.querySelector('.nav__tg'); if (t) t.setAttribute('aria-expanded', 'false'); } });
    it.classList.toggle('is-open', o); bt.setAttribute('aria-expanded', String(o));
  }));

  /* Mobiles Menü */
  const burger = d.getElementById('burger'), nav = d.getElementById('nav');
  if (burger && nav) {
    burger.addEventListener('click', () => {
      const open = burger.getAttribute('aria-expanded') !== 'true';
      burger.setAttribute('aria-expanded', String(open));
      burger.setAttribute('aria-label', open ? 'Menü schließen' : 'Menü öffnen');
      nav.classList.toggle('is-open', open);
      d.body.style.overflow = open ? 'hidden' : '';
    });
    d.addEventListener('keydown', ev => { if (ev.key === 'Escape' && nav.classList.contains('is-open')) burger.click(); });
  }

  /* Eintritt: Inhalte gleiten ruhig ein, Fundamentlinien wischen von links */
  const io = 'IntersectionObserver' in window ? new IntersectionObserver(es => es.forEach(en => {
    if (!en.isIntersecting) return;
    const el = en.target;
    if (el.classList.contains('rv')) {
      const sib = [...el.parentElement.children].filter(c => c.classList.contains('rv'));
      el.style.transitionDelay = Math.min(Math.max(0, sib.indexOf(el)), 5) * 80 + 'ms';
    }
    el.classList.add('is-in'); io.unobserve(el);
  }), { rootMargin: '0px 0px -10% 0px', threshold: 0.12 }) : null;
  d.querySelectorAll('.rv, .rv-img, .line, .steps, .num').forEach(el => io ? io.observe(el) : el.classList.add('is-in'));

  /* Zahlen zählen hoch */
  const counters = d.querySelectorAll('[data-count]');
  const countIO = 'IntersectionObserver' in window ? new IntersectionObserver(es => es.forEach(en => {
    if (!en.isIntersecting) return;
    const el = en.target, to = +el.dataset.count; countIO.unobserve(el);
    if (reduce) { el.textContent = to; return; }
    const t0 = performance.now(), dur = 1800;
    const tick = now => { const k = Math.min(1, (now - t0) / dur), v = 1 - Math.pow(1 - k, 3); el.textContent = Math.round(to * v); if (k < 1) requestAnimationFrame(tick); };
    requestAnimationFrame(tick);
  }), { threshold: 0.6 }) : null;
  counters.forEach(el => { if (countIO && !reduce) { el.textContent = '0'; countIO.observe(el); } });

  /* Bildwechsel im Hero – ruhiges Überblenden, kein Zoom */
  d.querySelectorAll('[data-slides]').forEach(box => {
    const slides = [...box.children], cnt = box.parentElement.querySelector('.slides__count b');
    let i = 0, timer = 0, visible = true, hover = false;
    const show = n => {
      i = (n + slides.length) % slides.length;
      slides.forEach((s, k) => s.classList.toggle('is-on', k === i));
      if (cnt) cnt.textContent = String(i + 1).padStart(2, '0');
      clearTimeout(timer); if (!reduce && visible && !hover) timer = setTimeout(() => show(i + 1), 5500);
    };
    box.addEventListener('mouseenter', () => { hover = true; clearTimeout(timer); });
    box.addEventListener('mouseleave', () => { hover = false; show(i); });
    box.addEventListener('click', () => show(i + 1));
    if ('IntersectionObserver' in window) new IntersectionObserver(es => { visible = es[0].isIntersecting; if (visible) show(i); else clearTimeout(timer); }).observe(box);
    show(0);
  });

  /* Leistungsindex: Bildvorschau folgt dem Cursor */
  const pv = d.querySelector('.sx__pv');
  if (pv && matchMedia('(hover: hover)').matches) {
    const pimg = pv.querySelector('img'); let tx = 0, ty = 0, x = 0, y = 0, raf = 0;
    const loop = () => { x += (tx - x) * 0.18; y += (ty - y) * 0.18; pv.style.transform = `translate3d(${x}px,${y}px,0) translate(-50%,-50%)`; raf = Math.abs(tx - x) + Math.abs(ty - y) > 0.5 ? requestAnimationFrame(loop) : 0; };
    d.querySelectorAll('.sx__r').forEach(r => {
      r.addEventListener('mouseenter', ev => { pimg.src = r.dataset.pv; pv.classList.add('is-on'); if (!x) { x = tx = ev.clientX + 160; y = ty = ev.clientY; } });
      r.addEventListener('mousemove', ev => { tx = ev.clientX + 160; ty = ev.clientY; if (!raf) raf = requestAnimationFrame(loop); });
      r.addEventListener('mouseleave', () => pv.classList.remove('is-on'));
    });
  }

  /* Reel: Gebäude aus Başkurt-B-Zeichen baut sich mit dem Scroll auf (wie im Reel) */
  const reel = d.querySelector('.reel');
  let drawReel = null;
  if (reel) {
    const cv = reel.querySelector('.reel__cv'), ctx = cv.getContext('2d');
    const track = reel.querySelector('.reel__track'), pct = reel.querySelector('.reel__pct b'), stages = [...reel.querySelectorAll('.reel__stages li')];
    const B = new Path2D('M0,0 L330,0 L330,260 L390,260 L390,600 L0,600Z M90,90 L240,90 L240,260 L90,260Z M90,350 L300,350 L300,510 L90,510Z');
    // Raster: 1 Einheit = 1 Zeichen. Hauptbaukörper 30 × 18, 5 Geschosse à 8 Zeilen, Staffelgeschoss
    const NX = 30, NZ = 18, FH = 6, FL = 4, MH = FH * FL, TOP = { x0: 5, x1: 25, z0: 3, z1: 15, h: 5 }, HS = 0.62;
    const C = { lit: '#E2E2DD', mid: '#8A8A85', dark: '#4A4A47', roof: '#B8B8B2', sig: '#E4FF1A' };
    const win = (x, row, len) => { // Fensterraster: Achsen alle 3 Einheiten, Fenster 1,8 breit
      const fr = row % FH, a = x % 3, fl = Math.floor(row / FH);
      if (x < 1.2 || x > len - 1.2) return false;
      if (fl === 0) return a >= 0.5 && a <= 2.6 && fr >= 1 && fr <= 4; // Erdgeschoss: größere Öffnungen
      return a >= 0.9 && a <= 2.5 && fr >= 2 && fr <= 4;
    };
    let W = 0, H = 0, dpr = 1, S = 1, sprites = {};
    const mk = (col, g) => { const c = d.createElement('canvas'); const w = Math.max(2, Math.round(g * 0.65 * dpr)), h = Math.max(3, Math.round(g * dpr)); c.width = w; c.height = h; const x = c.getContext('2d'); x.scale(w / 390, h / 600); x.fillStyle = col; x.fill(B, 'evenodd'); return c; };
    const size = () => {
      const r = cv.getBoundingClientRect(); dpr = Math.min(2, devicePixelRatio || 1); W = r.width; H = r.height;
      cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
      // Maßstab: fertiges Gebäude über den ganzen Drehbereich einpassen
      let m = 0; for (let a = -30; a >= -62; a -= 4) { const ex = proj(a, 0); m = Math.max(m, ex.w / W, ex.h / H); }
      S = 0.94 / m; const g = S * 0.96;
      sprites = {}; Object.entries(C).forEach(([k, v]) => sprites[k] = mk(v, g));
    };
    const proj = (deg, unused) => { // Ausdehnung in Rastereinheiten
      const a = deg * Math.PI / 180, cs = Math.cos(a), sn = Math.sin(a), sp = Math.sin(0.5);
      let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
      for (const [x, y, z] of [[-3, 0, -3], [NX + 3, 0, -3], [-3, 0, NZ + 3], [NX + 3, 0, NZ + 3], [0, MH + TOP.h, 0], [NX, MH + TOP.h, 0], [0, MH + TOP.h, NZ], [NX, MH + TOP.h, NZ]]) {
        const rx = x - NX / 2, rz = z - NZ / 2, X = rx * cs + rz * sn, Y = -y * Math.cos(0.5) - (-rx * sn + rz * cs) * sp;
        x0 = Math.min(x0, X); x1 = Math.max(x1, X); y0 = Math.min(y0, Y); y1 = Math.max(y1, Y);
      }
      return { w: x1 - x0, h: y1 - y0, cx: (x0 + x1) / 2, cy: (y0 + y1) / 2 };
    };
    const ease = t => 1 - Math.pow(1 - t, 3), clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
    drawReel = p => {
      if (!W) size();
      const deg = -30 - 32 * p, a = deg * Math.PI / 180, cs = Math.cos(a), sn = Math.sin(a), cp = Math.cos(0.5), sp = Math.sin(0.5);
      const ex = proj(deg), ox = W / 2 - ex.cx * S, oy = H / 2 - ex.cy * S;
      const P = (x, y, z) => { const rx = x - NX / 2, rz = z - NZ / 2; return [ox + (rx * cs + rz * sn) * S, oy + (-y * cp - (-rx * sn + rz * cs) * sp) * S]; };
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
      const gw = sprites.lit.width / dpr, gh = sprites.lit.height / dpr;
      const put = (k, x, y, z, al = 1) => { const [u, v] = P(x, y, z); ctx.globalAlpha = al; ctx.drawImage(sprites[k], u - gw / 2, v - gh / 2, gw, gh); };
      // 1) Fundament: gelber Umriss aus B-Zeichen wird umlaufend gezeichnet
      const per = [], o = 2;
      for (let x = -o; x <= NX + o; x++) per.push([x, -o]); for (let z = -o + 1; z <= NZ + o; z++) per.push([NX + o, z]);
      for (let x = NX + o - 1; x >= -o; x--) per.push([x, NZ + o]); for (let z = NZ + o - 1; z > -o; z--) per.push([-o, z]);
      const nb = Math.round(per.length * ease(clamp(p / 0.14)));
      for (let k = 0; k < nb; k++) put('sig', per[k][0], 0, per[k][1], 0.95);
      // 2) Höhe wächst Zeile für Zeile
      const total = MH + TOP.h, hcur = total * clamp((p - 0.14) / 0.74);
      const faces = (x0, x1, z0, z1, y0, y1, isTop) => {
        // sichtbare Seiten bestimmen (Normalen zur Kamera)
        const F = [];
        if (-sn * 0 + cs * -1 < 0 || true) {}
        const vis = (nx, nz) => (-nx * sn + nz * cs) < 0;
        if (vis(0, -1)) F.push(['z', z0, x0, x1]); if (vis(0, 1)) F.push(['z', z1, x0, x1]);
        if (vis(-1, 0)) F.push(['x', x0, z0, z1]); if (vis(1, 0)) F.push(['x', x1, z0, z1]);
        const lit = (f) => f[0] === 'z' ? 'lit' : 'mid';
        const ytop = Math.min(y1, hcur);
        for (const f of F) {
          const len = f[3] - f[2];
          const Q = f[0] === 'z' ? [[f[2], y0, f[1]], [f[3], y0, f[1]], [f[3], ytop, f[1]], [f[2], ytop, f[1]]] : [[f[1], y0, f[2]], [f[1], y0, f[3]], [f[1], ytop, f[3]], [f[1], ytop, f[2]]];
          ctx.globalAlpha = 1; ctx.fillStyle = f[0] === 'z' ? '#1C1C1B' : '#171716'; ctx.beginPath(); Q.forEach((q, k) => { const [u, v] = P(q[0], q[1], q[2]); k ? ctx.lineTo(u, v) : ctx.moveTo(u, v); }); ctx.closePath(); ctx.fill();
          for (let r = 0; r < y1 - y0; r++) {
            const yy = y0 + r + 0.5; if (yy > hcur) break;
            const fresh = hcur < total - 0.01 && hcur - yy < 1.6;
            for (let s = HS / 2; s < len; s += HS) {
              if (!isTop && win(s, r, len)) continue;
              if (isTop && (s % 4) > 1.4 && (s % 4) < 3 && r >= 1 && r <= 3) continue;
              const xx = f[0] === 'z' ? f[2] + s : f[1], zz = f[0] === 'z' ? f[1] : f[2] + s;
              put(fresh ? 'sig' : lit(f), xx, yy, zz, fresh ? 0.9 : 1);
            }
          }
        }
      };
      const cap = (x0, x1, z0, z1, y) => {
        ctx.globalAlpha = 1; ctx.fillStyle = '#202020'; ctx.beginPath(); [[x0, z0], [x1, z0], [x1, z1], [x0, z1]].forEach((q, k) => { const [u, v] = P(q[0], y, q[1]); k ? ctx.lineTo(u, v) : ctx.moveTo(u, v); }); ctx.closePath(); ctx.fill();
        for (let x = x0 + HS / 2; x < x1; x += HS) for (let z = z0 + 0.5; z < z1; z++) put('roof', x, y, z, 0.85); };
      const hm = Math.min(hcur, MH);
      if (hm > 0) { faces(0, NX, 0, NZ, 0, MH, false); cap(0, NX, 0, NZ, Math.floor(hm)); }
      if (hcur > MH) { faces(TOP.x0, TOP.x1, TOP.z0, TOP.z1, MH, MH + TOP.h, true); cap(TOP.x0, TOP.x1, TOP.z0, TOP.z1, Math.floor(hcur)); }
      ctx.globalAlpha = 1;
      const v = Math.round(p * 100);
      track.style.setProperty('--bp', p.toFixed(4)); pct.textContent = String(v).padStart(3, '0');
      stages.forEach(li => li.classList.toggle('is-on', v >= +li.dataset.at + (v > 0 ? 0 : 1)));
    };
    addEventListener('resize', () => { size(); drawReel(lastP); });
  }

  /* Faden „Baufortschritt" + Gebäude an den Scroll koppeln */
  const thread = d.querySelector('.thread'), tnum = thread && thread.querySelector('b');
  let lastP = reduce ? 1 : 0, ticking = false;
  const onFrame = () => {
    ticking = false;
    const max = root.scrollHeight - innerHeight;
    const p = max > 0 ? Math.min(1, Math.max(0, scrollY / max)) : 0;
    if (thread) { thread.style.setProperty('--p', p.toFixed(4)); tnum.textContent = Math.round(p * 100); thread.classList.toggle('is-on', scrollY > 200); }
    if (reel && drawReel) {
      const r = reel.getBoundingClientRect();
      const lead = innerHeight * 0.35; // schon beim Hereinscrollen beginnen, damit die Fläche nie leer ist
      const q = reduce ? 1 : Math.min(1, Math.max(0, (lead - r.top) / Math.max(1, r.height - innerHeight + lead)));
      if (Math.abs(q - lastP) > 0.0005 || !drawReel.done) { lastP = q; drawReel(q); drawReel.done = true; }
    }
  };
  const req = () => { if (!ticking) { ticking = true; requestAnimationFrame(onFrame); } };
  addEventListener('scroll', req, { passive: true }); addEventListener('resize', req); onFrame();

  /* Projektfilter */
  const chips = d.querySelectorAll('.chip[data-f]'), cards = d.querySelectorAll('#plist .pcard');
  chips.forEach(c => c.addEventListener('click', () => {
    chips.forEach(x => x.classList.toggle('is-on', x === c));
    const f = c.dataset.f;
    cards.forEach(card => card.classList.toggle('is-hidden', f !== 'alle' && !card.dataset.cats.split(' ').includes(f)));
  }));

  /* Galerie */
  const lb = d.getElementById('lb');
  if (lb && typeof lb.showModal === 'function') {
    const im = lb.querySelector('img'), cap = lb.querySelector('p');
    d.querySelectorAll('.gal__i').forEach(b => b.addEventListener('click', () => { im.src = b.dataset.full; im.alt = b.dataset.alt; cap.textContent = b.dataset.alt; lb.showModal(); }));
    lb.querySelector('.lb__x').addEventListener('click', () => lb.close());
    lb.addEventListener('click', ev => { if (ev.target === lb) lb.close(); });
  }

  /* Formulare: Prüfung, Versand an /api/anfrage, Rückfall auf E-Mail */
  d.querySelectorAll('form[data-form]').forEach(form => {
    const msg = form.querySelector('.form__msg');
    form.addEventListener('submit', async ev => {
      ev.preventDefault();
      let ok = true;
      form.querySelectorAll('[required]').forEach(f => {
        const bad = f.type === 'checkbox' ? !f.checked : !f.value.trim() || (f.type === 'email' && !/^\S+@\S+\.\S+$/.test(f.value));
        f.setAttribute('aria-invalid', bad ? 'true' : 'false'); if (bad) ok = false;
      });
      if (!ok) { msg.textContent = 'Bitte füllen Sie die markierten Felder aus.'; return; }
      const data = Object.fromEntries(new FormData(form).entries());
      data.formular = form.dataset.form; data.seite = location.pathname;
      msg.textContent = 'Wird gesendet …';
      try {
        const r = await fetch('/api/anfrage', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });
        if (!r.ok) throw new Error(r.status);
        form.reset(); msg.textContent = 'Danke. Ihre Nachricht ist angekommen – wir melden uns in der Regel innerhalb eines Werktags.';
      } catch (e) {
        const body = Object.entries(data).filter(([k]) => !['ds', 'agb', 'website'].includes(k)).map(([k, v]) => k + ': ' + v).join('\n');
        const subj = form.dataset.form === 'check' ? 'Check-Bestellung' : 'Projektanfrage';
        location.href = 'mailto:info@baskurt-architekten.de?subject=' + encodeURIComponent(subj) + '&body=' + encodeURIComponent(body);
        msg.textContent = 'Ihr E-Mail-Programm öffnet sich mit der vorbereiteten Nachricht.';
      }
    });
  });
})();

/* Mobile Kontaktleiste nach dem ersten Bildschirm einblenden */
(function () {
  const mb = document.querySelector('.mbar'); if (!mb) return;
  const f = () => mb.classList.toggle('is-on', scrollY > innerHeight * 0.6 && !location.pathname.includes('kontakt'));
  f(); addEventListener('scroll', f, { passive: true });
})();
