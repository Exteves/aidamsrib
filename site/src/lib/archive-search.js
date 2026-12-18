import { node, button, anchor, request } from './workbench.js';
import { sourceLink } from './planner.js';
import { treeUrl } from './routes.js';

export function archiveSearch(dialog) {
  const slug = dialog.dataset.tree;
  const form = dialog.querySelector('form');
  const input = form.querySelector('input');
  const result = dialog.querySelector('[aria-live]');
  const examples = dialog.querySelector('details');
  document.getElementById('open-search').onclick = () => { dialog.showModal(); input.focus(); };
  dialog.querySelector('[data-close]').onclick = () => dialog.close();
  for (const q of ['Quem nasceu em Minas Gerais antes de 1900?', 'Quais são meus trisavós sem certidão de nascimento?',
    'Quem aparece como testemunha em mais de um casamento?', 'Quais são as divergências com o FamilySearch?']) {
    examples.append(button(q, () => { input.value = q; examples.open = false; form.requestSubmit(); }));
  }
  let version = 0;
  dialog.onclose = () => { version++; form.reset(); result.replaceChildren(); };
  form.onsubmit = async (event) => {
    event.preventDefault();
    const current = ++version;
    result.textContent = 'Consultando esta árvore…';
    try {
      const data = await request(slug, { tipo: 'consulta', pergunta: input.value, pessoa: location.pathname.match(/\/people\/([^/]+)/)?.[1] });
      if (current !== version) return;
      result.replaceChildren(node('p', data.total, ' resultado(s)', data.total > 100 ? ' · primeiros 100' : ''), node('small', data.nota));
      for (const r of data.resultados) {
        const href = r.tarefa ? 'research/#' + r.tarefa : r.pessoa ? 'people/' + r.pessoa + '/' : null;
        const refs = node('div');
        const page = (id, n) => anchor('Página ' + n, treeUrl(slug, 'documents/' + id + '#page=' + n));
        if (r.pagina && r.fontes.length === 1) refs.append(page(r.fontes[0], r.pagina));
        if (r.citacoes.length) refs.append(node('details', node('summary', 'Afirmações relacionadas'), ...r.citacoes.map((c) =>
          node('p', anchor(c.fonte + ' · ' + c.campo, treeUrl(slug, 'sources/' + c.fonte + '/#claim-' + c.id)), ' ', c.pagina && page(c.fonte, c.pagina)))));
        result.append(node('article', node('strong', href ? anchor(r.titulo, treeUrl(slug, href)) : r.titulo),
          node('p', r.detalhe), ...r.fontes.flatMap((id) => [sourceLink(slug, id), ' ']), refs));
      }
    } catch (error) { if (current === version) result.textContent = error.message; }
  };
}
