import { test } from 'node:test';
import assert from 'node:assert/strict';
import { sourcePeople } from '../src/lib/sources.js';
import { sourceContent } from '../lib/source-content.js';
test('shared source deduplicates people without promoting candidate mentions', () => {
  const tree = { pessoas: [{id:'p1', fontes:[{id:'f1'}]}, {id:'p2'}, {id:'p3'}], relacoes:[{progenitor:'p1',filho:'p2',fontes:[{id:'f1'}]}], mencoes:[{id:'m1',fonte:'f1',candidatos:[{pessoa:'p3',estado:'candidata'}]},{id:'m2',fonte:'f1',candidatos:[{pessoa:'p2',estado:'confirmada'}]}] };
  const result = sourcePeople(tree, 'f1');
  assert.deepEqual(result.people.map((p) => p.id), ['p1','p2']);
  assert.deepEqual(result.unresolved.map((m) => m.id), ['m1']);
  assert.equal(sourcePeople(tree, 'f2').people.length, 0);
});
test('transcriptions preserve review status and missing text stays explicit', () => {
  const tree = { root:'/tmp', afirmacoes:[{citacoes:[{fonte:'f1',transcricao:'Texto literal',revisao_visual:{estado:'pendente'}}]}] };
  assert.match(sourceContent(tree,{id:'f1'}).blocks[0].state,/pendente/);
  assert.equal(sourceContent(tree,{id:'f2'}).blocks.length,0);
  assert.equal(sourceContent(tree,{id:'f1',processamento_documental:{manifesto:'missing-file'}}).warnings.length,1);
});

test('observational associations remain visible without confirming mentions', () => {
  const tree = { pessoas:[{id:'p1'}], relacoes:[], observacoes:[{fonte:'f1',pessoas:['p1']}], mencoes:[{id:'m1',fonte:'f1',candidatos:[{pessoa:'p1',estado:'candidata'}]}] };
  const result = sourcePeople(tree, 'f1');
  assert.equal(result.people.length, 1);
  assert.equal(result.unresolved.length, 1);
});

test('audio text is shown as pending and tampering is rejected', async () => {
  const { mkdtempSync, writeFileSync, rmSync } = await import('node:fs');
  const { tmpdir } = await import('node:os');
  const { join } = await import('node:path');
  const { createHash } = await import('node:crypto');
  const root = mkdtempSync(join(tmpdir(), 'audio-source-'));
  const hash = (s) => createHash('sha256').update(s).digest('hex');
  try {
    writeFileSync(join(root, 'audio.wav'), 'original');
    writeFileSync(join(root, 'text.txt'), '[0–1 s] Maria');
    writeFileSync(join(root, 'manifest.json'), JSON.stringify({ fonte:'f1', estado:'processado_nao_revisado', original_sha256:hash('original'), transcricao:'text.txt', arquivos:[{caminho:'text.txt',sha256:hash('[0–1 s] Maria')}] }));
    const source = { id:'f1', caminho:'audio.wav', processamento_audio:{manifesto:'manifest.json'} };
    assert.match(sourceContent({root}, source).blocks[0].state, /auditiva pendente/);
    writeFileSync(join(root, 'text.txt'), 'alterado');
    const invalid = sourceContent({root}, source);
    assert.equal(invalid.blocks.length, 0);
    assert.match(invalid.warnings[0], /integridade inválida/);
  } finally { rmSync(root, {recursive:true,force:true}); }
});
