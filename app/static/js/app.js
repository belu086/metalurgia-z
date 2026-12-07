/* ==========================================================================
   Metalurgia Z · Interacciones y animaciones (JavaScript puro, sin librerías)
   ========================================================================== */
(() => {
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const canHover = window.matchMedia('(hover: hover) and (pointer: fine)').matches;
  const $ = (s, c = document) => c.querySelector(s);
  const $$ = (s, c = document) => [...c.querySelectorAll(s)];

  /* ---------- Loader ---------- */
  const hideLoader = () => $('#pageLoader')?.classList.add('hide');
  window.addEventListener('load', hideLoader);
  setTimeout(hideLoader, 2500); // por si algún recurso tarda

  /* ---------- Toasts (mensajes flash) ---------- */
  const BS = window.bootstrap;
  $$('.toast').forEach(t => BS ? new BS.Toast(t).show() : t.classList.add('show'));
  function toast(msg, tipo = 'success') {
    const el = document.createElement('div');
    el.className = `toast z-toast align-items-center border-0 toast-${tipo}`;
    el.setAttribute('role', 'alert');
    el.innerHTML = `<div class="d-flex"><div class="toast-body"><i class="bi bi-lightning-charge-fill me-2"></i></div>
      <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button></div>`;
    el.querySelector('.toast-body').append(msg);
    $('#toastZone').append(el);
    if (!BS) { el.classList.add('show'); setTimeout(() => el.remove(), 3000); return; }
    const t = new BS.Toast(el, { delay: 3000 });
    el.addEventListener('hidden.bs.toast', () => el.remove());
    t.show();
  }

  /* ---------- Navbar y barra de progreso ---------- */
  const nav = $('#mainNav'), bar = $('#scrollProgress');
  let lastY = 0;
  const onScroll = () => {
    const y = window.scrollY;
    nav?.classList.toggle('scrolled', y > 40);
    const menuOpen = $('#navMenu')?.classList.contains('show');
    nav?.classList.toggle('nav-hidden', y > lastY && y > 400 && !menuOpen);
    lastY = y;
    const h = document.documentElement.scrollHeight - innerHeight;
    if (bar) bar.style.width = (h > 0 ? (y / h) * 100 : 0) + '%';
  };
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  /* ---------- Aparición al hacer scroll ---------- */
  const counters = new WeakSet();
  const io = new IntersectionObserver(entries => {
    entries.forEach(e => {
      if (!e.isIntersecting) return;
      e.target.classList.add('is-visible');
      $$('[data-count]', e.target).concat(e.target.matches('[data-count]') ? [e.target] : []).forEach(countUp);
      io.unobserve(e.target);
    });
  }, { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });
  $$('[data-reveal], .timeline, .stock-bar').forEach(el => io.observe(el));

  /* ---------- Contadores animados ---------- */
  function countUp(el) {
    if (counters.has(el)) return;
    counters.add(el);
    const fin = parseFloat(el.dataset.count) || 0;
    const dec = parseInt(el.dataset.decimals || '0', 10);
    const pre = el.dataset.prefix || '';
    const fmt = v => pre + v.toLocaleString('es-BO', { minimumFractionDigits: dec, maximumFractionDigits: dec });
    if (reduceMotion) { el.textContent = fmt(fin); return; }
    const dur = 1600, t0 = performance.now();
    const step = t => {
      const p = Math.min((t - t0) / dur, 1);
      el.textContent = fmt(fin * (1 - Math.pow(1 - p, 3)));
      if (p < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }

  /* ---------- Efecto 3D (tilt) en tarjetas: solo con mouse ---------- */
  if (canHover && !reduceMotion) {
    $$('.tilt').forEach(card => {
      card.addEventListener('mousemove', e => {
        const r = card.getBoundingClientRect();
        const x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height;
        card.style.transform = `perspective(900px) rotateX(${(0.5 - y) * 10}deg) rotateY(${(x - 0.5) * 12}deg) translateY(-4px)`;
        card.style.setProperty('--mx', `${x * 100}%`);
        card.style.setProperty('--my', `${y * 100}%`);
      });
      card.addEventListener('mouseleave', () => { card.style.transform = ''; });
    });

    /* Botones magnéticos */
    $$('.magnetic').forEach(b => {
      b.addEventListener('mousemove', e => {
        const r = b.getBoundingClientRect();
        b.style.transform = `translate(${(e.clientX - r.left - r.width / 2) * 0.25}px, ${(e.clientY - r.top - r.height / 2) * 0.35}px)`;
      });
      b.addEventListener('mouseleave', () => { b.style.transform = ''; });
    });
  }

  /* ---------- Efecto ripple al hacer clic ---------- */
  document.addEventListener('click', e => {
    const b = e.target.closest('.btn-ember');
    if (!b || reduceMotion) return;
    const r = b.getBoundingClientRect(), s = Math.max(r.width, r.height);
    const span = document.createElement('span');
    span.className = 'ripple';
    span.style.cssText = `width:${s}px;height:${s}px;left:${e.clientX - r.left - s / 2}px;top:${e.clientY - r.top - s / 2}px`;
    b.append(span);
    setTimeout(() => span.remove(), 600);
  });

  /* ---------- Video del hero ---------- */
  const video = $('#heroVideo'), vbtn = $('#videoToggle');
  if (video) {
    const conn = navigator.connection || {};
    // En modo ahorro de datos o con "menos movimiento" no se reproduce: queda el póster.
    if (conn.saveData || reduceMotion) { video.removeAttribute('autoplay'); video.pause(); }
    const setIcon = () => { vbtn.innerHTML = video.paused ? '<i class="bi bi-play-fill"></i>' : '<i class="bi bi-pause-fill"></i>'; };
    vbtn?.addEventListener('click', () => { video.paused ? video.play() : video.pause(); setIcon(); });
    video.addEventListener('play', setIcon); video.addEventListener('pause', setIcon);
    // Pausa el video cuando sale de la pantalla (ahorra batería en celulares)
    new IntersectionObserver(([e]) => {
      if (!e.isIntersecting) video.pause();
      else if (!conn.saveData && !reduceMotion && video.dataset.userPaused !== '1') video.play().catch(() => {});
    }, { threshold: 0.2 }).observe(video);
    vbtn?.addEventListener('click', () => { video.dataset.userPaused = video.paused ? '1' : '0'; });
  }

  /* ---------- Chispas de soldadura (canvas) ---------- */
  const cv = $('#sparks');
  if (cv && !reduceMotion) {
    const ctx = cv.getContext('2d');
    const mobile = innerWidth < 768;
    const MAX = mobile ? 45 : 110;
    let W, H, parts = [], running = true, dpr = Math.min(devicePixelRatio || 1, 2);
    const resize = () => { W = cv.width = cv.offsetWidth * dpr; H = cv.height = cv.offsetHeight * dpr; };
    resize(); window.addEventListener('resize', resize);
    let origen = { x: 0.78, y: 0.62 };
    cv.parentElement.addEventListener('pointermove', e => {
      const r = cv.getBoundingClientRect();
      origen = { x: (e.clientX - r.left) / r.width, y: (e.clientY - r.top) / r.height };
    });
    const nueva = () => ({
      x: origen.x * W, y: origen.y * H,
      vx: (Math.random() - 0.5) * 9 * dpr, vy: (Math.random() * -7 - 1) * dpr,
      life: 1, decay: 0.008 + Math.random() * 0.02, size: (Math.random() * 1.8 + 0.6) * dpr,
    });
    const tick = () => {
      if (!running) return;
      ctx.clearRect(0, 0, W, H);
      ctx.globalCompositeOperation = 'lighter';
      for (let i = 0; i < (mobile ? 2 : 4) && parts.length < MAX; i++) parts.push(nueva());
      parts = parts.filter(p => p.life > 0 && p.y < H);
      for (const p of parts) {
        const px = p.x, py = p.y;
        p.vy += 0.18 * dpr; p.x += p.vx; p.y += p.vy; p.life -= p.decay;
        ctx.strokeStyle = `rgba(255,${150 + p.life * 100 | 0},${60 * p.life | 0},${p.life})`;
        ctx.lineWidth = p.size;
        ctx.beginPath(); ctx.moveTo(px, py); ctx.lineTo(p.x, p.y); ctx.stroke();
      }
      requestAnimationFrame(tick);
    };
    new IntersectionObserver(([e]) => { const v = e.isIntersecting; if (v && !running) { running = true; tick(); } running = v; }).observe(cv);
    tick();
  }

  /* ---------- Agregar al carrito sin recargar + animación ---------- */
  const cartBtn = $('#cartBtn'), cartCount = $('#cartCount');
  $$('.js-add-cart').forEach(form => {
    form.addEventListener('submit', async e => {
      e.preventDefault();
      const btn = form.querySelector('button[type=submit], button:not([type])');
      try {
        const res = await fetch(form.action, { method: 'POST', body: new FormData(form), headers: { 'X-Requested-With': 'fetch' } });
        const data = await res.json();
        if (!data.ok) { toast(data.mensaje, 'warning'); return; }
        volarAlCarrito(btn);
        btn.classList.add('added');
        const original = btn.innerHTML;
        btn.innerHTML = '<i class="bi bi-check-lg"></i>' + (btn.classList.contains('btn-lg') ? ' ¡Agregado!' : '');
        setTimeout(() => { btn.classList.remove('added'); btn.innerHTML = original; }, 1400);
        setTimeout(() => {
          cartCount.textContent = data.items;
          cartCount.classList.remove('d-none', 'bump'); void cartCount.offsetWidth; cartCount.classList.add('bump');
        }, reduceMotion ? 0 : 700);
        toast(data.mensaje);
      } catch { form.submit(); }
    });
  });
  function volarAlCarrito(desde) {
    if (reduceMotion || !cartBtn) return;
    const a = desde.getBoundingClientRect(), b = cartBtn.getBoundingClientRect();
    const dot = document.createElement('div');
    dot.className = 'fly-dot';
    dot.style.left = a.left + a.width / 2 - 9 + 'px';
    dot.style.top = a.top + a.height / 2 - 9 + 'px';
    document.body.append(dot);
    requestAnimationFrame(() => {
      dot.style.transform = `translate(${b.left + b.width / 2 - a.left - a.width / 2}px, ${b.top + b.height / 2 - a.top - a.height / 2}px) scale(.4)`;
      dot.style.opacity = '.3';
    });
    setTimeout(() => dot.remove(), 850);
  }

  /* ---------- Botones + / − de cantidad ---------- */
  document.addEventListener('click', e => {
    const b = e.target.closest('[data-qty]');
    if (!b) return;
    const input = b.parentElement.querySelector('input');
    const max = parseInt(input.max || '9999', 10), min = parseInt(input.min || '0', 10);
    input.value = Math.min(max, Math.max(min, (parseInt(input.value, 10) || 0) + parseInt(b.dataset.qty, 10)));
    input.dispatchEvent(new Event('input', { bubbles: true }));
  });

  /* ---------- Confirmaciones ---------- */
  $$('form[data-confirm]').forEach(f => f.addEventListener('submit', e => {
    if (!confirm(f.dataset.confirm)) e.preventDefault();
  }));

  /* ---------- Mostrar contraseña y medidor de fuerza ---------- */
  $$('[data-toggle-pass]').forEach(b => b.addEventListener('click', () => {
    const i = $(b.dataset.togglePass);
    i.type = i.type === 'password' ? 'text' : 'password';
    b.innerHTML = i.type === 'password' ? '<i class="bi bi-eye"></i>' : '<i class="bi bi-eye-slash"></i>';
  }));
  const meter = $('#passMeter'), pass = $('#password');
  if (meter && pass) pass.addEventListener('input', () => {
    const v = pass.value;
    const s = [v.length >= 6, v.length >= 10, /[A-Z]/.test(v), /\d/.test(v), /[^\w]/.test(v)].filter(Boolean).length;
    meter.style.width = (s / 5) * 100 + '%';
    meter.style.background = ['#ef4444', '#ef4444', '#f59e0b', '#eab308', '#22c55e', '#22c55e'][s];
  });

  /* ---------- Vista previa de imagen en el formulario de producto ---------- */
  const imgIn = $('#imgInput'), imgPrev = $('#imgPreview');
  if (imgIn && imgPrev) imgIn.addEventListener('change', () => {
    const f = imgIn.files[0];
    if (f) { imgPrev.src = URL.createObjectURL(f); imgPrev.classList.remove('d-none'); imgPrev.classList.add('pop-in'); }
  });
})();
