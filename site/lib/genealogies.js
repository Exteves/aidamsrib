import { existsSync, readFileSync, readdirSync, lstatSync, realpathSync } from 'node:fs';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
// Astro relocates server modules during builds. Vite supplies the directory
// resolved by the configuration without persisting it in process.env on reload.
export const treesRoot = typeof __AIDAMS_TREES_ROOT__ !== 'undefined'
  ? __AIDAMS_TREES_ROOT__
  : resolve(process.env.AIDAMS_TREES_DIR || process.env.AIDAMS_ARVORES_DIR || fileURLToPath(new URL('../../trees/', import.meta.url)));
export function treeRoot(slug, root = treesRoot) {
  if (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug)) throw new Error('Identificador de árvore inválido');
  const folder = resolve(root, slug);
  if (lstatSync(folder).isSymbolicLink()) throw new Error('Árvore não pode ser um link simbólico');
  const metadata = JSON.parse(readFileSync(resolve(folder, 'data/arvore.json'), 'utf8'));
  if (metadata.id !== slug) throw new Error(`Identificador incompatível: ${slug}`);
  return realpathSync(folder);
}
// Before the first genealogy, trees/ does not exist yet; only a configured directory must exist.
const configuredRoot = Boolean(process.env.AIDAMS_TREES_DIR || process.env.AIDAMS_ARVORES_DIR);
export function discoverTrees(root = treesRoot) {
  if (!existsSync(root) && root === treesRoot && !configuredRoot) return [];
  if (!existsSync(root)) throw new Error(`Diretório de genealogias não encontrado: ${root}. Confira AIDAMS_TREES_DIR e reinicie o servidor após alterar os caminhos.`);
  return readdirSync(root, { withFileTypes: true }).filter((entry) => (entry.isDirectory() || entry.isSymbolicLink()) && existsSync(resolve(root, entry.name, 'data/arvore.json'))).map((entry) => {
    const folder = treeRoot(entry.name, root);
    return { ...JSON.parse(readFileSync(resolve(folder, 'data/arvore.json'), 'utf8')), slug: entry.name };
  }).sort((a, b) => a.titulo.localeCompare(b.titulo, 'pt-BR'));
}
export function loadTree(slug, root = treesRoot) {
  const folder = treeRoot(slug, root);
  const read = (name, fallback) => {
    try { return JSON.parse(readFileSync(resolve(folder, `data/${name}.json`), 'utf8')); }
    catch (error) { if (error.code === 'ENOENT' && fallback !== undefined) return fallback; throw error; }
  };
  const tree = { slug, root: folder, arvore: read('arvore'), pessoas: read('pessoas'), relacoes: read('relacoes'), fontes: read('fontes'), hipoteses: read('hipoteses', []), tarefas: read('tarefas', []), conciliacao: read('conciliacao', { divergencias: [] }), historico: read('registro-civil', { pedidos: [], buscas: [], atualizado_em: null }) };
  for (const key of ['pessoas', 'relacoes', 'fontes']) {
    if (new Set(tree[key].map((item) => item.id)).size !== tree[key].length) throw new Error(`IDs duplicados em ${slug}/${key}`);
  }
  if (!tree.pessoas.some((person) => person.id === tree.arvore.raiz)) throw new Error(`Raiz ausente em ${slug}`);
  for (const key of ['mencoes', 'eventos', 'observacoes', 'afirmacoes']) tree[key] = read(key, []);
  // Observations reference portal captures stored once in capturas.json; restore the full block for the interface.
  const captures = new Map(read('capturas', []).map(({ id, ...capture }) => [id, capture]));
  tree.observacoes = tree.observacoes.map((item) => {
    if (typeof item.captura !== 'string') return item;
    if (!captures.has(item.captura)) throw new Error(`Captura inexistente em ${slug}: ${item.captura}`);
    return { ...item, captura: structuredClone(captures.get(item.captura)) };
  });
  tree.divergencias = tree.conciliacao.divergencias ?? [];
  return tree;
}
export const allTrees = () => discoverTrees().map(({ slug }) => loadTree(slug));
