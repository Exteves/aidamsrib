import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createServer, request as httpRequest } from 'node:http';
import { mkdtempSync, mkdirSync, writeFileSync, readFileSync, readdirSync, statSync, symlinkSync, rmSync, existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { uploadMiddleware, safeSegments, localRequest, bridgeAddress } from '../plugins/inbox-upload.js';
import { hidden, formatBytes } from '../src/scripts/inbox.js';

async function withServer(run) {
  const dir = mkdtempSync(join(tmpdir(), 'inbox-upload-'));
  const projectRoot = join(dir, 'repo');
  const treesRoot = join(projectRoot, 'trees');
  mkdirSync(join(projectRoot, 'inbox'), { recursive: true });
  writeFileSync(join(projectRoot, 'inbox/LEIA-ME.md'), 'instruções');
  mkdirSync(join(treesRoot, 'familia-teste/data'), { recursive: true });
  writeFileSync(join(treesRoot, 'familia-teste/data/arvore.json'), JSON.stringify({ id: 'familia-teste', raiz: 'p001', titulo: 'Teste' }));
  const middleware = uploadMiddleware({ treesRoot, projectRoot });
  const server = createServer((req, res) => middleware(req, res, () => { res.statusCode = 404; res.end('next'); }));
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
  const { port } = server.address();
  const send = (method, target, { body, path, headers = {} } = {}) => new Promise((resolve, reject) => {
    const base = { host: `127.0.0.1:${port}`, origin: `http://127.0.0.1:${port}`, 'x-aidams-upload': '1', 'content-type': 'application/octet-stream' };
    if (path !== undefined) base['x-aidams-path'] = encodeURIComponent(path);
    const req = httpRequest({ host: '127.0.0.1', port, method, path: `/api/inbox/${target}`, headers: { ...base, ...headers } }, (res) => {
      let text = '';
      res.on('data', (chunk) => { text += chunk; });
      res.on('end', () => resolve({ status: res.statusCode, body: text.startsWith('{') ? JSON.parse(text) : text }));
    });
    req.on('error', reject);
    req.end(body);
  });
  try { await run({ send, projectRoot, treesRoot, dir }); }
  finally { server.close(); rmSync(dir, { recursive: true, force: true }); }
}

test('envio grava os bytes na caixa de entrada certa, privado e com subpastas', () => withServer(async ({ send, projectRoot, treesRoot }) => {
  const sent = await send('PUT', 'inicial', { path: 'Certidões/nascimento avó.pdf', body: '%PDF-1.4 conteúdo' });
  assert.equal(sent.status, 201);
  assert.equal(sent.body.estado, 'enviado');
  const file = join(projectRoot, 'inbox/Certidões/nascimento avó.pdf');
  assert.equal(readFileSync(file, 'utf8'), '%PDF-1.4 conteúdo');
  assert.equal(statSync(file).mode & 0o777, 0o600);
  assert.equal(statSync(join(projectRoot, 'inbox/Certidões')).mode & 0o777, 0o700);
  assert.equal((await send('PUT', 'familia-teste', { path: 'foto.jpg', body: 'jpg' })).status, 201);
  assert.ok(existsSync(join(treesRoot, 'familia-teste/inbox/foto.jpg')));
  assert.deepEqual(readdirSync(join(projectRoot, 'inbox/Certidões')), ['nascimento avó.pdf']);
}));

test('nunca substitui: mesmo conteúdo é duplicado, conteúdo diferente é conflito', () => withServer(async ({ send, projectRoot }) => {
  await send('PUT', 'inicial', { path: 'carta.txt', body: 'original' });
  const again = await send('PUT', 'inicial', { path: 'carta.txt', body: 'original' });
  assert.equal(again.status, 200);
  assert.equal(again.body.estado, 'duplicado');
  const other = await send('PUT', 'inicial', { path: 'carta.txt', body: 'outra versão' });
  assert.equal(other.status, 409);
  assert.equal(readFileSync(join(projectRoot, 'inbox/carta.txt'), 'utf8'), 'original');
  assert.deepEqual(readdirSync(join(projectRoot, 'inbox')).sort(), ['LEIA-ME.md', 'carta.txt'], 'sem temporários restantes');
}));

test('lista a caixa de entrada sem as instruções nem arquivos ocultos', () => withServer(async ({ send, projectRoot }) => {
  writeFileSync(join(projectRoot, 'inbox/.DS_Store'), 'x');
  await send('PUT', 'inicial', { path: 'pasta/audio.m4a', body: 'abc' });
  const listed = await send('GET', 'inicial');
  assert.equal(listed.status, 200);
  assert.equal(listed.body.destino, 'inbox/');
  assert.deepEqual(listed.body.arquivos.map((file) => [file.caminho, file.bytes]), [['pasta/audio.m4a', 3]]);
}));

test('recusa caminhos perigosos, links simbólicos e genealogias inexistentes', () => withServer(async ({ send, projectRoot, dir }) => {
  for (const path of ['../fora.txt', 'a/../../fora.txt', '.oculto', 'a//b.txt', '', 'a\\b.txt', 'x\u0000.txt', 'a/'.repeat(13) + 'b']) {
    assert.equal((await send('PUT', 'inicial', { path, body: 'x' })).status, 400, JSON.stringify(path));
  }
  assert.equal(existsSync(join(projectRoot, 'fora.txt')), false);
  mkdirSync(join(dir, 'fora'));
  symlinkSync(join(dir, 'fora'), join(projectRoot, 'inbox/atalho'));
  assert.equal((await send('PUT', 'inicial', { path: 'atalho/x.txt', body: 'x' })).status, 400);
  assert.deepEqual(readdirSync(join(dir, 'fora')), []);
  assert.equal((await send('PUT', 'nao-existe', { path: 'x.txt', body: 'x' })).status, 404);
  assert.equal((await send('PUT', 'Invalida', { path: 'x.txt', body: 'x' })).body, 'next');
}));

test('aceita apenas a própria página, neste computador', () => withServer(async ({ send, projectRoot }) => {
  assert.equal((await send('PUT', 'inicial', { path: 'a.txt', body: 'x', headers: { origin: 'https://exemplo.com' } })).status, 403);
  assert.equal((await send('PUT', 'inicial', { path: 'a.txt', body: 'x', headers: { 'x-aidams-upload': '' } })).status, 403);
  assert.equal((await send('PUT', 'inicial', { path: 'a.txt', body: 'x', headers: { host: 'atacante.exemplo:80', origin: 'http://atacante.exemplo:80' } })).status, 403, 'DNS rebinding');
  assert.equal((await send('GET', 'inicial', { headers: { host: 'atacante.exemplo' } })).status, 403);
  assert.equal((await send('POST', 'inicial', { path: 'a.txt', body: 'x' })).status, 405);
  assert.equal(existsSync(join(projectRoot, 'inbox/a.txt')), false);
}));

test('auxiliares da página: caminhos, ocultos e tamanhos', () => {
  assert.deepEqual(safeSegments(encodeURIComponent('Família/Certidão.pdf')), ['Família', 'Certidão.pdf']);
  assert.equal(safeSegments('%E0%A4%A'), null);
  assert.ok(hidden('fotos/.DS_Store') && hidden('Thumbs.db') && !hidden('fotos/avó.jpg'));
  assert.equal(formatBytes(512), '512 B');
  assert.equal(formatBytes(1536), '1,5 KB');
  assert.equal(formatBytes(5 * 1024 ** 3), '5 GB');
});

test('no contêiner, pedidos do computador chegam pela ponte do Docker; fora dele, só loopback', () => {
  const request = (remoteAddress, host = '127.0.0.1:4321') => ({ socket: { remoteAddress }, headers: { host } });
  assert.ok(localRequest(request('127.0.0.1'), false));
  assert.ok(!localRequest(request('172.17.0.1'), false));
  for (const address of ['172.17.0.1', '::ffff:192.168.65.1', '10.0.2.2']) assert.ok(localRequest(request(address), true), address);
  for (const address of ['8.8.8.8', '172.32.0.1', '::ffff:1.2.3.4', 'fe80::1', undefined]) assert.ok(!localRequest(request(address), true), String(address));
  assert.ok(!localRequest(request('172.17.0.1', 'evil.example:4321'), true));
  assert.ok(!bridgeAddress('192.168.1'));
});
