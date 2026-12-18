import { reader } from './document-reader.js';
import { catalog, leads, projects, matrix } from './research-assistant.js';
import { plannerSummary, planDetails, objectives, loadResearch, onResearchChange, taskLink, SCORE_CRITERIA, scoreLabel } from './planner.js';
import { books, families, protocols, decision } from './workbench.js';
import { reviews } from './review-desk.js';
import { historicalMap } from './historical-map.js';
import { familyForm } from './family-review.js';
import { treeUrl } from './routes.js';

function el(tag, ...children) {
  const node = document.createElement(tag);
  node.append(...children.filter((child) => child != null));
  return node;
}
function link(label, href) {
  const a = el('a', label);
  a.href = href;
  return a;
}
function table(headers, rows) {
  const grid = el('table', el('thead', el('tr', ...headers.map((h) => el('th', h)))),
    el('tbody', ...rows.map((row) => el('tr', ...row.map((cell, i) => el(i ? 'td' : 'th', cell ?? '—'))))));
  const box = el('div', grid);
  box.className = 'ledger';
  box.tabIndex = 0;
  return box;
}
const clean = (s) => s?.replaceAll('_', ' ') ?? 'sem registro';
const date = (s) => s?.split('-').reverse().join('/') ?? 'sem data';
const cm = (n) => n == null ? '—' : n.toLocaleString('pt-BR') + ' cM';
function filter(out, items, label, render) {
  const input = el('input');
  input.type = 'search';
  input.placeholder = label;
  input.setAttribute('aria-label', label);
  const box = el('div');
  const fold = (s) => s.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
  const apply = () => {
    const found = items.filter((item) => fold(item.nome).includes(fold(input.value.trim())));
    box.replaceChildren(found.length ? render(found) : el('p', 'Nenhum resultado para esta busca.'));
  };
  input.addEventListener('input', apply);
  out.append(input, box);
  apply();
}

function renderers(data, slug) {
  const { pessoas, testes, contatos, revisao, lugares } = data;
  const names = new Map(pessoas.map((p) => [p.id, p.nome]));
  const url = (path) => treeUrl(slug, path);
  const profile = (id) => link(names.get(id), url('people/' + encodeURIComponent(id) + '/'));
  const source = (id, title = id) => link(title, url('sources/' + encodeURIComponent(id) + '/'));
  const refs = (ids) => el('small', ...ids.flatMap((id) => [' ', source(id)]));
  function opportunities(out) {
    const { ultima, proxima, vencida, mudancas } = revisao;
    out.append(el('p', ultima ? 'Última revisão em ' + date(ultima) + '. ' : 'Sem revisão concluída. ',
      proxima ? (vencida ? 'Revisão pendente desde ' : 'Próxima revisão em ') + date(proxima) + '.' : 'Para repetir a pesquisa, informe ao agente o intervalo em dias.'));
    if (Object.keys(mudancas).length) out.append(el('h3', 'Novos registros ou alterações locais'),
      ...Object.entries(mudancas).map(([k, v]) => el('p', k, ' · ', Array.isArray(v) ? v.join(', ') : v)));
    out.append(el('p', 'A fila segue a pontuação: quanto mais pontos, mais a busca pode avançar a árvore agora. A pontuação não estima parentesco. ', link('Abrir próximas ações', url('research/'))));
    const legend = el('details', el('summary', 'Como a pontuação é formada'),
      el('p', 'Cada pergunta soma os critérios que se aplicam a ela. Abra uma pergunta para ver a sua composição.'),
      table(['Critério', 'Quando conta', 'Pontos'], SCORE_CRITERIA.map(([, label, hint, range]) => [label, hint, range])));
    legend.className = 'score-legend';
    out.append(legend);
    objectives(out, data, slug);
    out.append(plannerSummary(data, slug));
    for (const [title, rows, note] of [['Investigar agora', data.fila, 'Perguntas prontas para busca, da maior para a menor pontuação.'], ['Em espera', data.espera, 'Aguardam resposta, data de revisão ou outra condição antes de nova busca.']]) {
      out.append(el('h3', title, el('small', String(rows.length))), el('p', note));
      const queue = el('ol');
      queue.className = 'opportunity-queue';
      rows.forEach((r, index) => {
        const parts = Object.entries(r.motivos).sort((a, b) => b[1] - a[1]);
        const shown = parts.slice(0, 4).map(([key, n]) => {
          const part = el('span', scoreLabel(key) + ' ' + (n > 0 ? '+' : '−') + Math.abs(n));
          if (n < 0) part.dataset.negative = '';
          return part;
        });
        const reasons = parts.length > 4 ? [...shown, el('span', 'mais ' + (parts.length - 4) + ' critério' + (parts.length > 5 ? 's' : ''))] : shown;
        const score = el('span', el('strong', String(r.pontos)), el('small', 'pontos'));
        score.className = 'opportunity-score';
        const rank = el('span', String(index + 1));
        rank.className = 'opportunity-rank';
        rank.setAttribute('aria-hidden', 'true');
        const heading = el('span', el('strong', r.pergunta), reasons.length ? el('small', ...reasons) : null);
        heading.className = 'opportunity-title';
        const fact = (label, ...value) => value.some(Boolean) ? el('div', el('dt', label), el('dd', ...value)) : null;
        const body = el('dl', fact('Onde procurar', r.acervo), fact(r.espera ? 'Em espera' : 'Próximo passo', r.espera || r.passo),
          fact('Último resultado', r.anterior));
        body.className = 'opportunity-facts';
        const detail = el('details', el('summary', rank, heading, score), body, planDetails(data, slug, r, { foldScore: false }),
          taskLink(slug, { ...r, pergunta: 'Ver ficha em Próximas ações' }));
        detail.id = 'opportunities-' + r.id;
        detail.className = 'opportunity';
        detail.open = rows === data.fila && index === 0;
        queue.append(el('li', detail));
      });
      out.append(rows.length ? queue : el('p', 'Nenhuma pergunta nesta fila.'));
    }
    if (Object.values(data.omitidos).some(Boolean)) out.append(el('p', 'Exibição limitada às primeiras 100 tarefas de cada fila.'));
  }
  const active = (item) => !item.decisao || item.reaberta || item.decisao.estado === 'inconclusivo';
  function past(out, items) {
    const closed = [...new Map(items.filter((i) => !active(i)).map((i) => [i.chave, i])).values()];
    if (closed.length) out.append(el('details', el('summary', 'Decisões preservadas · ' + closed.length),
      ...closed.map((item) => el('article', item.par ? item.par.map((id) => names.get(id)).join(' e ') : item.candidato, decision(data, slug, item)))));
  }
  function cases(out) {
    past(out, data.alternativas);
    const archived = Object.entries(data.decisoes).filter(([key]) => !data.alternativas.some((a) => a.chave === key));
    if (archived.length) out.append(el('details', el('summary', 'Decisões sem hipótese ativa'),
      ...archived.map(([, history]) => el('article', el('h3', history.at(-1).assunto),
        ...history.map((d) => el('p', date(d.data), ' · ', d.pessoas.map((id) => names.get(id) || id).join(' e '), ' · ', clean(d.estado), ' · ', d.motivo))))));
    out.append(el('p', 'Compare explicações antes de propor mudanças. Nenhuma destas pistas cria um vínculo na árvore.'));
    if (!data.alternativas.length) out.append(el('p', 'Nenhuma hipótese em análise.'));
    const board = el('div');
    board.className = 'case-board';
    out.append(board);
    for (const row of data.alternativas.filter(active)) {
      board.append(el('article', el('h3', profile(row.pessoa), row.outra && ' e ', row.outra && profile(row.outra)),
        el('small', row.pergunta), el('h4', row.candidato),
        row.sinais?.length ? el('p', row.sinais.join(' · ')) : null,
        el('p', 'A favor ', row.favor.length ? refs(row.favor) : '· sem fontes classificadas'),
        el('p', 'Contra ', row.contra.length ? refs(row.contra) : '· sem fontes classificadas'),
        row.fontes?.length ? el('p', 'Para conferir ', refs(row.fontes)) : null,
        el('p', row.teste || 'Definir a próxima verificação.'), decision(data, slug, row)));
    }
  }
  function identities(out) {
    past(out, data.pares);
    out.append(el('p', 'Possíveis duplicatas para revisão. Grafias e vínculos em comum também podem ocorrer entre pessoas distintas.'));
    if (!data.pares.length) out.append(el('p', 'Nenhum par encontrado pelos critérios atuais.'));
    for (const pair of data.pares.filter(active)) out.append(el('article', el('h3', profile(pair.par[0]), ' e ', profile(pair.par[1])),
      el('p', pair.favor.join(' · ')), el('p', pair.contra.join(' · ') || 'Sem divergências detectadas nos campos comparados.'), refs(pair.fontes), decision(data, slug, pair)));
  }
  function collateral(out) {
    out.append(el('p', 'Vínculos documentados ou relatados, incluindo filiações não biológicas. Confira a natureza de cada vínculo no perfil. Investigue habilitações e inventários dos familiares para esclarecer a filiação.'));
    const links = (ids) => ids.length ? el('span', ...ids.flatMap((id) => [profile(id), ' '])) : '—';
    filter(out, data.colaterais.map((r) => ({ ...r, nome: names.get(r.id) })), 'Procurar pessoa', (rows) =>
      table(['Pessoa', 'Irmãos e meios-irmãos', 'Tios', 'Primos'], rows.map((r) => [profile(r.id), links(r.irmaos), links(r.tios), links(r.primos)])));
  }
  function archives(out) {
    out.append(el('p', 'Prepare consultas para os acervos. Confira a circulação do jornal e o período coberto pelo arquivo antes de pesquisar.'));
    const person = el('select', ...pessoas.map((p) => {
      const option = el('option', p.nome);
      option.value = p.id;
      return option;
    }));
    const alias = el('input');
    const place = el('input');
    const period = el('input');
    const results = el('div');
    const update = () => {
      const queries = [...new Set([names.get(person.value), alias.value.trim()].filter(Boolean))];
      const rows = queries.flatMap((name) => ['falecimento', 'proclamas', 'lista de passageiros', 'naturalização'].map((term, i) =>
        [i < 2 ? 'Hemeroteca' : i === 2 ? 'Arquivo portuário' : 'Arquivo Nacional', ['"' + name + '"', term, place.value, period.value].filter(Boolean).join(' ')]));
      results.replaceChildren(table(['Acervo', 'Consulta sugerida'], rows));
    };
    for (const [label, input] of [['Pessoa', person], ['Outro nome ou grafia', alias], ['Local ou porto', place], ['Período', period]]) {
      out.append(el('label', label, input));
      input.oninput = update;
    }
    out.append(results, el('p', 'Registre edição, página e coluna ou navio, data e porto. Confira a imagem original antes de associar a pessoa.'));
    update();
  }
  function dna(out) {
    if (!testes.length) return out.append(el('p', 'Nenhum teste cadastrado. Informe ao agente quem fez o exame, o laboratório e qual ramo investigar.'));
    out.append(el('p', 'Grupos reúnem pistas conectadas no mesmo teste. O ramo é uma hipótese. Os contatos aparecem pelo código da pista.'));
    for (const cross of data.intersecoes) {
      out.append(el('h3', 'Possível ancestral comum · ', cross.ancestral),
        ...Object.entries(cross.ramos).map(([key, row]) => el('p', key, ' → ', row.passos.join(' → '), refs(row.fontes))));
    }
    for (const t of testes) {
      out.append(el('h3', profile(t.pessoa), ' · ', t.laboratorio), el('p', t.id, ' · ', t.ramo, t.duplicado_de && ' · Repetição de ' + t.duplicado_de));
      if (!t.pistas.length) { out.append(el('p', 'Nenhuma correspondência registrada.')); continue; }
      matrix(out, data.grupos.find((kit) => kit.teste === t.id), table, profile);
      const groups = new Map();
      for (const m of t.pistas) {
        if (!m.grupo) continue;
        if (!groups.has(m.grupo)) groups.set(m.grupo, []);
        groups.get(m.grupo).push(m);
      }
      for (const [id, matches] of groups) {
        const block = el('article', el('h4', 'Grupo ' + id));
        for (const m of matches) {
          const meter = el('meter');
          meter.max = Math.max(1, ...matches.map((row) => row.cm || 0));
          meter.value = m.cm || 0;
          meter.setAttribute('aria-label', 'DNA compartilhado de ' + m.id);
          block.append(el('p', m.id, ' ', meter, ' ', cm(m.cm), m.compartilhadas.length ? ' ↔ ' + m.compartilhadas.join(', ') : ''));
        }
        out.append(block);
      }
      out.append(table(['Pista', 'DNA compartilhado', 'Maior segmento', 'Grupo', 'Ramo possível', 'Graus compatíveis', 'Contato'],
        t.pistas.map((m) => {
          const contact = contatos.find((c) => c.id === m.tarefa);
          return [el('span', m.id, el('small', m.portal + ' · ' + date(m.data)), m.duplicada_de && 'Repetição de ' + m.duplicada_de),
            el('span', cm(m.cm), m.revisao_anterior ? el('small', 'Revisão anterior') : null), cm(m.segmento),
            m.grupo && el('span', m.grupo, el('small', m.compartilhadas.join(', '))), m.ramo,
            m.graus?.length ? el('span', ...m.graus.map((r) => el('small', r.grau, ' ', source(r.fonte)))) : 'Sem faixa aplicável',
            contact && link(clean(contact.historico.at(-1).estado), '#contacts-' + m.tarefa)];
        })));
    }
  }
  function contacts(out) {
    protocols(out, data, slug);
    out.append(el('p', 'O envio informado não confirma entrega. Consulte o histórico antes de repetir um pedido.'));
    if (!contatos.length) out.append(el('p', 'Não há correspondência registrada nesta árvore.'));
    for (const c of contatos) {
      const detail = el('details', el('summary', c.assunto, el('small', clean(c.historico.at(-1).estado))),
        ...c.historico.map((entry) => el('p', date(entry.data), ' · ', clean(entry.estado), entry.origem === 'relato' ? ' · Informado pelo usuário' : entry.origem && ' · Conforme a tarefa',
          entry.fonte && source(entry.fonte), entry.rever_em && ' · Rever em ' + date(entry.rever_em))));
      detail.id = 'contacts-' + c.id;
      out.append(detail);
    }
  }
  function coverage(out) {
    out.append(el('p', 'Uma lacuna indica ausência de informação neste recorte. A existência de uma fonte não confirma a identidade.'));
    filter(out, pessoas, 'Procurar pessoa', (rows) => table(['Pessoa', ...Object.keys(rows[0].cobertura)],
      rows.map((p) => [profile(p.id), ...Object.values(p.cobertura).map((level) => {
        const cell = el('span', level);
        cell.dataset.level = level;
        return cell;
      })])));
  }
  function records(out) {
    out.append(el('p', 'Sugestões a conferir por época, país e jurisdição. Verifique se o documento já está no acervo antes de pedir uma cópia.'));
    filter(out, pessoas, 'Procurar pessoa', (rows) => el('div', ...rows.map((p) =>
      el('details', el('summary', p.nome, el('small', p.documentos.length + ' sugestões')),
        profile(p.id), p.documentos.length ? table(['Documento', 'Onde procurar', 'Objetivo'], p.documentos) : el('p', 'Sem novas sugestões.')))));
  }
  function places(out) {
    out.append(el('p', 'Compare pessoas por local e década. Grafias iguais podem indicar lugares distintos. ', link('Ver percursos no mapa', url('timeline/'))));
    const buckets = new Map();
    for (const place of lugares) {
      for (const event of place.ocorrencias) {
        const year = event.data?.match(/^(\d{3})\d(?:-|$)/);
        const key = place.nome_original + ' · ' + (year ? 'década de ' + year[1] + '0' : 'período incerto');
        if (!buckets.has(key)) buckets.set(key, []);
        buckets.get(key).push({ event, place });
      }
    }
    if (!buckets.size) return out.append(el('p', 'Ainda não há eventos com local registrado.'));
    const options = Array.from(buckets, ([nome, rows]) => ({ nome, rows })).sort((a, b) => a.nome.localeCompare(b.nome, 'pt'));
    filter(out, options, 'Procurar lugar ou década', (items) => el('div', ...items.map(({ nome, rows }) =>
      el('details', el('summary', nome, el('small', new Set(rows.map((r) => r.event.pessoa)).size + ' pessoa(s)')),
        ...rows.map(({ event: e, place: p }) => el('article', profile(e.pessoa), ' · ', clean(e.tipo), ' · ', date(e.data), refs(e.fontes),
          el('small', clean(p.identidade), p.variantes?.length ? ' · ' + p.variantes.join(', ') : ''),
          ...p.jurisdicoes.map((j) => el('p', j.nome, ' · ', j.periodo.literal || [j.periodo.inicio, j.periodo.fim].join(' – '), refs(j.fontes)))))))));
  }
  function book(out) {
    const button = el('button', 'Imprimir ou salvar em PDF');
    button.type = 'button';
    button.addEventListener('click', () => window.print());
    out.append(el('div', button, el('p', 'Livro privado, organizado a partir da raiz. Confira os relatos e as fontes antes de compartilhar.')));
    let last;
    for (const p of [...pessoas].sort((a, b) => (a.geracao ?? Infinity) - (b.geracao ?? Infinity))) {
      if (p.geracao !== last) {
        out.append(el('h3', p.geracao === null ? 'Outros familiares e pessoas da árvore' : p.geracao === 0 ? 'Pessoa de partida' : 'Geração ' + p.geracao));
        last = p.geracao;
      }
      const page = el('article', el('h4', profile(p.id)));
      page.id = 'book-' + p.id;
      for (const f of p.fontes.filter((f) => f.foto)) {
        const img = el('img');
        img.alt = f.titulo;
        img.src = url('documents/' + encodeURIComponent(f.id));
        page.append(img);
      }
      for (const f of p.fatos) page.append(el('p', el('em', clean(f.estado)), ' ', f.texto, refs(f.fontes)));
      if (new Set(p.percurso.map((step) => step.local)).size > 1)
        page.append(el('p', 'Locais dos eventos, sem presumir residência ou migração — ', p.percurso.map((e) => date(e.data) + ' · ' + e.local).join(' → ')));
      if (p.fontes.length) page.append(el('small', ...p.fontes.flatMap((f) => [source(f.id, f.id + ' · ' + f.titulo), ' '])));
      out.append(page);
    }
  }
  return { leads: (out) => leads(out, data, slug), reader: (out) => reader(out, data, slug),
    projects: (out) => projects(out, data, slug), catalog: (out) => catalog(out, data, slug), review: (out) => reviews(out, data, slug), registers: (out) => books(out, data, slug),
    map: (out) => historicalMap(out, data, slug), branches: (out) => families(out, data, slug), cases, collateral, identities, archives, family: (out) => familyForm(out, el), opportunities, dna, contacts, coverage, records, places, book };
}

export async function openResearch(root) {
  const status = root.querySelector('[role=status]');
  const slug = root.dataset.tree;
  try {
    let sections = renderers(await loadResearch(slug), slug);
    const menu = root.querySelector('.mobile-chapter select');
    menu.onchange = () => {
      if (menu.value === 'album') location.assign(treeUrl(slug, 'album/'));
      else location.hash = menu.value;
    };
    const show = () => {
      const id = location.hash.slice(1);
      const key = Object.hasOwn(sections, id.split('-')[0]) ? id.split('-')[0] : 'opportunities';
      menu.value = key;
      const section = root.querySelector('section');
      const title = section.querySelector('h2');
      for (const a of root.querySelectorAll('nav a')) {
        if (a.hash === '#' + key) {
          a.setAttribute('aria-current', 'page');
          title.textContent = a.textContent;
          const list = a.closest('.notebooks');
          if (list && (a.offsetTop < list.scrollTop || a.offsetTop + a.offsetHeight > list.scrollTop + list.clientHeight))
            list.scrollTop = a.offsetTop - list.clientHeight / 3;
        }
        else a.removeAttribute('aria-current');
      }
      const out = section.querySelector('.chapter');
      out.replaceChildren();
      out.dataset.section = key;
      sections[key](out);
      section.hidden = false;
      status.hidden = true;
      const target = document.getElementById(id);
      if (target && out.contains(target)) {
        if (target.tagName === 'DETAILS') target.open = true;
        target.scrollIntoView();
      } else if (id) title.focus({ preventScroll: true });
    };
    show();
    window.addEventListener('hashchange', show);
    onResearchChange(slug, async () => {
      try { sections = renderers(await loadResearch(slug), slug); }
      catch {
        status.hidden = false;
        status.textContent = 'A atualização falhou. Recarregue a central para conferir as alterações.';
        return;
      }
      if (root.querySelector('.chapter').dataset.section === 'opportunities' && !root.querySelector('#opportunities-plan[open]')) show();
      else {
        status.hidden = false;
        status.replaceChildren('Há mudanças na pesquisa. ', link('Recarregar a central', location.pathname + location.hash));
        status.querySelector('a').onclick = (event) => { event.preventDefault(); location.reload(); };
      }
    });
  } catch {
    status.textContent = 'A central precisa do servidor local e do harness. Verifique a conexão e recarregue a página.';
  }
}
