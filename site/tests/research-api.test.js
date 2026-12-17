import { test } from 'node:test';
import assert from 'node:assert/strict';
import { resolve } from 'node:path';
import { researchMiddleware } from '../plugins/research-api.js';

const projectRoot = resolve(import.meta.dirname, '../..');
const handle = researchMiddleware({ projectRoot, treesRoot: resolve(projectRoot, 'examples') });
async function request(site, method = 'GET', slug = 'familia-exemplo') {
  const res = { statusCode: 200, setHeader(k, v) { this[k] = v; }, end(body) { this.data = JSON.parse(body); } };
  await handle({ url: '/api/research/' + slug, method, socket: { remoteAddress: '127.0.0.1' },
    headers: { host: '127.0.0.1:4321', 'x-aidams-research': '1', 'sec-fetch-site': site } }, res, () => { res.statusCode = 404; });
  return res;
}

test('a central só responde a leituras locais da mesma origem, sem cache', async () => {
  assert.equal((await request('cross-site')).statusCode, 403);
  assert.equal((await request('same-origin', 'POST')).statusCode, 405);
  assert.equal((await request('same-origin', 'GET', '../private')).statusCode, 404);
  assert.equal((await request('same-origin', 'GET', 'missing-tree')).statusCode, 404);
  const res = await request('same-origin');
  assert.equal(res.statusCode, 200);
  assert.equal(res['Cache-Control'], 'private, no-store');
  assert.equal(res.data.pessoas[0].id, 'p001');
  assert.deepEqual(res.data.testes, []);
});
