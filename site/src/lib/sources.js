import { citations } from './data.js';
import { treeUrl } from './routes.js';
export const sourceUrl = (tree, id) => treeUrl(tree.slug, `sources/${encodeURIComponent(id)}/`);
export const mentionUrl = (tree, id) => treeUrl(tree.slug, `mentions/${encodeURIComponent(id)}/`);
export function sourcePeople(tree, id) {
  const ids = new Set();
  const cited = (value) => citations(value).some((c) => (typeof c === 'string' ? c : c.id) === id);
  for (const p of tree.pessoas) if (cited(p)) ids.add(p.id);
  for (const r of tree.relacoes) if (cited(r)) {
    [r.progenitor, r.filho, ...(r.pessoas ?? [])].filter(Boolean).forEach((p) => ids.add(p));
  }
  for (const e of tree.eventos ?? []) if (e.fontes?.includes(id)) {
    e.participantes?.forEach((p) => { if (p.pessoa) ids.add(p.pessoa); });
  }
  for (const o of tree.observacoes ?? []) if (o.fonte === id) {
    for (const person of o.pessoas ?? []) ids.add(person);
  }
  const mentions = (tree.mencoes ?? []).filter((m) => m.fonte === id);
  for (const m of mentions) for (const c of m.candidatos ?? []) if (c.estado === 'confirmada') ids.add(c.pessoa);
  return { people: tree.pessoas.filter((p) => ids.has(p.id)), mentions,
    unresolved: mentions.filter((m) => !m.candidatos?.some((c) => c.estado === 'confirmada')) };
}
