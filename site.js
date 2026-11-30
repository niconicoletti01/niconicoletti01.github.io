// Progressive entrance transitions for a vertical sequence of full-size projects.
const panels = Array.from(document.querySelectorAll('.project-panel'));
if (panels.length && 'IntersectionObserver' in window && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
 const observer = new IntersectionObserver(entries => {
  for (const entry of entries) if(entry.isIntersecting) {
   entry.target.classList.add('panel-visible');
   observer.unobserve(entry.target);
  }
 },{threshold:0.10});
 for (const panel of panels) {
  if(panel.getBoundingClientRect().top >= innerHeight && location.hash !== '#'+panel.id) {
   panel.classList.add('panel-ready');
   observer.observe(panel);
  }
 }
 window.addEventListener('hashchange',()=>document.getElementById(location.hash.slice(1))?.classList.add('panel-visible'));
}
