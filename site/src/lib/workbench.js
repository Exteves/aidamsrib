export function node(tag, ...children) {
  const item = document.createElement(tag);
  item.append(...children.filter((child) => child != null && child !== false));
  return item;
}
export function anchor(label, href) {
  const a = node('a', label);
  a.href = href;
  return a;
}
export function button(title, action) {
  const control = node('button', title);
  control.type = 'button';
  control.onclick = action;
  return control;
}
export function field(parent, label, type = 'text', value = '', optional = false) {
  const input = node(Array.isArray(type) ? 'select' : type === 'textarea' ? 'textarea' : 'input');
  if (Array.isArray(type)) {
    for (const [key, name] of type) input.add(new Option(name, key));
  } else if (type !== 'textarea') input.type = type;
  if (type === 'checkbox') input.checked = Boolean(value);
  else if (value != null && value !== '') input.value = value;
  input.required = !optional;
  if (type === 'number') input.min = '1';
  parent.append(type === 'checkbox' ? node('label', input, label) : node('label', label, input));
  return input;
}
export const dateLabel = (date) => date ? date.split('-').reverse().join('/') : 'Sem prazo';
export async function request(slug, dados, confirmacao) {
  const response = await fetch('/api/research/' + slug + '/desk', { method: 'POST', cache: 'no-store',
    headers: { 'X-Aidams-Research': '1', 'Content-Type': 'application/json' }, body: JSON.stringify({ dados, confirmacao }) });
  const result = await response.json();
  if (!response.ok) throw new Error(result.erro || 'Confira a conexão local e os dados da ficha.');
  return result;
}
export function submit(form, slug, read) {
  const status = node('p');
  status.setAttribute('role', 'status');
  const send = node('button', 'Simular alteração');
  form.append(send, status);
  form.onsubmit = async (event) => {
    event.preventDefault();
    send.disabled = true;
    try {
      const plan = read();
      const preview = await request(slug, plan);
      status.textContent = preview.mensagem;
      if (!preview.mudou || !window.confirm(preview.mensagem + '\n\nConfirmar gravação privada com histórico?')) return;
      const result = await request(slug, plan, preview.simulacao);
      if (result.gravado) {
        if ('BroadcastChannel' in window) {
          const channel = new BroadcastChannel('research-' + slug);
          channel.postMessage('refresh');
          channel.close();
        }
        location.reload();
      }
    } catch (error) { status.textContent = error.message; }
    finally { send.disabled = false; }
  };
}
export function decision(data, slug, item) {
  const pair = item.chave.startsWith('par-');
  const box = node('details', node('summary', item.reaberta ? 'Evidências alteradas · reavaliar' : item.decisao ? 'Decisão registrada' : 'Registrar decisão'));
  for (const entry of data.decisoes[item.chave] || []) box.append(node('p', dateLabel(entry.data), ' · ', entry.estado.replaceAll('_', ' '), ' · ', entry.motivo));
  const form = node('form');
  const options = pair ? [['distintas', 'Pessoas distintas'], ['possivel_duplicata', 'Possível duplicata']] : [['descartada', 'Descartada'], ['sustentada', 'Sustentada para revisão']];
  const status = field(form, 'Conclusão', [['inconclusivo', 'Inconclusivo'], ...options]);
  const reason = field(form, 'Justificativa e evidências', 'textarea');
  submit(form, slug, () => ({ tipo: 'decisao', chave: item.chave, estado: status.value, motivo: reason.value }));
  box.append(form);
  return box;
}
export function books(out, data, slug) {
  out.append(node('p', 'Registre intervalos contínuos por imagem digital. Mantenha folhas, termos, nomes e limitações nas notas de cada leitura.'));
  function editor(book = {}) {
    const form = node('form');
    const id = field(form, 'Código da pesquisa no livro', 'text', book.id);
    id.pattern = '[a-z][a-z0-9-]{0,59}';
    id.placeholder = 'batismos-1890';
    const name = field(form, 'Acervo, coleção e livro ou DGS', 'text', book.titulo);
    const goal = field(form, 'Família, local e período', 'text', book.alvo);
    const count = field(form, 'Total de imagens', 'number', book.total);
    if (book.id) for (const input of [id, name, goal, count]) input.readOnly = true;
    const start = field(form, 'Primeira imagem', 'number', book.proxima || book.ilegiveis?.[0] || 1);
    const end = field(form, 'Última imagem', 'number', start.value);
    const status = field(form, 'Leitura', [['legivel', 'Examinada e legível'], ['ilegivel', 'Ilegível · voltar a examinar']]);
    const note = field(form, 'Folhas, termos, famílias e resultado', 'textarea');
    submit(form, slug, () => ({ tipo: 'livro', id: id.value, titulo: name.value, alvo: goal.value, total: +count.value,
      inicio: +start.value, fim: +end.value, estado: status.value, nota: note.value }));
    return form;
  }
  for (const book of data.livros) {
    const meter = node('progress');
    meter.max = book.total;
    meter.value = book.examinadas - book.ilegiveis.length;
    meter.setAttribute('aria-label', 'Imagens legíveis');
    out.append(node('article', node('h3', book.titulo), node('p', book.alvo), meter,
      node('p', String(meter.value), ' de ', book.total, ' legíveis · Próxima não examinada — ', book.proxima ?? 'nenhuma'),
      node('p', 'Por examinar — ', book.lacunas.map(([a, b]) => a === b ? a : a + '–' + b).join(', ') || 'nenhuma'),
      node('p', 'Ilegíveis — ', book.ilegiveis.join(', ') || 'nenhuma'),
      node('details', node('summary', 'Histórico de leituras'), ...book.leituras.map((r) => node('p', dateLabel(r.data), ' · ', r.inicio, '–', r.fim, ' · ', r.estado, ' · ', r.nota))),
      node('details', node('summary', 'Retomar leitura'), editor(book))));
  }
  const add = node('details', node('summary', 'Iniciar pesquisa em um livro'), editor());
  add.open = !data.livros.length;
  out.append(add);
}
function familyEditor(data, slug, family = {}) {
  const form = node('form');
  const id = field(form, 'Código da família independente', 'text', family.id);
  id.placeholder = 'ramo-a';
  id.readOnly = Boolean(family.id);
  const piste = field(form, 'Correspondência associada', [['', 'Sem correspondência'], ...data.testes.flatMap((kit) => kit.pistas.map((m) =>
    [kit.id + ':' + m.id, kit.id + ' · ' + m.id]))], family.teste ? family.teste + ':' + family.pista : '', true);
  const people = node('div');
  form.append(people);
  const rows = [];
  function person(p = {}) {
    const box = node('fieldset', node('legend', 'Pessoa ' + (rows.length + 1)));
    const key = field(box, 'Código da pessoa', 'text', p.id);
    key.readOnly = Boolean(p.id);
    key.placeholder = 'a1';
    const lists = {};
    for (const [k, title] of Object.entries({ pais: 'Códigos dos pais neste ramo', nomes: 'Nomes e grafias autorizadas', locais: 'Lugares', casamentos: 'Casamentos', ancestrais: 'Códigos de ancestrais já conciliados', fontes: 'Códigos das fontes' }))
      lists[k] = field(box, title, 'text', p[k]?.join('; '), k !== 'fontes');
    const locator = field(box, 'Localizador da evidência', 'text', p.localizador);
    people.append(box);
    rows.push(() => ({ id: key.value.trim(), localizador: locator.value,
      ...Object.fromEntries(Object.entries(lists).map(([k, input]) => [k, input.value.split(';').map((s) => s.trim()).filter(Boolean)])) }));
  }
  for (const p of family.pessoas || [{}]) person(p);
  form.append(button('Adicionar pessoa a este ramo', () => person()));
  const permission = field(form, 'Tenho autorização para guardar e comparar estes dados em privado.', 'checkbox');
  submit(form, slug, () => {
    const [teste, pista] = piste.value.split(':');
    return { tipo: 'familia', base: family.base, familia: { id: id.value.trim(), consentimento: permission.checked,
      ...(teste ? { teste, pista } : {}), pessoas: rows.map((read) => read()) } };
  });
  return node('details', node('summary', family.id ? 'Ampliar ou atualizar este ramo' : 'Iniciar família independente'),
    node('p', 'Separe os itens por ponto e vírgula. Use códigos locais e só repita o código de um ancestral entre famílias após conferir a identidade.'), form);
}
export function families(out, data, slug) {
  out.append(node('p', 'Estas árvores privadas ficam separadas da genealogia. Cada família usa códigos próprios. Coincidências orientam a investigação e precisam de confirmação.'));
  out.append(familyEditor(data, slug));
  const labels = { nomes: 'Nomes', locais: 'Lugares', casamentos: 'Casamentos', ancestrais: 'Ancestrais conciliados', fontes: 'Fontes em comum', teste: 'Mesmo teste de referência', compartilhadas: 'Correspondência compartilhada registrada' };
  for (const match of data.coincidencias) {
    out.append(node('article', node('h3', match.familias.join(' × ')), ...Object.keys(labels).filter((k) => match[k]?.length)
      .map((k) => node('p', labels[k], ' · ', match[k].join(', ')))));
  }
  for (const branch of data.familias) {
    const people = new Map(branch.pessoas.map((p) => [p.id, p]));
    const parents = new Set(branch.pessoas.flatMap((p) => p.pais || []));
    const visited = new Set();
    function card(id) {
      const p = people.get(id);
      const row = node('li', node('strong', p.id), ' · ', (p.nomes || []).join(' / '), node('small', (p.locais || []).join(' · '), ' · ', p.fontes.join(', '), ' · ', p.localizador));
      if (visited.has(id)) row.append(' · Também aparece em outro ramo');
      else {
        visited.add(id);
        if (p.pais?.length) row.append(node('ul', ...p.pais.map(card)));
      }
      return row;
    }
    out.append(node('article', node('h3', branch.id), branch.teste && node('p', 'Teste ', branch.teste, ' · pista ', branch.pista),
      node('ul', ...branch.pessoas.filter((p) => !parents.has(p.id)).map((p) => card(p.id))), familyEditor(data, slug, branch)));
  }
}
function printLetter(title, name, institution, subject, attachments, protocol) {
  if (!institution || !subject || !name) return alert('Preencha instituição, requerente e pedido antes de imprimir.');
  const letter = node('section', node('h1', title), node('p', 'À instituição ', institution),
    protocol && node('p', 'Protocolo ', protocol), node('p', 'Eu, ', name, title === 'Acompanhamento de solicitação'
      ? ', solicito informações sobre o andamento do pedido abaixo e sobre eventuais pendências.\n' : ', solicito ', subject),
    node('p', 'Anexos — ', attachments || 'Nenhum.'), node('p', 'Local e data ____________________________________'),
    node('p', 'Assinatura ______________________________________'), node('p', name));
  letter.className = 'request-print';
  document.body.append(letter);
  try { window.print(); } finally { letter.remove(); }
}
export function protocols(out, data, slug) {
  const money = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' });
  const total = Object.values(data.pedidos).reduce((sum, rows) => sum + rows.at(-1).centavos, 0);
  out.append(node('h3', 'Custos registrados · ' + money.format(total / 100)));
  const closed = Object.entries(data.pedidos).filter(([id]) => !data.tarefas.some((task) => task.id === id));
  if (closed.length) out.append(node('details', node('summary', 'Pedidos de tarefas encerradas'),
    ...closed.map(([, rows]) => node('article', node('h3', rows.at(-1).assunto || rows.at(-1).protocolo),
      ...rows.map((r) => node('p', dateLabel(r.data), ' · ', r.estado, ' · ', r.protocolo, ' · ', money.format(r.centavos / 100), ' · ', r.exigencias))))));
  if (!data.tarefas.length) return;
  const form = node('form');
  const task = field(form, 'Tarefa relacionada', data.tarefas.map((r) => [r.id, r.pergunta]));
  const body = node('div');
  form.append(body);
  function edit() {
    body.replaceChildren();
    const history = data.pedidos[task.value] || [];
    const current = history.at(-1) || {};
    const contact = data.contatos.find((c) => c.id === task.value)?.historico.at(-1);
    const status = field(body, 'Situação', ['identificado', 'preparado', 'enviado', 'aguardando', 'respondido', 'sem_resposta'].map((s) => [s, s.replaceAll('_', ' ')]), contact?.estado === 'incorporado' ? 'respondido' : contact?.estado);
    const deadline = field(body, 'Rever em', 'date', contact?.rever_em, true);
    const source = field(body, 'Fonte da resposta', [['', 'Ainda sem documento catalogado'], ...data.catalogo.map((s) => [s.id, s.titulo])], contact?.fonte, true);
    const number = field(body, 'Protocolo', 'text', current.protocolo, true);
    const cost = field(body, 'Custo acumulado do pedido em reais', 'number', (current.centavos || 0) / 100);
    cost.step = '0.01';
    cost.min = '0';
    const inputs = {};
    for (const [k, label] of Object.entries({ instituicao: 'Instituição', requerente: 'Requerente', assunto: 'Pedido e identificação do registro', anexos: 'Anexos conferidos', exigencias: 'Resposta, exigências e próxima ação' }))
      inputs[k] = field(body, label, k === 'assunto' || k === 'exigencias' ? 'textarea' : 'text', current[k], true);
    const guidance = node('p');
    guidance.setAttribute('aria-live', 'polite');
    function advise() {
      if (status.value === 'respondido') {
        guidance.textContent = inputs.exigencias.value.trim()
          ? 'Confira as exigências com a resposta original, reúna os anexos e registre o prazo antes de responder.'
          : 'Catalogue a resposta e confira se o documento atende ao pedido antes de encerrar a tarefa.';
      } else if (['enviado', 'aguardando', 'sem_resposta'].includes(status.value)) {
        guidance.textContent = deadline.value ? 'Rever em ' + dateLabel(deadline.value) + '. Confira o histórico antes de cobrar.'
          : 'Defina uma data para lembrar de conferir a resposta.';
      } else guidance.textContent = 'Confira os documentos exigidos e o custo antes de enviar o pedido.';
    }
    status.onchange = deadline.onchange = inputs.exigencias.oninput = advise;
    advise();
    body.append(guidance);
    const print = (title) => printLetter(title, inputs.requerente.value, inputs.instituicao.value, inputs.assunto.value, inputs.anexos.value, number.value);
    body.append(node('p', 'Confira o texto e as exigências da instituição antes de assinar. A impressão permite salvar em PDF.'),
      button('Imprimir requerimento', () => print('Requerimento de certidão')), button('Imprimir lembrete', () => print('Acompanhamento de solicitação')));
    if (history.length) body.append(node('details', node('summary', 'Histórico do protocolo'), ...history.map((row) => node('p', dateLabel(row.data), ' · ', row.estado, ' · ', row.protocolo, ' · ', money.format(row.centavos / 100), ' · ', row.exigencias))));
    return () => ({ tipo: 'pedido', tarefa: task.value, estado: status.value, protocolo: number.value, centavos: Math.round(+cost.value * 100),
      rever_em: deadline.value, fonte: source.value, ...Object.fromEntries(Object.entries(inputs).map(([k, input]) => [k, input.value])) });
  }
  let read = edit();
  task.onchange = () => { read = edit(); };
  submit(form, slug, () => read());
  const panel = node('details', node('summary', 'Gerenciar protocolos, prazos e requerimentos'), form);
  for (const c of data.contatos) {
    const last = c.historico.at(-1);
    if (last.rever_em && last.rever_em <= data.hoje && data.tarefas.some((t) => t.id === c.id))
      out.append(button('Rever hoje · ' + c.assunto, () => { task.value = c.id; read = edit(); panel.open = true; task.focus(); }));
  }
  out.append(panel);
}
