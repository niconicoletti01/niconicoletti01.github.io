const filters = document.querySelector('[data-filters]');
if (filters) {
  const cards = Array.from(document.querySelectorAll('[data-category]'));
  const count = document.querySelector('[data-count]');
  filters.hidden = false;
  filters.addEventListener('click', event => {
    const button = event.target.closest('button[data-filter]');
    if (!button) return;
    const selection = button.dataset.filter;
    for (const option of filters.querySelectorAll('button')) {
      option.setAttribute('aria-pressed', String(option === button));
    }
    let visible = 0;
    for (const card of cards) {
      card.hidden = selection !== 'all' && !card.dataset.category.split(' ').includes(selection);
      if (!card.hidden) visible++;
    }
    count.textContent = visible + (visible === 1 ? ' project' : ' projects');
  });
}
