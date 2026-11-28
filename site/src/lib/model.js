import { treeUrl } from './routes.js';
// Slots use explicitly sourced parental roles, never names or array order.
export function ancestorSlots(root, relations, generations = 4) {
  const result = [];
  function visit(id, generation, index, path, trail, relation = null) {
    if (id && trail.includes(id)) throw new Error(`Ciclo de ascendência: ${id}`);
    result.push({ id, generation, index, path, relation });
    if (generation + 1 >= generations) return;
    for (const [offset, role] of ['pai', 'mae'].entries()) {
      const candidates = relations.filter((r) => r.tipo === 'filiacao' && r.filho === id && r.papel === role);
      // Ambiguous/alternate parents are listed on profiles instead of arbitrarily selected.
      const parent = id && candidates.length === 1 ? candidates[0] : null;
      visit(parent?.progenitor ?? null, generation + 1, index * 2 + offset,
        `${path}${offset}`, id ? [...trail, id] : trail, parent);
    }
  }
  visit(root, 0, 0, 'r', []);
  return result;
}
const generationSpacing = 5.8;
export function landscapePosition(slot, generations) {
  return { x: slot.generation * generationSpacing, y: (0.5 - (slot.index + 0.5) / 2 ** slot.generation) * 2 ** (generations - 1) * 2.3 };
}
export function compactLandscape(slots) {
  const byPath = new Map(slots.map((slot) => [slot.path, slot]));
  const nodes = [];
  let nextRow = 0;
  function visit(path) {
    const slot = byPath.get(path);
    if (!slot) return null;
    const node = { ...slot, x: slot.generation * generationSpacing, y: 0 };
    nodes.push(node);
    const parents = slot.id ? [visit(path + '0'), visit(path + '1')].filter(Boolean) : [];
    node.y = parents.length ? (parents[0].y + parents.at(-1).y) / 2 : -nextRow++ * 2.45;
    return node;
  }
  const root = visit('r');
  const center = root.y;
  for (const node of nodes) node.y -= center;
  return nodes;
}
export function fanAngles(slot) {
  // Left semicircle is paternal; right semicircle is maternal.
  return { start: Math.PI - Math.PI * (slot.index + 1) / 2 ** slot.generation,
    end: Math.PI - Math.PI * slot.index / 2 ** slot.generation };
}
export function familyRelations(id, relations) {
  return relations.filter((r) => r.progenitor === id || r.filho === id || r.pessoas?.includes(id));
}
export const profileUrl = (id, slug) => treeUrl(slug, `people/${encodeURIComponent(id)}/`);
export function formatDate(value) {
  if (!value) return 'Data desconhecida';
  return /^\d{4}-\d{2}-\d{2}$/.test(value) ? value.split('-').reverse().join('/') : value;
}

export function birthSummary(p) {
  const date = p.nascimento?.data;
  const place = p.nascimento?.local;
  const local = place?.valor ?? p.local;
  const countries = { brasil:'BR', brazil:'BR', portugal:'PT', espanha:'ES', spain:'ES', italia:'IT', italy:'IT', alemanha:'DE', germany:'DE', franca:'FR', france:'FR', argentina:'AR', uruguai:'UY', uruguay:'UY' };
  const countryName = local?.split(',').at(-1).trim().normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
  const country = countries[countryName] ?? null;
  const flag = country ? [...country].map((c) => String.fromCodePoint(127397+c.charCodeAt(0))).join('') : '';
  const value = date?.valor ?? (typeof p.nascimento === 'string' ? p.nascimento : null);
  return {
    country, flag,
    place: local ? `${flag ? `${flag} ` : ''}${local}${place?.estado ? ` · ${place.estado}` : ''}` : 'Local de nascimento desconhecido',
    date: `${formatDate(value)}${date?.estado ? ` · ${date.estado}` : ''}`,
  };
}
