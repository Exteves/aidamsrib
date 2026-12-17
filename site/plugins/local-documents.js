import { treeRoot, discoverTrees } from '../lib/genealogies.js';
import { treeUrl } from '../src/lib/routes.js';
import { existsSync, readFileSync, realpathSync, statSync, createReadStream } from 'node:fs';
import { resolve, relative, isAbsolute, extname } from 'node:path';

export function resolveDocument(root, source) {
  if (!source?.caminho) return null;
  try {
    const base = realpathSync(root);
    // Trees not yet migrated may still cite the old inbox name (source/ became inbox/).
    const candidates = [source.caminho, ...(/^source\//.test(source.caminho) ? [source.caminho.replace(/^source\//, 'inbox/')] : [])];
    const found = candidates.map((path) => resolve(base, path)).find((path) => existsSync(path));
    if (!found) return null;
    const file = realpathSync(found);
    const rel = relative(base, file);
    if (rel === '..' || rel.startsWith('../') || isAbsolute(rel) || !statSync(file).isFile()) return null;
    return file;
  } catch { return null; }
}
export function sourceLinks(root, source, slug) {
  const links = [];
  if (resolveDocument(root, source)) links.push({ href:treeUrl(slug, `documents/${encodeURIComponent(source.id)}`), label:'Abrir documento local' });
  if (typeof source?.url === 'string' && /^https?:\/\//i.test(source.url)) links.push({ href:source.url, label:'Consultar acervo online' });
  return links;
}
export function readEvidence(root) {
  try { return JSON.parse(readFileSync(resolve(root,'data/recortes.json'),'utf8')); }
  catch (error) { if (error.code === 'ENOENT') return []; throw error; }
}
export function evidenceForPerson(root, id, relations) {
  const family = relations.filter((r) => r.progenitor === id || r.filho === id || r.pessoas?.includes(id));
  return readEvidence(root).filter((capture) => capture.relacoes?.some((relationId) => family.some((r) => r.id === relationId && r.fontes?.some((f) => f.id === capture.fonte))));
}
const mime = { '.txt':'text/plain; charset=utf-8', '.pdf':'application/pdf', '.jpg':'image/jpeg', '.jpeg':'image/jpeg', '.png':'image/png', '.m4a':'audio/mp4', '.mp3':'audio/mpeg', '.wav':'audio/wav', '.flac':'audio/flac', '.ogg':'audio/ogg', '.opus':'audio/ogg', '.md':'text/plain; charset=utf-8', '.ged':'text/plain; charset=utf-8', '.docx':'application/vnd.openxmlformats-officedocument.wordprocessingml.document' };
export function documentMiddleware(root) {
  return (req, res, next) => {
    const path = (req.url ?? '').split('?')[0];
    const reply = (code, text) => { res.statusCode=code; res.setHeader('Content-Type','text/plain; charset=utf-8'); res.end(text); };
    const legacy = path.match(/^\/(documents|excerpts|documentos|recortes)\/([fc]\d+)\/?$/);
    if (legacy) {
      const trees = discoverTrees(root);
      if (trees.length !== 1) return reply(409, 'Selecione a genealogia na página inicial.');
      res.statusCode = 307;
      res.setHeader('Location', treeUrl(trees[0].slug, `${['recortes', 'excerpts'].includes(legacy[1]) ? 'excerpts' : 'documents'}/${legacy[2]}`));
      return res.end();
    }
    const match = path.match(/^\/(?:trees|arvores)\/([a-z0-9]+(?:-[a-z0-9]+)*)\/(documents|excerpts|documentos|recortes)\/([fc]\d+)\/?$/);
    if (!match) return /\/(documents|excerpts|documentos|recortes)\//.test(path) ? reply(404, 'Documento não encontrado.') : next();
    let selectedRoot;
    try { selectedRoot = treeRoot(match[1], root); } catch { return reply(404, 'Árvore não encontrada.'); }
    const crop = ['excerpts', 'recortes'].includes(match[2]);
    if (!['GET','HEAD'].includes(req.method)) { res.setHeader('Allow','GET, HEAD'); return reply(405,'Método não permitido.'); }
    const id = match[3];
    if (!(crop ? /^c\d+$/ : /^f\d+$/).test(id)) return reply(404,'Documento não encontrado no catálogo.');
    let sources;
    try { sources=crop ? readEvidence(selectedRoot).filter((r) => r.estado === 'revisado') : JSON.parse(readFileSync(resolve(selectedRoot,'data/fontes.json'),'utf8')); }
    catch { return reply(503,'Catálogo indisponível. Tente novamente após conferir os arquivos da genealogia.'); }
    const file=resolveDocument(selectedRoot,sources.find((s)=>s.id===id));
    if (!file) return reply(404,'Documento indisponível no acervo local.');
    const extension=extname(file).toLowerCase();
    res.setHeader('Content-Type',mime[extension] ?? 'application/octet-stream');
    res.setHeader('X-Content-Type-Options','nosniff');
    res.setHeader('Cache-Control','private, no-store');
    res.setHeader('Content-Length',statSync(file).size);
    res.setHeader('Content-Disposition',`${['.txt','.pdf','.jpg','.jpeg','.png','.m4a','.mp3','.wav','.flac','.ogg','.opus','.md','.ged'].includes(extension)?'inline':'attachment'}; filename="${id}${extension}"`);
    if (req.method==='HEAD') return res.end();
    const stream=createReadStream(file);
    stream.on('error',()=>res.destroy());
    res.on('close',()=>stream.destroy());
    stream.pipe(res);
  };
}
export default function localDocuments(root) {
  const attach = (server) => { server.middlewares.use(documentMiddleware(root)); };
  return { name:'genealogy-local-documents', configureServer:attach, configurePreviewServer:attach };
}
