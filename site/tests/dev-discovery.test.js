import { test } from 'node:test';
import assert from 'node:assert/strict';
import { cpSync, mkdirSync, mkdtempSync, rmSync, symlinkSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { dev } from 'astro';

// Exercise the ordinary configuration with no trees-directory environment override.
// Build-only tests with AIDAMS_TREES_DIR cannot detect SSR discovery failures.
test('desenvolvimento encontra a árvore no diretório padrão, sem variável de ambiente', { timeout: 45000 }, async () => {
  const site = fileURLToPath(new URL('../', import.meta.url));
  mkdirSync(join(site, '.local'), { recursive: true });
  const workspace = mkdtempSync(join(site, '.local', 'dev-discovery-'));
  const app = join(workspace, 'site');
  mkdirSync(app);
  for (const name of ['src', 'lib', 'plugins', 'astro.config.mjs', 'package.json']) cpSync(join(site, name), join(app, name), { recursive: true });
  symlinkSync(join(site, 'node_modules'), join(app, 'node_modules'), 'dir');
  const folder = join(workspace, 'trees', 'synthetic-example', 'data');
  mkdirSync(folder, { recursive: true });
  for (const [name, value] of Object.entries({ arvore: { id: 'synthetic-example', titulo: 'Genealogia fictícia de exemplo', raiz: 'p001' }, pessoas: [{ id: 'p001', nome: { valor: 'Pessoa fictícia', estado: 'relato' } }], relacoes: [], fontes: [] })) writeFileSync(join(folder, `${name}.json`), JSON.stringify(value));
  const saved = Object.fromEntries(['AIDAMS_TREES_DIR', 'AIDAMS_ARVORES_DIR'].map((key) => [key, process.env[key]]));
  for (const key of Object.keys(saved)) delete process.env[key];
  let server;
  try {
    server = await dev({ root: app, server: { host: '127.0.0.1', port: 0 }, logLevel: 'silent' });
    assert.equal(process.env.AIDAMS_TREES_DIR, undefined, 'Carregar a configuração não deve persistir um diretório calculado no ambiente do servidor');
    const base = `http://127.0.0.1:${server.address.port}`;
    const response = await fetch(base, { signal: AbortSignal.timeout(15000) });
    const html = await response.text();
    assert.equal(response.status, 200, html.slice(0, 500));
    assert.ok(html.includes('>Pessoa fictícia</a>'), 'O catálogo deve exibir o nome da pessoa raiz da árvore descoberta');
    assert.ok(!html.includes('Genealogia fictícia de exemplo'));
    assert.ok(!html.includes('Nenhuma genealogia cadastrada'));
    const profile = await fetch(`${base}/trees/synthetic-example/people/p001/`, { signal: AbortSignal.timeout(15000) });
    assert.equal(profile.status, 200);
    assert.ok((await profile.text()).includes('Pessoa fictícia'));
  } finally {
    await server?.stop();
    for (const [key, value] of Object.entries(saved)) { if (value === undefined) delete process.env[key]; else process.env[key] = value; }
    rmSync(workspace, { recursive: true, force: true });
  }
});
