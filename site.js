// Progressive motion and location-aware navigation; all content remains readable without JavaScript.
(() => {
  const panels = Array.from(document.querySelectorAll('.project-panel'));
  const nav = document.getElementById('portfolio-progress');
  if (!panels.length || !nav) return;
  const sequence = document.getElementById('projects');
  const links = Array.from(nav.querySelectorAll('a[data-project]'));
  const toggle = nav.querySelector('.progress-toggle');
  const indices = nav.querySelectorAll('.progress-index, .progress-count');
  const currentLabel = nav.querySelector('.progress-current');
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const mobile = matchMedia('(max-width: 900px)');
  const visuals = panels.map(p => p.querySelector('.panel-visual img')).filter(Boolean);
  let frame = 0, active = -1;
  const closeMenu = (restoreFocus = false) => {
    nav.classList.remove('is-open');
    toggle.setAttribute('aria-expanded', 'false');
    if (restoreFocus && !nav.hidden && mobile.matches) toggle.focus({preventScroll:true});
  };
  toggle.addEventListener('click', () => {
    const open = !nav.classList.contains('is-open');
    nav.classList.toggle('is-open', open);
    toggle.setAttribute('aria-expanded', String(open));
  });
  document.addEventListener('pointerdown', event => {
    if (!nav.contains(event.target)) closeMenu();
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && nav.classList.contains('is-open')) closeMenu(true);
  });
  links.forEach(link => link.addEventListener('click', () => {
    const target = document.getElementById(link.dataset.project);
    if (target) target.querySelectorAll('.motion-pending').forEach(el => el.classList.add('motion-visible'));
    closeMenu(mobile.matches);
  }));
  function setActive(index) {
    if (index === active) return;
    active = index;
    const value = String(index + 1).padStart(2, '0') + ' / ' + String(panels.length).padStart(2, '0');
    indices.forEach(el => el.textContent = value);
    currentLabel.textContent = links[index].querySelector('.progress-label').textContent;
    links.forEach((link, i) => {
      if (i === index) link.setAttribute('aria-current','location');
      else link.removeAttribute('aria-current');
    });
  }
  function update() {
    frame = 0;
    const height = window.innerHeight;
    const readingLine = height * .42;
    const bounds = sequence.getBoundingClientRect();
    const inProjects = bounds.top <= readingLine && bounds.bottom > readingLine;
    if (!inProjects && !nav.hidden) closeMenu();
    nav.hidden = !inProjects;
    let index = 0;
    panels.forEach((p, i) => { if (p.getBoundingClientRect().top <= readingLine) index = i; });
    setActive(index);
    if (!motion.matches) {
      // Gentle scale progression as the complete image enters the viewport. No clipping.
      for (const img of visuals) {
        const rect = img.parentElement.getBoundingClientRect();
        if (rect.bottom < -100 || rect.top > height + 100) continue;
        const progress = Math.max(0, Math.min(1, (height - rect.top) / (height * .8)));
        img.style.setProperty('--visual-scale', (.966 + .034 * progress).toFixed(4));
      }
    }
  }
  function schedule() { if (!frame) frame = requestAnimationFrame(update); }
  if ('IntersectionObserver' in window && !motion.matches) {
    const observer = new IntersectionObserver(entries => {
      entries.forEach(entry => {
        if (!entry.isIntersecting) return;
        entry.target.classList.add('motion-visible');
        observer.unobserve(entry.target);
      });
    }, {threshold:0, rootMargin:'0px 0px -5% 0px'});
    panels.forEach(panel => {
      panel.querySelectorAll('.panel-copy, .panel-visual').forEach(el => {
        if (el.getBoundingClientRect().top >= window.innerHeight && location.hash !== '#' + panel.id) {
          el.classList.add('motion-pending');
          observer.observe(el);
        }
      });
    });
  }
  window.addEventListener('scroll', schedule, {passive:true});
  window.addEventListener('resize', schedule, {passive:true});
  window.addEventListener('hashchange', () => {
    const target = document.getElementById(location.hash.slice(1));
    if (target) target.querySelectorAll('.motion-pending').forEach(el => el.classList.add('motion-visible'));
    schedule();
  });
  const watch = (query, fn) => query.addEventListener ? query.addEventListener('change',fn) : query.addListener(fn);
  watch(mobile, () => { closeMenu(); schedule(); });
  watch(motion, () => {
    if (motion.matches) {
      document.querySelectorAll('.motion-pending').forEach(el => el.classList.add('motion-visible'));
      visuals.forEach(img => img.style.removeProperty('--visual-scale'));
    }
    schedule();
  });
  window.addEventListener('load', schedule, {once:true});
  schedule();
})();
