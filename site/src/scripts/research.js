import { matchesTask } from '../lib/research.js';

const form = document.querySelector('#research-filters');
const rows = [...document.querySelectorAll('[data-research-task]')];
const count = document.querySelector('#research-count');
const empty = document.querySelector('#research-empty');
function filterTasks() {
  const values = new FormData(form);
  const options = { query: values.get('query'), priority: values.get('priority'), status: values.get('status'), ancestorsOnly: values.has('ancestorsOnly') };
  let visible = 0;
  for (const row of rows) {
    const task = { search: row.dataset.search, priority: row.dataset.priority, status: row.dataset.status, active: row.dataset.active === 'true', ancestor: row.dataset.ancestor === 'true' };
    const matches = matchesTask(task, options);
    row.hidden = !matches;
    if (matches) visible++;
  }
  count.textContent = `${visible} ${visible === 1 ? 'tarefa encontrada' : 'tarefas encontradas'} de ${rows.length} registradas.`;
  empty.hidden = visible > 0;
}
if (form) {
  form.hidden = false;
  form.addEventListener('submit', (event) => event.preventDefault());
  form.addEventListener('input', filterTasks);
  form.addEventListener('change', filterTasks);
  form.addEventListener('reset', () => setTimeout(filterTasks, 0));
  function revealTarget() {
    const target = rows.find((row) => `#${row.id}` === location.hash);
    if (!target) return;
    form.reset();
    form.elements.namedItem('status').value = 'todas';
    filterTasks();
    target.scrollIntoView({ block: 'start' });
  }
  filterTasks();
  revealTarget();
  window.addEventListener('hashchange', revealTarget);
}
