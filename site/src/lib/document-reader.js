import { node, field, request, button, anchor } from './workbench.js';
import { sourceLink } from './planner.js';
import { treeUrl } from './routes.js';

const fold = (s) => s.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase().trim();
function show(out, result, slug, data, expected, copy) {
  const lines = result.linhas;
  const names = new Map(data.pessoas.map((p) => [p.id, p.nome]));
  out.replaceChildren(node('p', result.metodo, ' · ', result.tipo?.replaceAll('_', ' '), ' · página ', result.pagina));
  if (result.sugestao) out.append(node('p', 'Indício no cabeçalho · ', result.sugestao));
  if (result.aviso) out.append(node('p', result.aviso));
  const matching = expected && lines.findIndex((l) => fold(l.texto).includes(fold(expected)));
  if (expected) out.append(node('p', 'Na árvore · ', expected, matching >= 0 ? ' · texto semelhante encontrado' : ' · valor literal não localizado. Confira possíveis divergências no original.'));
  let focus = () => {};
  const reference = node('div');
  if (result.imagem) {
    const [width, height] = result.tamanho;
    const zoom = field(out, 'Ampliação', 'range', 125, true);
    zoom.min = '50';
    zoom.max = '350';
    const contrast = field(out, 'Contraste', 'range', 100, true);
    contrast.min = '50';
    contrast.max = '250';
    const img = node('img');
    img.alt = 'Página renderizada para conferência';
    img.src = 'data:image/jpeg;base64,' + result.imagem;
    const rect = node('span');
    const page = node('div', img, rect);
    const viewport = node('div', page);
    viewport.className = 'reading-page';
    out.append(viewport);
    contrast.oninput = () => { img.style.filter = 'contrast(' + contrast.value + '%)'; };
    zoom.oninput = () => { page.style.width = zoom.value + '%'; };
    zoom.oninput();
    focus = ([x, y, right, bottom]) => {
      Object.assign(rect.style, { left: x * 100 / width + '%', top: y * 100 / height + '%',
        width: (right - x) * 100 / width + '%', height: (bottom - y) * 100 / height + '%' });
      const center = () => {
        viewport.scrollTop = rect.offsetTop - viewport.clientHeight / 2;
        viewport.scrollLeft = Math.max(0, rect.offsetLeft - 20);
      };
      img.onload = center;
      center();
    };
    if (!lines.length) rect.hidden = true;
  }
  if (!lines.length) return out.append(node('p', 'Sem linhas reconhecidas. Confira a imagem manualmente.'));
  const picker = field(out, 'Linha para conferir', lines.map((l, i) => [String(i), (i + 1) + ' · ' + l.texto.slice(0, 85)]), String(matching >= 0 ? matching : 0));
  const detail = node('div');
  const prev = button('Anterior', () => select(-1));
  const next = button('Seguinte', () => select(1));
  function select(delta = 0) {
    const i = Math.min(lines.length - 1, Math.max(0, picker.selectedIndex + delta));
    picker.selectedIndex = i;
    prev.disabled = i === 0;
    next.disabled = i === lines.length - 1;
    const line = lines[i];
    detail.replaceChildren(node('p', node('strong', line.campos.join(' · ') || 'Linha ' + (i + 1))), node('blockquote', line.texto));
    for (const id of line.pessoas) detail.append(node('p', 'Nome semelhante · ', anchor(names.get(id), treeUrl(slug, 'people/' + id + '/'))));
    if (line.caixa) {
      focus(line.caixa);
      detail.append(node('small', 'Recorte sugerido na prévia em pixels · ', line.caixa.join(', '), ' · imagem ', result.tamanho.join(' × ')));
    }
    if (copy) detail.append(button('Acrescentar à transcrição provisória', () => copy(line.texto, result.pagina)));
  }
  picker.onchange = () => select();
  out.append(prev, next, button('Fixar linha para comparar', () => {
    const line = lines[picker.selectedIndex];
    reference.replaceChildren(node('p', 'Referência · ', line.texto), button('Remover referência', () => reference.replaceChildren()));
    if (line.caixa) {
      const [x, y, r, b] = line.caixa;
      const canvas = node('canvas');
      canvas.width = r - x;
      canvas.height = b - y;
      const img = out.querySelector('.reading-page img');
      img.decode().then(() => canvas.getContext('2d').drawImage(img, x, y, r - x, b - y, 0, 0, r - x, b - y));
      reference.prepend(canvas);
    }
  }), reference, detail);
  select();
}

export function reader(out, data, slug, target) {
  const options = data.catalogo.filter((s) => s.ext).map((s) => [s.id, s.titulo]);
  if (!options.length) return out.append(node('p', 'Nenhum original local no catálogo.'));
  out.append(node('p', 'Leitura local. O reconhecimento pode errar, sobretudo em manuscritos. Compare com a imagem antes de confirmar uma citação.'));
  const source = target ? null : field(out, 'Original', options);
  const selected = location.hash.slice('#reader-'.length);
  if (source && options.some(([id]) => id === selected)) source.value = selected;
  const page = target?.page || field(out, 'Página ou imagem', 'number', 1);
  const body = node('div');
  const run = button('Ler página', async () => {
    const id = target?.id || source.value;
    const number = Number(page.value || 1);
    run.disabled = true;
    body.textContent = 'Preparando a página localmente…';
    try {
      const result = await request(slug, { tipo: 'leitura', fonte: id, pagina: number });
      if (source && source.value !== id || Number(page.value || 1) !== number) return;
      show(body, result, slug, data, target?.value, target?.copy);
      body.prepend(sourceLink(slug, id, 'Ficha da fonte'));
    } catch (error) { body.textContent = error.message; }
    finally { run.disabled = false; }
  });
  if (source) source.onchange = () => { page.value = '1'; body.replaceChildren(); };
  page.addEventListener('input', () => body.replaceChildren());
  out.append(run, body);
}
