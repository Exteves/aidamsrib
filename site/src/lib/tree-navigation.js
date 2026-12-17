// Geometry and relationship context; never infer a parent from a name or slot.
export function sectorLabelBox(inner, outer, start, end) {
  const angle = (start + end) / 2;
  const radius = (inner + outer) / 2;
  const clearance = Math.min((outer - inner) / 2, radius * Math.sin((end - start) / 2)) * .86;
  const width = Math.min(4.8, 2 * clearance / Math.hypot(1, .375));
  return { x: Math.cos(angle) * radius, y: Math.sin(angle) * radius, width, height: width * .375 };
}
export function readingZoom(worldWidth, viewportWidth, frustumWidth, currentZoom = 1) {
  const target = Math.min(340, viewportWidth - 24);
  return Math.min(160, Math.max(currentZoom, target * frustumWidth / (viewportWidth * worldWidth)));
}
export function connectionsFor(id, relations) {
  return relations.flatMap((relation) => {
    if (relation.tipo === 'filiacao' && relation.filho === id) return [{ id: relation.progenitor, relation, role: relation.papel === 'pai' ? 'Pai' : relation.papel === 'mae' ? 'Mãe' : 'Progenitor' }];
    if (relation.tipo === 'filiacao' && relation.progenitor === id) return [{ id: relation.filho, relation, role: 'Filho(a)' }];
    if (relation.pessoas?.includes(id)) return relation.pessoas.filter((person) => person !== id).map((person) => ({ id: person, relation, role: 'União' }));
    return [];
  });
}
export const normalizeSearch = (value) => value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
export function readableCountryPlace(birth, flagSupported) {
  return birth.flag && birth.country && !flagSupported ? birth.place.replace(birth.flag, `[${birth.country}]`) : birth.place;
}

// A recorded parent is not necessarily a biological parent. Only explicit tags qualify.
export function perspective(relations, mode) {
  const accepted = { biologica: ['biologica', 'genetica'], registral: ['registral', 'civil', 'legal'],
    afetiva: ['afetiva', 'socioafetiva', 'criacao', 'de criacao'] };
  if (!Object.hasOwn(accepted, mode)) return relations;
  return relations.filter((r) => {
    if (r.tipo !== 'filiacao') return true;
    if (!['relato', 'documentado'].includes(r.estado)) return false;
    const tags = normalizeSearch(r.natureza || '').split(/[,;/+]| e /).map((s) => s.trim());
    return accepted[mode].some((value) => tags.includes(value));
  });
}
