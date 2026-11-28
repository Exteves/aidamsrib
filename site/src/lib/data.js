export function reconciliationSummary(record) {
  const state = record.situacao;
  return state ? `Identidade: ${state.identidade}; evidência: ${state.evidencia}; pesquisa: ${state.pesquisa}; sincronização: ${state.sincronizacao}`.replaceAll('_', ' ') : 'Estado ainda não avaliado';
}
export function citations(value, result = []) {
  if (!value || typeof value !== 'object') return result;
  if (Array.isArray(value)) { value.forEach((v) => citations(v, result)); return result; }
  if (Array.isArray(value.fontes)) result.push(...value.fontes);
  for (const [key, child] of Object.entries(value)) if (key !== 'fontes') citations(child, result);
  return result.filter((c, i, all) => all.findIndex((a) => a.id === c.id && a.localizador === c.localizador) === i);
}
