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

test('mesa aceita somente pedido JSON local e vincula a confirmação à simulação', async (t) => {
  const { Readable } = await import('node:stream');
  const { cpSync, mkdtempSync, existsSync, rmSync } = await import('node:fs');
  const { tmpdir } = await import('node:os');
  const treesRoot = mkdtempSync(resolve(tmpdir(), 'desk-'));
  t.after(() => rmSync(treesRoot, { recursive: true, force: true }));
  const root = resolve(treesRoot, 'familia-exemplo');
  cpSync(resolve(projectRoot, 'examples/familia-exemplo'), root, { recursive: true });
  const api = researchMiddleware({ projectRoot, treesRoot });
  const dados = { tipo: 'livro', id: 'livro', titulo: 'Livro de teste', alvo: 'Família fictícia', total: 20, inicio: 1, fim: 10, estado: 'legivel', nota: 'Folhas 1–10' };
  async function post(body, headers = {}) {
    const req = Object.assign(Readable.from([JSON.stringify(body)]), {
      method: 'POST', url: '/api/research/familia-exemplo/desk', socket: { remoteAddress: '127.0.0.1' },
      headers: { host: '127.0.0.1:4321', origin: 'http://127.0.0.1:4321', 'content-type': 'application/json',
        'x-aidams-research': '1', 'sec-fetch-site': 'same-origin', ...headers }
    });
    const res = { statusCode: 200, setHeader() {}, end(text) { this.data = JSON.parse(text); } };
    await api(req, res, () => assert.fail('Rota desconhecida'));
    return res;
  }
  assert.equal((await post({ dados }, { origin: 'https://example.org' })).statusCode, 403);
  assert.equal((await post({ dados }, { 'content-type': 'text/plain' })).statusCode, 415);
  assert.equal((await post({ dados, extra: 'x'.repeat(256000) })).statusCode, 413);
  const search = await post({ dados: { tipo: 'consulta', pergunta: 'Quem nasceu em Minas Gerais antes de 1970?' } });
  assert.ok(search.data.resultados.some((r) => r.pessoa === 'p002' && r.fontes.includes('f002')));
  const page = await post({ dados: { tipo: 'leitura', fonte: 'f002', pagina: 1 } });
  assert.ok(page.data.linhas.some((line) => line.campos.includes('filiação')));
  assert.equal((await post({ dados: { tipo: 'dossie', id: 'ausente' } })).statusCode, 409);
  assert.equal(existsSync(resolve(root, 'research/workbench.json')), false);
  const preview = await post({ dados });
  assert.equal(preview.statusCode, 200);
  const confirmacao = preview.data.simulacao;
  assert.ok(confirmacao);
  assert.equal((await post({ dados: { ...dados, fim: 12 }, confirmacao })).statusCode, 409);
  assert.equal(existsSync(resolve(root, 'research/workbench.json')), false);
  assert.ok((await post({ dados, confirmacao })).data.gravado);
  assert.equal((await post({ dados, confirmacao })).statusCode, 409);
});
