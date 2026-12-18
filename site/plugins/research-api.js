import { existsSync } from 'node:fs';
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { resolve } from 'node:path';
import { treeRoot } from '../lib/genealogies.js';
import { localRequest } from './inbox-upload.js';

function desk(projectRoot, folder, body) {
  return new Promise((resolveResult) => {
    const env = resolve(projectRoot, '.venv/bin/python');
    const child = execFile(process.env.AIDAMS_PYTHON || (existsSync(env) ? env : 'python3'),
      [resolve(projectRoot, 'scripts/workbench.py'), '--arvore', folder, '--web'],
      { cwd: projectRoot, timeout: 90000, maxBuffer: 8 * 1024 * 1024 }, (error, stdout) => {
        try { resolveResult({ status: error ? 409 : 200, result: JSON.parse(stdout) }); }
        catch { resolveResult({ status: 503, result: { erro: 'O harness não conseguiu concluir esta operação.' } }); }
      });
    child.stdin.on('error', () => {});
    child.stdin.end(body);
  });
}

const execute = promisify(execFile);

export function researchMiddleware({ projectRoot, treesRoot }) {
  return async (req, res, next) => {
    const route = req.url?.match(/^\/api\/research\/([a-z0-9]+(?:-[a-z0-9]+)*)(\/desk)?\/?$/);
    if (!route) return next();
    res.setHeader('Cache-Control', 'private, no-store');
    res.setHeader('Cross-Origin-Resource-Policy', 'same-origin');
    res.setHeader('Content-Type', 'application/json; charset=utf-8');
    const fail = (code) => { res.statusCode = code; res.end('{}'); };
    if (!localRequest(req) || req.headers['sec-fetch-site'] !== 'same-origin' ||
      req.headers['x-aidams-research'] !== '1') return fail(403);
    if (req.method !== (route[2] ? 'POST' : 'GET')) return fail(405);
    let folder;
    try { folder = treeRoot(route[1], treesRoot); } catch { return fail(404); }
    if (route[2]) {
      if (req.headers.origin !== 'http://' + req.headers.host) return fail(403);
      if (req.headers['content-type'] !== 'application/json') return fail(415);
      let body = '';
      req.setEncoding('utf8');
      try {
        for await (const chunk of req) {
          body += chunk;
          if (body.length > 256000) return fail(413);
        }
        const { status, result } = await desk(projectRoot, folder, body);
        res.statusCode = status;
        return res.end(JSON.stringify(result));
      } catch { return fail(400); }
    }
    try {
      const { stdout } = await execute(process.env.AIDAMS_PYTHON || 'python3',
        [resolve(projectRoot, 'scripts/research_center.py'), '--arvore', folder],
        { cwd: projectRoot, timeout: 60000, maxBuffer: 16 * 1024 * 1024 });
      res.end(stdout);
    } catch { fail(503); }
  };
}

export default function researchApi(roots) {
  const install = (server) => { server.middlewares.use(researchMiddleware(roots)); };
  return { name: 'local-research', configureServer: install, configurePreviewServer: install };
}
