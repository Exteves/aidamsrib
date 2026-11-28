import { test } from 'node:test';
import assert from 'node:assert/strict';
import { allTrees } from '../lib/genealogies.js';
import { ancestorSlots, compactLandscape, fanAngles, landscapePosition } from '../src/lib/model.js';
const relation=(progenitor,filho,papel)=>({tipo:'filiacao',progenitor,filho,papel});
test('slots preservam lados, desconhecidos e ancestrais compartilhados',()=>{
  const relations=[relation('father','root','pai'),relation('mother','root','mae'),relation('shared','father','pai'),relation('shared','mother','pai')];
  const slots=ancestorSlots('root',relations,3);
  assert.equal(slots.length,7);
  assert.equal(slots.find((s)=>s.path==='r0').id,'father');
  assert.equal(slots.find((s)=>s.path==='r1').id,'mother');
  assert.equal(slots.filter((s)=>s.id==='shared').length,2);
  assert.equal(slots.find((s)=>s.path==='r01').id,null);
  assert.ok(fanAngles(slots.find((s)=>s.path==='r0')).start>=Math.PI/2);
  assert.ok(fanAngles(slots.find((s)=>s.path==='r1')).end<=Math.PI/2);
  assert.ok(landscapePosition(slots[1],3).x>0);
});
test('não adivinha papéis; filiação ambígua e ciclos não passam silenciosamente',()=>{
  assert.equal(ancestorSlots('r',[relation('a','r',undefined)],2)[1].id,null);
  assert.equal(ancestorSlots('r',[relation('a','r','pai'),relation('b','r','pai')],2)[1].id,null);
  assert.throws(()=>ancestorSlots('r',[relation('r','r','pai')],3),/Ciclo/);
});
test('Landscape conserva ocorrências e encerra a expansão depois de cada lacuna', () => {
  const relations = [
    relation('father', 'root', 'pai'), relation('mother', 'root', 'mae'),
    relation('shared', 'father', 'pai'), relation('shared', 'mother', 'pai'),
  ];
  const slots = ancestorSlots('root', relations, 7);
  const nodes = compactLandscape(slots);
  assert.equal(nodes.length, 11);
  assert.equal(nodes.filter((node) => node.id === 'shared').length, 2);
  assert.equal(nodes[0].y, 0);
  const parents = nodes.filter((node) => node.generation === 1);
  assert.equal(parents[0].y + parents[1].y, 0);
  for (const gap of nodes.filter((node) => !node.id)) {
    assert.ok(!nodes.some((node) => node.path !== gap.path && node.path.startsWith(gap.path)));
  }
  assert.equal(slots.length, 127);
});
test('dados reais têm IDs válidos e ascendência sem ciclos para cada centro',()=>{
  for (const { pessoas, relacoes } of allTrees()) {
  const ids=new Set(pessoas.map((p)=>p.id)); assert.equal(ids.size,pessoas.length);
  for(const r of relacoes) for(const id of r.tipo==='filiacao'?[r.progenitor,r.filho]:r.pessoas??[]) assert.ok(ids.has(id),`${r.id}: ${id}`);
  for(const p of pessoas) assert.doesNotThrow(()=>ancestorSlots(p.id,relacoes,7));

  }
});

test('nascimento mantém precisão, confiança e país explícito', async () => {
  const { birthSummary } = await import('../src/lib/model.js');
  const known = birthSummary({nascimento:{data:{valor:'1901-02-03',estado:'relato'},local:{valor:'Curitiba, Paraná, Brasil',estado:'hipotese'}}});
  assert.equal(known.country,'BR');
  assert.ok(known.flag);
  assert.equal(known.date,'03/02/1901 · relato');
  assert.match(known.place,/hipotese/);
  assert.equal(birthSummary({nascimento:{data:{valor:'1917'},local:{valor:'São Paulo'}}}).country,null);
  assert.equal(birthSummary({nascimento:{data:{valor:'1917'}}}).date,'1917');
  assert.equal(birthSummary({}).flag,'');
  assert.match(birthSummary({}).place,/desconhecido/);
});
