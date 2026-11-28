import test from 'node:test';
import assert from 'node:assert/strict';
import { ancestorIds, rankTasks, isActive, matchesTask, destinationHref } from '../src/lib/research.js';

test('sugestões seguem ascendência registrada sem incluir cônjuges ou entrar em ciclos', () => {
  const ancestors = ancestorIds('root', [
    { tipo: 'filiacao', filho: 'root', progenitor: 'parent', natureza: 'adotiva' },
    { tipo: 'filiacao', filho: 'parent', progenitor: 'grandparent', estado: 'hipotese' },
    { tipo: 'uniao', pessoas: ['parent', 'spouse'] },
    { tipo: 'filiacao', filho: 'grandparent', progenitor: 'root' }
  ]);
  assert.deepEqual([...ancestors], ['parent', 'grandparent']);
  const tasks = [
    { id: 'collateral', pessoas: ['spouse'], prioridade: 'alta', estado: 'aberta' },
    { id: 'ancestor-low', pessoas: ['grandparent'], prioridade: 'baixa', estado: 'aberta' },
    { id: 'ancestor-high', pessoas: ['parent'], prioridade: 'alta', estado: 'aberta' },
    { id: 'closed', pessoas: ['parent'], prioridade: 'alta', estado: 'concluida' }
  ];
  assert.deepEqual(rankTasks(tasks.filter(isActive), ancestors).map((t) => t.id), ['ancestor-high', 'ancestor-low', 'collateral']);
  assert.equal(tasks[0].id, 'collateral');
  assert.deepEqual(rankTasks([], ancestors), []);
});

test('links dos destinos permitem HTTPS e rotas locais, sem scripts ou credenciais', () => {
  assert.equal(destinationHref('/documents/f001'), '/documents/f001');
  assert.equal(destinationHref('https://www.familysearch.org/en/search/'), 'https://www.familysearch.org/en/search/');
  for (const url of ['javascript:alert(1)', '//example.org', '/\\example.org', 'https://user:password@example.org', '/\nexample.org', null]) assert.equal(destinationHref(url), null);
});

test('filtros combinam acentos, prioridade, situação e ascendência; encerradas não reaparecem por busca', () => {
  const task = { search: 'José — certidão em São Paulo', priority: 'alta', status: 'concluida', active: false, ancestor: true };
  assert.equal(matchesTask(task, { query: 'jose' }), false);
  assert.equal(matchesTask(task, { query: ' SAO PAULO ', status: 'concluida', priority: 'alta', ancestorsOnly: true }), true);
  assert.equal(matchesTask(task, { status: 'todas', priority: 'baixa' }), false);
  assert.equal(matchesTask({ ...task, ancestor: false }, { status: 'todas', ancestorsOnly: true }), false);
  assert.equal(matchesTask({ ...task, active: true, status: 'bloqueada' }), true);
});
