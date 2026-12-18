import { node, field, request, submit, anchor, button } from './workbench.js';
import { reader } from './document-reader.js';
import { treeUrl } from './routes.js';

export function reviews(out, data, slug) {
  const groups = new Map();
  for (const row of data.revisoes) for (const id of row.fontes) {
    if (!groups.has(id)) groups.set(id, []);
    groups.get(id).push(row);
  }
  const names = new Map(data.pessoas.map((p) => [p.id, p.nome]));
  const catalog = new Map(data.catalogo.map((s) => [s.id, s]));
  out.append(node('p', data.revisoes.length, ' afirmações pendentes. Confira cada trecho individualmente. Uma fonte pode aparecer em várias fichas.'));
  if (Object.keys(data.qualidade).length) {
    const log = node('details', node('summary', 'Avaliações de informantes e correções propostas'));
    for (const [id, entries] of Object.entries(data.qualidade)) {
      const target = data.alvos[id];
      log.append(node('article', node('strong', target ? [names.get(target.id) || target.id, target.campo.replaceAll('/', ' ')].join(' ') : id),
        ...entries.map((c) => node('p', anchor(c.fonte, treeUrl(slug, 'sources/' + c.fonte + '/')), ' · ',
          [c.informante || 'Informante desconhecido', c.conhecimento, c.intervalo, c.nota].filter(Boolean).join(' · ')))));
    }
    out.append(log);
  }
  if (!groups.size) return;
  const source = field(out, 'Revisar por fonte', [...groups].sort((a, b) => b[1].length - a[1].length)
    .map(([id, rows]) => [id, rows.length + ' · ' + (catalog.get(id)?.titulo || id)]));
  const selected = location.hash.slice('#review-'.length);
  if (groups.has(selected)) source.value = selected;
  const viewer = node('div');
  const editor = node('div');
  const layout = node('div', viewer, editor);
  layout.className = 'review-desk';
  out.append(layout);
  function display(id, page, crop) {
    const href = treeUrl(slug, 'documents/' + encodeURIComponent(id)) + (page ? '#page=' + page : '');
    const ext = catalog.get(id)?.ext;
    viewer.replaceChildren(anchor('Ficha da fonte · ' + id, treeUrl(slug, 'sources/' + id + '/')));
    if (ext) viewer.append(' · ', anchor('Abrir original', href));
    if (crop || ['.png', '.jpg', '.jpeg'].includes(ext)) {
      const image = node('img');
      image.alt = crop ? 'Trecho revisado ' + crop : 'Original ' + id;
      image.src = crop ? treeUrl(slug, 'excerpts/' + encodeURIComponent(crop)) : href;
      viewer.append(image);
    } else if (['.pdf', '.md', '.ged', '.txt'].includes(ext)) {
      const frame = node('iframe');
      frame.title = 'Documento ' + id;
      frame.src = href;
      viewer.append(frame);
    } else viewer.append(node('p', 'Prévia indisponível. Consulte o catálogo da fonte.'));
  }
  let generation = 0;
  function refresh() {
    editor.replaceChildren();
    const rows = groups.get(source.value);
    const select = field(editor, 'Afirmação', rows.map((row, index) => [String(index), [
      ...row.pessoas.map((p) => names.get(p)), row.alvo.campo.replaceAll('/', ' '), row.valor].filter(Boolean).join(' · ')]));
    const body = node('div');
    editor.append(body);
    async function open() {
      const seq = ++generation;
      const row = rows[+select.value];
      body.replaceChildren('Abrindo ficha…');
      display(source.value);
      try {
        const info = await request(slug, { tipo: 'ficha', id: row.id });
        if (seq !== generation) return;
        const form = node('form');
        body.replaceChildren(node('h3', row.valor), node('small', row.estado, ' · ', row.alvo.colecao, ' ', row.alvo.id), form);
        const readers = info.citacoes.map((c, i) => {
          const box = node('fieldset', node('legend', c.fonte, ' · ', catalog.get(c.fonte)?.titulo));
          form.append(box);
          const quality = info.qualidade[i]?.fonte === c.fonte ? info.qualidade[i] : {};
          const page = field(box, 'Página física ou imagem', 'number', c.pagina_pdf, true);
          box.append(button('Ver original', () => display(c.fonte, page.value)));
          if (c.fonte === source.value) display(c.fonte, page.value);
          const crops = info.recortes.filter((r) => r.fonte === c.fonte && r.estado === 'revisado');
          if (!crops.length) box.append(node('small', 'Sem recorte revisado para esta relação.'));
          const links = [];
          for (const crop of crops) {
            box.append(button('Ver trecho · ' + (crop.descricao || crop.id), () => display(c.fonte, crop.pagina_pdf, crop.id)));
            const bind = field(box, 'Vincular este recorte à citação', 'checkbox', c.recortes.includes(crop.id), true);
            bind.disabled = bind.checked;
            links.push([crop.id, bind]);
          }
          const locator = field(box, 'Localizador', 'text', c.localizador, true);
          const transcript = field(box, 'Transcrição literal', 'textarea', c.transcricao, true);
          const informant = field(box, 'Quem informou este fato?', 'text', quality.informante, true);
          const knowledge = field(box, 'Conhecimento do informante', [['desconhecido', 'Desconhecido'], ['direto', 'Direto'], ['indireto', 'Indireto']], quality.conhecimento);
          const interval = field(box, 'Tempo entre o fato e a declaração', 'text', quality.intervalo, true);
          const note = field(box, 'Limitações ou correção a propor', 'textarea', quality.nota, true);
          const reviewer = field(box, 'Responsável pela conferência', 'text', '', true);
          if (!['.pdf', '.jpg', '.jpeg', '.png', '.webp', '.tif', '.tiff'].includes(catalog.get(c.fonte)?.ext))
            box.append(node('small', 'Para concluir, é preciso conferir a imagem do documento. É possível salvar a transcrição parcial.'));
          const checked = field(box, 'Conferi visualmente esta citação', 'checkbox', false, true);
          const assist = node('details', node('summary', 'Ler e comparar com a árvore'));
          reader(assist, data, slug, { id: c.fonte, page, value: row.valor, copy: (line, number) => {
            transcript.value = [transcript.value, line].filter(Boolean).join('\n');
            page.value = String(number);
            checked.checked = false;
            transcript.focus();
          } });
          box.append(assist);
          return () => ({ fonte: c.fonte, recortes: [...new Set([...c.recortes, ...links.filter(([, input]) => input.checked).map(([id]) => id)])],
            pagina_pdf: +page.value || null, localizador: locator.value, transcricao: transcript.value,
            informante: informant.value, conhecimento: knowledge.value, intervalo: interval.value, nota: note.value, responsavel: reviewer.value, conferido: checked.checked });
        });
        const done = field(form, 'Concluir após conferir todas as citações', 'checkbox', false, true);
        form.append(node('p', 'A revisão preserva os fatos. Para corrigir um fato, registre a divergência e peça uma proposta ao agente.'));
        submit(form, slug, () => ({ tipo: 'revisao', id: row.id, base: info.base, concluir: done.checked, citacoes: readers.map((read) => read()) }));
      } catch (error) { if (seq === generation) body.textContent = error.message; }
    }
    select.onchange = open;
    open();
  }
  source.onchange = refresh;
  refresh();
}
