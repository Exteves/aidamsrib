import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, symlinkSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import test from 'node:test';
import { printCard, renderCardBack, renderPersonCard } from '../src/lib/person-card.mjs';

const root = fileURLToPath(new URL('../../', import.meta.url));
const sample = join(root, 'examples', 'familia-exemplo');
const script = join(root, 'site/scripts/person-cards.mjs');

test('exportação simula sem gravar e salva a mesma carta do perfil na árvore selecionada', (t) => {
  const temp = mkdtempSync(join(tmpdir(), 'person-card-'));
  t.after(() => rmSync(temp, { recursive: true, force: true }));
  const tree = join(temp, 'familia-exemplo');
  cpSync(join(sample, 'data'), join(tree, 'data'), { recursive: true });
  const archive = join(tree, '.archive');
  const run = (...args) => spawnSync(process.execPath, [script, '--tree', tree, ...args], { encoding: 'utf8' });
  const people = JSON.parse(readFileSync(join(tree, 'data/pessoas.json'), 'utf8'));
  const relations = JSON.parse(readFileSync(join(tree, 'data/relacoes.json'), 'utf8'));
  assert.equal(run().status, 0);
  assert.equal(existsSync(archive), false);
  assert.equal(run('--person', 'ausente', '--write').status, 1);
  assert.equal(run('--person', people[0].id, '--write').status, 0);
  const target = join(archive, 'person-cards');
  assert.deepEqual(readdirSync(target).sort(), [people[0].id + '-verso.svg', people[0].id + '.svg']);
  assert.equal(run('--write').status, 0);
  for (const p of people) {
    const front = renderPersonCard(p, { people, relations });
    assert.equal(readFileSync(join(target, p.id + '.svg'), 'utf8'), front);
    assert.equal(readFileSync(join(target, p.id + '-verso.svg'), 'utf8'), renderCardBack());
  }
  rmSync(target, { recursive: true });
  const outside = join(temp, 'outside');
  mkdirSync(outside);
  symlinkSync(outside, target);
  assert.equal(run('--write').status, 1);
  assert.deepEqual(readdirSync(outside), []);
});

test('exemplos fictícios salvos usam o gerador dos perfis', () => {
  const examples = join(root, 'examples/person-cards');
  for (const p of JSON.parse(readFileSync(join(examples, 'people.json'), 'utf8'))) {
    assert.equal(readFileSync(join(examples, p.id + '.svg'), 'utf8'), renderPersonCard(p));
  }
  assert.equal(readFileSync(join(examples, 'back.svg'), 'utf8'), renderCardBack());
});

test('versão para gráfica tem 63 × 88 mm mais 3 mm de sangria, sem o filete escuro na linha de corte', (t) => {
  const front = renderPersonCard({ id: 'p1', nome: { valor: 'Pessoa de exemplo', estado: 'documentado' } });
  const print = printCard(front);
  assert.match(print, /^<svg xmlns="http:\/\/www\.w3\.org\/2000\/svg" width="69mm" height="94mm" viewBox="-17\.143 -17\.143 394\.286 537\.286">/);
  assert.equal((print.match(/xmlns="http:\/\/www\.w3\.org\/2000\/svg"/g) ?? []).length, 1);
  assert.match(print, /<rect class="card-edge" x="1" y="1" width="358" height="501" fill=/);
  assert.ok(print.includes('>Pessoa de exemplo<'));
  assert.match(printCard(renderCardBack()), /width="69mm"[\s\S]*Até Adão/);
  const temp = mkdtempSync(join(tmpdir(), 'person-card-print-'));
  t.after(() => rmSync(temp, { recursive: true, force: true }));
  const tree = join(temp, 'familia-exemplo');
  cpSync(join(sample, 'data'), join(tree, 'data'), { recursive: true });
  const id = JSON.parse(readFileSync(join(tree, 'data/pessoas.json'), 'utf8'))[0].id;
  assert.equal(spawnSync(process.execPath, [script, '--tree', tree, '--person', id, '--print', '--write'], { encoding: 'utf8' }).status, 0);
  assert.deepEqual(readdirSync(join(tree, '.archive/person-cards')).sort(), [id + '-print.svg', id + '-verso-print.svg', id + '-verso.svg', id + '.svg']);
});
