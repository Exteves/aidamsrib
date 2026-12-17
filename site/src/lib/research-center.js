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
    out.append(el('p', 'A ordem considera o ganho esperado da busca. A pontuação não estima parentesco. ', link('Abrir próximas ações', url('research/'))));
    for (const [title, rows] of [['Investigar agora', data.fila], ['Em espera', data.espera]]) {
      out.append(el('h3', title + ' · ' + rows.length));
      for (const r of rows) {
        const detail = el('details', el('summary', r.pergunta, el('small', r.pontos + ' pontos')),
          el('p', r.acervo, r.rever_em ? ' · Rever em ' + date(r.rever_em) : ''),
          r.anterior && el('p', 'Último resultado — ', r.anterior), el('p', r.espera || r.passo),
          el('small', Object.entries(r.motivos).map(([k, n]) => clean(k) + ' ' + (n > 0 ? '+' : '') + n).join(' · ')));
        detail.open = rows === data.fila && r === rows[0];
        out.append(detail);
      }
    }
    if (Object.values(data.omitidos).some(Boolean)) out.append(el('p', 'Exibição limitada às primeiras 100 tarefas de cada fila.'));
  }
  function dna(out) {
    if (!testes.length) return out.append(el('p', 'Nenhum teste cadastrado. Informe ao agente quem fez o exame, o laboratório e qual ramo investigar.'));
    out.append(el('p', 'Grupos reúnem pistas conectadas no mesmo teste. O ramo é uma hipótese. Os contatos aparecem pelo código da pista.'));
    for (const t of testes) {
      out.append(el('h3', profile(t.pessoa), ' · ', t.laboratorio), el('p', t.id, ' · ', t.ramo, t.duplicado_de && ' · Repetição de ' + t.duplicado_de));
      if (!t.pistas.length) { out.append(el('p', 'Nenhuma correspondência registrada.')); continue; }
      out.append(table(['Pista', 'DNA compartilhado', 'Maior segmento', 'Grupo', 'Ramo possível', 'Contato'],
        t.pistas.map((m) => {
          const contact = contatos.find((c) => c.id === m.tarefa);
          return [el('span', m.id, el('small', m.portal + ' · ' + date(m.data)), m.duplicada_de && 'Repetição de ' + m.duplicada_de),
            el('span', cm(m.cm), m.revisao_anterior ? el('small', 'Revisão anterior') : null), cm(m.segmento),
            m.grupo && el('span', m.grupo, el('small', m.compartilhadas.join(', '))), m.ramo,
            contact && link(clean(contact.historico.at(-1).estado), '#contacts-' + m.tarefa)];
        })));
    }
  }
  function contacts(out) {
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
  return { opportunities, dna, contacts, coverage, records, places, book };
}

export async function openResearch(root) {
  const status = root.querySelector('[role=status]');
  const slug = root.dataset.tree;
  try {
    const response = await fetch('/api/research/' + slug, { headers: { 'X-Aidams-Research': '1' }, cache: 'no-store' });
    if (!response.ok) throw new Error();
    const sections = renderers(await response.json(), slug);
    const show = () => {
      const id = location.hash.slice(1);
      const key = Object.hasOwn(sections, id.split('-')[0]) ? id.split('-')[0] : 'opportunities';
      const section = root.querySelector('section');
      const title = section.querySelector('h2');
      for (const a of root.querySelectorAll('nav a')) {
        if (a.hash === '#' + key) { a.setAttribute('aria-current', 'page'); title.textContent = a.textContent; }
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
  } catch {
    status.textContent = 'A central precisa do servidor local e do harness. Verifique a conexão e recarregue a página.';
  }
}
