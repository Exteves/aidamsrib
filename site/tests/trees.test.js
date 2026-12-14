import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, mkdirSync, writeFileSync, readFileSync, rmSync, symlinkSync } from 'node:fs';
import { join } from 'node:path';
import { Writable } from 'node:stream';
import { spawnSync } from 'node:child_process';
import { discoverTrees, loadTree, treeRoot } from '../lib/genealogies.js';
import { profileUrl } from '../src/lib/model.js';
import { scopeLocalHref } from '../src/lib/routes.js';
import { documentMiddleware } from '../plugins/local-documents.js';

async function request(root, url) {
  const chunks = [], headers = {};
  const res = new Writable({ write(chunk, encoding, done) { chunks.push(chunk); done(); } });
  res.setHeader = (key, value) => { headers[key] = value; };
  const finished = new Promise((resolve, reject) => { res.on('finish', resolve); res.on('error', reject); });
  documentMiddleware(root)({ url, method: 'GET' }, res, () => { res.statusCode = 999; res.end(); });
  await finished;
  return { status: res.statusCode ?? 200, body: Buffer.concat(chunks).toString(), headers };
}
test('observações recompõem capturas armazenadas uma única vez', () => {
  mkdirSync(new URL('../.local/', import.meta.url), { recursive: true });
  const root = mkdtempSync(new URL('../.local/aidams-captures-', import.meta.url).pathname);
  try {
    const folder = join(root, 'alpha');
    mkdirSync(join(folder, 'data'), { recursive: true });
    const capture = { portal: 'familysearch', cobertura: { descricao: 'Consulta sintética' } };
    const data = { arvore: { id: 'alpha', titulo: 'Família alpha', raiz: 'p001', publicacao_autorizada: false }, pessoas: [{ id: 'p001', nome: { valor: 'Pessoa', estado: 'relato', fontes: [] } }], relacoes: [], fontes: [],
      capturas: [{ id: 'cap-1', ...capture }], observacoes: [{ id: 'o1', captura: 'cap-1' }, { id: 'o2', captura: 'cap-1' }, { id: 'o3', captura: { portal: 'legado' } }] };
    for (const [name, value] of Object.entries(data)) writeFileSync(join(folder, 'data', `${name}.json`), JSON.stringify(value));
    const tree = loadTree('alpha', root);
    assert.deepEqual(tree.observacoes[0].captura, capture);
    assert.notEqual(tree.observacoes[0].captura, tree.observacoes[1].captura);
    assert.deepEqual(tree.observacoes[2].captura, { portal: 'legado' });
    writeFileSync(join(folder, 'data', 'observacoes.json'), JSON.stringify([{ id: 'o9', captura: 'cap-9' }]));
    assert.throws(() => loadTree('alpha', root), /Captura inexistente/);
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});
test('duas árvores com IDs iguais preservam perfis, documentos, recortes e rotas', async () => {
  mkdirSync(new URL('../.local/', import.meta.url), { recursive: true });
  const root = mkdtempSync(new URL('../.local/aidams-trees-', import.meta.url).pathname);
  try {
    assert.deepEqual(discoverTrees(root), []);
    assert.throws(() => discoverTrees(join(root, 'missing')), /Diretório de genealogias não encontrado/);
    for (const slug of ['alpha', 'beta']) {
      const folder = join(root, slug);
      mkdirSync(join(folder, 'data'), { recursive: true });
      const data = { arvore: { id: slug, titulo: `Família ${slug}`, raiz: 'p001', publicacao_autorizada: false }, pessoas: [{ id: 'p001', nome: { valor: `Pessoa privada ${slug}`, estado: 'relato', fontes: [] } }], relacoes: [], fontes: [{ id: 'f001', titulo: 'Original', caminho: 'original.pdf' }], recortes: [{ id: 'c001', fonte: 'f001', pagina_pdf: 1, relacoes: [], descricao: 'Recorte sintético', estado: 'revisado', caminho: 'recorte.png' }] };
      data.fontes[0].registros_vitais = { versao: 1, itens: [{ id: 'birth', tipo: 'nascimento', natureza: 'registro_civil', integridade: 'completo', pessoas: ['p001'], candidatos: [], titular_literal: `Pessoa privada ${slug}`, pagina_pdf: 1, localizador: 'Termo sintético 1', limites: 'Documento fictício, sem comprovação de outros familiares.' }] };
      for (const [name, value] of Object.entries(data)) writeFileSync(join(folder, 'data', `${name}.json`), JSON.stringify(value));
      writeFileSync(join(folder, 'original.pdf'), `%PDF-${slug}`);
      writeFileSync(join(folder, 'recorte.png'), `crop-${slug}`);
    }
    assert.equal(discoverTrees(root).length, 2);
    assert.equal(loadTree('alpha', root).pessoas[0].nome.valor, 'Pessoa privada alpha');
    assert.deepEqual(loadTree('beta', root).tarefas, []);
    assert.equal(profileUrl('p001', 'alpha'), '/trees/alpha/people/p001/');
    assert.notEqual(profileUrl('p001', 'alpha'), profileUrl('p001', 'beta'));
    assert.throws(() => profileUrl('p001'));
    assert.equal(scopeLocalHref('/#f001', 'beta'), '/trees/beta/#f001');
    assert.equal(scopeLocalHref('/documents/f001#page=2', 'beta'), '/trees/beta/documents/f001#page=2');
    assert.equal(scopeLocalHref('https://example.org/', 'beta'), 'https://example.org/');
    assert.equal(scopeLocalHref('/documentos/f001#page=2', 'beta'), '/trees/beta/documents/f001#page=2');
    assert.equal(scopeLocalHref('/arvores/alpha/pessoas/p001/', 'beta'), '/trees/alpha/people/p001/');
    for (const slug of ['alpha', 'beta']) {
      assert.equal((await request(root, `/trees/${slug}/documents/f001`)).body, `%PDF-${slug}`);
      assert.equal((await request(root, `/trees/${slug}/excerpts/c001`)).body, `crop-${slug}`);
    }
    assert.equal((await request(root, '/documents/f001')).status, 409);
    assert.equal((await request(root, '/trees/missing/documents/f001')).status, 404);
    const alphaSources = readFileSync(join(root, 'alpha', 'data/fontes.json'), 'utf8');
    symlinkSync(join(root, 'beta', 'original.pdf'), join(root, 'alpha', 'escape.pdf'));
    writeFileSync(join(root, 'alpha', 'data/fontes.json'), JSON.stringify([{ id: 'f001', caminho: 'escape.pdf' }]));
    assert.equal((await request(root, '/trees/alpha/documents/f001')).status, 404);
    writeFileSync(join(root, 'alpha', 'data/fontes.json'), alphaSources);
    assert.throws(() => treeRoot('../beta', root));
    symlinkSync(join(root, 'beta'), join(root, 'alias'));
    assert.throws(() => treeRoot('alias', root));
    rmSync(join(root, 'alias'));
    const output = join(root, 'build');
    const build = spawnSync(process.execPath, ['node_modules/astro/bin/astro.mjs', 'build', '--outDir', output], { cwd: new URL('../', import.meta.url), env: { ...process.env, NODE_TEST_CONTEXT: '', AIDAMS_TREES_DIR: root }, encoding: 'utf8' });
    assert.equal(build.status, 0, JSON.stringify({error:build.error,signal:build.signal,stdout:build.stdout,stderr:build.stderr}));
    for (const [slug, other] of [['alpha', 'beta'], ['beta', 'alpha']]) {
      const html = readFileSync(join(output, 'trees', slug, 'people/p001/index.html'), 'utf8');
      assert.ok(html.includes(`<title>Carta de Pessoa privada ${slug}</title>`));
      assert.ok(html.includes(`Pessoa privada ${slug}`));
      assert.ok(!html.includes(`Pessoa privada ${other}`));
      assert.ok(html.includes(`/trees/${slug}/?pessoa=p001`));
      assert.ok(readFileSync(join(output, 'trees', slug, 'civil-registry/index.html'), 'utf8').includes('Nenhuma consulta'));
      for (const suffix of ['reports/index.html', 'reports/all/index.html']) {
        const report = readFileSync(join(output, 'trees', slug, suffix), 'utf8');
        assert.ok(report.includes('Relatórios de investigação'));
        assert.ok(report.includes(`Pessoa privada ${slug}`));
        assert.ok(!report.includes(`Pessoa privada ${other}`));
        assert.ok(report.includes(`/trees/${slug}/reports/all/`));
        assert.ok(report.includes('Distribuição geográfica'));
        assert.ok(report.includes('Registros que temos e que faltam'));
        assert.ok(report.includes('data-state="disponivel"'));
        assert.ok(report.includes(`/trees/${slug}/documents/f001#page=1`));
        assert.ok(!report.includes(`/trees/${other}/documents/f001`));
        assert.ok(report.includes('Nenhum item nesta lista'));
      }
    }
    rmSync(join(root, 'beta'), { recursive: true });
    const legacy = await request(root, '/documents/f001');
    assert.equal(legacy.status, 307);
    assert.equal(legacy.headers.Location, '/trees/alpha/documents/f001');
    writeFileSync(join(root, 'alpha', 'data/arvore.json'), JSON.stringify({ id: 'wrong' }));
    assert.throws(() => loadTree('alpha', root), /incompatível/);
  } finally { rmSync(root, { recursive: true, force: true }); }
});
