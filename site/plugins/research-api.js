import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { resolve } from 'node:path';
import { treeRoot } from '../lib/genealogies.js';
import { localRequest } from './inbox-upload.js';

const execute = promisify(execFile);

export function researchMiddleware({ projectRoot, treesRoot }) {
  return async (req, res, next) => {
    const route = req.url?.match(/^\/api\/research\/([a-z0-9]+(?:-[a-z0-9]+)*)\/?$/);
    if (!route) return next();
    res.setHeader('Cache-Control', 'private, no-store');
    res.setHeader('Cross-Origin-Resource-Policy', 'same-origin');
    res.setHeader('Content-Type', 'application/json; charset=utf-8');
    const fail = (code) => { res.statusCode = code; res.end('{}'); };
    if (!localRequest(req) || req.headers['sec-fetch-site'] !== 'same-origin' ||
      req.headers['x-aidams-research'] !== '1') return fail(403);
    if (req.method !== 'GET') return fail(405);
    let folder;
    try { folder = treeRoot(route[1], treesRoot); } catch { return fail(404); }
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
