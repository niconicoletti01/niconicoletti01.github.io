// Reveal each project as it enters the viewport. Content remains visible without JS.
const cards = [...document.querySelectorAll('.project-card')];
if ('IntersectionObserver' in window && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      entry.target.classList.add('is-visible');
      observer.unobserve(entry.target);
    }
  }, { threshold: 0.12 });
  for (const card of cards) {
    if (card.getBoundingClientRect().top >= window.innerHeight && location.hash !== '#' + card.id) {
      card.classList.add('reveal-ready');
      observer.observe(card);
    }
  }
  window.addEventListener('hashchange', () => {
    const target = document.getElementById(location.hash.slice(1));
    if (target?.classList.contains('project-card')) target.classList.add('is-visible');
  });
}
