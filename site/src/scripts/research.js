import { plannerSummary, loadResearch, onResearchChange, planDetails, scoreReasons } from '../lib/planner.js';
import { node, anchor } from '../lib/workbench.js';
import { treeUrl } from '../lib/routes.js';
import { matchesTask, statusLabels } from '../lib/research.js';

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
    const byQueue = ['agora', 'espera'].includes(options.status);
    const matches = (!byQueue || row.dataset.queue === options.status) && matchesTask(task, byQueue ? { ...options, status: 'ativas' } : options);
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
    target.open = true;
    target.scrollIntoView({ block: 'start' });
  }
  filterTasks();
  revealTarget();
  window.addEventListener('hashchange', revealTarget);
  const note = document.querySelector('#plan-state');
  const slug = note.dataset.tree;
  const byId = new Map(rows.map((row) => [row.id, row]));
  const review = node('div');
  note.after(review);
  const search = new Map(rows.map((row) => [row.id, row.dataset.search]));
  async function refresh() {
    try {
      const data = await loadResearch(slug);
      review.replaceChildren(plannerSummary(data, slug));
      const open = [...data.fila, ...data.espera];
      if (open.some((r) => !byId.has(r.id)) || rows.some((row) => row.dataset.active === 'true' && !open.some((r) => r.id === row.id))) {
        note.textContent = 'A lista de tarefas mudou. Atualize o site para consultar as fichas atuais.';
        note.append(' ', anchor('Abrir a fila atual', treeUrl(slug, 'investigation/#opportunities')));
        return;
      }
      for (const r of open.reverse()) {
        const row = byId.get(r.id);
        row.dataset.queue = r.espera ? 'espera' : 'agora';
        row.dataset.status = r.estado;
        row.dataset.search = [search.get(r.id), r.passo, r.espera, ...r.documentos.map((d) => d.documento)].join(' ');
        row.dataset.priority = r.prioridade;
        row.dataset.ancestor = String(r.direta);
        row.querySelector('.research-state').textContent = (r.espera ? 'Em espera' : 'Investigar agora') + ' · ' + statusLabels[r.estado];
        row.querySelector('.research-next').replaceChildren(node('strong', r.espera ? 'Em espera' : 'Próxima ação'), r.espera || r.passo);
        row.querySelector('.research-plan').replaceChildren(planDetails(data, slug, r, { foldScore: false }));
        const reasons = row.querySelector('.opportunity-reasons');
        reasons.replaceChildren(...scoreReasons(r));
        reasons.hidden = false;
        const score = row.querySelector('.opportunity-score');
        score.querySelector('strong').textContent = r.pontos;
        score.hidden = false;
        row.parentElement.prepend(row);
      }
      data.fila.forEach((r, index) => { byId.get(r.id).querySelector('.opportunity-rank').textContent = index + 1; });
      document.querySelector('#figure-now').textContent = data.fila.length;
      document.querySelector('#figure-wait').textContent = data.espera.length;
      if (!location.hash && data.fila[0]) byId.get(data.fila[0].id).open = true;
      note.replaceChildren('Ordem da fila da central: quanto mais pontos, mais a busca pode avançar a árvore agora. A pontuação não mede parentesco. ', anchor('Como a pontuação é formada', treeUrl(slug, 'investigation/#opportunities')));
      filterTasks();
      if (location.hash) { const t = document.getElementById(location.hash.slice(1)); if (t) { if (t.tagName === 'DETAILS') t.open = true; t.scrollIntoView(); } }
    } catch { note.textContent = 'Planejamento indisponível. A lista salva não indica a prioridade atual.'; }
  }
  refresh();
  onResearchChange(slug, refresh);
}
