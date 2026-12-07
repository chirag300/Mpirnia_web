// The research map. Dr. Pirnia sits at the centre with the five research areas on a ring around him, always shown.
// Each area's projects, people and partners are laid out around it but stay hidden as faint dots until a soft
// spotlight passes over them: it follows the pointer, and on a phone it sweeps down the map as the page scrolls.
// Hovering an area sphere shows all of its own; the "Show all details" switch shows everything. Click anything shown.
{
  const root = document.querySelector('[data-map]');
  if (root && window.d3) {
    const data = JSON.parse(document.getElementById('map-data').textContent);
    if (innerWidth < 700) { data.themes = []; data.partners = []; } // phones: areas and people only, so the map stays readable
    const cv = root.querySelector('canvas'), ctx = cv.getContext('2d');
    const tip = root.querySelector('.tip'), panel = root.querySelector('.panel'), body = panel.querySelector('[data-body]');
    const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches, coarse = matchMedia('(pointer: coarse)').matches;
    const css = (n) => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
    const A = (c, a) => c.replace(/\)\s*$/, ` / ${a})`);
    const halo = (txt, x, y) => { ctx.lineJoin = 'round'; ctx.lineWidth = 5; ctx.strokeStyle = A(C.paper, 0.92); ctx.strokeText(txt, x, y); ctx.fillText(txt, x, y); };
    const C = { ink: css('--color-ink'), ink2: css('--color-ink-2'), muted: css('--color-muted'), paper: css('--color-paper'), paper2: css('--color-paper-2'), light: css('--color-light'), rule: css('--color-rule') };
    const areaColor = Object.fromEntries(data.areas.map((a) => [a.id, css(`--c-${a.id}`)]));
    const darken = (c, d) => c.replace(/oklch\(([\d.]+)%/, (m, l) => `oklch(${Math.max(0, +l - d)}%`);
    const smooth = (a, b, x) => { const u = Math.max(0, Math.min(1, (x - a) / (b - a))); return u * u * (3 - 2 * u); };
    const ease = (u) => 1 - (1 - Math.min(1, u)) ** 3;
    const imgs = {};
    const load = (src) => { if (!src || imgs[src]) return; const im = new Image(); im.src = src; im.onload = () => draw(); imgs[src] = im; };
    const F1 = '500 12px "Hanken Grotesk", system-ui', F2 = '500 12.5px "Hanken Grotesk", system-ui';

    // nodes and links
    const nodes = [], links = [], byId = {};
    const add = (n) => { nodes.push(n); byId[n.id] = n; return n; };
    const center = add({ id: 'pirnia', type: 'center', label: 'Mehrdad Pirnia', img: data.center.img, r: 58, ...data.center });
    data.areas.forEach((a) => add({ ...a, type: 'area', r: 44 }));
    data.themes.forEach((t) => add({ ...t, id: 't-' + t.id, type: 'theme', r: 0 }));
    data.people.forEach((p) => add({ ...p, id: 'p-' + p.id, type: 'person', r: 17 }));
    data.partners.forEach((p) => add({ ...p, id: 'o-' + p.id, type: 'partner', r: 13 }));
    nodes.forEach((n) => load(n.img));
    data.areas.forEach((a) => links.push({ source: 'pirnia', target: a.id, kind: 'spine', area: a.id }));
    data.themes.forEach((t) => links.push({ source: t.area, target: 't-' + t.id, kind: 'theme', area: t.area }));
    data.people.forEach((p) => (p.areas.length ? p.areas : ['pirnia']).forEach((a) => links.push({ source: a, target: 'p-' + p.id, kind: a === 'pirnia' ? 'far' : 'person', area: a })));
    data.partners.forEach((p) => p.areas.forEach((a) => links.push({ source: a, target: 'o-' + p.id, kind: 'partner', area: a })));
    const bridges = data.bridges.map((b) => ({ ...b, s: byId[b.a], t: byId[b.b] }));
    links.forEach((l) => { l.parts = Array.from({ length: l.kind === 'spine' ? 3 : 1 }, () => Math.random()); });
    const nbr = {}; links.forEach((l) => { (nbr[l.source] ||= new Set()).add(l.target); (nbr[l.target] ||= new Set()).add(l.source); });
    bridges.forEach((b) => { nbr[b.a].add(b.b); nbr[b.b].add(b.a); });
    // "home": the area (or Pirnia) a hidden item belongs to; Pirnia and the areas have none and always show
    nodes.forEach((n) => { n.home = n.type === 'theme' ? [n.area] : n.type === 'person' ? (n.areas.length ? n.areas : ['pirnia']) : n.type === 'partner' ? n.areas : null; n.vis = n.home ? 0 : 1; });
    const areaNodes = data.areas.map((a) => byId[a.id]);
    areaNodes.forEach((n, i) => { n.ang = -Math.PI / 2 + (i * 2 * Math.PI) / areaNodes.length; });

    // geometry
    let W = 1200, H = 800, S = 800, cx = 600, cy = 400, k = 1, tx = 0, ty = 0, introB = 0;
    let compact = false; // too little room to keep every name on show: a face is then captioned when it is nearest the spotlight or hovered
    const RX = () => (W > 960 ? S * 0.36 : W * 0.34), RY = () => (W < 700 ? H * 0.3 : S * 0.24); // phones: a tall narrow canvas
    const ringAt = (n) => { n.fx = n.x = cx + Math.cos(n.ang) * RX(); n.fy = n.y = cy + Math.sin(n.ang) * RY(); };
    const lines = (t) => { if (t.length < 14 || !t.includes(' ')) return [t]; const i = t.lastIndexOf(' ', Math.ceil(t.length / 2) + 2); return i > 0 ? [t.slice(0, i), t.slice(i + 1)] : [t]; };
    const measure = (n) => { ctx.font = n.type === 'theme' ? F2 : F1; n.lines = n.type === 'theme' ? [n.label] : lines(n.label); n.tw = Math.max(...n.lines.map((x) => ctx.measureText(x).width)); };
    // each item's footprint, label included, so the layout leaves room to read whatever the spotlight reveals
    const box = (n) => {
      if (n.type === 'center') { const h = Math.max(n.r + 8, 74); return [n.x - h, n.y - n.r - 8, n.x + h, n.y + n.r + 40]; }
      if (n.type === 'area') { const h = W >= 700 ? 100 : 66; return [n.x - h, n.y - n.r - 8, n.x + h, n.y + n.r + (W >= 700 ? 62 : 32)]; }
      if (n.type === 'theme') { const h = n.tw / 2 + 23; return [n.x - h, n.y - 19, n.x + h, n.y + 19]; }
      if (compact && n.type === 'person') return [n.x - n.r - 10, n.y - n.r - 5, n.x + n.r + 10, n.y + n.r + 20];
      const h = Math.max(n.r + 4, n.tw / 2 + 5); return [n.x - h, n.y - n.r - 5, n.x + h, n.y + n.r + 8 + 14 * n.lines.length];
    };
    nodes.forEach((n) => { if (n.home) measure(n); });
    // rectangle collision: push overlapping footprints apart along the shorter overlap; pinned nodes never move
    const rects = () => {
      let ns = [];
      const force = () => {
        for (let i = 0; i < ns.length; i++) {
          const a = ns[i]; let P = box(a);
          for (let j = i + 1; j < ns.length; j++) {
            const b = ns[j]; if (a.fx != null && b.fx != null) continue;
            const Q = box(b), ox = Math.min(P[2], Q[2]) - Math.max(P[0], Q[0]); if (ox <= 0) continue;
            const oy = Math.min(P[3], Q[3]) - Math.max(P[1], Q[1]); if (oy <= 0) continue;
            const am = a.fx == null, bm = b.fx == null, s = am && bm ? 0.5 : 1;
            if (ox < oy) { const d = ox * (P[0] + P[2] < Q[0] + Q[2] ? -1 : 1); if (am) a.x += d * s; if (bm) b.x -= d * s; }
            else { const d = oy * (P[1] + P[3] < Q[1] + Q[3] ? -1 : 1); if (am) a.y += d * s; if (bm) b.y -= d * s; }
            P = box(a);
          }
        }
      };
      force.initialize = (n) => { ns = n; };
      return force;
    };
    const clamp = () => nodes.forEach((n) => {
      if (!n.home) return; const [x0, y0, x1, y1] = box(n), m = 16;
      const left = W > 960 && y0 < introB ? W * 0.3 : m, bottom = H - (W > 960 && x0 < 440 ? 110 : m);
      if (x0 < left) n.x += left - x0; else if (x1 > W - m) n.x -= x1 - (W - m);
      if (y0 < 96) n.y += 96 - y0; else if (y1 > bottom) n.y -= y1 - bottom;
    });
    const sim = d3.forceSimulation(nodes).stop()
      .force('link', d3.forceLink(links).id((n) => n.id).distance((l) => S * ({ spine: 0.27, theme: 0.15, person: 0.22, partner: 0.19, far: 0.24 })[l.kind]).strength((l) => (l.kind === 'spine' ? 0 : 0.3)))
      .force('charge', d3.forceManyBody().strength((n) => (n.type === 'center' ? -300 : n.type === 'area' ? -180 : -40)).distanceMax(400))
      .force('rects', rects());
    // a seeded start, so the hidden map is laid out the same way on every visit
    let seed = 7; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
    const layout = () => {
      seed = 7; center.fx = center.x = cx; center.fy = center.y = cy; areaNodes.forEach(ringAt);
      compact = false; nodes.forEach((n) => { if (n.home) measure(n); });
      // shortcut: one fill ratio for the whole canvas; above ~50% the force layout cannot keep every label clear
      const need = nodes.reduce((sum, n) => { const b = box(n); return sum + (b[2] - b[0]) * (b[3] - b[1]); }, 0);
      compact = need > 0.5 * ((W > 960 ? W * 0.7 : W) * (H - 112) + (W > 960 ? W * 0.3 * Math.max(0, H - 110 - introB) : 0));
      // each area deals its items out over the directions around it that have room (inside the canvas, clear of the
      // other spheres and the intro), nearest the side facing away from Pirnia first, in widening rings
      const fixed = nodes.filter((n) => !n.home), D = S * 0.2;
      const roomAt = (x, y) => y > 120 && y < H - 60 && x > (W > 960 && y < introB ? W * 0.3 : 0) + 50 && x < W - 50 && fixed.every((m) => Math.hypot(m.x - x, m.y - y) > m.r + 70);
      [center, ...areaNodes].forEach((f) => {
        const mine = nodes.filter((n) => n.home && n.home[0] === f.id), out = f === center ? Math.PI / 2 : Math.atan2(f.y - cy, f.x - cx);
        const gap = (a) => Math.abs(Math.atan2(Math.sin(a - out), Math.cos(a - out)));
        mine.forEach((n, j) => {
          measure(n);
          let dirs = [], d = D * (f === center ? 0.85 : 1);
          for (let ring = 0; ring < 4 && !dirs.length; ring++, d *= 1.35) dirs = Array.from({ length: 48 }, (_, i) => (i * Math.PI) / 24).filter((a) => roomAt(f.x + Math.cos(a) * d, f.y + Math.sin(a) * d)).sort((a, b) => gap(a) - gap(b));
          const a = dirs.length ? dirs[Math.round((j * dirs.length) / mine.length) % dirs.length] + (rnd() - 0.5) * 0.08 : out + j;
          n.x = f.x + Math.cos(a) * d * (0.9 + rnd() * 0.25); n.y = f.y + Math.sin(a) * d * (0.9 + rnd() * 0.25); n.vx = n.vy = 0;
        });
      });
      sim.force('link').distance(sim.force('link').distance()); sim.alpha(1);
      for (let i = 0; i < 300; i++) { sim.tick(); clamp(); }
      const apart = sim.force('rects'); for (let i = 0; i < 120; i++) { apart(); clamp(); } // then only untangle what still overlaps
    };
    const size = () => {
      const r = cv.getBoundingClientRect(), d = Math.min(devicePixelRatio || 1, 2);
      W = r.width; H = r.height; S = Math.min(W > 960 ? W * 0.62 : W, H * 0.98); cv.width = Math.round(W * d); cv.height = Math.round(H * d);
      cx = W > 960 ? W * 0.6 : W / 2; cy = H * (W > 960 ? 0.5 : 0.52);
      introB = root.querySelector('.map__intro').getBoundingClientRect().bottom - r.top + 24;
      center.r = W < 700 ? 44 : 58; areaNodes.forEach((n) => { n.r = W < 700 ? 32 : 44; });
      const pr = Math.round(17 * Math.max(0.82, Math.min(1, S / 880))); nodes.forEach((n) => { if (n.type === 'person') n.r = pr; });
      layout(); spotAt(); draw();
    };

    // what is shown: the spotlight, the hovered area's own items, the open item, or everything
    let hover = null, sel = null, drag = null, pan = null, t = 0, last = 0, running = false, raf = 0;
    let focus = null, pinned = null, leaveT = 0, spot = null, client = null, showAll = false;
    const F = () => focus || pinned;
    const toWorld = (x, y) => [(x - tx) / k, (y - ty) / k];
    const R0 = () => Math.max(130, Math.min(190, S * 0.21));
    const light = (n) => {
      if (!spot) return 0; const [x0, y0, x1, y1] = box(n), bx = (x0 + x1) / 2, by = (y0 + y1) / 2;
      if (spot.band) { const R = H * 0.17; return 1 - smooth(R * 0.45, R, Math.abs(by - spot.y)); }
      const R = R0() / k; return 1 - smooth(R * 0.5, R, Math.hypot(bx - spot.x, by - spot.y));
    };
    const want = (n) => (!n.home || showAll || n === hover || n === sel || (F() && n.home.includes(F())) ? 1 : light(n));
    // phones follow the scroll: the band sits at the middle of the screen; elsewhere the spotlight sits under the pointer
    const spotAt = () => {
      const r = cv.getBoundingClientRect();
      if (coarse) { const y = innerHeight / 2 - r.top; spot = y > -H * 0.2 && y < H * 1.2 ? { band: true, y: toWorld(0, y)[1] } : null; return; }
      if (!client) return; const x = client[0] - r.left, y = client[1] - r.top;
      spot = x >= 0 && y >= 0 && x <= W && y <= H ? (([wx, wy]) => ({ x: wx, y: wy }))(toWorld(x, y)) : null;
    };
    const fo = () => hover || sel || byId[F()] || null;
    const lit = () => { const f = fo(); if (!f) return null; return new Set([f.id, ...(nbr[f.id] || [])]); };
    const hold = () => { clearTimeout(leaveT); leaveT = 0; };
    const setFocus = (id) => { hold(); if (id !== focus) { focus = id; if (!running) draw(); } };
    const letGo = () => { if (focus && !leaveT) leaveT = setTimeout(() => { leaveT = 0; focus = null; if (!running) draw(); }, 600); };
    const pick = (x, y) => {
      const [wx, wy] = toWorld(x, y); let best = null, bd = Infinity;
      nodes.forEach((n) => { if (n.vis < 0.5) return; const r = n.type === 'theme' ? n.tw / 2 + 17 : n.r; const d = Math.hypot(n.x - wx, n.y - wy); if (d < r + 6 && d < bd) { bd = d; best = n; } });
      return best;
    };
    const curve = (a, b, bend = 0.12) => { const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2, dx = b.x - a.x, dy = b.y - a.y; return [mx - dy * bend, my + dx * bend]; };
    const at = (a, c, b, p) => [(1 - p) ** 2 * a.x + 2 * (1 - p) * p * c[0] + p * p * b.x, (1 - p) ** 2 * a.y + 2 * (1 - p) * p * c[1] + p * p * b.y];

    // drawing
    const G = Array.from({ length: 520 }, (_, i) => { const y = 1 - (i / 519) * 2, r = Math.sqrt(1 - y * y), th = i * Math.PI * (3 - Math.sqrt(5)); return [Math.cos(th) * r, y, Math.sin(th) * r]; });
    const globe = () => {
      const R = S * 0.17, rot = t * 0.09, tilt = 0.38, cr = Math.cos(rot), sr = Math.sin(rot), ct = Math.cos(tilt), st = Math.sin(tilt);
      G.forEach(([x, y, z]) => {
        const x1 = x * cr + z * sr, z1 = -x * sr + z * cr, y1 = y * ct - z1 * st, z2 = y * st + z1 * ct;
        ctx.fillStyle = A(C.ink2, 0.05 + (0.22 * (z2 + 1)) / 2); ctx.beginPath(); ctx.arc(center.x + x1 * R, center.y + y1 * R, 0.6 + (1.1 * (z2 + 1)) / 2, 0, 7); ctx.fill();
      });
      ctx.setLineDash([2, 7]); ctx.lineDashOffset = -t * 6; ctx.strokeStyle = A(C.ink2, 0.18); ctx.lineWidth = 1;
      [[1, 1], [1.4, 1.5]].forEach(([fx, fy]) => { ctx.beginPath(); ctx.ellipse(center.x, center.y, RX() * fx, RY() * fy, 0, 0, 7); ctx.stroke(); });
      ctx.setLineDash([]);
    };
    const lens = () => { // a soft pool of light where the spotlight is
      if (!spot || showAll) return;
      if (spot.band) { const R = H * 0.17, g = ctx.createLinearGradient(0, spot.y - R, 0, spot.y + R); g.addColorStop(0, A(C.light, 0)); g.addColorStop(0.5, A(C.light, 0.5)); g.addColorStop(1, A(C.light, 0)); ctx.fillStyle = g; ctx.fillRect(-W, spot.y - R, W * 3, R * 2); return; }
      const R = R0() / k, g = ctx.createRadialGradient(spot.x, spot.y, 0, spot.x, spot.y, R); g.addColorStop(0, A(C.light, 0.6)); g.addColorStop(1, A(C.light, 0));
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(spot.x, spot.y, R, 0, 7); ctx.fill();
    };
    const sphere = (n, a) => {
      const c = areaColor[n.id];
      ctx.save(); ctx.globalAlpha = a; ctx.shadowColor = A(C.ink, 0.28); ctx.shadowBlur = 26; ctx.shadowOffsetX = 8; ctx.shadowOffsetY = 14;
      const g = ctx.createRadialGradient(n.x - n.r * 0.38, n.y - n.r * 0.42, n.r * 0.1, n.x, n.y, n.r * 1.05);
      g.addColorStop(0, C.light); g.addColorStop(0.45, c); g.addColorStop(1, darken(c, 20));
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(n.x, n.y, n.r, 0, 7); ctx.fill(); ctx.restore();
      ctx.globalAlpha = a; ctx.fillStyle = C.ink; ctx.textAlign = 'center';
      const inside = (txt) => { const h = ctx.measureText(txt).width / 2 + 6; return Math.max(h, Math.min(W - h, n.x)); };
      ctx.font = `400 ${W < 700 ? 15 : 18}px Newsreader, Georgia, serif`; halo(n.short, inside(n.short), n.y + n.r + 22);
      if (W >= 700) { ctx.font = F2; ctx.fillStyle = C.ink2; halo(n.tag, inside(n.tag), n.y + n.r + 40); }
      if (F() === n.id) { ctx.font = F1; ctx.fillStyle = C.muted; halo(n.count, inside(n.count), n.y + n.r + (W >= 700 ? 57 : 39)); }
      ctx.globalAlpha = 1;
    };
    const face = (n, a) => {
      ctx.save(); ctx.globalAlpha = a; ctx.shadowColor = A(C.ink, 0.25); ctx.shadowBlur = 12; ctx.shadowOffsetY = 5;
      ctx.fillStyle = C.light; ctx.beginPath(); ctx.arc(n.x, n.y, n.r + 3, 0, 7); ctx.fill(); ctx.restore();
      ctx.save(); ctx.globalAlpha = a; ctx.beginPath(); ctx.arc(n.x, n.y, n.r, 0, 7); ctx.clip();
      const im = imgs[n.img];
      if (im && im.complete && im.naturalWidth) ctx.drawImage(im, n.x - n.r, n.y - n.r, n.r * 2, n.r * 2);
      else { const c = areaColor[(n.areas || [])[0]] || C.rule; const g = ctx.createRadialGradient(n.x - n.r * 0.4, n.y - n.r * 0.4, 1, n.x, n.y, n.r); g.addColorStop(0, C.light); g.addColorStop(1, c); ctx.fillStyle = g; ctx.fillRect(n.x - n.r, n.y - n.r, n.r * 2, n.r * 2); ctx.fillStyle = C.ink; ctx.font = `600 ${Math.round(n.r * 0.7)}px "Hanken Grotesk", system-ui`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(n.initials || '', n.x, n.y + 1); ctx.textBaseline = 'alphabetic'; }
      ctx.restore();
    };
    const pill = (n, a, on) => {
      ctx.font = F2; const w = n.tw + 34, x = n.x - w / 2, y = n.y - 15;
      ctx.save(); ctx.globalAlpha = a; ctx.shadowColor = A(C.ink, on ? 0.22 : 0.12); ctx.shadowBlur = on ? 16 : 8; ctx.shadowOffsetY = on ? 6 : 3;
      ctx.fillStyle = on ? C.light : C.paper2; ctx.beginPath(); ctx.roundRect(x, y, w, 30, 15); ctx.fill(); ctx.restore();
      ctx.globalAlpha = a; ctx.fillStyle = areaColor[n.area]; ctx.beginPath(); ctx.arc(x + 14, n.y, 4.5, 0, 7); ctx.fill();
      ctx.fillStyle = C.ink2; ctx.textAlign = 'left'; ctx.fillText(n.label, x + 24, n.y + 4.5); ctx.globalAlpha = 1;
    };
    const names = (n, a, col) => { ctx.globalAlpha = a; ctx.fillStyle = col; ctx.font = F1; ctx.textAlign = 'center'; n.lines.forEach((x, i) => halo(x, n.x, n.y + n.r + 16 + i * 14)); ctx.globalAlpha = 1; };
    const ring = (n, a) => {
      ctx.globalAlpha = a; ctx.fillStyle = C.light; ctx.strokeStyle = C.ink2; ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.moveTo(n.x, n.y - n.r); ctx.lineTo(n.x + n.r, n.y); ctx.lineTo(n.x, n.y + n.r); ctx.lineTo(n.x - n.r, n.y); ctx.closePath(); ctx.fill(); ctx.stroke();
      names(n, a, C.ink2);
    };

    function draw() {
      if (!running) nodes.forEach((n) => { n.vis = want(n); });
      const d = Math.min(devicePixelRatio || 1, 2); ctx.setTransform(d, 0, 0, d, 0, 0);
      ctx.clearRect(0, 0, W, H); ctx.save(); ctx.translate(tx, ty); ctx.scale(k, k);
      const e = running ? ease(t / 1.2) : 1, saved = []; // on first view the map grows out from the centre
      if (e < 1) nodes.forEach((n) => { if (n !== center) { saved.push([n, n.x, n.y]); n.x = cx + (n.x - cx) * e; n.y = cy + (n.y - cy) * e; } });
      let near = null; // in a crowded layout only the face nearest the spotlight is captioned
      if (compact && spot && !spot.band) { let bd = (R0() / k) * 0.6; nodes.forEach((n) => { if (n.type !== 'person' || n.vis < 0.5) return; const dd = Math.hypot(n.x - spot.x, n.y - spot.y); if (dd < bd) { bd = dd; near = n; } }); }
      const L = lit(), f0 = fo(), dim = (n) => (L && !L.has(n.id) ? (n.home ? 0.16 : 0.42) : 1) * n.vis;
      globe(); lens();
      nodes.forEach((n) => { // hidden items show as faint dots, so there is always a hint of what sits around each area
        if (!n.home || n.vis > 0.98) return;
        ctx.globalAlpha = 0.34 * (1 - n.vis); ctx.fillStyle = areaColor[n.home[0]] || C.muted; ctx.beginPath(); ctx.arc(n.x, n.y, 2.6, 0, 7); ctx.fill();
      });
      ctx.globalAlpha = 1;
      bridges.forEach((b) => {
        const on = L && L.has(b.a) && L.has(b.b) && (f0.id === b.a || f0.id === b.b), c = curve(b.s, b.t, -0.28);
        ctx.setLineDash([5, 6]); ctx.lineDashOffset = -t * 10; ctx.strokeStyle = A(C.ink2, on ? 0.6 : L ? 0.06 : 0.22); ctx.lineWidth = on ? 1.8 : 1.2;
        ctx.beginPath(); ctx.moveTo(b.s.x, b.s.y); ctx.quadraticCurveTo(c[0], c[1], b.t.x, b.t.y); ctx.stroke(); ctx.setLineDash([]);
      });
      links.forEach((l) => {
        const a = l.source, b = l.target, va = Math.min(a.vis, b.vis); if (va < 0.02) return;
        const col = areaColor[l.area] || C.muted, on = !L || (L.has(a.id) && L.has(b.id)), c = curve(a, b, l.kind === 'spine' ? 0.06 : 0.1);
        ctx.strokeStyle = A(col, (on ? (l.kind === 'spine' ? 0.75 : 0.5) : 0.08) * va); ctx.lineWidth = l.kind === 'spine' ? 2.2 : 1.1;
        ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.quadraticCurveTo(c[0], c[1], b.x, b.y); ctx.stroke();
        if (!reduce && on && va > 0.9) l.parts.forEach((p) => { const q = at(a, c, b, p); ctx.fillStyle = l.kind === 'spine' ? col : A(col, 0.9); ctx.beginPath(); ctx.arc(q[0], q[1], l.kind === 'spine' ? 3 : 2, 0, 7); ctx.fill(); });
      });
      ['partner', 'theme', 'person', 'center', 'area'].forEach((type) => nodes.forEach((n) => {
        if (n.type !== type || n.vis < 0.02) return; const a = dim(n), on = f0 === n || (L && L.has(n.id) && f0.type !== 'center');
        if (type === 'area') sphere(n, a);
        else if (type === 'theme') pill(n, a, on);
        else if (type === 'partner') ring(n, a);
        else if (type === 'center') { face(n, a); ctx.fillStyle = C.ink; ctx.font = '400 19px Newsreader, Georgia, serif'; ctx.textAlign = 'center'; halo('Mehrdad Pirnia', n.x, n.y + n.r + 28); }
        else face(n, a);
      }));
      nodes.forEach((n) => { if (n.type === 'person' && n.vis >= 0.02 && (!compact || n === hover || n === sel || n === near)) names(n, dim(n), C.ink); }); // captions on top
      saved.forEach(([n, x, y]) => { n.x = x; n.y = y; });
      ctx.restore();
    }
    const loop = (now) => {
      const dt = Math.min(0.05, (now - (last || now)) / 1000); last = now; t += dt;
      nodes.forEach((n) => { if (n.home) { const w = want(n); n.vis += (w - n.vis) * Math.min(1, dt * 11); if (Math.abs(w - n.vis) < 0.004) n.vis = w; } });
      links.forEach((l) => { l.parts = l.parts.map((p) => (p + dt * (l.kind === 'spine' ? 0.22 : 0.16)) % 1); });
      draw(); if (running) raf = requestAnimationFrame(loop);
    };
    const setRun = (on) => { running = on && !reduce; cancelAnimationFrame(raf); last = 0; if (running) raf = requestAnimationFrame(loop); else draw(); };
    let seen = false, held = reduce; const pb = root.querySelector('[data-pause]');
    const sync = () => { setRun(seen && !held); if (pb) pb.textContent = held ? 'Play' : 'Pause'; };
    new IntersectionObserver(([en]) => { seen = en.isIntersecting; sync(); }).observe(root);
    if (pb) pb.addEventListener('click', () => { held = !held; sync(); });

    // the "Show all details" switch, off by default
    const sw = root.querySelector('[data-showall]');
    if (sw) { sw.hidden = false; sw.addEventListener('click', () => { showAll = !showAll; sw.setAttribute('aria-checked', String(showAll)); if (!running) draw(); }); }

    // the panel
    const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
    const list = (title, items) => { if (!items || !items.length) return; body.append(el('h3', '', title)); const ul = el('ul'); items.forEach((it) => { const li = el('li'); if (it.url) { const a = el('a', '', it.t); a.href = it.url; li.append(a); } else li.textContent = it.t; if (it.y) li.append(document.createTextNode(`, ${it.y}`)); ul.append(li); }); body.append(ul); };
    const open = (n) => {
      sel = n; pinned = n.type === 'area' ? n.id : n.type === 'center' ? 'pirnia' : null; body.replaceChildren();
      const kind = el('span', 'panel__kind'), swc = el('span', 'swatch'); swc.style.setProperty('--c', areaColor[n.area || (n.areas || [])[0] || n.id] || C.muted); kind.append(swc, document.createTextNode(({ center: 'At the centre', area: 'Research area', theme: 'Theme', person: 'Person', partner: 'Partner' })[n.type]));
      body.append(kind, el('h2', '', n.label));
      if (n.type === 'person' || n.type === 'center') { if (n.img) { const im = el('img', 'panel__photo'); im.src = n.img; im.alt = ''; body.append(im); } if (n.role) body.append(el('p', '', n.role)); }
      if (n.blurb) body.append(el('p', '', n.blurb));
      if (n.type === 'area') {
        const faces = el('div', 'panel__faces'); nodes.filter((m) => m.type === 'person' && m.areas.includes(n.id)).slice(0, 10).forEach((m) => { if (m.img) { const im = el('img'); im.src = m.img; im.alt = m.label; im.title = m.label; faces.append(im); } else faces.append(el('span', '', m.initials)); }); body.append(faces);
        list('Where it meets other areas', bridges.filter((b) => b.a === n.id || b.b === n.id).map((b) => ({ t: b.label })));
      }
      list('Latest papers', n.papers);
      if (n.url) { const a = el('a', 'btn', n.type === 'area' ? 'Open this research' : 'Open page'); a.href = n.url; body.append(a); }
      panel.classList.add('is-open'); panel.setAttribute('aria-hidden', 'false');
      root.querySelectorAll('.map__legend [data-area]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.area === n.id));
      draw();
    };
    const close = () => { sel = null; pinned = null; panel.classList.remove('is-open'); panel.setAttribute('aria-hidden', 'true'); root.querySelectorAll('.map__legend [data-area]').forEach((b) => b.setAttribute('aria-pressed', 'false')); draw(); };
    panel.querySelector('.panel__close').addEventListener('click', close);
    addEventListener('keydown', (e) => { if (e.key === 'Escape' && sel) close(); });
    root.querySelectorAll('.map__legend [data-area]').forEach((b) => {
      b.addEventListener('click', () => open(byId[b.dataset.area]));
      b.addEventListener('pointerenter', () => setFocus(b.dataset.area)); b.addEventListener('focus', () => setFocus(b.dataset.area));
      b.addEventListener('pointerleave', letGo); b.addEventListener('blur', letGo);
    });

    // pointer: the spotlight follows it; hover an area to show all of its own; drag, pan, click to open
    const pos = (e) => { const r = cv.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
    cv.addEventListener('pointerdown', (e) => {
      const [x, y] = pos(e), n = pick(x, y);
      if (n) drag = { n, x, y, moved: false }; else if (!coarse) pan = { x, y, tx, ty };
      cv.setPointerCapture(e.pointerId); cv.classList.add('is-dragging');
    });
    cv.addEventListener('pointermove', (e) => {
      const [x, y] = pos(e); client = [e.clientX, e.clientY]; spotAt();
      if (drag) { if (Math.hypot(x - drag.x, y - drag.y) > 4) drag.moved = true; if (drag.moved && drag.n !== center) { const [wx, wy] = toWorld(x, y); drag.n.x = wx; drag.n.y = wy; if (drag.n.fx != null) { drag.n.fx = wx; drag.n.fy = wy; } } if (!running) draw(); return; }
      if (pan) { tx = pan.tx + x - pan.x; ty = pan.ty + y - pan.y; spotAt(); if (!running) draw(); return; }
      const n = pick(x, y);
      if (n && (n.type === 'area' || n.type === 'center')) setFocus(n.id);
      else if (n && focus && n.home && n.home.includes(focus)) hold();
      else letGo();
      if (n !== hover) { hover = n; cv.classList.toggle('is-over', !!n); }
      if (n && n.type !== 'area') { tip.replaceChildren(el('b', '', n.label), document.createTextNode(n.hint || n.role || n.blurb || '')); const r = root.getBoundingClientRect(), c = cv.getBoundingClientRect(); tip.style.left = Math.min(x + c.left - r.left + 18, r.width - 300) + 'px'; tip.style.top = y + c.top - r.top + 18 + 'px'; tip.classList.add('is-on'); } else tip.classList.remove('is-on');
      if (!running) draw();
    });
    const up = () => { if (drag && !drag.moved) open(drag.n); drag = null; pan = null; cv.classList.remove('is-dragging'); };
    cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up);
    cv.addEventListener('pointerleave', () => { hover = null; client = null; if (!coarse) spot = null; letGo(); tip.classList.remove('is-on'); if (!running) draw(); });
    addEventListener('scroll', () => { spotAt(); if (!running) draw(); }, { passive: true }); // scrolling moves the map under a still pointer
    cv.addEventListener('wheel', (e) => { if (!(e.ctrlKey || e.metaKey)) return; e.preventDefault(); zoom(e.deltaY < 0 ? 1.12 : 1 / 1.12, ...pos(e)); }, { passive: false });
    const zoom = (f, x = W / 2, y = H / 2) => { const nk = Math.max(0.6, Math.min(2.6, k * f)); tx = x - (x - tx) * (nk / k); ty = y - (y - ty) * (nk / k); k = nk; spotAt(); draw(); };
    root.querySelector('[data-zoom="in"]').addEventListener('click', () => zoom(1.25));
    root.querySelector('[data-zoom="out"]').addEventListener('click', () => zoom(0.8));
    root.querySelector('[data-zoom="reset"]').addEventListener('click', () => { k = 1; tx = 0; ty = 0; close(); layout(); draw(); });

    // the kinetic name: each letter thickens as the pointer comes near
    const letters = [...root.querySelectorAll('.kin span')];
    root.addEventListener('pointermove', (e) => { letters.forEach((s) => { const b = s.getBoundingClientRect(), d = Math.hypot(e.clientX - (b.left + b.width / 2), e.clientY - (b.top + b.height / 2)); s.style.setProperty('--w', Math.round(300 + 360 * Math.max(0, 1 - d / 260))); }); });

    new ResizeObserver(size).observe(cv);
    document.fonts.ready.then(() => { layout(); draw(); }); // label widths change once the fonts arrive
  }
}
