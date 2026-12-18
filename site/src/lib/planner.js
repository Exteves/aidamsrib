import { node, anchor, field, submit, dateLabel } from './workbench.js';
import { treeUrl } from './routes.js';

export const money = (cents) => (cents / 100).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
export const taskLink = (slug, row) => anchor(row.pergunta, treeUrl(slug, 'research/#' + encodeURIComponent(row.id)));
export const sourceLink = (slug, id, label = id) => anchor(label, treeUrl(slug, 'sources/' + encodeURIComponent(id) + '/'));
export function choices(form, label, options, selected = []) {
  const box = node('fieldset', node('legend', label));
  box.className = 'check-list';
  const inputs = options.map(([id, name]) => [id, field(box, name, 'checkbox', selected.includes(id), true)]);
  if (!inputs.length) box.append(node('small', 'Nenhum item disponível.'));
  form.append(box);
  return () => inputs.filter(([, input]) => input.checked).map(([id]) => id);
}
// The order of the queue comes from these criteria (scripts/planejamento.py and scripts/research_hub.py).
// Each entry names what earns the points and the range it can add, so a total can be read back into reasons.
export const SCORE_CRITERIA = [
  ['linha_direta', 'Linha direta', 'Alguém da pergunta está na ascendência aceita da raiz.', '+100'],
  ['prioridade', 'Prioridade da tarefa', 'Alta, média ou baixa, definida na tarefa.', '+10 a +30'],
  ['ganho_esperado', 'Ganho esperado', 'Quanto a busca pode esclarecer, segundo o plano.', '0 a +20'],
  ['filiação incompleta', 'Filiação incompleta', 'Falta pai ou mãe de uma pessoa da pergunta.', '+15'],
  ['perguntas em comum', 'Perguntas em comum', 'O mesmo documento responde a outras perguntas.', 'até +24'],
  ['original no acervo', 'Original no acervo', 'O registro completo já está catalogado.', '+12'],
  ['cobertura', 'Cobertura do acervo', 'O acervo cobre o lugar e o período, ou não.', '−20 a +10'],
  ['divergência', 'Divergência', 'Há conflito registrado para uma pessoa da pergunta.', '+8'],
  ['pista de DNA', 'Pista de DNA', 'A pergunta parte de uma correspondência genética.', '+8'],
  ['planejamento_delimitado', 'Plano delimitado', 'Objetivo, documento e critérios já definidos.', '+5'],
  ['acesso disponível', 'Acesso disponível', 'O acervo pode ser consultado agora.', '+5'],
  ['custo estimado', 'Custo estimado', 'Gratuito soma; pedidos pagos descontam.', '−12 a +3'],
  ['buscas anteriores', 'Buscas anteriores', 'Cada busca já feita desconta 2 pontos.', 'até −10']
];
const criteria = new Map(SCORE_CRITERIA.map(([key, label, hint]) => [key, { label, hint }]));
export const scoreLabel = (key) => criteria.get(key)?.label ?? key.replaceAll('_', ' ');
const signed = (n) => (n > 0 ? '+' : n < 0 ? '−' : '') + Math.abs(n);
// The strongest criteria of a row, with their values, for the folded line of the queue.
export function scoreReasons(row, limit = 4) {
  const parts = Object.entries(row.motivos).sort((a, b) => b[1] - a[1]);
  const shown = parts.slice(0, limit).map(([key, n]) => {
    const part = node('span', scoreLabel(key) + ' ' + signed(n));
    if (n < 0) part.dataset.negative = '';
    return part;
  });
  const rest = parts.length - limit;
  return rest > 0 ? [...shown, node('span', 'mais ' + rest + ' critério' + (rest > 1 ? 's' : ''))] : shown;
}
export function scoreBreakdown(row) {
  const entries = Object.entries(row.motivos).sort((a, b) => b[1] - a[1]);
  const top = Math.max(1, ...entries.map(([, n]) => Math.abs(n)));
  const list = node('ul', ...entries.map(([key, n]) => {
    const bar = node('span');
    bar.className = 'score-bar';
    bar.style.setProperty('--share', (Math.abs(n) / top).toFixed(3));
    const item = node('li', node('span', scoreLabel(key), criteria.has(key) ? node('small', criteria.get(key).hint) : null), bar, node('strong', signed(n)));
    if (n < 0) item.dataset.negative = '';
    return item;
  }));
  const box = node('div', node('p', node('strong', row.pontos + ' pontos'), ' = soma dos critérios abaixo'), list);
  box.className = 'score-breakdown';
  return box;
}
export function planDetails(data, slug, row, { foldScore = true } = {}) {
  const box = node('div');
  box.className = 'plan-detail';
  const tasks = new Map(data.fila.map((r) => [r.id, r]));
  const names = new Map(data.pessoas.map((p) => [p.id, p.nome]));
  for (const d of row.documentos) {
    const label = node('small', 'Documento alvo');
    label.className = 'plan-label';
    const details = node('div', label, node('strong', d.documento, d.titulares?.length ? ' · ' + d.titulares.map((id) => names.get(id)).join(', ') : ''),
      d.custo != null && node('span', ' · Estimativa de ' + money(d.custo)));
    if (d.locais.length) details.append(node('p', 'Registro no acervo ', ...d.locais.flatMap((id) => [sourceLink(slug, id), ' '])));
    const others = d.perguntas.filter((id) => id !== row.id && tasks.has(id));
    if (others.length) details.append(node('details', node('summary', 'Outras perguntas atendidas · ' + others.length),
      ...others.map((id) => node('p', taskLink(slug, tasks.get(id))))));
    for (const id of d.acervos || []) {
      const ref = data.acervos.find((a) => a.id === id);
      if (ref) details.append(node('p', anchor(ref.instituicao, treeUrl(slug, 'investigation/#catalog-' + id)),
        ' · ', ref.lugar, ' · ', ref.inicio, '–', ref.fim, ' · ', ref.acesso));
    }
    box.append(details);
  }
  const score = scoreBreakdown(row);
  box.append(foldScore ? node('details', node('summary', 'Por que ' + row.pontos + ' pontos'), score) : score);
  if (row.rever_em) box.append(node('p', 'Rever em ', dateLabel(row.rever_em)));
  return box;
}
export function objectives(out, data, slug) {
  const block = node('details', node('summary', 'Planejar um documento para várias perguntas'));
  block.id = 'opportunities-plan';
  block.append(node('p', 'Associe apenas perguntas que o mesmo registro pode esclarecer. A estimativa é por documento. Deixe o preço em branco se for desconhecido.'));
  function editor(d = {}) {
    const form = node('form');
    const key = field(form, 'Código do plano', 'text', d.id);
    key.placeholder = 'casamento-1890';
    key.readOnly = Boolean(d.id);
    const name = field(form, 'Documento, titular e período', 'text', d.documento);
    const cost = field(form, 'Estimativa em reais', 'number', d.custo == null ? '' : d.custo / 100, true);
    cost.min = '0';
    cost.step = '0.01';
    const options = [...data.tarefas, ...data.encerradas.filter((r) => d.tarefas?.includes(r.id))];
    const tasks = choices(form, 'Perguntas relacionadas', options.map((r) => [r.id, r.pergunta]), d.tarefas);
    const archives = choices(form, 'Acervos a conferir', data.acervos.map((r) => [r.id, r.instituicao + ' · ' + r.registro + ' · ' + r.lugar]), d.acervos);
    submit(form, slug, () => ({ tipo: 'objetivo', id: key.value, base: d.base, documento: name.value,
      tarefas: tasks(), acervos: archives(), custo: cost.value === '' ? null : Math.round(cost.valueAsNumber * 100) }));
    return node('details', node('summary', d.documento || 'Novo plano de busca'), form);
  }
  block.append(editor(), ...data.objetivos.map(editor));
  out.append(block);
}
export async function loadResearch(slug) {
  const response = await fetch('/api/research/' + slug, { headers: { 'X-Aidams-Research': '1' }, cache: 'no-store' });
  if (!response.ok) throw new Error('Não foi possível consultar o planejamento local.');
  return response.json();
}
export function onResearchChange(slug, refresh) {
  if (!('BroadcastChannel' in window)) return;
  const channel = new BroadcastChannel('research-' + slug);
  channel.onmessage = refresh;
  window.addEventListener('pageshow', (e) => { if (e.persisted) refresh(); });
}
export async function previewTasks(root) {
  const slug = root.dataset.tree;
  try {
    const data = await loadResearch(slug);
    root.replaceChildren(...data.fila.slice(0, 3).map((r) => node('article', node('h3', taskLink(slug, r)), node('p', r.passo))));
    if (!data.fila.length) root.append(node('p', data.espera.length ? 'As tarefas abertas estão em espera.' : 'Nenhuma tarefa aberta.'));
  } catch { root.textContent = 'Fila indisponível. Consulte Próximas ações no servidor local.'; }
}

export function plannerSummary(data, slug) {
  const out = node('div');
  if (data.recomendacao) {
    const { tarefa, documento } = data.recomendacao;
    const names = documento.titulares?.map((id) => data.pessoas.find((p) => p.id === id)?.nome || id);
    out.append(node('p', node('strong', 'Documento para ' + documento.perguntas.length + ' perguntas · '),
      anchor([documento.documento, ...(names || [])].join(' · '), treeUrl(slug, 'investigation/#opportunities-' + tarefa)),
      documento.locais.length ? ' · já catalogado' : documento.custo == null ? ' · custo a verificar' : ' · ' + money(documento.custo)));
  }
  if (data.roteiro.length) out.append(reviewPlan(data, slug));
  return out;
}
function reviewPlan(data, slug) {
  const box = node('details', node('summary', 'Planejar a revisão de fontes visuais'));
  box.append(node('p', 'A cada passo, priorizamos a fonte que acrescenta mais afirmações ainda sem cobertura. Ter todas as fontes no roteiro não conclui a revisão.'));
  for (const step of data.roteiro) box.append(node('p', anchor(data.catalogo.find((s) => s.id === step.fonte)?.titulo,
    treeUrl(slug, 'investigation/#review-' + step.fonte)), ' · +', step.novas, ' · ', step.total, ' de ', data.revisoes.length,
    ' abrangidas · ', step.integrais, ' com todas as fontes no roteiro'));
  return box;
}
