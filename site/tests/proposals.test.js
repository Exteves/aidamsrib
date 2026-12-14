import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createServer, request as httpRequest } from 'node:http';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, mkdirSync, writeFileSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { proposalsMiddleware, pythonRunner } from '../plugins/proposals-api.js';
import { describe, fieldLabel, loadProposals, openHypotheses } from '../src/lib/proposals.js';
import { outcomeText } from '../src/scripts/approvals.js';

const projectRoot = resolve(import.meta.dirname, '../..');
const hypothesis = { valor: '1900', estado: 'hipotese', fontes: [{ id: 'f001' }] };

// A minimal genealogy written through the harness itself, so approvals run the real command.
function makeTree(dir) {
  const treesRoot = join(dir, 'trees');
  const root = join(treesRoot, 'familia-teste');
  mkdirSync(join(root, 'data'), { recursive: true });
  writeFileSync(join(root, 'entrevista.md'), 'Relato sintético.\n');
  writeFileSync(join(root, 'certidao.txt'), 'Certidão sintética.\n');
  const data = {
    pessoas: [{ id: 'p001', nome: { valor: 'Pessoa sintética', estado: 'relato', fontes: [{ id: 'f001' }] }, nascimento: { data: hypothesis } }],
    relacoes: [],
    fontes: [{ id: 'f001', caminho: 'entrevista.md' }, { id: 'f002', caminho: 'certidao.txt', titulo: 'Certidão sintética' }],
  };
  execFileSync('python3', ['-c', `
import json, sys
sys.path.insert(0, ${JSON.stringify(join(projectRoot, 'scripts'))})
import genealogia as g
from pathlib import Path
data = json.loads(sys.argv[1]); root = Path(sys.argv[2])
g.migrate(data, [])
for name, content in g.outputs(data).items():
  (root / name).write_bytes(content)
`, JSON.stringify(data), root]);
  writeFileSync(join(root, 'data/arvore.json'), JSON.stringify({ id: 'familia-teste', raiz: 'p001', titulo: 'Teste', publicacao_autorizada: false }));
  mkdirSync(join(root, 'research/proposals'), { recursive: true });
  const proposal = { id: 'nascimento', estado: 'pendente', titulo: 'Nascimento sintético', resumo: 'Certidão sintética.', evidencias: [{ fonte: 'f002' }],
    alteracoes: [{ colecao: 'pessoas', id: 'p001', campo: 'nascimento.data', antes: hypothesis, depois: { valor: '1900', estado: 'documentado', fontes: [{ id: 'f002' }] } }] };
  writeFileSync(join(root, 'research/proposals/nascimento.json'), JSON.stringify(proposal));
  return { treesRoot, root };
}

async function withServer(run, runner) {
  const dir = mkdtempSync(join(tmpdir(), 'proposals-'));
  const { treesRoot, root } = makeTree(dir);
  const middleware = proposalsMiddleware({ treesRoot, projectRoot, ...(runner && { run: runner }) });
  const server = createServer((req, res) => middleware(req, res, () => { res.statusCode = 404; res.end('next'); }));
  await new Promise((done) => server.listen(0, '127.0.0.1', done));
  const { port } = server.address();
  const send = (method, path, { body, headers = {} } = {}) => new Promise((done, fail) => {
    const base = { host: `127.0.0.1:${port}`, origin: `http://127.0.0.1:${port}`, 'x-aidams-approval': '1', 'content-type': 'application/json' };
    const req = httpRequest({ host: '127.0.0.1', port, method, path, headers: { ...base, ...headers } }, (res) => {
      let text = '';
      res.on('data', (chunk) => { text += chunk; });
      res.on('end', () => done({ status: res.statusCode, body: text.startsWith('{') ? JSON.parse(text) : text }));
    });
    req.on('error', fail);
    req.end(body === undefined ? undefined : JSON.stringify(body));
  });
  try { await run({ send, root }); }
  finally { server.close(); rmSync(dir, { recursive: true, force: true }); }
}

test('aprovação pela página grava a revisão pelo harness e registra a decisão', () => withServer(async ({ send, root }) => {
  const listed = await send('GET', '/api/proposals/familia-teste');
  assert.equal(listed.status, 200);
  assert.deepEqual(listed.body.propostas.map((p) => [p.id, p.situacao]), [['nascimento', 'pronta']]);
  const approved = await send('POST', '/api/proposals/familia-teste/nascimento', { body: { acao: 'aprovar', comentario: 'Conferi.' } });
  assert.equal(approved.status, 200, JSON.stringify(approved.body));
  assert.match(approved.body.revisao, /^\d{8}T\d{6}-[0-9a-f]{8}$/);
  const people = JSON.parse(readFileSync(join(root, 'data/pessoas.json'), 'utf8'));
  assert.equal((Array.isArray(people) ? people : people.pessoas)[0].nascimento.data.estado, 'documentado');
  const saved = JSON.parse(readFileSync(join(root, 'research/proposals/nascimento.json'), 'utf8'));
  assert.deepEqual([saved.estado, saved.decisao.comentario, saved.decisao.revisao], ['aprovada', 'Conferi.', approved.body.revisao]);
  const again = await send('POST', '/api/proposals/familia-teste/nascimento', { body: { acao: 'aprovar' } });
  assert.equal(again.status, 409);
  assert.match(again.body.erro, /já aprovada/);
}));

test('a rota recusa pedidos de fora da página e entradas inválidas', () => withServer(async ({ send }) => {
  assert.equal((await send('POST', '/api/proposals/familia-teste/nascimento', { body: { acao: 'aprovar' }, headers: { origin: 'http://evil.example' } })).status, 403);
  assert.equal((await send('POST', '/api/proposals/familia-teste/nascimento', { body: { acao: 'aprovar' }, headers: { 'x-aidams-approval': '' } })).status, 403);
  assert.equal((await send('POST', '/api/proposals/familia-teste/nascimento', { body: { acao: 'apagar' } })).status, 400);
  assert.equal((await send('POST', '/api/proposals/familia-teste/nascimento', { body: { acao: 'aprovar' }, headers: { host: 'example.com' } })).status, 403);
  assert.equal((await send('POST', '/api/proposals/outra-arvore/nascimento', { body: { acao: 'aprovar' } })).status, 404);
  assert.equal((await send('DELETE', '/api/proposals/familia-teste/nascimento')).status, 405);
  assert.equal((await send('POST', '/api/proposals/familia-teste/nascimento', { body: { acao: 'aprovar', comentario: 'x'.repeat(9000) } })).status, 413);
  assert.equal((await send('GET', '/api/proposals/familia-teste/..%2f..')).status, 404);
}, async () => ({ code: 0, stdout: '[]', stderr: '' })));

test('recusa passa o comentário e a ação ao harness, sem shell', () => withServer(async ({ send }) => {
  const refused = await send('POST', '/api/proposals/familia-teste/nascimento', { body: { acao: 'recusar', comentario: ' Outra pessoa; $(rm -rf /) ' } });
  assert.equal(refused.status, 200);
  assert.deepEqual(refused.body, { estado: 'recusada', revisao: null });
}, async (args) => {
  assert.deepEqual(args.slice(2), ['recusar', '--id', 'nascimento', '--gravar', '--comentario', 'Outra pessoa; $(rm -rf /)']);
  return { code: 0, stdout: 'Proposta recusada; os dados da árvore não mudaram.\n', stderr: '' };
}));

test('página descreve valores com nomes e lista hipóteses sem proposta', () => {
  const names = new Map([['p1', 'Nair'], ['p2', 'Minervina']]);
  assert.deepEqual(describe({ valor: '1934-04-07', estado: 'documentado', fontes: [{ id: 'f125' }] }, names), { text: '07/04/1934', estado: 'documentado', fontes: [{ id: 'f125' }] });
  assert.equal(describe({ id: 'r1', tipo: 'filiacao', progenitor: 'p2', filho: 'p1', papel: 'mae', estado: 'hipotese' }, names).text, 'Filiação (mae): Minervina → Nair');
  assert.equal(describe({ tipo: 'obito', data: '2011-05-13', local: 'São Paulo', estabelecimento: 'Hospital', estado: 'documentado' }).text, '13/05/2011, Hospital, São Paulo');
  assert.equal(describe(null).text, 'Sem registro');
  assert.equal(fieldLabel({ colecao: 'pessoas', campo: 'eventos[tipo=residencia_habitual]' }), 'Evento — Residência habitual');
  assert.equal(fieldLabel({ colecao: 'relacoes' }), 'Parentesco');
  const tree = {
    pessoas: [{ id: 'p1', nome: { valor: 'Nair', estado: 'documentado' }, nascimento: { data: { valor: '1934', estado: 'hipotese' } }, eventos: [{ tipo: 'obito', data: '2011', estado: 'hipotese' }] }, { id: 'p2', nome: { valor: 'Minervina', estado: 'hipotese' } }],
    relacoes: [{ id: 'r1', tipo: 'filiacao', progenitor: 'p2', filho: 'p1', papel: 'mae', estado: 'hipotese' }],
  };
  const covering = [{ estado: 'pendente', alteracoes: [{ colecao: 'pessoas', id: 'p1', campo: 'nascimento.data' }] }];
  const open = openHypotheses(tree, covering);
  assert.deepEqual(open.map((g) => [g.nome, g.itens.map((i) => i.rotulo)]), [['Nair', ['Evento — Óbito', 'Mãe: Minervina']], ['Minervina', ['Nome']]]);
  assert.equal(openHypotheses(tree, [{ ...covering[0], estado: 'recusada' }])[0].itens.length, 3);
});

test('propostas ilegíveis aparecem como problema, e a mensagem de sucesso cita a revisão', () => {
  const dir = mkdtempSync(join(tmpdir(), 'proposals-load-'));
  try {
    assert.deepEqual(loadProposals(dir), []);
    mkdirSync(join(dir, 'research/proposals'), { recursive: true });
    writeFileSync(join(dir, 'research/proposals/quebrada.json'), '{');
    writeFileSync(join(dir, 'research/proposals/ignorada.txt'), 'x');
    assert.deepEqual(loadProposals(dir).map((p) => [p.id, p.estado]), [['quebrada', 'invalida']]);
  } finally { rmSync(dir, { recursive: true, force: true }); }
  assert.match(outcomeText({ revisao: '20261214T1-abc' }, 'aprovar'), /revisão 20261214T1-abc/);
  assert.match(outcomeText({}, 'recusar'), /não mudaram/);
  assert.equal(typeof pythonRunner(projectRoot), 'function');
});
