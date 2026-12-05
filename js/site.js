{
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const tok = (n) => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const alpha = (c, a) => c.replace(/\)\s*$/, ` / ${a})`);

  // one reveal
  const io = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { e.target.classList.add('is-in'); io.unobserve(e.target); } }), { rootMargin: '0px 0px -10% 0px' });
  $$('[data-reveal]').forEach((el, i) => { el.style.setProperty('--i', i % 6); io.observe(el); });

  // loops: run only on screen, pause on hover and focus, visible pause control
  $$('[data-loop]').forEach((el) => {
    const btn = el.querySelector('[data-loop-toggle]');
    const s = { seen: false, hover: false, focus: false, held: reduce };
    const sync = () => {
      const run = s.seen && !s.hover && !s.focus && !s.held;
      el.classList.toggle('is-running', run);
      $$('svg', el).forEach((svg) => { try { run ? svg.unpauseAnimations() : svg.pauseAnimations(); } catch (e) {} });
      el.dispatchEvent(new CustomEvent('loop', { detail: run }));
      if (btn) btn.textContent = s.held ? 'Play' : 'Pause';
    };
    if (btn) btn.addEventListener('click', () => { s.held = !s.held; sync(); });
    [['pointerenter', 'hover', true], ['pointerleave', 'hover', false], ['focusin', 'focus', true], ['focusout', 'focus', false]]
      .forEach(([t, k, v]) => el.addEventListener(t, () => { s[k] = v; sync(); }));
    new IntersectionObserver(([e]) => { s.seen = e.isIntersecting; sync(); }).observe(el);
    sync();
  });

  // drifting particles that link when they pass close: the ground of each research hero; the pointer pushes them
  $$('canvas.drift').forEach((cv) => {
    const ctx = cv.getContext('2d'), hero = cv.closest('.hero') || cv.parentElement, pb = hero.querySelector('[data-pause]');
    const col = tok(cv.dataset.color || '--color-muted'), ink = tok('--color-ink-2');
    let w = 0, h = 0, P = [], run = false, raf = 0, mx = -999, my = -999, seen = false, held = reduce;
    const draw = () => {
      ctx.clearRect(0, 0, w, h);
      for (let i = 0; i < P.length; i++) {
        const a = P[i];
        for (let j = i + 1; j < P.length; j++) { const b = P[j], d = Math.hypot(a.x - b.x, a.y - b.y); if (d < 120) { ctx.strokeStyle = alpha(ink, 0.14 * (1 - d / 120)); ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke(); } }
        const near = Math.hypot(a.x - mx, a.y - my) < 150;
        ctx.fillStyle = alpha(col, near ? 0.95 : 0.6); ctx.beginPath(); ctx.arc(a.x, a.y, a.r + (near ? 1.5 : 0), 0, 7); ctx.fill();
      }
    };
    const size = () => {
      const r = cv.getBoundingClientRect(), d = Math.min(devicePixelRatio || 1, 2); w = r.width; h = r.height;
      cv.width = Math.round(w * d); cv.height = Math.round(h * d); ctx.setTransform(d, 0, 0, d, 0, 0);
      P = Array.from({ length: Math.min(160, Math.round(w * h / 9000)) }, () => ({ x: Math.random() * w, y: Math.random() * h, vx: (Math.random() - 0.5) * 0.3, vy: (Math.random() - 0.5) * 0.3, r: 1.2 + Math.random() * 2.2 }));
      draw();
    };
    const step = () => {
      P.forEach((p) => { const dx = p.x - mx, dy = p.y - my, d = Math.hypot(dx, dy); if (d < 150 && d > 0) { p.vx += dx / d * 0.03; p.vy += dy / d * 0.03; } p.vx = p.vx * 0.99 + (Math.random() - 0.5) * 0.01; p.vy = p.vy * 0.99 + (Math.random() - 0.5) * 0.01; p.x += p.vx; p.y += p.vy; if (p.x < 0 || p.x > w) p.vx *= -1; if (p.y < 0 || p.y > h) p.vy *= -1; });
      draw(); if (run) raf = requestAnimationFrame(step);
    };
    const sync = () => { run = seen && !held; cancelAnimationFrame(raf); if (run) raf = requestAnimationFrame(step); if (pb) pb.textContent = held ? 'Play' : 'Pause'; };
    if (pb) pb.addEventListener('click', () => { held = !held; sync(); });
    hero.addEventListener('pointermove', (e) => { const r = cv.getBoundingClientRect(); mx = e.clientX - r.left; my = e.clientY - r.top; });
    hero.addEventListener('pointerleave', () => { mx = my = -999; });
    new IntersectionObserver(([e]) => { seen = e.isIntersecting; sync(); }).observe(cv);
    new ResizeObserver(size).observe(cv);
  });

  // portraits that tilt toward the pointer
  $$('.tilt').forEach((c) => {
    if (reduce) return;
    c.addEventListener('pointermove', (e) => { const r = c.getBoundingClientRect(); c.style.setProperty('--ry', ((e.clientX - r.left) / r.width - 0.5) * 14 + 'deg'); c.style.setProperty('--rx', -((e.clientY - r.top) / r.height - 0.5) * 14 + 'deg'); });
    c.addEventListener('pointerleave', () => { c.style.setProperty('--rx', '0deg'); c.style.setProperty('--ry', '0deg'); });
  });
  $$('[data-hold]').forEach((b) => b.addEventListener('click', () => { const t = document.getElementById(b.dataset.hold); const on = t.classList.toggle('is-held'); b.textContent = on ? 'Play' : 'Pause'; }));

  // tabs and toggles
  $$('[role="tablist"]').forEach((list) => {
    const tabs = $$('[role="tab"]', list);
    const pick = (tab) => tabs.forEach((x) => { const on = x === tab; x.setAttribute('aria-selected', on); x.tabIndex = on ? 0 : -1; document.getElementById(x.getAttribute('aria-controls')).hidden = !on; });
    tabs.forEach((tab, i) => {
      tab.addEventListener('click', () => pick(tab));
      tab.addEventListener('keydown', (e) => { const d = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0; if (d) { const n = tabs[(i + d + tabs.length) % tabs.length]; pick(n); n.focus(); } });
    });
  });
  $$('[data-modes]').forEach((fig) => {
    $$('[data-mode]', fig).forEach((b) => b.addEventListener('click', () => {
      fig.dataset.state = b.dataset.mode;
      $$('[data-mode]', fig).forEach((x) => x.setAttribute('aria-pressed', x === b));
      const note = fig.querySelector('[data-note]'); if (note) note.textContent = b.dataset.note;
    }));
  });

  // flight phases: the plane follows the profile, the phase it is in lights up
  $$('[data-flight]').forEach((fig) => {
    const path = fig.querySelector('[data-profile]'), dot = fig.querySelector('[data-plane]'), labels = $$('[data-x0]', fig);
    const L = path.getTotalLength(); let p = 0.18, raf = 0, last = 0, run = false;
    const place = () => {
      const pt = path.getPointAtLength(p * L); dot.setAttribute('cx', pt.x); dot.setAttribute('cy', pt.y);
      labels.forEach((l) => l.classList.toggle('dim', !(pt.x >= +l.dataset.x0 && pt.x < +l.dataset.x1)));
    };
    const loop = (now) => { p = (p + Math.min(0.05, (now - (last || now)) / 1000) / 14) % 1; last = now; place(); if (run) raf = requestAnimationFrame(loop); };
    fig.addEventListener('loop', (e) => { run = e.detail; cancelAnimationFrame(raf); last = 0; if (run) raf = requestAnimationFrame(loop); });
    place();
  });

  // merit order: move demand, read the clearing price
  $$('[data-merit]').forEach((fig) => {
    const input = fig.querySelector('input'), line = fig.querySelector('[data-demand]'), out = fig.querySelector('output'), steps = $$('[data-step]', fig);
    const set = () => {
      const x = 60 + (+input.value / 100) * 600; line.setAttribute('transform', `translate(${x - 60} 0)`);
      let hit = steps[steps.length - 1];
      steps.forEach((s) => { const on = x >= +s.dataset.x0 && x < +s.dataset.x1; if (on) hit = s; s.classList.toggle('dim', !on); });
      out.textContent = hit.dataset.name;
    };
    input.addEventListener('input', set); set();
  });

  // filters on the team and publication pages
  $$('[data-filter]').forEach((root) => {
    const items = $$('[data-item]', root), q = root.querySelector('.search'), count = root.querySelector('[data-count]');
    const state = {};
    const apply = () => {
      const s = (q && q.value.trim().toLowerCase()) || '';
      let n = 0;
      items.forEach((it) => {
        const ok = Object.entries(state).every(([k, v]) => v === 'all' || (it.dataset[k] || '').split(' ').includes(v)) && (!s || it.textContent.toLowerCase().includes(s));
        it.hidden = !ok; if (ok) n++;
      });
      $$('[data-group]', root).forEach((g) => { g.hidden = !$$('[data-item]', g).some((it) => !it.hidden); });
      if (count) count.textContent = n === 1 ? 'Showing 1' : `Showing ${n}`;
      const empty = root.querySelector('[data-empty]'); if (empty) empty.hidden = n > 0;
    };
    $$('[data-key]', root).forEach((b) => {
      const k = b.dataset.key; if (b.getAttribute('aria-pressed') === 'true') state[k] = b.dataset.val;
      b.addEventListener('click', () => { state[k] = b.dataset.val; $$(`[data-key="${k}"]`, root).forEach((x) => x.setAttribute('aria-pressed', x === b)); apply(); });
    });
    if (q) q.addEventListener('input', apply);
    apply();
  });

  // copy the email address
  $$('[data-copy]').forEach((b) => b.addEventListener('click', () => {
    navigator.clipboard.writeText(b.dataset.copy).then(() => { b.textContent = 'Copied'; setTimeout(() => { b.textContent = 'Copy address'; }, 2000); }).catch(() => {});
  }));
}
