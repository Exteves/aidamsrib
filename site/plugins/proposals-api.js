// Lets the "Aprovar hipóteses" page approve or refuse the agent's proposals. Every decision runs
// scripts/propostas.py, which rebuilds the plan from the current data, validates the tree and records
// a revision with history. Only the local dev/preview server mounts it, for loopback requests from the site.
import { execFile } from 'node:child_process';
import { resolve } from 'node:path';
import { treeRoot } from '../lib/genealogies.js';
import { localRequest } from './inbox-upload.js';

const MAX_BODY = 8 * 1024;
const ID = '[a-z0-9]+(?:-[a-z0-9]+)*';
const ROUTE = new RegExp(`^/api/proposals/(${ID})(?:/(${ID}))?/?$`);

export function pythonRunner(projectRoot, python = process.env.AIDAMS_PYTHON || 'python3') {
  const script = resolve(projectRoot, 'scripts/propostas.py');
  return (args) => new Promise((done) => {
    execFile(python, [script, ...args], { cwd: projectRoot, timeout: 120_000, maxBuffer: 4 * 1024 * 1024 }, (error, stdout, stderr) => {
      done({ code: error ? (typeof error.code === 'number' ? error.code : 1) : 0, stdout, stderr });
    });
  });
}

const clean = (text) => text.trim().replace(/^Erro:\s*/, '');

export function proposalsMiddleware({ treesRoot, projectRoot, run = pythonRunner(projectRoot) }) {
  // One decision at a time per genealogy; the history lock would refuse a concurrent one anyway.
  const queues = new Map();
  const serial = (slug, task) => {
    const next = (queues.get(slug) ?? Promise.resolve()).then(task, task);
    queues.set(slug, next.catch(() => {}));
    return next;
  };
  return (req, res, next) => {
    const match = (req.url ?? '').split('?')[0].match(ROUTE);
    if (!match) return next();
    const reply = (code, body) => {
      res.statusCode = code;
      res.setHeader('Content-Type', 'application/json; charset=utf-8');
      res.setHeader('Cache-Control', 'no-store');
      res.end(JSON.stringify(body));
    };
    if (!localRequest(req)) return reply(403, { erro: 'Aprovação aceita apenas neste computador.' });
    const [, slug, id] = match;
    let folder;
    try { folder = treeRoot(slug, treesRoot); } catch { return reply(404, { erro: 'Genealogia não encontrada.' }); }
    if (req.method === 'GET' && !id) {
      return run(['--arvore', folder, 'listar', '--json']).then(({ code, stdout, stderr }) => {
        if (code !== 0) return reply(503, { erro: clean(stderr) || 'Não foi possível ler as propostas.' });
        try { return reply(200, { propostas: JSON.parse(stdout) }); } catch { return reply(503, { erro: 'Resposta inválida do harness.' }); }
      });
    }
    if (req.method !== 'POST' || !id) { res.setHeader('Allow', id ? 'POST' : 'GET'); return reply(405, { erro: 'Método não permitido.' }); }
    // A custom header forces a CORS preflight that this server never approves; the Origin check covers the rest.
    if (req.headers.origin !== `http://${req.headers.host}` || req.headers['x-aidams-approval'] !== '1') return reply(403, { erro: 'Aprovação aceita apenas pela página do site.' });
    if (!(req.headers['content-type'] ?? '').startsWith('application/json')) return reply(415, { erro: 'Envie JSON.' });
    if (Number(req.headers['content-length']) > MAX_BODY) { res.setHeader('Connection', 'close'); return reply(413, { erro: 'Comentário longo demais.' }); }
    let body = '';
    let tooLarge = false;
    req.setEncoding('utf8');
    // Past the limit the rest is read and dropped, so the reply still reaches the page.
    req.on('data', (chunk) => { if (tooLarge) return; body += chunk; if (body.length > MAX_BODY) { tooLarge = true; body = ''; } });
    req.on('end', () => {
      if (tooLarge) return reply(413, { erro: 'Comentário longo demais.' });
      let input;
      try { input = JSON.parse(body); } catch { return reply(400, { erro: 'JSON inválido.' }); }
      const action = input?.acao;
      if (action !== 'aprovar' && action !== 'recusar') return reply(400, { erro: 'Ação deve ser aprovar ou recusar.' });
      const note = typeof input.comentario === 'string' ? input.comentario.trim().slice(0, 2000) : '';
      const args = ['--arvore', folder, action, '--id', id, '--gravar', ...(note ? ['--comentario', note] : [])];
      serial(slug, () => run(args)).then(({ code, stdout, stderr }) => {
        if (code !== 0) return reply(409, { erro: clean(stderr) || 'A decisão não foi registrada.' });
        const revision = stdout.match(/Revisão: (\S+)/)?.[1];
        return reply(200, { estado: action === 'aprovar' ? 'aprovada' : 'recusada', revisao: revision && revision !== 'nenhuma' ? revision : null });
      });
    });
  };
}

export default function proposalsApi(roots) {
  const attach = (server) => { server.middlewares.use(proposalsMiddleware(roots)); };
  return { name: 'genealogy-proposals-api', configureServer: attach, configurePreviewServer: attach };
}
