// The research map: Dr. Pirnia at the centre and five research areas as clay spheres, energy moving along the links.
// An area's themes, people and partners stay folded inside it until the pointer reaches it, then fan out. Click to open.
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
    const imgs = {};
    const load = (src) => { if (!src || imgs[src]) return; const im = new Image(); im.src = src; im.onload = () => draw(); imgs[src] = im; };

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
    // what shows: Pirnia and the five areas always; the rest only while its area has focus (hover, legend or an open panel)
    const homeOf = (n) => (n.type === 'theme' ? [n.area] : n.type === 'person' ? (n.areas.length ? n.areas : ['pirnia']) : n.type === 'partner' ? n.areas : null);
    nodes.forEach((n) => { n.home = homeOf(n); n.vis = n.home ? 0 : 1; n.sp = 6 + Math.random() * 6; if (n.home) n.from = byId[n.home[0]]; });
    let focus = null, pinned = null, leaveT = 0;
    const F = () => focus || pinned;
    const want = (n) => (!n.home || n.home.includes(F()) ? 1 : 0);
    const nbr = {}; links.forEach((l) => { (nbr[l.source] ||= new Set()).add(l.target); (nbr[l.target] ||= new Set()).add(l.source); });
    bridges.forEach((b) => { nbr[b.a].add(b.b); nbr[b.b].add(b.a); });

    // layout: start everything around its area so the map assembles from the centre
    let W = 0, H = 0, S = 0, cx = 0, cy = 0, k = 1, tx = 0, ty = 0;
    { const r0 = cv.getBoundingClientRect(); W = r0.width || 1200; H = r0.height || 800; S = Math.min(W > 960 ? W * 0.62 : W, H * 0.98); cx = W > 960 ? W * 0.6 : W / 2; cy = H * 0.5; }
    data.areas.forEach((a, i) => { const n = byId[a.id], ang = -Math.PI / 2 + i * 2 * Math.PI / data.areas.length; n.ang = ang; n.x = cx + Math.cos(ang) * S * 0.08; n.y = cy + Math.sin(ang) * S * 0.08; });
    nodes.forEach((n) => { if (n.x != null) return; const home = byId[n.area || (n.areas || [])[0]] || center; n.x = (home.x ?? cx) + (Math.random() - 0.5) * 30; n.y = (home.y ?? cy) + (Math.random() - 0.5) * 30; });
    center.x = cx; center.y = cy;
    // only the focused area's themes, people and partners take part in the layout; Pirnia and the areas are pinned,
    // so a hover fans one area out without moving anything else, and collisions keep it clear of the other spheres
    const lines = (t) => { if (t.length < 14 || !t.includes(' ')) return [t]; const i = t.lastIndexOf(' ', Math.ceil(t.length / 2) + 2); return i > 0 ? [t.slice(0, i), t.slice(i + 1)] : [t]; };
    const measure = (n) => { ctx.font = n.type === 'theme' ? '500 12.5px "Hanken Grotesk", system-ui' : '500 12px "Hanken Grotesk", system-ui'; n.lines = n.type === 'theme' ? [n.label] : lines(n.label); n.tw = Math.max(...n.lines.map((x) => ctx.measureText(x).width)); };
    let tight = false, introB = 0; // tight: the focused cluster is too big to label every face, so names show on hover
    const full = (n) => { if (n.tw == null) measure(n); return n.type === 'theme' ? n.tw / 2 + 26 : Math.max(n.r + 20, n.tw / 2 + 8); };
    const room = (n) => (tight && n.type === 'person' ? n.r + 9 : full(n));
    // shortcut: compares the cluster's label footprint with a fixed share of the canvas; good enough for 5 areas of up to ~25 items
    const crowded = (id) => nodes.reduce((a, n) => a + (n.home && n.home.includes(id) ? Math.PI * full(n) ** 2 : 0), 0) > (W > 960 ? W * 0.7 : W) * (H - 224) * 0.36;
    const act = (n) => !n.home || want(n) === 1;
    const linkOn = (l) => l.kind !== 'spine' && act(l.source) && act(l.target) && (l.source.id === F() || l.target.id === F());
    const clamp = () => { const m = 28; nodes.forEach((n) => { if (!n.home) return; const hw = n.tw == null ? 40 : n.type === 'theme' ? n.tw / 2 + 18 : tight && n.type === 'person' ? n.r : Math.max(n.r, n.tw / 2); n.x = Math.max(m + hw + (W > 960 && n.y < introB ? W * 0.3 : 0), Math.min(W - m - hw, n.x)); n.y = Math.max(100 + (n.r || 15), Math.min(H - (W > 960 && n.x < 440 ? 124 : 40) - (n.type === 'theme' ? 16 : n.r + 14 * (n.lines || [1]).length + 6), n.y)); }); };
    const sim = d3.forceSimulation(nodes)
      .force('link', d3.forceLink(links).id((n) => n.id).distance((l) => S * ({ spine: 0.27, theme: 0.15, person: tight ? 0.17 : 0.23, partner: 0.2, far: 0.26 })[l.kind]).strength((l) => (linkOn(l) ? 0.5 : 0)))
      .force('charge', d3.forceManyBody().strength((n) => (n.type === 'center' ? -250 : n.type === 'area' ? (n.id === F() ? -260 : -160) : act(n) ? -70 : 0)))
      .force('collide', d3.forceCollide((n) => (!act(n) ? 0 : n.type === 'center' ? n.r + 48 : n.type === 'area' ? n.r + 72 : room(n))).iterations(4))
      .alphaDecay(0.022).on('tick', () => { clamp(); if (!running) draw(); });
    // the areas sit pinned on a ring so the resting map stays tidy; they grow out from the centre on first view
    const areaNodes = data.areas.map((a) => byId[a.id]), ease = (u) => 1 - (1 - Math.min(1, u)) ** 3;
    const RX = () => (W > 960 ? S * 0.36 : W * 0.34), RY = () => (W < 700 ? H * 0.3 : S * 0.24); // phones: a tall narrow canvas
    const ringAt = (n, e = 1) => { n.fx = cx + Math.cos(n.ang) * RX() * e; n.fy = cy + Math.sin(n.ang) * RY() * e; };
    const size = () => {
      const r = cv.getBoundingClientRect(), d = Math.min(devicePixelRatio || 1, 2);
      W = r.width; H = r.height; S = Math.min(W > 960 ? W * 0.62 : W, H * 0.98); cv.width = Math.round(W * d); cv.height = Math.round(H * d); ctx.setTransform(d, 0, 0, d, 0, 0);
      cx = W > 960 ? W * 0.6 : W / 2; cy = H * (W > 960 ? 0.5 : 0.52);
      center.fx = cx; center.fy = cy;
      const ib = root.querySelector('.map__intro').getBoundingClientRect(); introB = ib.bottom - r.top + 24; center.r = W < 700 ? 44 : 58; areaNodes.forEach((n) => { n.r = W < 700 ? 32 : 44; });
      const pr = Math.round(17 * Math.max(0.82, Math.min(1, S / 880))); nodes.forEach((n) => { if (n.type === 'person') n.r = pr; if (n.home) n.tw = null; });
      const K = sim.force('collide'); K.radius(K.radius());
      areaNodes.forEach((n) => ringAt(n, reduce ? 1 : ease(t / 1.2)));
      sim.force('link').distance(sim.force('link').distance()); sim.alpha(0.6).restart();
    };

    // state
    let hover = null, sel = null, drag = null, pan = null, t = 0, last = 0, running = false, raf = 0;
    const fo = () => hover || sel || byId[F()] || null;
    const lit = () => { const f = fo(); if (!f) return null; return new Set([f.id, ...(nbr[f.id] || [])]); };
    const refocus = () => {
      const f = byId[F()];
      // newly shown items set off from the sphere in the directions that have room, nearest the side away from Pirnia first
      let j = 0; const out = f ? Math.atan2(f.y - cy, f.x - cx) : 0, D = S * 0.2, gap = (a) => Math.abs(Math.atan2(Math.sin(a - out), Math.cos(a - out)));
      const dirs = !f ? [] : Array.from({ length: 36 }, (_, i) => (i * Math.PI) / 18).filter((a) => { const x = f.x + Math.cos(a) * D, y = f.y + Math.sin(a) * D; return y > 130 && y < H - 80 && x > (W > 960 && y < introB ? W * 0.3 : 0) + 60 && x < W - 60; }).sort((a, b) => gap(a) - gap(b));
      nodes.forEach((n) => {
        if (!f || !n.home || !n.home.includes(f.id) || n.vis > 0.05) return;
        const a = dirs.length ? dirs[j % dirs.length] + (Math.random() - 0.5) * 0.1 : out + j * 0.55, d = dirs.length ? D * (0.85 + 0.3 * ((j / dirs.length) | 0)) : f.r + 6; j++;
        n.from = f; n.x = f.x + Math.cos(a) * d; n.y = f.y + Math.sin(a) * d; n.vx = n.vy = 0;
      });
      tight = !!f && (W < 700 || crowded(f.id));
      const L = sim.force('link'), Q = sim.force('charge'), K = sim.force('collide'); L.strength(L.strength()); L.distance(L.distance()); Q.strength(Q.strength()); K.radius(K.radius());
      if (running) sim.alpha(0.9).restart();
      else { nodes.forEach((n) => { n.vis = want(n); }); sim.stop(); for (let i = 0; i < 200; i++) { sim.tick(); clamp(); } draw(); }
    };
    const hold = () => { clearTimeout(leaveT); leaveT = 0; };
    const setFocus = (id) => { hold(); if (id !== focus) { focus = id; refocus(); } };
    const letGo = () => { if (!leaveT) leaveT = setTimeout(() => { leaveT = 0; focus = null; refocus(); }, 380); };
    const reach = (f) => nodes.reduce((m, n) => (n.home && n.vis > 0.5 && n.home.includes(f.id) ? Math.max(m, Math.hypot(n.x - f.x, n.y - f.y) + 40) : m), f.r + 50);
    const toScreen = (x, y) => [x * k + tx, y * k + ty], toWorld = (x, y) => [(x - tx) / k, (y - ty) / k];
    const pick = (x, y) => {
      const [wx, wy] = toWorld(x, y); let best = null, bd = Infinity;
      nodes.forEach((n) => { if (n.vis < 0.6) return; const r = n.type === 'theme' ? (n.w || 60) / 2 : n.r; const d = Math.hypot(n.x - wx, n.y - wy); if (d < r + 6 && d < bd) { bd = d; best = n; } });
      return best;
    };
    const curve = (a, b, bend = 0.12) => { const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2, dx = b.x - a.x, dy = b.y - a.y; return [mx - dy * bend, my + dx * bend]; };
    const at = (a, c, b, p) => [(1 - p) ** 2 * a.x + 2 * (1 - p) * p * c[0] + p * p * b.x, (1 - p) ** 2 * a.y + 2 * (1 - p) * p * c[1] + p * p * b.y];

    // the wireframe globe behind the centre: a Fibonacci sphere of dots, turning slowly
    const G = Array.from({ length: 520 }, (_, i) => { const y = 1 - (i / 519) * 2, r = Math.sqrt(1 - y * y), th = i * Math.PI * (3 - Math.sqrt(5)); return [Math.cos(th) * r, y, Math.sin(th) * r]; });
    const globe = () => {
      const R = S * 0.17, rot = t * 0.09, tilt = 0.38, cr = Math.cos(rot), sr = Math.sin(rot), ct = Math.cos(tilt), st = Math.sin(tilt);
      G.forEach(([x, y, z]) => {
        const x1 = x * cr + z * sr, z1 = -x * sr + z * cr, y1 = y * ct - z1 * st, z2 = y * st + z1 * ct;
        ctx.fillStyle = A(C.ink2, 0.05 + 0.22 * (z2 + 1) / 2); ctx.beginPath(); ctx.arc(center.x + x1 * R, center.y + y1 * R, 0.6 + 1.1 * (z2 + 1) / 2, 0, 7); ctx.fill();
      });
      ctx.setLineDash([2, 7]); ctx.lineDashOffset = -t * 6; ctx.strokeStyle = A(C.ink2, 0.18); ctx.lineWidth = 1;
      [[1, 1], [1.4, 1.5]].forEach(([fx, fy]) => { ctx.beginPath(); ctx.ellipse(center.x, center.y, RX() * fx, RY() * fy, 0, 0, 7); ctx.stroke(); });
      ctx.setLineDash([]);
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
      if (W >= 700) { ctx.font = '500 12.5px "Hanken Grotesk", system-ui'; ctx.fillStyle = C.ink2; halo(n.tag, inside(n.tag), n.y + n.r + 40); }
      if (F() === n.id) { ctx.font = '500 12px "Hanken Grotesk", system-ui'; ctx.fillStyle = C.muted; halo(n.count, inside(n.count), n.y + n.r + (W >= 700 ? 57 : 39)); }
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
      ctx.font = '500 12.5px "Hanken Grotesk", system-ui'; const w = ctx.measureText(n.label).width + 34; n.w = w;
      const x = n.x - w / 2, y = n.y - 15;
      ctx.save(); ctx.globalAlpha = a; ctx.shadowColor = A(C.ink, on ? 0.22 : 0.12); ctx.shadowBlur = on ? 16 : 8; ctx.shadowOffsetY = on ? 6 : 3;
      ctx.fillStyle = on ? C.light : C.paper2; ctx.beginPath(); ctx.roundRect(x, y, w, 30, 15); ctx.fill(); ctx.restore();
      ctx.globalAlpha = a; ctx.fillStyle = areaColor[n.area]; ctx.beginPath(); ctx.arc(x + 14, n.y, 4.5, 0, 7); ctx.fill();
      ctx.fillStyle = C.ink2; ctx.textAlign = 'left'; ctx.fillText(n.label, x + 24, n.y + 4.5); ctx.globalAlpha = 1;
    };
    const ring = (n, a) => {
      ctx.globalAlpha = a; ctx.fillStyle = C.light; ctx.strokeStyle = C.ink2; ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.moveTo(n.x, n.y - n.r); ctx.lineTo(n.x + n.r, n.y); ctx.lineTo(n.x, n.y + n.r); ctx.lineTo(n.x - n.r, n.y); ctx.closePath(); ctx.fill(); ctx.stroke();
      ctx.fillStyle = C.ink2; ctx.font = '500 12px "Hanken Grotesk", system-ui'; ctx.textAlign = 'center'; (n.lines || [n.label]).forEach((x, i) => halo(x, n.x, n.y + n.r + 16 + i * 14)); ctx.globalAlpha = 1;
    };
    const label = (n, a) => { ctx.globalAlpha = a; ctx.fillStyle = C.ink; ctx.font = '500 12px "Hanken Grotesk", system-ui'; ctx.textAlign = 'center'; (n.lines || [n.label]).forEach((x, i) => halo(x, n.x, n.y + n.r + 16 + i * 14)); ctx.globalAlpha = 1; };

    function draw() {
      ctx.setTransform(Math.min(devicePixelRatio || 1, 2), 0, 0, Math.min(devicePixelRatio || 1, 2), 0, 0);
      ctx.clearRect(0, 0, W, H); ctx.save(); ctx.translate(tx, ty); ctx.scale(k, k);
      const L = lit(), f0 = fo(), dim = (n) => (L && !L.has(n.id) ? (n.home ? 0.16 : 0.42) : 1) * n.vis;
      const moved = []; // folded nodes are drawn partway between their area and their place on the map
      nodes.forEach((n) => { if (n.home && n.vis > 0 && n.vis < 1) { const f = n.from; moved.push([n, n.x, n.y]); n.x = f.x + (n.x - f.x) * n.vis; n.y = f.y + (n.y - f.y) * n.vis; } });
      globe();
      bridges.forEach((b) => {
        const on = L && L.has(b.a) && L.has(b.b) && (f0.id === b.a || f0.id === b.b);
        const c = curve(b.s, b.t, -0.28);
        ctx.setLineDash([5, 6]); ctx.lineDashOffset = -t * 10; ctx.strokeStyle = A(C.ink2, on ? 0.6 : L ? 0.06 : 0.22); ctx.lineWidth = on ? 1.8 : 1.2;
        ctx.beginPath(); ctx.moveTo(b.s.x, b.s.y); ctx.quadraticCurveTo(c[0], c[1], b.t.x, b.t.y); ctx.stroke(); ctx.setLineDash([]);
        if (on && !F()) { const m = at(b.s, c, b.t, 0.5); ctx.font = '500 13px "Hanken Grotesk", system-ui'; const w = ctx.measureText(b.label).width + 20; ctx.fillStyle = A(C.light, 0.92); ctx.beginPath(); ctx.roundRect(m[0] - w / 2, m[1] - 14, w, 28, 14); ctx.fill(); ctx.fillStyle = C.ink; ctx.textAlign = 'center'; ctx.fillText(b.label, m[0], m[1] + 4.5); }
      });
      links.forEach((l) => {
        const a = l.source, b = l.target, va = Math.min(a.vis, b.vis); if (va < 0.01) return;
        const col = areaColor[l.area] || C.muted, on = !L || (L.has(a.id) && L.has(b.id));
        const c = curve(a, b, l.kind === 'spine' ? 0.06 : 0.1);
        ctx.strokeStyle = A(col, (on ? (l.kind === 'spine' ? 0.75 : 0.5) : 0.08) * va); ctx.lineWidth = l.kind === 'spine' ? 2.2 : 1.1;
        ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.quadraticCurveTo(c[0], c[1], b.x, b.y); ctx.stroke();
        if (!reduce && on && va > 0.9) l.parts.forEach((p) => { const q = at(a, c, b, p); ctx.fillStyle = l.kind === 'spine' ? col : A(col, 0.9); ctx.beginPath(); ctx.arc(q[0], q[1], l.kind === 'spine' ? 3 : 2, 0, 7); ctx.fill(); });
      });
      const order = ['partner', 'theme', 'person', 'center', 'area'];
      order.forEach((type) => nodes.forEach((n) => {
        if (n.type !== type || n.vis < 0.01) return; const a = dim(n), on = f0 === n || (L && L.has(n.id) && f0.type !== 'center');
        if (type === 'area') sphere(n, a);
        else if (type === 'theme') pill(n, a, on);
        else if (type === 'partner') ring(n, a);
        else { face(n, a); if (type === 'center') { ctx.fillStyle = C.ink; ctx.font = '400 19px Newsreader, Georgia, serif'; ctx.textAlign = 'center'; halo('Mehrdad Pirnia', n.x, n.y + n.r + 28); } else if (hover === n || k > 1.5 || (on && !tight)) label(n, a); }
      }));
      ctx.restore();
      moved.forEach(([n, x, y]) => { n.x = x; n.y = y; });
    }
    const loop = (now) => {
      const dt = Math.min(0.05, (now - (last || now)) / 1000); last = now; t += dt;
      nodes.forEach((n) => { if (!n.home) return; const w = want(n); n.vis += (w - n.vis) * Math.min(1, dt * n.sp); if (Math.abs(w - n.vis) < 0.004) n.vis = w; });
      links.forEach((l) => { l.parts = l.parts.map((p) => (p + dt * (l.kind === 'spine' ? 0.22 : 0.16)) % 1); });
      if (t < 1.3) { areaNodes.forEach((n) => { if (!drag || drag.n !== n) ringAt(n, ease(t / 1.2)); }); sim.alpha(Math.max(sim.alpha(), 0.3)).restart(); }
      draw(); if (running) raf = requestAnimationFrame(loop);
    };
    const setRun = (on) => { running = on && !reduce; cancelAnimationFrame(raf); last = 0; if (running) raf = requestAnimationFrame(loop); else draw(); };
    let seen = false, held = reduce; const pb = root.querySelector('[data-pause]');
    const sync = () => { setRun(seen && !held); if (pb) pb.textContent = held ? 'Play' : 'Pause'; };
    new IntersectionObserver(([e]) => { seen = e.isIntersecting; sync(); }).observe(root);
    if (pb) pb.addEventListener('click', () => { held = !held; sync(); });

    // the panel
    const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
    const list = (title, items) => { if (!items || !items.length) return; body.append(el('h3', '', title)); const ul = el('ul'); items.forEach((it) => { const li = el('li'); if (it.url) { const a = el('a', '', it.t); a.href = it.url; li.append(a); } else li.textContent = it.t; if (it.y) li.append(document.createTextNode(`, ${it.y}`)); ul.append(li); }); body.append(ul); };
    const open = (n) => {
      sel = n; pinned = n.type === 'area' ? n.id : n.type === 'center' ? 'pirnia' : F(); refocus(); body.replaceChildren();
      const kind = el('span', 'panel__kind'); const sw = el('span', 'swatch'); sw.style.setProperty('--c', areaColor[n.area || (n.areas || [])[0] || n.id] || C.muted); kind.append(sw, document.createTextNode(({ center: 'At the centre', area: 'Research area', theme: 'Theme', person: 'Person', partner: 'Partner' })[n.type]));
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
    const close = () => { sel = null; pinned = null; refocus(); panel.classList.remove('is-open'); panel.setAttribute('aria-hidden', 'true'); root.querySelectorAll('.map__legend [data-area]').forEach((b) => b.setAttribute('aria-pressed', 'false')); draw(); };
    panel.querySelector('.panel__close').addEventListener('click', close);
    addEventListener('keydown', (e) => { if (e.key === 'Escape' && sel) close(); });
    root.querySelectorAll('.map__legend [data-area]').forEach((b) => {
      b.addEventListener('click', () => open(byId[b.dataset.area]));
      b.addEventListener('pointerenter', () => setFocus(b.dataset.area)); b.addEventListener('focus', () => setFocus(b.dataset.area));
      b.addEventListener('pointerleave', letGo); b.addEventListener('blur', letGo);
    });

    // pointer: drag nodes, pan the map, hover, click
    const pos = (e) => { const r = cv.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
    cv.addEventListener('pointerdown', (e) => {
      const [x, y] = pos(e), n = pick(x, y);
      if (n) { drag = { n, x, y, moved: false }; if (n !== center) { n.fx = n.x; n.fy = n.y; } sim.alphaTarget(0.25).restart(); }
      else if (!coarse) pan = { x, y, tx, ty };
      cv.setPointerCapture(e.pointerId); cv.classList.add('is-dragging');
    });
    cv.addEventListener('pointermove', (e) => {
      const [x, y] = pos(e);
      if (drag) { if (Math.hypot(x - drag.x, y - drag.y) > 4) drag.moved = true; if (drag.n !== center && drag.moved) { const [wx, wy] = toWorld(x, y); drag.n.fx = wx; drag.n.fy = wy; } return; }
      if (pan) { tx = pan.tx + x - pan.x; ty = pan.ty + y - pan.y; draw(); return; }
      const n = pick(x, y);
      if (n) setFocus(n.type === 'area' ? n.id : n.type === 'center' ? 'pirnia' : focus);
      else if (focus) { const f = byId[focus], [wx, wy] = toWorld(x, y); if (Math.hypot(wx - f.x, wy - f.y) < reach(f)) hold(); else letGo(); }
      if (n !== hover) { hover = n; cv.classList.toggle('is-over', !!n); if (!running) draw(); }
      if (n && n.type !== 'area') { tip.replaceChildren(el('b', '', n.label), document.createTextNode(n.hint || n.role || n.blurb || '')); const r = root.getBoundingClientRect(), c = cv.getBoundingClientRect(); tip.style.left = Math.min(x + c.left - r.left + 18, r.width - 300) + 'px'; tip.style.top = (y + c.top - r.top + 18) + 'px'; tip.classList.add('is-on'); } else tip.classList.remove('is-on');
    });
    const up = () => {
      if (drag) { if (!drag.moved) open(drag.n); if (drag.n.type !== 'area' && drag.n !== center) { drag.n.fx = null; drag.n.fy = null; } sim.alphaTarget(0); } // a dragged area stays where it is dropped
      drag = null; pan = null; cv.classList.remove('is-dragging');
    };
    cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up);
    cv.addEventListener('pointerleave', () => { hover = null; letGo(); tip.classList.remove('is-on'); if (!running) draw(); });
    cv.addEventListener('wheel', (e) => { if (!(e.ctrlKey || e.metaKey)) return; e.preventDefault(); zoom(e.deltaY < 0 ? 1.12 : 1 / 1.12, ...pos(e)); }, { passive: false });
    const zoom = (f, x = W / 2, y = H / 2) => { const nk = Math.max(0.6, Math.min(2.6, k * f)); tx = x - (x - tx) * (nk / k); ty = y - (y - ty) * (nk / k); k = nk; draw(); };
    root.querySelector('[data-zoom="in"]').addEventListener('click', () => zoom(1.25));
    root.querySelector('[data-zoom="out"]').addEventListener('click', () => zoom(0.8));
    root.querySelector('[data-zoom="reset"]').addEventListener('click', () => { k = 1; tx = 0; ty = 0; close(); areaNodes.forEach((n) => ringAt(n)); sim.alpha(0.5).restart(); draw(); });

    // the kinetic name: each letter thickens as the pointer comes near
    const letters = [...root.querySelectorAll('.kin span')];
    root.addEventListener('pointermove', (e) => { letters.forEach((s) => { const b = s.getBoundingClientRect(), d = Math.hypot(e.clientX - (b.left + b.width / 2), e.clientY - (b.top + b.height / 2)); s.style.setProperty('--w', Math.round(300 + 360 * Math.max(0, 1 - d / 260))); }); });

    new ResizeObserver(size).observe(cv);
    document.fonts.ready.then(() => { nodes.forEach((n) => { if (n.home) n.tw = null; }); sim.force('collide').radius(sim.force('collide').radius()); draw(); });
    if (reduce) { size(); sim.stop(); for (let i = 0; i < 300; i++) sim.tick(); draw(); }
  }
}
