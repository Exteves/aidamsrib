export function treeUrl(slug, suffix = '') {
  if (typeof slug !== 'string' || !/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug)) throw new Error('Árvore obrigatória para construir uma URL');
  return `/trees/${slug}/${suffix.replace(/^\//, '')}`;
}
export function scopeLocalHref(href, slug) {
  if (typeof href !== 'string') return href;
  const routes = { pessoas: 'people', documentos: 'documents', recortes: 'excerpts', pesquisa: 'research', 'registro-civil': 'civil-registry' };
  const scoped = href.match(/^\/(?:arvores|trees)\/([a-z0-9]+(?:-[a-z0-9]+)*)\/(.*)$/);
  if (scoped) return treeUrl(scoped[1], scoped[2].replace(/^[^/?#]+/, (part) => routes[part] ?? part));
  if (!/^\/(?:$|[?#]|(?:people|pessoas|documents|documentos|excerpts|recortes)\/|(?:research|pesquisa|civil-registry|registro-civil)(?:\/|$))/.test(href)) return href;
  const suffix = href.slice(1).replace(/^[^/?#]+/, (part) => routes[part] ?? part);
  return treeUrl(slug, suffix);
}
