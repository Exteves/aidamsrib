// Receives files dropped on the "Enviar documentos" page and stores them, byte for byte, in an inbox:
// the initial one (inbox/ at the repository root) or a genealogy's trees/<id>/inbox/.
// Only the local dev/preview server mounts it, and only loopback requests from the site itself are accepted.
import { createHash, randomUUID } from 'node:crypto';
import { createWriteStream, existsSync, fsyncSync, linkSync, lstatSync, mkdirSync, openSync, closeSync, readdirSync, readSync, realpathSync, statSync, unlinkSync } from 'node:fs';
import { dirname, relative, resolve, sep } from 'node:path';
import { treeRoot } from '../lib/genealogies.js';

export const MAX_BYTES = 4 * 1024 ** 3;
const KEEP = new Set(['.gitkeep', 'LEIA-ME.md']);
const LOOPBACK = new Set(['127.0.0.1', '::1', '::ffff:127.0.0.1']);
const LOCAL_HOSTS = new Set(['localhost', '127.0.0.1', '[::1]']);

// Relative path as the browser reports it (folder uploads keep their subfolders). Returns segments or null.
export function safeSegments(raw) {
  if (typeof raw !== 'string') return null;
  let path;
  try { path = decodeURIComponent(raw).normalize('NFC'); } catch { return null; }
  const segments = path.split('/');
  if (!segments.length || segments.length > 12) return null;
  for (const segment of segments) {
    // eslint-disable-next-line no-control-regex
    if (!segment || segment === '.' || segment === '..' || segment.startsWith('.') || /[\u0000-\u001f\u007f\\]/.test(segment)) return null;
    if (Buffer.byteLength(segment) > 200) return null;
  }
  return segments;
}

export function inboxFor(target, { treesRoot, projectRoot }) {
  if (target === 'inicial') return resolve(projectRoot, 'inbox');
  return resolve(treeRoot(target, treesRoot), 'inbox');
}

export function listInbox(folder, limit = 2000) {
  const files = [];
  const walk = (dir) => {
    for (const entry of readdirSync(dir, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name, 'pt-BR'))) {
      if (files.length >= limit || entry.name.startsWith('.') || (dir === folder && KEEP.has(entry.name))) continue;
      const path = resolve(dir, entry.name);
      if (entry.isDirectory()) walk(path);
      else if (entry.isFile()) {
        const stat = statSync(path);
        files.push({ caminho: relative(folder, path).split(sep).join('/'), bytes: stat.size, modificado: stat.mtime.toISOString() });
      }
    }
  };
  if (existsSync(folder)) walk(folder);
  return files;
}

function sameFile(path, expected) {
  const hash = createHash('sha256');
  const buffer = Buffer.alloc(1024 * 1024);
  const fd = openSync(path, 'r');
  try { for (let read; (read = readSync(fd, buffer, 0, buffer.length, null)) > 0;) hash.update(buffer.subarray(0, read)); }
  finally { closeSync(fd); }
  return hash.digest('hex') === expected;
}

// In the Docker setup (AIDAMS_CONTAINER=1) the host's requests arrive from the bridge gateway, a
// private address; compose publishes the port on the host's loopback only, so nothing else reaches it.
export function bridgeAddress(address) {
  const ipv4 = String(address ?? '').replace(/^::ffff:/, '');
  const parts = ipv4.split('.').map(Number);
  if (parts.length !== 4 || parts.some((n) => !Number.isInteger(n) || n < 0 || n > 255)) return false;
  return parts[0] === 10 || (parts[0] === 172 && parts[1] >= 16 && parts[1] <= 31) || (parts[0] === 192 && parts[1] === 168);
}

export function localRequest(req, container = process.env.AIDAMS_CONTAINER === '1') {
  const host = (req.headers.host ?? '').replace(/:\d+$/, '');
  const address = req.socket?.remoteAddress;
  return (LOOPBACK.has(address) || (container && bridgeAddress(address))) && LOCAL_HOSTS.has(host);
}

export function uploadMiddleware(roots) {
  return (req, res, next) => {
    const path = (req.url ?? '').split('?')[0];
    const match = path.match(/^\/api\/inbox\/(inicial|[a-z0-9]+(?:-[a-z0-9]+)*)\/?$/);
    if (!match) return next();
    const reply = (code, body) => {
      res.statusCode = code;
      res.setHeader('Content-Type', 'application/json; charset=utf-8');
      res.setHeader('Cache-Control', 'no-store');
      res.end(JSON.stringify(body));
    };
    if (!localRequest(req)) return reply(403, { erro: 'Envio aceito apenas neste computador.' });
    let folder;
    try { folder = inboxFor(match[1], roots); } catch { return reply(404, { erro: 'Genealogia não encontrada.' }); }
    if (req.method === 'GET') {
      try { return reply(200, { destino: match[1] === 'inicial' ? 'inbox/' : `trees/${match[1]}/inbox/`, arquivos: listInbox(folder) }); }
      catch { return reply(503, { erro: 'Não foi possível ler a caixa de entrada.' }); }
    }
    if (req.method !== 'PUT') { res.setHeader('Allow', 'GET, PUT'); return reply(405, { erro: 'Método não permitido.' }); }
    // PUT with a custom header forces a CORS preflight, which this server never approves; the Origin check covers the rest.
    if (req.headers.origin !== `http://${req.headers.host}` || req.headers['x-aidams-upload'] !== '1') return reply(403, { erro: 'Envio aceito apenas pela página do site.' });
    const segments = safeSegments(req.headers['x-aidams-path']);
    if (!segments) return reply(400, { erro: 'Nome de arquivo inválido.' });
    const declared = Number(req.headers['content-length']);
    if (Number.isFinite(declared) && declared > MAX_BYTES) return reply(413, { erro: 'Arquivo maior que 4 GB.' });
    const name = segments.join('/');
    const target = resolve(folder, ...segments);
    let parent;
    try {
      mkdirSync(dirname(target), { recursive: true, mode: 0o700 });
      parent = realpathSync(dirname(target));
      const base = realpathSync(folder);
      if (parent !== base && !parent.startsWith(base + sep)) return reply(400, { erro: 'Caminho fora da caixa de entrada.' });
      if (existsSync(target) && !lstatSync(target).isFile()) return reply(409, { erro: 'Já existe uma pasta com esse nome.', caminho: name, estado: 'conflito' });
    } catch { return reply(500, { erro: 'Não foi possível preparar a pasta.' }); }
    const temp = resolve(parent, `.upload-${randomUUID()}.part`);
    const hash = createHash('sha256');
    let bytes = 0;
    let failed = false;
    const fd = openSync(temp, 'wx', 0o600);
    const out = createWriteStream(null, { fd, autoClose: false });
    const abort = (code, body) => {
      if (failed) return;
      failed = true;
      out.destroy();
      try { closeSync(fd); } catch { /* already closed */ }
      try { unlinkSync(temp); } catch { /* already removed */ }
      if (!res.headersSent && code) reply(code, body);
    };
    req.on('data', (chunk) => {
      bytes += chunk.length;
      if (bytes > MAX_BYTES) { abort(413, { erro: 'Arquivo maior que 4 GB.' }); req.destroy(); return; }
      hash.update(chunk);
    });
    req.on('aborted', () => abort());
    req.on('error', () => abort());
    out.on('error', () => abort(500, { erro: 'Falha ao gravar o arquivo.' }));
    req.pipe(out);
    out.on('finish', () => {
      if (failed) return;
      try { fsyncSync(fd); closeSync(fd); } catch { return abort(500, { erro: 'Falha ao gravar o arquivo.' }); }
      const sha256 = hash.digest('hex');
      try {
        // A hard link never replaces an existing file, so a concurrent upload cannot overwrite one.
        linkSync(temp, target);
        unlinkSync(temp);
        return reply(201, { estado: 'enviado', caminho: name, bytes, sha256 });
      } catch (error) {
        try { unlinkSync(temp); } catch { /* already removed */ }
        if (error.code !== 'EEXIST') return reply(500, { erro: 'Falha ao gravar o arquivo.' });
        if (sameFile(target, sha256)) return reply(200, { estado: 'duplicado', caminho: name, bytes, sha256 });
        return reply(409, { estado: 'conflito', caminho: name, erro: 'Já existe um arquivo diferente com esse nome. Renomeie e envie de novo.' });
      }
    });
  };
}

export default function inboxUpload(roots) {
  const attach = (server) => { server.middlewares.use(uploadMiddleware(roots)); };
  return { name: 'genealogy-inbox-upload', configureServer: attach, configurePreviewServer: attach };
}
