import { node, button, request, dateLabel, anchor } from './workbench.js';
import { treeUrl } from './routes.js';
import { sourceLink } from './planner.js';

const describe = (v) => typeof v === 'object' && v ? Object.entries(v).filter(([, x]) => x != null)
  .map(([k, x]) => k.replaceAll('_', ' ') + ' ' + describe(x)).join(' · ') : v || '';

export async function report(out, id, data, slug, download) {
  out.textContent = 'Reunindo evidências…';
  try {
    const result = await request(slug, { tipo: 'dossie', id });
    const p = result.projeto;
    const names = new Map(data.pessoas.map((x) => [x.id, x.nome]));
    const sheet = node('div', node('h2', p.titulo), node('p', 'Privado · ', dateLabel(data.hoje), ' · ', p.pessoas.map((pid) => names.get(pid)).join(', ')),
      node('h3', p.objetivo), node('p', 'Conclusões de trabalho. As citações relacionadas exigem avaliação individual.'));
    sheet.className = 'proof-sheet';
    const refs = (ids) => ids.flatMap((sid) => [sourceLink(slug, sid), ' ']);
    for (const s of p.sessoes) {
      sheet.append(node('h3', 'Sessão de ', dateLabel(s.data)), node('p', s.resumo), ...refs(s.fontes));
      for (const [key, label] of Object.entries({ hipoteses: 'Hipóteses', favor: 'A favor', contra: 'Contra e tratamento dos conflitos',
        conclusao: 'Conclusão provisória', limites: 'Limitações', pendencias: 'Pendências', proxima: 'Próxima ação' }))
        sheet.append(node('p', node('strong', label + ' · '), s[key] || 'Sem registro'));
    }
    sheet.append(node('h3', 'Buscas e cobertura'));
    for (const t of result.perguntas) {
      sheet.append(node('h4', t.pergunta), node('p', t.acervo, ' · ', t.periodo), ...refs(t.fontes));
      if (!t.buscas.length) sheet.append(node('p', 'Nenhuma busca registrada.'));
      for (const b of t.buscas) sheet.append(node('p', dateLabel(b.data), ' · ', b.acervo, ' · ', b.periodo, ' · ', b.consulta,
        ' · ', describe(b.cobertura), ' · ', b.resultado, ' ', ...refs(b.fontes || [])));
    }
    sheet.append(node('h3', 'Fontes e dependências'));
    for (const f of result.fontes) sheet.append(node('p', sourceLink(slug, f.id, f.id + ' · ' + f.titulo), ' · ', f.procedencia));
    sheet.append(node('p', result.dependencias.limite));
    for (const group of result.dependencias.grupos.filter((g) => g.length > 1)) sheet.append(node('p', 'Grupo relacionado · ', ...refs(group)));
    for (const reason of result.motivos) sheet.append(node('p', reason));
    sheet.append(node('h3', 'Citações relacionadas'));
    if (!result.afirmacoes.length) sheet.append(node('p', 'Nenhuma citação vinculada no recorte.'));
    for (const a of result.afirmacoes) {
      sheet.append(node('h4', names.get(a.alvo.id) || a.alvo.id, ' · ', a.alvo.campo, ' · ', a.valor), node('small', a.estado));
      for (const c of a.citacoes) {
        sheet.append(node('p', sourceLink(slug, c.fonte), ' · ', c.pagina_pdf && 'p. ' + c.pagina_pdf, ' ', describe(c.localizador),
          ' · revisão visual ', c.revisao_visual?.estado || 'pendente'), node('blockquote', c.transcricao || 'Transcrição pendente.'));
        if (!c.recortes?.length) sheet.append(node('small', 'Sem recorte vinculado.'));
        for (const key of c.recortes || []) {
          if (!result.recortes.includes(key)) { sheet.append(node('small', key, ' · revisão do recorte pendente')); continue; }
          const img = node('img');
          img.alt = 'Recorte ' + key + ' · ' + c.fonte;
          img.src = treeUrl(slug, 'excerpts/' + encodeURIComponent(key));
          img.style.maxWidth = '100%';
          sheet.append(node('figure', img, node('figcaption', anchor(img.alt, img.src))));
        }
      }
    }
    sheet.append(node('h3', 'Conflitos na conciliação das pessoas selecionadas'));
    if (!result.conflitos.length) sheet.append(node('p', 'Sem divergência registrada neste recorte.'));
    for (const d of result.conflitos) sheet.append(node('p', names.get(d.pessoa), ' · ', d.campo, ' · ', describe(d.importado), ' · ',
      describe(d.decisao), ' · ', describe(d.situacao), ' · ', d.justificativa));
    out.replaceChildren(sheet, node('p', 'Revise dados de pessoas vivas antes de compartilhar. O HTML inclui o texto, as referências e os recortes revisados disponíveis.'),
      button('Salvar HTML privado', async () => {
        if (!window.confirm('Salvar uma cópia privada com dados da família neste dispositivo?')) return;
        const copy = sheet.cloneNode(true);
        for (const a of copy.querySelectorAll('a')) a.replaceWith(a.textContent);
        for (const image of copy.querySelectorAll('img')) {
          try {
            const response = await fetch(image.src, { cache: 'no-store', mode: 'same-origin' });
            const blob = await response.blob();
            if (!response.ok || !['image/jpeg', 'image/png'].includes(blob.type)) throw new Error();
            const reader = new FileReader();
            image.src = await new Promise((resolve, reject) => {
              reader.onload = () => resolve(reader.result);
              reader.onerror = reject;
              reader.readAsDataURL(blob);
            });
          } catch { image.replaceWith('Imagem indisponível · ' + image.alt); }
        }
        download('proof-report.html', '<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Dossiê privado</title><style>body{max-width:74ch;margin:3em auto;padding:1em;line-height:1.6;overflow-wrap:anywhere}p,blockquote{white-space:pre-line}h3{border-top:1px solid;padding-top:1em}</style>' + copy.outerHTML + '</html>', 'text/html');
      }), button('Imprimir ou salvar PDF', () => {
        const copy = sheet.cloneNode(true);
        copy.className = 'request-print';
        document.body.append(copy);
        try { window.print(); } finally { copy.remove(); }
      }));
  } catch (error) { out.textContent = error.message; }
}
