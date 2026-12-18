const form = document.querySelector('#report-search');
if (form instanceof HTMLFormElement) {
  const query = form.querySelector('input');
  const status = document.querySelector('#report-search-status');
  const normalize = (value) => value.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLocaleLowerCase('pt-BR');
  const lists = [...document.querySelectorAll('[data-report-list]')];
  const update = () => {
    const words = normalize(query.value.trim()).split(/\s+/).filter(Boolean);
    let count = 0;
    for (const list of lists) {
      let visible = 0;
      for (const row of list.querySelectorAll('[data-report-row]')) {
        const text = normalize(row.dataset.search || '');
        row.hidden = !words.every((word) => text.includes(word));
        if (!row.hidden) visible++;
      }
      count += visible;
      list.querySelector('[data-report-empty]').hidden = visible > 0;
      const more = list.querySelector('[data-report-more]');
      if (more) {
        more.hidden = words.length > 0 && ![...more.querySelectorAll('[data-report-row]')].some((row) => !row.hidden);
        more.open = words.length > 0 && !more.hidden;
      }
    }
    for (const history of document.querySelectorAll('[data-report-history]')) history.open = words.length > 0 && [...history.querySelectorAll('[data-report-row]')].some((row) => !row.hidden);
    status.textContent = words.length ? `${count} resultados nas listas. Os totais continuam referentes ao escopo escolhido.` : 'Os totais representam o escopo escolhido; a busca filtra as listas abaixo.';
  };
  form.hidden = false;
  form.addEventListener('submit', (event) => event.preventDefault());
  query.addEventListener('input', update);
  form.addEventListener('reset', () => { query.value = ''; update(); query.focus(); });
}

const indexLinks = document.querySelectorAll('.report-index a[href^="#"]');
function markSelectedSection() {
  for (const link of indexLinks) {
    if (link.hash === window.location.hash) link.setAttribute('aria-current', 'location');
    else link.removeAttribute('aria-current');
  }
}
markSelectedSection();
window.addEventListener('hashchange', markSelectedSection);
