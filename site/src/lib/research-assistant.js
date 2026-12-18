import { node, field, button, anchor, request, submit, dateLabel } from './workbench.js';
import { sourceLink, choices, money, taskLink } from './planner.js';
import { treeUrl } from './routes.js';
import { report } from './proof-report.js';

function download(file, content, type) {
  const url = URL.createObjectURL(new Blob([content], { type }));
  const a = anchor('Salvar', url);
  a.download = file;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
}

export function leads(out, data, slug) {
  out.append(node('p', 'Menções, participantes e observações sem decisão. Fontes distintas podem reproduzir o mesmo original. A triagem não cria pessoas nem parentescos.'));
  const form = node('form');
  const search = field(form, 'Nome, categoria ou fonte', 'search', '', true);
  const pending = field(form, 'Somente pendentes e reabertas', 'checkbox', true, true);
  form.append(node('button', 'Filtrar pistas'));
  const list = node('div');
  out.append(form, list);
  let seq = 0;
  async function load(start) {
    const current = ++seq;
    list.textContent = 'Comparando registros…';
    try {
      const result = await request(slug, { tipo: 'pistas', busca: search.value, pendentes: pending.checked, inicio: start });
      if (seq !== current) return;
      list.replaceChildren(node('p', result.total ? (start + 1) + '–' + (start + result.pistas.length) + ' de ' + result.total + ' pistas' : 'Nenhuma pista neste recorte.'));
      list.append(node('small', result.trechos == null ? 'Somente registros estruturados. Peça a verificação do índice para incluir trechos documentais.' : result.trechos + ' trechos pesquisados no índice local. Confira cada leitura no documento.'));
      if (start) list.append(button('Voltar 20', () => load(start - 20)));
      if (start + 20 < result.total) list.append(button('Próximas 20', () => load(start + 20)));
      for (const r of result.pistas) {
        const box = node('details', node('summary', r.titulo, node('small', r.tipo, ' · ', r.fontes.length, ' fonte(s)', r.reaberta ? ' · reaberta' : r.decisao ? ' · ' + r.decisao.estado : '')), node('p', r.pergunta));
        for (const item of r.itens) {
          box.append(node('blockquote', item.trecho), node('small', ...item.fontes.flatMap((id) => [sourceLink(slug, id), ' ']), item.onde));
          for (const id of item.pessoas) box.append(node('p', 'Contexto · ', anchor(data.pessoas.find((p) => p.id === id)?.nome || id, treeUrl(slug, 'people/' + id + '/'))));
        }
        if (r.total > r.itens.length) box.append(node('p', 'Primeiros 12 de ', r.total, ' registros. Fontes ', ...r.fontes.flatMap((id) => [sourceLink(slug, id), ' '])));
        if (r.decisao) box.append(node('p', dateLabel(r.decisao.data), ' · ', r.decisao.estado, ' · ', r.decisao.motivo));
        const review = node('form');
        const status = field(review, 'Triagem', [['inconclusiva', 'Inconclusiva'], ['investigar', 'Investigar'], ['descartada', 'Descartar pista']]);
        const reason = field(review, 'Motivo e próxima verificação', 'textarea');
        submit(review, slug, () => ({ tipo: 'pista', id: r.id, base: r.base, assinatura: r.assinatura, estado: status.value, motivo: reason.value }));
        box.append(review);
        list.append(box);
      }
    } catch (error) { if (seq === current) list.textContent = error.message; }
  }
  form.onsubmit = (event) => { event.preventDefault(); load(0); };
  load(0);
}

const fields = { instituicao: 'Instituição', lugar: 'Lugar e jurisdição histórica', registro: 'Tipo de registro', inicio: 'Primeiro ano', fim: 'Último ano',
  cobertura: 'Cobertura e lacunas conhecidas', indice: 'Indexação', modalidade: 'Consulta online ou presencial', acesso: 'Restrições e custo', referencia: 'Referência pública, livro, cota ou DGS', url: 'URL pública sem parâmetros (opcional)', verificado: 'Data de verificação' };
function editor(parent, slug, a = {}) {
  const form = node('form');
  const id = field(form, 'Código local', 'text', a.id);
  id.readOnly = Boolean(a.base);
  id.placeholder = 'paroquia-centro';
  const inputs = Object.entries(fields).map(([key, title]) => {
    const type = { inicio: 'number', fim: 'number', verificado: 'date', url: 'url' }[key] || 'text';
    const input = field(form, title, type, a[key], key === 'url');
    return [key, input];
  });
  submit(form, slug, () => ({ tipo: 'acervo', base: a.base, id: id.value, ...Object.fromEntries(inputs.map(([key, input]) =>
    [key, input.type === 'number' ? input.valueAsNumber : input.value])) }));
  parent.append(form);
}
export function catalog(out, data, slug) {
  out.append(node('p', 'Registre a cobertura que conferiu. Vincule o acervo a um documento em ', anchor('Oportunidades', '#opportunities-plan'), '.'));
  const add = node('details', node('summary', 'Cadastrar acervo ou importar ficha pública'));
  const file = field(add, 'Preencher com uma ficha JSON', 'file', '', true);
  file.accept = '.json';
  const draft = node('div');
  add.append(draft);
  editor(draft, slug);
  file.onchange = async () => {
    if (!file.files.length) return;
    try {
      if (file.files[0].size > 64000) throw new Error();
      const parsed = JSON.parse(await file.files[0].text());
      if (parsed.formato !== 'acervo-1' || !parsed.instituicao) throw new Error();
      draft.replaceChildren(node('p', 'Confira a procedência e todos os campos antes de simular.'));
      editor(draft, slug, Object.fromEntries(Object.keys(fields).map((k) => [k, parsed[k]])));
    } catch { draft.textContent = 'Selecione uma ficha pública válida de até 64 kB.'; }
  };
  out.append(add);
  const filter = field(out, 'Lugar, instituição ou tipo de registro', 'search', '', true);
  const year = field(out, 'Ano do evento', 'number', '', true);
  const list = node('div');
  out.append(list);
  const fold = (s) => s.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
  function show() {
    list.replaceChildren();
    for (const a of data.acervos) {
      if (year.value && (year.valueAsNumber < a.inicio || year.valueAsNumber > a.fim) ||
        !fold([a.lugar, a.instituicao, a.registro].join(' ')).includes(fold(filter.value.trim()))) continue;
      const box = node('details', node('summary', a.instituicao, ' · ', a.registro, ' · ', a.inicio, '–', a.fim, node('small', a.lugar)),
        node('p', a.cobertura), node('p', a.indice, ' · ', a.modalidade, ' · ', a.acesso),
        node('p', a.url ? anchor(a.referencia, a.url) : a.referencia, ' · conferido em ', dateLabel(a.verificado)));
      box.id = 'catalog-' + a.id;
      const edit = node('details', node('summary', 'Atualizar cobertura'));
      editor(edit, slug, a);
      box.append(button('Salvar ficha pública', () => {
        const record = { formato: 'acervo-1', ...Object.fromEntries(Object.keys(fields).map((k) => [k, a[k]])) };
        if (window.confirm('Confirme que os campos abaixo contêm apenas informações públicas, sem dados da família.\n\n' + Object.values(record).join('\n')))
          download('archive.json', JSON.stringify(record, null, 2), 'application/json');
      }), edit);
      list.append(box);
    }
    if (!list.children.length) list.append(node('p', 'Nenhuma cobertura cadastrada para esta seleção.'));
  }
  filter.oninput = year.oninput = show;
  show();
}

function projectForm(data, slug, project = {}) {
  const form = node('form');
  const id = field(form, 'Código do projeto', 'text', project.id);
  id.placeholder = 'origem-materna';
  id.readOnly = Boolean(project.id);
  const title = field(form, 'Título', 'text', project.titulo);
  const goal = field(form, 'Pergunta central', 'textarea', project.objetivo);
  const people = choices(form, 'Pessoas', data.pessoas.map((p) => [p.id, p.nome]), project.pessoas);
  const tasks = choices(form, 'Perguntas relacionadas', [...data.tarefas, ...data.encerradas].map((r) => [r.id, r.pergunta]), project.tarefas);
  const sources = choices(form, 'Fontes do projeto', data.catalogo.map((s) => [s.id, s.titulo]), project.fontes);
  const notes = { resumo: 'Descobertas desta sessão', hipoteses: 'Hipóteses', favor: 'Evidências a favor', contra: 'Evidências contrárias e resolução dos conflitos',
    conclusao: 'Conclusão provisória', limites: 'Limites da conclusão', pendencias: 'Bloqueios e pedidos pendentes', proxima: 'Próxima ação para retomar' };
  const inputs = Object.entries(notes).map(([key, label]) => [key, field(form, label, 'textarea', '', !['resumo', 'proxima'].includes(key))]);
  submit(form, slug, () => ({ tipo: 'projeto', id: id.value, base: project.base, titulo: title.value, objetivo: goal.value,
    pessoas: people(), tarefas: tasks(), fontes: sources(), ...Object.fromEntries(inputs.map(([k, v]) => [k, v.value])) }));
  return form;
}
export function projects(out, data, slug) {
  out.append(node('p', 'Reúna as fontes e perguntas de uma investigação. Cada sessão preserva as notas anteriores.'),
    node('details', node('summary', 'Iniciar projeto'), projectForm(data, slug)));
  const byId = new Map([...data.tarefas, ...data.encerradas].map((r) => [r.id, r]));
  for (const p of data.projetos) {
    const last = p.sessoes.at(-1);
    const box = node('details', node('summary', p.titulo, node('small', p.sessoes.length, ' sessão(ões) · ', money(p.custo), ' em pedidos')),
      node('h3', p.objetivo), node('p', 'Para retomar · ', last.proxima));
    box.id = 'projects-' + p.id;
    for (const id of [...p.ordem, ...p.espera, ...p.tarefas.filter((id) => !p.ordem.includes(id) && !p.espera.includes(id))]) {
      const task = byId.get(id);
      const order = data.pedidos[id]?.at(-1);
      const history = data.contatos.find((c) => c.id === id)?.historico.at(-1);
      const answer = order?.fonte || history?.fonte;
      box.append(node('p', p.espera.includes(id) ? 'Em espera · ' : p.ordem.includes(id) ? 'Investigar · ' : 'Fora da fila · ',
        task ? taskLink(slug, task) : id, order && ' · ' + order.estado + ' · ' + money(order.centavos), history && ' · ' + history.estado, answer && sourceLink(slug, answer, ' · Abrir resposta')));
    }
    const branches = node('details', node('summary', 'Hipóteses por pessoa'));
    for (const pid of p.pessoas) {
      const items = data.alternativas.filter((a) => a.pessoa === pid);
      branches.append(node('h4', data.pessoas.find((x) => x.id === pid)?.nome || pid));
      if (!items.length) branches.append(node('p', 'Sem alternativas estruturadas.'));
      for (const question of new Set(items.map((a) => a.pergunta))) {
        branches.append(node('details', node('summary', question), ...items.filter((a) => a.pergunta === question).map((a) =>
          node('p', a.candidato, ' · ', a.reaberta ? 'reavaliar' : a.decisao?.estado || 'em estudo', ' · ', a.teste))));
      }
    }
    box.append(branches);
    for (const s of [...p.sessoes].reverse()) box.append(node('article', node('strong', dateLabel(s.data)), node('p', s.resumo),
      ...[s.hipoteses, s.favor, s.contra, s.conclusao, s.limites, s.pendencias, s.proxima].filter(Boolean).map((v) => node('p', v)),
      ...s.fontes.flatMap((id) => [sourceLink(slug, id), ' '])));
    const target = node('div');
    box.append(button('Preparar dossiê de comprovação', () => report(target, p.id, data, slug, download)), target,
      node('details', node('summary', 'Registrar nova sessão'), projectForm(data, slug, p)));
    out.append(box);
  }
}

export function matrix(out, kit, table, profile) {
  if (!kit?.pistas.length) return;
  const box = node('details', node('summary', 'Matriz de correspondências · ', kit.pistas.length),
    node('p', '● indica compartilhamento registrado. Um espaço vazio indica falta de informação. Uma conexão indireta não comprova ancestral comum nem triangulação.'));
  if (kit.comparar.length) box.append(node('p', 'Comparação possível com consentimento · ', ...kit.comparar.flatMap((id) => [profile(id), ' '])));
  const offset = field(box, 'Colunas da matriz', kit.pistas.filter((_, i) => i % 20 === 0).map((m, i) => [String(i * 20), 'A partir de ' + m.id]));
  const body = node('div');
  function show() {
    const cols = kit.pistas.slice(+offset.value, +offset.value + 20);
    body.replaceChildren(table(['Pista', 'Grupo', 'Sinais no grupo', 'Famílias', ...cols.map((m) => m.id)], kit.pistas.map((m) =>
      [m.id, m.grupo, m.sinais.length > 1 ? 'Ramos mistos' : m.sinais.join('') || 'Indefinido',
        m.familias.length ? anchor(m.familias.join(', '), '#branches') : null,
        ...cols.map((other) => other === m ? '—' : m.vizinhas.includes(other.id) ? '●' : '')])));
  }
  offset.onchange = show;
  box.ontoggle = () => { if (box.open) show(); };
  box.append(body);
  out.append(box);
}
