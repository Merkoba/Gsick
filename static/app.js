(() => {
  'use strict';

  const $ = (sel) => document.querySelector(sel);
  const body = document.body;
  const root = document.documentElement;
  const channel = body.dataset.channel;
  const MAX = Number(body.dataset.max);
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const input = $('#input');
  const field = $('#field');
  const meter = $('#meter');
  const notice = $('#notice');
  const sub = $('#sub');
  const list = $('#posts');
  const title = $('#title');
  const warp = $('#warp');
  const gotoInput = $('#goto');
  const glow = $('#glow');

  // The stylesheet cannot be told these inline (the CSP forbids it), so set them here.
  root.style.setProperty('--h', body.dataset.hue);
  root.style.setProperty('--len', Math.max(4, [...title.textContent].length));

  for (const el of document.querySelectorAll('[data-hue]')) {
    if (el !== body) el.style.setProperty('--ph', el.dataset.hue);
  }

  // ------------------------------------------------------------------ sky

  const sky = (() => {
    const canvas = $('#sky');
    const g = canvas.getContext('2d');
    const hue = Number(body.dataset.hue);
    const TAU = Math.PI * 2;
    let w = 0, h = 0, raf = 0, energy = 0, px = 0.5, py = 0.5;

    const stars = Array.from({ length: 170 }, () => ({
      x: Math.random(), y: Math.random(), z: 0.2 + Math.random() * 0.8, p: Math.random() * TAU,
    }));

    const orbs = [0, 45, -60, 150].map((dh) => ({
      dh, a: Math.random() * TAU, b: Math.random() * TAU,
      s: 0.00006 + Math.random() * 0.00008, r: 0.34 + Math.random() * 0.24,
    }));

    let sparks = [];
    let rings = [];

    function size() {
      const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
      w = window.innerWidth;
      h = window.innerHeight;
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
      g.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    function draw(t) {
      g.globalCompositeOperation = 'source-over';
      g.fillStyle = '#04050a';
      g.fillRect(0, 0, w, h);
      g.globalCompositeOperation = 'lighter';
      const big = Math.max(w, h);

      for (const o of orbs) {
        const x = w * (0.5 + 0.42 * Math.cos(o.a + t * o.s)) + (px - 0.5) * 70;
        const y = h * (0.42 + 0.4 * Math.sin(o.b + t * o.s * 1.3)) + (py - 0.5) * 70;
        const r = big * o.r * (1 + energy * 0.18);
        const grad = g.createRadialGradient(x, y, 0, x, y, r);
        grad.addColorStop(0, `hsla(${hue + o.dh}, 95%, 55%, ${0.2 + energy * 0.12})`);
        grad.addColorStop(1, 'hsla(0, 0%, 0%, 0)');
        g.fillStyle = grad;
        g.fillRect(0, 0, w, h);
      }

      for (const s of stars) {
        const x = (((s.x * w - (px - 0.5) * 50 * s.z + t * 0.004 * s.z) % w) + w) % w;
        const y = (((s.y * h - (py - 0.5) * 50 * s.z - t * 0.002 * s.z) % h) + h) % h;
        const tw = 0.3 + 0.7 * Math.sin(t * 0.0012 * s.z + s.p) ** 2;
        g.fillStyle = `hsla(${hue + 30}, 85%, 86%, ${tw * s.z * 0.75})`;
        const d = s.z * 1.7 + energy;
        g.fillRect(x, y, d, d);
      }

      for (const p of sparks) {
        p.x += p.vx; p.y += p.vy; p.vy += 0.035; p.life -= p.decay;
        g.fillStyle = `hsla(${p.hue}, 100%, 72%, ${Math.max(0, p.life)})`;
        g.beginPath();
        g.arc(p.x, p.y, 1.2 + p.life * 1.8, 0, TAU);
        g.fill();
      }

      sparks = sparks.filter((p) => p.life > 0);

      for (const r of rings) {
        r.r += (r.max - r.r) * 0.055;
        const a = 1 - r.r / r.max;
        g.strokeStyle = `hsla(${r.hue}, 100%, 75%, ${a})`;
        g.lineWidth = 1 + a * 5;
        g.beginPath();
        g.arc(r.x, r.y, r.r, 0, TAU);
        g.stroke();
      }

      rings = rings.filter((r) => r.r < r.max * 0.985);
      energy *= 0.94;
      raf = reduced ? 0 : requestAnimationFrame(draw);
    }

    function start() {
      if (!raf) raf = requestAnimationFrame(draw);
    }

    size();
    start();
    window.addEventListener('resize', () => { size(); if (reduced) requestAnimationFrame(draw); });

    document.addEventListener('visibilitychange', () => {
      if (document.hidden) { cancelAnimationFrame(raf); raf = 0; } else if (!reduced) start();
    });

    return {
      point(x, y) { px = x / w; py = y / h; },
      spark(x, y, n, h2 = hue) {
        if (reduced) return;

        for (let i = 0; i < n; i++) {
          const a = Math.random() * TAU, v = 0.6 + Math.random() * 2.6;

          sparks.push({
            x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 1.2,
            life: 1, decay: 0.012 + Math.random() * 0.025, hue: h2 + (Math.random() * 80 - 40),
          });
        }

        if (sparks.length > 600) sparks.splice(0, sparks.length - 600);
        energy = Math.min(1.6, energy + 0.12);
      },
      ring(x, y, h2 = hue) {
        if (reduced) return;
        rings.push({ x, y, r: 10, max: Math.hypot(w, h) * 0.75, hue: h2 });
        rings.push({ x, y, r: 4, max: Math.hypot(w, h) * 0.4, hue: h2 + 60 });
        energy = 1.6;
      },
      surge() { energy = 1.6; },
    };
  })();

  // ---------------------------------------------------------------- words

  const GLYPHS = '▓▒░<>/\\[]{}=+*^?#01';
  const tokens = new WeakMap();

  // Reveal text through a short burst of noise. Only ever writes textContent.
  function decode(el, text) {
    const token = {};
    tokens.set(el, token);
    if (reduced) { el.textContent = text; return; }
    const chars = [...text];
    const start = performance.now();
    const duration = Math.min(1500, 420 + chars.length * 7);

    const tick = (now) => {
      if (tokens.get(el) !== token) return;
      const p = Math.min(1, (now - start) / duration);
      const shown = Math.floor(p * chars.length);
      let out = chars.slice(0, shown).join('');

      for (let i = shown; i < Math.min(chars.length, shown + 10); i++) {
        out += chars[i] === ' ' ? ' ' : GLYPHS[Math.floor(Math.random() * GLYPHS.length)];
      }

      el.textContent = out;
      if (p < 1) requestAnimationFrame(tick); else el.textContent = text;
    };

    requestAnimationFrame(tick);
  }

  let noticeTimer = 0;

  function say(text, bad = false) {
    notice.textContent = text;
    notice.classList.toggle('bad', bad);
    notice.classList.add('on');
    clearTimeout(noticeTimer);
    noticeTimer = setTimeout(() => notice.classList.remove('on'), 3200);
  }

  const slug = (raw) =>
    [...raw.normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{N}]/gu, '')].slice(0, 25).join('');

  // --------------------------------------------------------------- travel

  function leave(url) {
    body.classList.add('leaving');
    sky.surge();
    sky.ring(window.innerWidth / 2, window.innerHeight * 0.4);
    setTimeout(() => location.assign(url), reduced ? 0 : 360);
  }

  window.addEventListener('pageshow', () => body.classList.remove('leaving'));

  function travel(raw) {
    const name = slug(raw);
    if (!name) { say('that is not a word', true); return; }
    leave('/' + encodeURIComponent(name));
  }

  function drift() {
    leave('/-/drift?from=' + encodeURIComponent(channel));
  }

  const warpOpen = () => !warp.hidden;

  function openWarp() {
    warp.hidden = false;
    gotoInput.value = '';
    gotoInput.focus();
  }

  function closeWarp() {
    warp.hidden = true;
    input.focus();
  }

  // ---------------------------------------------------------------- marks

  const els = new Map(); // id -> { el, body }
  let state = [];

  for (const el of list.querySelectorAll('.post')) {
    const id = Number(el.dataset.id);
    const text = el.querySelector('.body').textContent;
    els.set(id, { el, body: text });

    state.push({
      id, hue: Number(el.dataset.hue), mine: el.classList.contains('mine'),
      name: el.querySelector('.name').textContent, body: text,
    });

    if (!reduced) decode(el.querySelector('.name'), el.querySelector('.name').textContent);
  }

  function build(p) {
    const el = document.createElement('article');
    el.className = 'post arrive';
    el.dataset.id = p.id;
    const name = document.createElement('h2');
    name.className = 'name';
    const text = document.createElement('p');
    text.className = 'body';
    el.append(name, text);
    return el;
  }

  function render() {
    const seen = new Set();
    let prev = null;

    for (const p of state) {
      let entry = els.get(p.id);

      if (!entry) {
        entry = { el: build(p), body: null };
        els.set(p.id, entry);
      }

      const { el } = entry;
      el.style.setProperty('--ph', p.hue);
      el.classList.toggle('mine', Boolean(p.mine));
      const name = el.querySelector('.name');
      if (name.textContent !== p.name && entry.body !== null) name.textContent = p.name;
      if (entry.body === null) decode(name, p.name);

      if (entry.body !== p.body) {
        entry.body = p.body;
        decode(el.querySelector('.body'), p.body);
      }

      const want = prev ? prev.nextElementSibling : list.firstElementChild;
      if (want !== el) list.insertBefore(el, want);
      prev = el;
      seen.add(p.id);
    }

    for (const [id, entry] of els) {
      if (!seen.has(id)) { entry.el.remove(); els.delete(id); }
    }
  }

  function setCount(n) {
    sub.textContent = n === 0 ? 'nobody has been here. be the first.' : n === 1 ? '1 voice' : `${n} voices`;
  }

  const ERRORS = {
    empty: 'say something first',
    toobig: 'that is too long',
    toomuch: "you're doing that too much",
    banned: 'you cannot leave marks here',
  };

  let busy = false;
  let sent = 0; // counts marks left, so a refresh that started earlier can be dropped

  async function send() {
    const text = input.value.trim();
    if (!text || busy) return;
    busy = true;
    field.classList.add('sending');

    try {
      const res = await fetch('/-/post', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ channel, body: text }),
        credentials: 'omit',
        cache: 'no-store',
      });

      const data = await res.json().catch(() => ({}));

      if (res.ok && data.post) {
        sent++;
        input.value = '';
        input.placeholder = 'rewrite your mark';
        grow();
        const old = els.get(data.post.id);
        if (old) { old.el.remove(); els.delete(data.post.id); }
        state = [data.post, ...state.filter((p) => p.id !== data.post.id)];
        render();
        setCount(data.count);
        const r = field.getBoundingClientRect();
        sky.ring(r.left + r.width / 2, r.top + r.height / 2, data.post.hue);
        sky.spark(r.left + r.width / 2, r.top + r.height / 2, 90, data.post.hue);
        say(data.replaced ? 'your mark was rewritten' : 'your mark is left');
      } else {
        say(ERRORS[data.error] || 'that did not go through', true);
      }
    } catch {
      say('the signal was lost. try again', true);
    } finally {
      busy = false;
      field.classList.remove('sending');
    }
  }

  async function refresh() {
    if (!channel || busy || document.hidden) return;
    const before = sent;

    try {
      const res = await fetch('/-/posts/' + encodeURIComponent(channel), { credentials: 'omit', cache: 'no-store' });
      if (!res.ok) return;
      const data = await res.json();
      if (busy || sent !== before || !Array.isArray(data.posts)) return;
      state = data.posts;
      render();
      setCount(data.count);
    } catch { /* the next tick will try again */ }
  }

  if (channel) setInterval(refresh, 20000);

  // ---------------------------------------------------------------- input

  function grow() {
    input.style.height = 'auto';
    input.style.height = input.scrollHeight + 'px';
    if (!channel) { meter.textContent = ''; return; }
    const left = MAX - input.value.length;
    meter.textContent = left <= MAX * 0.3 ? String(left) : '';
    meter.classList.toggle('low', left <= 40);
  }

  let chargeTimer = 0;

  input.addEventListener('input', () => {
    grow();
    const r = field.getBoundingClientRect();
    sky.spark(r.left + 24 + Math.random() * (r.width - 48), r.bottom - 6, 5);
    field.classList.add('charged');
    clearTimeout(chargeTimer);
    chargeTimer = setTimeout(() => field.classList.remove('charged'), 140);
  });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      e.preventDefault();
      if (warpOpen()) closeWarp(); else if (channel) openWarp(); else input.focus();
      return;
    }

    if (e.isComposing || e.ctrlKey || e.metaKey || e.altKey) return;
    const active = document.activeElement;

    if (warpOpen()) {
      if (e.key === 'Enter') { e.preventDefault(); travel(gotoInput.value); }
      return;
    }

    if (active instanceof HTMLButtonElement && (e.key === 'Enter' || e.key === ' ')) return;

    if (e.key === 'Enter' && active === input) {
      e.preventDefault();
      if (channel) send(); else travel(input.value);
      return;
    }

    if (e.key === ' ' && input.value === '') {
      e.preventDefault();
      drift();
      return;
    }

    if (e.key.length === 1 && active !== input) input.focus();
  });

  title.addEventListener('click', () => { if (channel) openWarp(); else input.focus(); });
  $('#h-travel')?.addEventListener('click', openWarp);
  $('#h-drift').addEventListener('click', drift);
  warp.addEventListener('click', (e) => { if (e.target === warp) closeWarp(); });

  // -------------------------------------------------------------- pointer

  if (matchMedia('(hover: hover) and (pointer: fine)').matches && !reduced) {
    let tilted = null;

    window.addEventListener('pointermove', (e) => {
      sky.point(e.clientX, e.clientY);
      glow.classList.add('on');
      glow.style.transform = `translate3d(${e.clientX}px, ${e.clientY}px, 0)`;
      const card = e.target instanceof Element ? e.target.closest('.post') : null;

      if (tilted && tilted !== card) {
        tilted.style.removeProperty('--rx');
        tilted.style.removeProperty('--ry');
      }

      tilted = card;

      if (card) {
        const r = card.getBoundingClientRect();
        const x = (e.clientX - r.left) / r.width - 0.5;
        const y = (e.clientY - r.top) / r.height - 0.5;
        card.style.setProperty('--rx', `${(-y * 7).toFixed(2)}deg`);
        card.style.setProperty('--ry', `${(x * 9).toFixed(2)}deg`);
      }
    }, { passive: true });
  }

  grow();
})();
