// Pirnia Lab: every interaction and scroll scene. Plain script, loaded after GSAP, ScrollTrigger and Lenis.
(() => {
  const root = document.documentElement;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const fine = matchMedia('(hover: hover) and (pointer: fine)').matches;
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const css = getComputedStyle(root);
  const G = window.gsap, ST = window.ScrollTrigger;
  const motion = !reduce && G && ST;
  const ready = () => root.classList.add('ready');

  // ---------- page colour follows the section in the middle of the screen ----------
  const BG = { sky: '--color-paper', white: '--color-paper-2', blue: '--color-accent', volt: '--color-volt', ink: '--color-ink' };
  const grounds = $$('[data-bg]');
  if (grounds.length && 'IntersectionObserver' in window) {
    root.classList.add('bgs');
    const paint = (el) => { document.body.style.backgroundColor = css.getPropertyValue(BG[el.dataset.bg]).trim(); };
    paint(grounds[0]);
    const io = new IntersectionObserver((es) => es.forEach((e) => e.isIntersecting && paint(e.target)), { rootMargin: '-48% 0px -48% 0px' });
    grounds.forEach((g) => io.observe(g));
  }

  // ---------- nav: menu on small screens, tucks away while reading down ----------
  const nav = document.querySelector('.nav'), menu = document.querySelector('.nav__menu');
  if (menu) menu.addEventListener('click', () => { const open = menu.getAttribute('aria-expanded') !== 'true'; menu.setAttribute('aria-expanded', open); nav.toggleAttribute('data-open', open); });
  let lastY = scrollY;
  addEventListener('scroll', () => { const y = scrollY; nav.classList.toggle('is-hidden', y > 300 && y > lastY && !nav.hasAttribute('data-open')); lastY = y; }, { passive: true });
  addEventListener('keydown', (e) => { if (e.key === 'Escape' && nav.hasAttribute('data-open')) { menu.click(); menu.focus(); } });

  // ---------- badge rails wider than the screen can be dragged ----------
  $$('[data-rail]').forEach((rail) => {
    const fit = () => rail.classList.toggle('is-drag', rail.scrollWidth > rail.clientWidth + 4);
    fit(); addEventListener('resize', fit);
    let x0 = null, s0 = 0, moved = false;
    rail.addEventListener('pointerdown', (e) => { if (e.pointerType !== 'mouse' || !rail.classList.contains('is-drag')) return; x0 = e.clientX; s0 = rail.scrollLeft; moved = false; });
    addEventListener('pointermove', (e) => { if (x0 === null) return; const d = e.clientX - x0; if (Math.abs(d) > 4) moved = true; rail.scrollLeft = s0 - d; });
    addEventListener('pointerup', () => { x0 = null; });
    rail.addEventListener('click', (e) => { if (moved) { e.stopPropagation(); e.preventDefault(); moved = false; } }, true);
  });

  // ---------- cards that turn over ----------
  $$('.flip, .badge__card').forEach((b) => b.addEventListener('click', () => b.setAttribute('aria-pressed', b.getAttribute('aria-pressed') !== 'true')));

  // ---------- moments timeline: a two-column masonry that keeps the order, the contrail down the middle ----------
  const wide = matchMedia('(min-width: 60.01rem)');
  const layout = (tl) => {
    root.classList.toggle('masonry', wide.matches);
    if (!wide.matches) { [...tl.children].forEach((li) => { li.style.transform = ''; }); tl.style.height = ''; return; }
    const cols = [0, 0], gap = 56;
    [...tl.children].forEach((li) => {
      if (li.hidden) return;
      if (li.matches('.yr')) {
        const y = Math.max(...cols) + (cols[0] ? 40 : 0);
        li.style.transform = `translate(calc(${tl.clientWidth / 2}px - 50%), ${y}px)`;
        cols[0] = cols[1] = y + li.offsetHeight + 32; return;
      }
      const c = cols[0] <= cols[1] ? 0 : 1;
      li.classList.toggle('is-l', !c); li.classList.toggle('is-r', !!c);
      li.style.transform = `translateY(${cols[c] + (c ? 60 : 0) * (cols[0] === cols[1])}px)`;
      cols[c] += li.offsetHeight + gap + (c ? 60 : 0) * (cols[0] === cols[1]);
    });
    tl.style.height = `${Math.max(...cols)}px`;
  };
  addEventListener('resize', () => $$('.timeline').forEach(layout));
  addEventListener('load', () => $$('.timeline').forEach(layout));

  // ---------- filters: team, publications, moments ----------
  $$('[data-filter]').forEach((box) => {
    const items = $$('[data-item]', box), q = box.querySelector('.search'), count = box.querySelector('[data-count]'), empty = box.querySelector('[data-empty]');
    const state = {};
    $$('[data-key]', box).forEach((b) => { if (b.getAttribute('aria-pressed') === 'true') state[b.dataset.key] = b.dataset.val; });
    const apply = () => {
      const t = (q?.value || '').trim().toLowerCase();
      let n = 0;
      items.forEach((it) => {
        const ok = Object.entries(state).every(([k, v]) => v === 'all' || (it.dataset[k] || '').split(' ').includes(v)) && (!t || it.textContent.toLowerCase().includes(t));
        it.hidden = !ok; n += ok;
      });
      $$('[data-group]', box).forEach((g) => { g.hidden = !g.querySelector('[data-item]:not([hidden])'); });
      // the timeline: year markers only above their own moments, sides alternate again
      const tl = box.querySelector('.timeline');
      if (tl) {
        layout(tl);
        let side = 0, head = null, has = false;
        [...tl.children].forEach((li) => {
          if (li.matches('.yr')) { if (head) head.hidden = !has; head = li; has = false; return; }
          if (li.hidden) return;
          has = true; li.classList.toggle('is-l', side % 2 === 0); li.classList.toggle('is-r', side % 2 === 1); side++;
        });
        if (head) head.hidden = !has;
        layout(tl);
        ST?.refresh();
      }
      if (count) count.textContent = `${n} shown`;
      if (empty) empty.hidden = n > 0;
    };
    $$('[data-key]', box).forEach((b) => b.addEventListener('click', () => {
      state[b.dataset.key] = b.dataset.val;
      $$(`[data-key="${b.dataset.key}"]`, box).forEach((x) => x.setAttribute('aria-pressed', x === b));
      apply();
    }));
    q?.addEventListener('input', apply);
    apply();
  });

  // ---------- one reveal for lists of things ----------
  const io = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } }), { rootMargin: '0px 0px -8% 0px' });
  $$('.moment, .member, .room, .thread, .team-card, .collab, .fact, .newslist li, .prows li, .talk, .rows li').forEach((el, i) => {
    el.setAttribute('data-reveal', ''); el.style.transitionDelay = `${(i % 4) * 70}ms`; io.observe(el);
  });

  // ---------- diagrams ----------
  $$('[data-dia]').forEach((fig) => {
    if (reduce) $$('svg', fig).forEach((s) => s.pauseAnimations?.());
    else new IntersectionObserver(([e]) => $$('svg', fig).forEach((s) => (e.isIntersecting ? s.unpauseAnimations?.() : s.pauseAnimations?.()))).observe(fig);
    $$('[data-mode]', fig).forEach((b) => b.addEventListener('click', () => { fig.dataset.state = b.dataset.mode; $$('[data-mode]', fig).forEach((x) => x.setAttribute('aria-pressed', x === b)); }));
    const out = fig.querySelector('[data-out]');
    const range = fig.querySelector('[data-range]');
    if (range) {
      const cities = $$('.city', fig);
      const set = () => {
        const km = +range.value, near = cities.filter((c) => +c.dataset.km <= km);
        cities.forEach((c) => c.classList.toggle('on', near.includes(c)));
        out.textContent = `${km} km: ${near.length ? near.map((c) => c.textContent.trim()).join(', ') : 'nothing yet'}`;
      };
      range.addEventListener('input', set); set();
    }
    const demand = fig.querySelector('[data-demand-in]');
    if (demand) {
      const line = fig.querySelector('[data-demand]'), steps = $$('.step', fig);
      const set = () => {
        const x = 60 + (+demand.value / 100) * 600;
        line.setAttribute('transform', `translate(${x - 60} 0)`);
        let hit = steps[steps.length - 1];
        steps.forEach((s) => { const on = x >= +s.dataset.x0 && x < +s.dataset.x1; if (on) hit = s; s.classList.toggle('dim', !on); });
        out.textContent = `Price set by ${hit.dataset.name.toLowerCase()}`;
      };
      demand.addEventListener('input', set); set();
    }
  });

  // ---------- the boarding pass leans toward the pointer ----------
  if (fine && !reduce) $$('[data-tilt]').forEach((c) => {
    c.addEventListener('pointermove', (e) => { const r = c.getBoundingClientRect(); c.style.setProperty('--ry', `${((e.clientX - r.left) / r.width - 0.5) * 16}deg`); c.style.setProperty('--rx', `${-((e.clientY - r.top) / r.height - 0.5) * 16}deg`); });
    c.addEventListener('pointerleave', () => { c.style.setProperty('--rx', '0deg'); c.style.setProperty('--ry', '0deg'); });
  });

  // ---------- split-flap headings riffle once when they arrive ----------
  const ABC = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789';
  if (!reduce) $$('.flap').forEach((f) => {
    const cells = $$('.flap__c', f).filter((c) => c.textContent.trim());
    const fin = cells.map((c) => c.textContent);
    const ob = new IntersectionObserver(([e]) => {
      if (!e.isIntersecting) return; ob.disconnect();
      cells.forEach((c, i) => {
        let k = 0; const n = 8 + i * 2;
        const tick = () => { c.textContent = k++ < n ? ABC[(Math.random() * ABC.length) | 0] : fin[i]; if (k <= n) setTimeout(tick, 45); };
        tick();
      });
    }, { threshold: 0.6 });
    ob.observe(f);
  });

  if (!motion) { ready(); return; }

  // ================= motion from here on =================
  G.registerPlugin(ST);
  const lenis = window.Lenis ? new window.Lenis({ lerp: 0.1, anchors: { offset: -90 } }) : null;
  if (lenis) { lenis.on('scroll', ST.update); G.ticker.add((t) => lenis.raf(t * 1000)); G.ticker.lagSmoothing(0); }
  const vh = () => innerHeight;

  // cursor with a label over things that take you somewhere
  if (fine) {
    const dot = document.querySelector('.cursor'), label = dot.querySelector('.cursor__label');
    const x = G.quickTo(dot, 'x', { duration: 0.35, ease: 'power3' }), y = G.quickTo(dot, 'y', { duration: 0.35, ease: 'power3' });
    addEventListener('pointermove', (e) => {
      if (!dot.classList.contains('on')) { G.set(dot, { x: e.clientX, y: e.clientY }); dot.classList.add('on'); }
      x(e.clientX); y(e.clientY);
      const t = e.target.closest?.('[data-cursor]')?.dataset.cursor || '';
      if (t !== label.textContent) { label.textContent = t; dot.classList.toggle('is-label', !!t); }
    });
    document.addEventListener('pointerleave', () => dot.classList.remove('on'));
  }

  // hero entrances
  const tl = G.timeline({ defaults: { ease: 'power4.out' } });
  if (document.querySelector('.giant')) {
    tl.from('.giant__ch', { yPercent: 90, opacity: 0, duration: 1.4, stagger: 0.07 }, 0)
      .from('.hero__portrait img', { y: 120, scale: 0.9, opacity: 0, duration: 1.5 }, 0.2)
      .from('.hero__h, .hero__lede, .hero__text .acts', { y: 40, opacity: 0, duration: 1.1, stagger: 0.1 }, 0.5)
      .from('.spin', { scale: 0, rotate: -120, duration: 1.4, ease: 'back.out(1.6)' }, 0.8);
  } else {
    tl.from('.hero--sub .sub__text > *', { y: 50, opacity: 0, duration: 1.1, stagger: 0.09 }, 0)
      .from('.phero__pic, .orbit', { y: 90, rotate: 8, opacity: 0, duration: 1.4 }, 0.15)
      .from('.ticket', { '--ry': '55deg', '--rx': '-25deg', opacity: 0, duration: 1.6 }, 0.15);
  }
  tl.from('.hero .obj > .obj__m, .hero--sub .objs .obj > .obj__m, .phero__pic .obj > .obj__m, .orbit .obj > .obj__m', { scale: 0, rotate: -60, duration: 1.1, ease: 'back.out(1.9)', stagger: 0.07 }, 0.6);
  ready();

  // scroll parallax: hero pieces leave at their own speeds, the 3D objects scatter and turn
  $$('.hero [data-speed], .hero--sub [data-speed]').forEach((el) => {
    G.to(el, {
      y: () => parseFloat(el.dataset.speed) * vh(), x: () => parseFloat(el.dataset.drift || 0) * innerWidth, rotate: parseFloat(el.dataset.spin || 0), ease: 'none',
      scrollTrigger: { trigger: el.closest('.sec'), start: 'top top', end: 'bottom top', scrub: true, invalidateOnRefresh: true },
    });
  });
  $$('.giant__ch').forEach((c, i) => G.to(c, { y: (i % 2 ? -1 : 1) * (24 + i * 10), ease: 'none', scrollTrigger: { trigger: '.hero', start: 'top top', end: 'bottom top', scrub: true } }));
  // everywhere else, photos drift against the scroll
  $$('[data-speed]').filter((el) => !el.closest('.hero, .hero--sub')).forEach((el) => {
    const d = parseFloat(el.dataset.speed) * 400;
    G.fromTo(el, { y: -d }, { y: d, ease: 'none', scrollTrigger: { trigger: el, start: 'top bottom', end: 'bottom top', scrub: true } });
  });

  // the pointer nudges the 3D objects
  if (fine) $$('.hero, .hero--sub').forEach((h) => {
    const ms = $$('.obj__m', h).map((m, i) => ({ x: G.quickTo(m, 'x', { duration: 1, ease: 'power3' }), y: G.quickTo(m, 'y', { duration: 1, ease: 'power3' }), k: 14 + (i % 4) * 10 }));
    h.addEventListener('pointermove', (e) => { const dx = e.clientX / innerWidth - 0.5, dy = e.clientY / innerHeight - 0.5; ms.forEach((m) => { m.x(dx * m.k * 2); m.y(dy * m.k * 2); }); });
  });

  // scattered words drift into their sentence
  $$('.scatter').forEach((p) => G.from($$('.w', p), {
    opacity: 0.1, x: () => G.utils.random(-120, 120), y: () => G.utils.random(-60, 60), rotate: () => G.utils.random(-14, 14), ease: 'none', stagger: 0.012,
    scrollTrigger: { trigger: p, start: 'top 92%', end: 'top 30%', scrub: 1 },
  }));
  G.from('.chips .chip', { y: 60, opacity: 0, rotate: (i) => (i % 2 ? 18 : -18), stagger: 0.08, duration: 1, ease: 'back.out(1.5)', scrollTrigger: { trigger: '.chips', start: 'top 90%' } });

  // section headings rise and settle
  $$('.sec:not(.hero):not(.hero--sub) .heading').forEach((h) => G.from(h, { yPercent: 40, opacity: 0.15, ease: 'none', scrollTrigger: { trigger: h, start: 'top 96%', end: 'top 62%', scrub: true } }));

  // project cards: pinned and flown sideways on wide screens
  const track = document.querySelector('[data-track]');
  ST.matchMedia({
    '(min-width: 60.01rem)': () => {
      if (!track) return;
      root.classList.add('pinned');
      const row = track.querySelector('.fleet__row');
      const dist = () => Math.max(0, row.scrollWidth - innerWidth);
      const skew = G.quickTo(row, 'skewX', { duration: 0.5, ease: 'power3' });
      G.to(row, { x: () => -dist(), ease: 'none', scrollTrigger: { trigger: '.fleet', start: 'top top', end: () => `+=${dist()}`, pin: true, scrub: 0.6, invalidateOnRefresh: true, onUpdate: (s) => skew(G.utils.clamp(-6, 6, s.getVelocity() / -400)), onLeave: () => skew(0), onLeaveBack: () => skew(0) } });
      return () => root.classList.remove('pinned');
    },
  });
  G.from('.fleet__row > li', { y: 120, rotate: (i) => (i % 2 ? 8 : -8), opacity: 0, stagger: 0.06, duration: 1.1, ease: 'power3.out', scrollTrigger: { trigger: '.fleet', start: 'top 70%' } });

  // flight profiles: the plane flies the path as you scroll, its leg lights up
  $$('[data-fp], [data-dia="flight"]').forEach((fig) => {
    const path = fig.querySelector('[data-path]'), plane = fig.querySelector('[data-plane]');
    const L = path.getTotalLength(), legs = $$('.leg', fig), cards = $$('.fp__leg', fig);
    const fly = (p) => {
      p = G.utils.clamp(0.0005, 0.999, p);
      const a = path.getPointAtLength(p * L), b = path.getPointAtLength(Math.min(L, p * L + 4));
      plane.setAttribute('transform', `translate(${a.x} ${a.y}) rotate(${(Math.atan2(b.y - a.y, b.x - a.x) * 180) / Math.PI})`);
      path.style.strokeDashoffset = 1 - p;
      legs.forEach((l, i) => {
        const on = a.x >= +l.dataset.x0 && a.x < +l.dataset.x1;
        l.classList.toggle('on', on);
        if (cards[i]) cards[i].classList.toggle('on', on);
      });
    };
    fly(0);
    const pin = fig.dataset.fp === 'pin';
    ST.create(pin
      ? { trigger: fig.closest('.fly__pin'), start: 'top top', end: '+=320%', pin: true, scrub: 0.8, onUpdate: (s) => fly(s.progress) }
      : { trigger: fig, start: 'top 78%', end: 'bottom 45%', scrub: 0.8, onUpdate: (s) => fly(s.progress) });
  });

  // the moments timeline has its own little plane
  const trail = document.querySelector('.contrail');
  if (trail) G.to('.contrail__plane', { y: () => trail.offsetHeight - 54, ease: 'none', scrollTrigger: { trigger: trail, start: 'top 55%', end: 'bottom 55%', scrub: 0.5, invalidateOnRefresh: true } });

  // lanyards drop onto the rail, then swing with the scroll and the pointer
  $$('[data-rail]').forEach((rail) => {
    const badges = $$('.badge', rail);
    G.from(badges, { y: -320, rotation: () => G.utils.random(-30, 30), duration: 1.8, ease: 'elastic.out(1, 0.45)', stagger: 0.07, scrollTrigger: { trigger: rail, start: 'top 85%' } });
    const settle = () => G.to(badges, { rotation: 0, duration: 2, ease: 'elastic.out(1, 0.28)', overwrite: 'auto' });
    let idle;
    ST.create({ trigger: rail, start: 'top bottom', end: 'bottom top', onUpdate: (s) => {
      const v = G.utils.clamp(-16, 16, s.getVelocity() / -80);
      G.to(badges, { rotation: (i) => v * (0.7 + (i % 3) * 0.2), duration: 0.4, ease: 'power2.out', overwrite: 'auto' });
      clearTimeout(idle); idle = setTimeout(settle, 120);
    } });
    if (fine) badges.forEach((b) => b.addEventListener('pointermove', (e) => {
      G.to(b, { rotation: G.utils.clamp(-14, 14, e.movementX * 0.9), duration: 0.3, overwrite: 'auto', onComplete: () => G.to(b, { rotation: 0, duration: 1.8, ease: 'elastic.out(1, 0.25)' }) });
    }));
  });

  // approach cards fan in; passes and photos drop in with a tilt
  G.utils.toArray('.steps').forEach((s) => G.from($$('.step-card', s), { y: 160, rotate: (i) => [-12, 9, -7][i], ease: 'none', stagger: 0.1, scrollTrigger: { trigger: s, start: 'top 100%', end: 'top 45%', scrub: 1 } }));
  G.utils.toArray('.pass__grid').forEach((g) => G.from($$('.pass', g), { y: 110, rotation: () => G.utils.random(-14, 14), opacity: 0, duration: 1, ease: 'back.out(1.4)', stagger: { each: 0.05, from: 'random' }, scrollTrigger: { trigger: g, start: 'top 80%' } }));
  G.utils.toArray('.flips').forEach((g) => G.from($$('.flip', g), { y: 80, rotateY: -50, opacity: 0, duration: 1, ease: 'power3.out', stagger: 0.07, scrollTrigger: { trigger: g, start: 'top 82%' } }));
  G.utils.toArray('.dia svg').forEach((s) => G.from(s, { scale: 0.92, opacity: 0, duration: 1.2, ease: 'power3.out', scrollTrigger: { trigger: s, start: 'top 85%' } }));
  $$('.draw').forEach((d) => G.fromTo(d, { strokeDashoffset: 1 }, { strokeDashoffset: 0, ease: 'none', scrollTrigger: { trigger: d.closest('figure'), start: 'top 75%', end: 'bottom 60%', scrub: true } }));
  G.utils.toArray('.next').forEach((n) => G.from(n.querySelector('.next__t'), { xPercent: -12, opacity: 0.2, ease: 'none', scrollTrigger: { trigger: n, start: 'top 95%', end: 'top 50%', scrub: true } }));
  G.utils.toArray('.book3d__in').forEach((b) => G.from(b, { rotateY: -80, rotateX: 20, y: 80, ease: 'none', scrollTrigger: { trigger: b, start: 'top 95%', end: 'top 40%', scrub: true } }));

  // footer: the name rises into place
  G.from('.foot__mark', { yPercent: 55, ease: 'none', scrollTrigger: { trigger: '.foot', start: 'top bottom', end: 'bottom bottom', scrub: true } });

  // project list: a photo follows the pointer
  const peek = document.querySelector('.peek');
  if (peek && fine) {
    const pi = peek.querySelector('img');
    const px = G.quickTo(peek, 'x', { duration: 0.5, ease: 'power3' }), py = G.quickTo(peek, 'y', { duration: 0.5, ease: 'power3' });
    $$('.prow').forEach((a) => {
      a.addEventListener('pointerenter', () => { pi.src = a.dataset.img; peek.classList.add('on'); });
      a.addEventListener('pointerleave', () => peek.classList.remove('on'));
      a.addEventListener('pointermove', (e) => { px(e.clientX + 24); py(e.clientY - 120); });
    });
  }

  addEventListener('load', () => ST.refresh());
})();
