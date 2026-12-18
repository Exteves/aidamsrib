import { anchor, node, dateLabel, request } from './workbench.js';
import { treeUrl } from './routes.js';

export async function health(out, slug, site) {
  const status = node('p', 'Conferindo o acervo e o backup…');
  out.append(status);
  try {
    const result = await request(slug, { tipo: 'manutencao', site });
    const checks = result.verificacoes;
    status.textContent = checks.backup_desatualizado ? 'Há mudanças após o último backup verificado.' :
      checks.backup === 'ok' ? 'Backup com restauração verificada.' : 'Verificação de backup pendente.';
    if (checks.dados_do_site === 'aviso') out.append(node('p', 'Os dados mudaram desde a geração do site. Atualize a página ou gere o site novamente.'));
    if (result.incompleto) out.append(node('p', 'Diagnóstico incompleto. Confira os erros antes de interpretar as contagens.'));
    out.append(node('p', 'Índice ', result.indice, ' · ', result.entrada.duplicado || 0, ' duplicatas na entrada · ', result.sem_associacao.length, ' fontes sem associação detectada'),
      node('details', node('summary', 'Ver avisos e erros'), ...Object.entries(checks).filter(([, level]) => level !== 'ok')
        .map(([name, level]) => node('p', name.replaceAll('_', ' '), ' · ', level))),
      anchor('Conferir entrada', treeUrl(slug, 'inbox/')));
  } catch { status.textContent = 'Não foi possível verificar o acervo. Solicite o diagnóstico ao agente.'; }
}
export async function overview(root) {
  const slug = root.dataset.tree;
  const url = (suffix) => treeUrl(slug, suffix);
  const section = (title, ...children) => node('section', node('h2', title), ...children);
  try {
    const response = await fetch('/api/research/' + slug, { headers: { 'X-Aidams-Research': '1' }, cache: 'no-store' });
    if (!response.ok) throw new Error();
    const data = await response.json();
    const next = data.fila[0];
    const [prompt, label, destination] = next ? [next.pergunta, 'Ver prioridades', 'investigation/#opportunities-' + next.id]
      : data.revisoes.length ? ['Confira os documentos pendentes', 'Revisar fontes', 'investigation/#review']
        : ['Confira a cobertura de cada ramo', 'Examinar lacunas', 'investigation/#coverage'];
    const action = section('Próxima investigação', node('h3', prompt), next && node('p', next.passo), anchor(label, url(destination)));
    action.className = 'priority';
    const due = data.contatos.filter((c) => {
      const deadline = c.historico.at(-1).rever_em;
      return deadline && deadline <= data.hoje && data.tarefas.some((t) => t.id === c.id);
    }).length;
    const counts = node('nav', ...[['review', data.revisoes.length, 'Afirmações a revisar'], ['contacts', data.contatos.filter((c) => ['aguardando', 'enviado'].includes(c.historico.at(-1).estado)).length, 'Respostas aguardadas'],
      ['identities', data.pares.filter((p) => !p.decisao || p.reaberta || p.decisao.estado === 'inconclusivo').length, 'Identidades a conferir'], ['opportunities', data.fila.length, 'Investigações na fila']]
      .map(([key, value, label]) => anchor(node('span', node('strong', String(value)), label), url('investigation/#' + key))));
    const branch = section('Filiação por ramo', node('p', 'Pessoas com pelo menos dois progenitores registrados entre os ascendentes de cada ramo, incluindo a pessoa indicada.'));
    for (const r of data.ramos) {
      const bar = node('progress');
      bar.max = r.total;
      bar.value = r.comPais;
      bar.setAttribute('aria-label', r.nome);
      branch.append(node('p', r.nome, ' · ', r.comPais, ' de ', r.total), bar);
    }
    if (!data.ramos.length) branch.append(node('p', 'Ainda não há ramos identificados para a raiz.'));
    const history = section('Últimas revisões', ...data.historico.map((r) => node('p', node('small', dateLabel(r.data)), ' · ', r.motivo)));
    if (!data.historico.length) history.append(node('p', 'Ainda não há revisões locais.'));
    const changes = section('Desde a última revisão periódica', node('p', 'Próxima revisão · ', dateLabel(data.revisao.proxima)));
    const modified = data.revisao.mudancas;
    if (!Object.keys(modified).length) changes.append(node('p', data.revisao.intervalo ? 'Nenhuma mudança detectada.' : 'Sem acompanhamento periódico ativo.'));
    for (const [key, values] of Object.entries(modified)) {
      if (key === 'pessoas' || key === 'fontes') {
        changes.append(node('strong', key === 'pessoas' ? 'Pessoas novas ou atualizadas' : 'Fontes novas ou atualizadas'));
        if (key === 'fontes') {
          for (const id of values) changes.append(node('p', anchor(data.catalogo.find((f) => f.id === id)?.titulo || id, url('sources/' + id + '/'))));
          continue;
        }
        for (const id of values) changes.append(node('p', anchor(data.pessoas.find((p) => p.id === id)?.nome || id, url('people/' + id + '/'))));
      } else changes.append(node('p', key, ' · ', Array.isArray(values) ? values.length : values));
    }
    if (due) changes.append(anchor('Rever hoje · ' + due + ' contatos', url('investigation/#contacts')));
    const tasks = section('Outras prioridades', ...data.fila.slice(1, 4).map((r) => node('p', anchor(r.pergunta, url('research/#' + r.id)))), anchor('Ver todas as ações', url('research/')));
    const checks = section('Integridade do acervo');
    root.replaceChildren(action, counts, tasks, changes, branch, checks, history);
    await health(checks, slug, root.dataset.snapshot);
  } catch { root.textContent = 'Abra o servidor local do projeto para consultar o andamento da pesquisa. A árvore continua disponível pelo link acima.'; }
}
