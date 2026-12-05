// The research map: Dr. Pirnia at the centre, five research areas as clay spheres, the themes, people and partners
// around them, energy moving along every link. Drag anything, hover to see what connects, click to open it.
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
    data.areas.forEach((a) => add({ ...a, type: 'area', r: 40 }));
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

    // layout: start everything around its area so the map assembles from the centre
    let W = 0, H = 0, S = 0, cx = 0, cy = 0, k = 1, tx = 0, ty = 0;
    { const r0 = cv.getBoundingClientRect(); W = r0.width || 1200; H = r0.height || 800; S = Math.min(W > 960 ? W * 0.62 : W, H * 0.98); cx = W > 960 ? W * 0.6 : W / 2; cy = H * 0.5; }
    data.areas.forEach((a, i) => { const n = byId[a.id], ang = -Math.PI / 2 + i * 2 * Math.PI / data.areas.length; n.ang = ang; n.x = cx + Math.cos(ang) * S * 0.08; n.y = cy + Math.sin(ang) * S * 0.08; });
    nodes.forEach((n) => { if (n.x != null) return; const home = byId[n.area || (n.areas || [])[0]] || center; n.x = (home.x ?? cx) + (Math.random() - 0.5) * 30; n.y = (home.y ?? cy) + (Math.random() - 0.5) * 30; });
    center.x = cx; center.y = cy;
    const sim = d3.forceSimulation(nodes)
      .force('link', d3.forceLink(links).id((n) => n.id).distance((l) => S * ({ spine: 0.27, theme: 0.115, person: 0.12, partner: 0.14, far: 0.3 })[l.kind]).strength((l) => (l.kind === 'spine' ? 0.04 : 0.4)))
      .force('charge', d3.forceManyBody().strength((n) => (n.type === 'area' ? -700 : n.type === 'center' ? -1600 : n.type === 'person' ? -150 : -110)))
      .force('collide', d3.forceCollide((n) => (n.type === 'theme' ? n.label.length * 3.4 + 18 : n.r + 10)).iterations(2))
      .force('x', d3.forceX((n) => (n.type === 'area' ? cx + Math.cos(n.ang) * S * 0.31 : cx)).strength((n) => (n.type === 'area' ? 0.35 : 0.02)))
      .force('y', d3.forceY((n) => (n.type === 'area' ? cy + Math.sin(n.ang) * S * 0.24 : cy)).strength((n) => (n.type === 'area' ? 0.35 : 0.04)))
      .alphaDecay(0.02).on('tick', () => { const m = 28; nodes.forEach((n) => { if (n === center || n.fx != null) return; const hw = n.type === 'theme' ? (n.w || 120) / 2 : n.type === 'partner' ? 70 : n.r; n.x = Math.max(m + hw + (W > 960 ? W * 0.3 : 0), Math.min(W - m - hw, n.x)); n.y = Math.max(96, Math.min(H - (W > 960 ? 120 : 40), n.y)); }); if (!running) draw(); });
    const size = () => {
      const r = cv.getBoundingClientRect(), d = Math.min(devicePixelRatio || 1, 2);
      W = r.width; H = r.height; S = Math.min(W > 960 ? W * 0.62 : W, H * 0.98); cv.width = Math.round(W * d); cv.height = Math.round(H * d); ctx.setTransform(d, 0, 0, d, 0, 0);
      cx = W > 960 ? W * 0.6 : W / 2; cy = H * (W > 960 ? 0.5 : 0.52);
      center.fx = cx; center.fy = cy;
      sim.force('link').distance(sim.force('link').distance()); sim.alpha(0.6).restart();
    };

    // state
    let hover = null, sel = null, drag = null, pan = null, t = 0, last = 0, running = false, raf = 0;
    const lit = () => { const f = hover || sel; if (!f) return null; const s = new Set([f.id, ...(nbr[f.id] || [])]); return s; };
    const toScreen = (x, y) => [x * k + tx, y * k + ty], toWorld = (x, y) => [(x - tx) / k, (y - ty) / k];
    const pick = (x, y) => {
      const [wx, wy] = toWorld(x, y); let best = null, bd = Infinity;
      nodes.forEach((n) => { const r = n.type === 'theme' ? (n.w || 60) / 2 : n.r; const d = Math.hypot(n.x - wx, n.y - wy); if (d < r + 6 && d < bd) { bd = d; best = n; } });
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
      [[0.31, 0.24], [0.46, 0.37]].forEach(([fx, fy]) => { ctx.beginPath(); ctx.ellipse(center.x, center.y, S * fx, S * fy, 0, 0, 7); ctx.stroke(); });
      ctx.setLineDash([]);
    };
    const sphere = (n, a) => {
      const c = areaColor[n.id];
      ctx.save(); ctx.globalAlpha = a; ctx.shadowColor = A(C.ink, 0.28); ctx.shadowBlur = 26; ctx.shadowOffsetX = 8; ctx.shadowOffsetY = 14;
      const g = ctx.createRadialGradient(n.x - n.r * 0.38, n.y - n.r * 0.42, n.r * 0.1, n.x, n.y, n.r * 1.05);
      g.addColorStop(0, C.light); g.addColorStop(0.45, c); g.addColorStop(1, darken(c, 20));
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(n.x, n.y, n.r, 0, 7); ctx.fill(); ctx.restore();
      ctx.globalAlpha = a; ctx.fillStyle = C.ink; ctx.textAlign = 'center';
      ctx.font = `400 ${W < 640 ? 15 : 18}px Newsreader, Georgia, serif`; halo(n.short, n.x, n.y + n.r + 24);
      ctx.font = '500 12px "Hanken Grotesk", system-ui'; ctx.fillStyle = C.muted; halo(n.count, n.x, n.y + n.r + 41); ctx.globalAlpha = 1;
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
      ctx.fillStyle = C.ink2; ctx.font = '500 12px "Hanken Grotesk", system-ui'; ctx.textAlign = 'left'; halo(n.label, n.x + n.r + 7, n.y + 4); ctx.globalAlpha = 1;
    };
    const label = (n, a) => { ctx.globalAlpha = a; ctx.fillStyle = C.ink; ctx.font = '500 12.5px "Hanken Grotesk", system-ui'; ctx.textAlign = 'center'; halo(n.label, n.x, n.y + n.r + 17); ctx.globalAlpha = 1; };

    function draw() {
      ctx.setTransform(Math.min(devicePixelRatio || 1, 2), 0, 0, Math.min(devicePixelRatio || 1, 2), 0, 0);
      ctx.clearRect(0, 0, W, H); ctx.save(); ctx.translate(tx, ty); ctx.scale(k, k);
      const L = lit(), dim = (id) => (L && !L.has(id) ? 0.16 : 1);
      globe();
      bridges.forEach((b) => {
        const on = L && L.has(b.a) && L.has(b.b) && ((hover || sel).id === b.a || (hover || sel).id === b.b);
        const c = curve(b.s, b.t, -0.28);
        ctx.setLineDash([5, 6]); ctx.lineDashOffset = -t * 10; ctx.strokeStyle = A(C.ink2, on ? 0.6 : L ? 0.06 : 0.22); ctx.lineWidth = on ? 1.8 : 1.2;
        ctx.beginPath(); ctx.moveTo(b.s.x, b.s.y); ctx.quadraticCurveTo(c[0], c[1], b.t.x, b.t.y); ctx.stroke(); ctx.setLineDash([]);
        if (on) { const m = at(b.s, c, b.t, 0.5); ctx.font = '500 13px "Hanken Grotesk", system-ui'; const w = ctx.measureText(b.label).width + 20; ctx.fillStyle = A(C.light, 0.92); ctx.beginPath(); ctx.roundRect(m[0] - w / 2, m[1] - 14, w, 28, 14); ctx.fill(); ctx.fillStyle = C.ink; ctx.textAlign = 'center'; ctx.fillText(b.label, m[0], m[1] + 4.5); }
      });
      links.forEach((l) => {
        const a = l.source, b = l.target, col = areaColor[l.area] || C.muted, on = !L || (L.has(a.id) && L.has(b.id));
        const c = curve(a, b, l.kind === 'spine' ? 0.06 : 0.1);
        ctx.strokeStyle = A(col, on ? (l.kind === 'spine' ? 0.75 : 0.5) : 0.08); ctx.lineWidth = l.kind === 'spine' ? 2.2 : 1.1;
        ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.quadraticCurveTo(c[0], c[1], b.x, b.y); ctx.stroke();
        if (!reduce && on) l.parts.forEach((p) => { const q = at(a, c, b, p); ctx.fillStyle = l.kind === 'spine' ? col : A(col, 0.9); ctx.beginPath(); ctx.arc(q[0], q[1], l.kind === 'spine' ? 3 : 2, 0, 7); ctx.fill(); });
      });
      const order = ['partner', 'theme', 'person', 'center', 'area'];
      order.forEach((type) => nodes.forEach((n) => {
        if (n.type !== type) return; const a = dim(n.id), on = (hover || sel) === n || (L && L.has(n.id) && (hover || sel).type !== 'center');
        if (type === 'area') sphere(n, a);
        else if (type === 'theme') pill(n, a, on);
        else if (type === 'partner') ring(n, a);
        else { face(n, a); if (type === 'center') { ctx.fillStyle = C.ink; ctx.font = '400 19px Newsreader, Georgia, serif'; ctx.textAlign = 'center'; halo('Mehrdad Pirnia', n.x, n.y + n.r + 28); } else if (on || k > 1.5 || (hover === n)) label(n, a); }
      }));
      ctx.restore();
    }
    const loop = (now) => {
      const dt = Math.min(0.05, (now - (last || now)) / 1000); last = now; t += dt;
      links.forEach((l) => { l.parts = l.parts.map((p) => (p + dt * (l.kind === 'spine' ? 0.22 : 0.16)) % 1); });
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
      sel = n; body.replaceChildren();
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
    const close = () => { sel = null; panel.classList.remove('is-open'); panel.setAttribute('aria-hidden', 'true'); root.querySelectorAll('.map__legend [data-area]').forEach((b) => b.setAttribute('aria-pressed', 'false')); draw(); };
    panel.querySelector('.panel__close').addEventListener('click', close);
    addEventListener('keydown', (e) => { if (e.key === 'Escape' && sel) close(); });
    root.querySelectorAll('.map__legend [data-area]').forEach((b) => b.addEventListener('click', () => open(byId[b.dataset.area])));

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
      const n = pick(x, y); if (n !== hover) { hover = n; cv.classList.toggle('is-over', !!n); if (!running) draw(); }
      if (n) { tip.replaceChildren(el('b', '', n.label), document.createTextNode(n.hint || n.role || n.blurb || '')); const r = root.getBoundingClientRect(), c = cv.getBoundingClientRect(); tip.style.left = Math.min(x + c.left - r.left + 18, r.width - 300) + 'px'; tip.style.top = (y + c.top - r.top + 18) + 'px'; tip.classList.add('is-on'); } else tip.classList.remove('is-on');
    });
    const up = () => {
      if (drag) { if (!drag.moved) open(drag.n); if (drag.n !== center) { drag.n.fx = null; drag.n.fy = null; } sim.alphaTarget(0); }
      drag = null; pan = null; cv.classList.remove('is-dragging');
    };
    cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up);
    cv.addEventListener('pointerleave', () => { hover = null; tip.classList.remove('is-on'); if (!running) draw(); });
    cv.addEventListener('wheel', (e) => { if (!(e.ctrlKey || e.metaKey)) return; e.preventDefault(); zoom(e.deltaY < 0 ? 1.12 : 1 / 1.12, ...pos(e)); }, { passive: false });
    const zoom = (f, x = W / 2, y = H / 2) => { const nk = Math.max(0.6, Math.min(2.6, k * f)); tx = x - (x - tx) * (nk / k); ty = y - (y - ty) * (nk / k); k = nk; draw(); };
    root.querySelector('[data-zoom="in"]').addEventListener('click', () => zoom(1.25));
    root.querySelector('[data-zoom="out"]').addEventListener('click', () => zoom(0.8));
    root.querySelector('[data-zoom="reset"]').addEventListener('click', () => { k = 1; tx = 0; ty = 0; close(); draw(); });
    root.querySelector('[data-shuffle]').addEventListener('click', () => { nodes.forEach((n) => { if (n !== center) { n.vx += (Math.random() - 0.5) * 60; n.vy += (Math.random() - 0.5) * 60; } }); sim.alpha(0.9).restart(); });

    // the kinetic name: each letter thickens as the pointer comes near
    const letters = [...root.querySelectorAll('.kin span')];
    root.addEventListener('pointermove', (e) => { letters.forEach((s) => { const b = s.getBoundingClientRect(), d = Math.hypot(e.clientX - (b.left + b.width / 2), e.clientY - (b.top + b.height / 2)); s.style.setProperty('--w', Math.round(300 + 360 * Math.max(0, 1 - d / 260))); }); });

    new ResizeObserver(size).observe(cv);
    document.fonts.ready.then(draw);
    if (reduce) { size(); sim.stop(); for (let i = 0; i < 300; i++) sim.tick(); draw(); }
  }
}
