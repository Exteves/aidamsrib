import geography from '../../../geodata/brazil-states.json';
import { node, field, anchor, submit } from './workbench.js';
import { treeUrl } from './routes.js';

const svg = (tag, attrs) => {
  const item = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [k, v] of Object.entries(attrs)) item.setAttribute(k, v);
  return item;
};
function project(lon, lat) { return [(lon + 75) * 12, (6 - lat) * 12]; }
function outline(geometry) {
  const polygons = geometry.type === 'Polygon' ? [geometry.coordinates] : geometry.coordinates;
  return polygons.flatMap((p) => p.map((ring) => 'M' + ring.map(([x, y]) => project(x, y).join(',')).join('L') + 'Z')).join('');
}
export function historicalMap(out, data, slug) {
  if (data.catalogo.length) {
    const form = node('form');
    const fields = {};
    for (const [key, label] of Object.entries({ local: 'Lugar na época', referencia: 'Município atual, UF, Brasil',
      inicio: 'Primeiro ano de vigência', fim: 'Último ano de vigência', anterior: 'Nome anterior', emancipacao: 'Emancipação',
      paroquia: 'Freguesia ou paróquia', comarca: 'Comarca', cartorio: 'Cartório ou acervo', vizinhos: 'Localidades vizinhas' })) {
      fields[key] = field(form, label, ['inicio', 'fim'].includes(key) ? 'number' : 'text', '', !['local', 'referencia', 'inicio', 'fim'].includes(key));
    }
    fields.fonte = field(form, 'Fonte da jurisdição', data.catalogo.map((s) => [s.id, s.titulo]));
    fields.localizador = field(form, 'Página ou trecho da fonte');
    submit(form, slug, () => ({ tipo: 'territorio', ...Object.fromEntries(Object.entries(fields)
      .map(([key, input]) => [key, input.type === 'number' ? +input.value : input.value])) }));
    out.append(node('details', node('summary', 'Registrar uma referência histórica'), form));
  }
  const year = field(out, 'Ano da pesquisa', 'number', +data.hoje.slice(0, 4));
  year.max = '9999';
  const slider = field(out, 'Explorar por ano', 'range');
  slider.min = '1500';
  slider.max = year.value;
  slider.value = year.value;
  const shape = svg('svg', { viewBox: '0 0 510 490', role: 'img', 'aria-label': 'Municípios com referências históricas ou eventos até o ano indicado' });
  for (const s of geography.estados) shape.append(svg('path', { d: outline(s.geometry) }));
  const markers = svg('g', {});
  shape.append(markers);
  const list = node('div');
  const wrap = node('div', shape, list);
  wrap.className = 'historic-map';
  out.append(node('p', 'Limites atuais do IBGE, com referências históricas por período. Os pontos indicam sedes atuais. Um evento não comprova residência ou migração.'), wrap);
  const src = (id) => anchor(id, treeUrl(slug, 'sources/' + encodeURIComponent(id) + '/'));
  function draw() {
    const y = +year.value;
    markers.replaceChildren();
    list.replaceChildren();
    if (!year.checkValidity()) return;
    const points = new Map();
    function pointFor(point) {
      if (!points.has(point.ibge)) points.set(point.ibge, { point, events: [], entries: [] });
      return points.get(point.ibge);
    }
    for (const r of data.territorios) if (r.inicio <= y && y <= r.fim) pointFor(r.ponto).entries.push(r);
    const moves = [];
    for (const place of data.lugares) {
      if (!place.ponto) continue;
      for (const e of place.ocorrencias) {
        const match = e.data?.match(/^(\d{4})(?:-|$)/);
        if (match && +match[1] <= y) {
          pointFor(place.ponto).events.push(e);
          if (e.estado === 'documentado' && /^(imigracao|emigracao|migracao|deslocamento|mudanca|embarque|desembarque)$/.test(e.tipo))
            moves.push({ ...e, local: place.nome_original });
        }
      }
      for (const j of place.jurisdicoes || []) {
        const lo = j.periodo.inicio?.slice(0, 4), hi = j.periodo.fim?.slice(0, 4);
        if (lo && hi && +lo <= y && y <= +hi) pointFor(place.ponto).entries.push({ local: j.nome, inicio: lo, fim: hi, fontes: j.fontes });
      }
    }
    list.append(node('h3', 'Consulta em ', year.value), node('p', 'Verde · há informação territorial no período. Vermelho · apenas eventos anteriores ou do ano.'));
    if (moves.length) list.append(node('details', node('summary', 'Deslocamentos documentados'),
      ...moves.sort((a, b) => a.data.localeCompare(b.data)).map((m) => node('p', m.data, ' · ', m.local, ' · ', m.tipo, ' · ',
        anchor(data.pessoas.find((p) => p.id === m.pessoa)?.nome, treeUrl(slug, 'people/' + m.pessoa + '/')), ' ', ...m.fontes.map(src)))));
    if (!points.size) list.append(node('p', 'Sem locais mapeáveis neste período. Confira os lugares ainda não resolvidos na central.'));
    for (const { point, events, entries } of points.values()) {
      const [cx, cy] = project(point.lon, point.lat);
      const label = point.nome + ' · ' + point.uf;
      const marker = svg('circle', { cx, cy, r: 5, class: entries.length ? 'known' : 'unknown' });
      const title = svg('title', {});
      title.textContent = label;
      marker.append(title);
      const detail = node('details', node('summary', label, ' · ', events.length, ' evento(s)'));
      for (const row of entries) {
        detail.append(node('strong', row.local, ' · ', row.inicio, '–', row.fim),
          ...Object.entries({ anterior: 'Nome anterior', emancipacao: 'Emancipação', paroquia: 'Paróquia', comarca: 'Comarca', cartorio: 'Cartório', vizinhos: 'Vizinhos' })
            .filter(([k]) => row[k]).map(([k, name]) => node('p', name, ' · ', row[k])),
          node('small', row.localizador, ' ', ...(row.fontes || [row.fonte]).map(src)));
      }
      if (!entries.length) detail.append(node('p', 'Jurisdição do período a confirmar.'));
      for (const e of events.sort((a, b) => a.data.localeCompare(b.data))) detail.append(node('p', e.data, ' · ', e.tipo.replaceAll('_', ' '), ' · ', e.estado, ' · ',
        anchor(data.pessoas.find((p) => p.id === e.pessoa)?.nome, treeUrl(slug, 'people/' + e.pessoa + '/')), ' ', ...e.fontes.map(src)));
      marker.onclick = () => { detail.open = true; detail.scrollIntoView({ block: 'nearest' }); };
      detail.ontoggle = () => marker.setAttribute('r', detail.open ? '8' : '5');
      list.append(detail);
      markers.append(marker);
    }
  }
  year.oninput = () => { slider.value = year.value; draw(); };
  slider.oninput = () => { year.value = slider.value; draw(); };
  draw();
}
