import { test } from 'node:test';
import assert from 'node:assert/strict';
import { perspective, connectionsFor, sectorLabelBox, readingZoom, normalizeSearch, readableCountryPlace } from '../src/lib/tree-navigation.js';

test('rótulos do leque permanecem dentro dos seus setores em todas as gerações', () => {
  for (let generation = 0; generation < 7; generation++) {
    for (let index = 0; index < 2 ** generation; index++) {
      const start = Math.PI * index / 2 ** generation + .006, end = Math.PI * (index + 1) / 2 ** generation - .006;
      const inner = generation * 3, outer = (generation + 1) * 3 - .07;
      const box = sectorLabelBox(inner, outer, start, end);
      assert.ok(box.width > 0 && box.height > 0);
      for (const dx of [-.5,.5]) for (const dy of [-.5,.5]) {
        const x = box.x + dx * box.width, y = box.y + dy * box.height;
        assert.ok(Math.hypot(x,y) >= inner && Math.hypot(x,y) <= outer);
        assert.ok(Math.atan2(y,x) >= start && Math.atan2(y,x) <= end);
      }
    }
  }
});
test('zoom guiado reserva largura de leitura sem remover a visão completa', () => {
  for (const viewport of [280,350,1200]) {
    const zoom = readingZoom(2.5, viewport, 40);
    const rendered = 2.5 * viewport / 40 * zoom;
    assert.ok(rendered >= Math.min(340, viewport - 24) - .01);
    assert.ok(rendered / 768 * 40 >= 12);
  }
  assert.equal(readingZoom(.001, 350, 40), 160);
});
test('contexto preserva filiações alternativas, adotivas e papéis não identificados', () => {
  const relations = [{id:'r1',tipo:'filiacao',progenitor:'a',filho:'p',papel:'mae',natureza:'adotiva',estado:'relato'},{id:'r2',tipo:'filiacao',progenitor:'b',filho:'p',papel:'mae',estado:'hipotese'},{id:'r3',tipo:'filiacao',progenitor:'p',filho:'c',estado:'relato'},{id:'r4',tipo:'uniao',pessoas:['p','u'],estado:'documentado'}];
  const connections = connectionsFor('p',relations);
  assert.deepEqual(connections.map((item) => item.id),['a','b','c','u']);
  assert.equal(connections[0].relation.natureza,'adotiva');
  assert.equal(connections[1].relation.estado,'hipotese');
  assert.equal(connectionsFor('c',relations)[0].role,'Progenitor');
  assert.equal(normalizeSearch('Álvaro'),'alvaro');
});

test('país explícito tem alternativa textual sem criar bandeira para local desconhecido', () => {
  const birth = { place: '🇧🇷 São Paulo, Brasil · relato', flag: '🇧🇷', country: 'BR' };
  assert.equal(readableCountryPlace(birth, false), '[BR] São Paulo, Brasil · relato');
  assert.equal(readableCountryPlace(birth, true), birth.place);
  assert.equal(readableCountryPlace({place:'Local desconhecido',flag:'',country:null},false),'Local desconhecido');
});

test('perspectivas separam naturezas explícitas sem apagar alternativas ou inferir filiação', () => {
  const rows = ['biológica e registral', 'de criação', 'genética', null, 'socioafetiva', 'biológica'].map((natureza, i) =>
    ({ tipo: 'filiacao', natureza, estado: i === 5 ? 'hipotese' : 'documentado', progenitor: String(i), filho: 'raiz' }));
  rows.push({ tipo: 'uniao', pessoas: ['raiz', 'u'] });
  const ids = (key) => connectionsFor('raiz', perspective(rows, key)).map((x) => x.id);
  assert.deepEqual(ids('biologica'), ['0', '2', 'u']);
  assert.deepEqual(ids('registral'), ['0', 'u']);
  assert.deepEqual(ids('afetiva'), ['1', '4', 'u']);
  assert.deepEqual(ids('investigativa'), ['0', '1', '2', '3', '4', '5', 'u']);
});
