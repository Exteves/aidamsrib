import { allTrees } from '../lib/genealogies.js';
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, mkdirSync, writeFileSync, symlinkSync, rmSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { Writable } from 'node:stream';
import { createHash } from 'node:crypto';
import { documentMiddleware, resolveDocument, sourceLinks, readEvidence, evidenceForPerson } from '../plugins/local-documents.js';

test('documentos locais: conteúdo, cabeçalhos, erros e confinamento por catálogo', async () => {
  const dir=mkdtempSync(join(tmpdir(),'aidams-docs-'));
  try {
    const root=join(dir,'tree'); mkdirSync(join(root,'data'),{recursive:true});
    writeFileSync(join(root,'data/arvore.json'),JSON.stringify({id:'tree'}));
    writeFileSync(join(root,'original.pdf'),'%PDF-test');
    writeFileSync(join(dir,'outside.txt'),'private');
    symlinkSync(join(dir,'outside.txt'),join(root,'escape.txt'));
    writeFileSync(join(root,'data/fontes.json'),JSON.stringify([{id:'f001',caminho:'original.pdf'}]));
    writeFileSync(join(root,'crop.png'),'crop fixture');
    writeFileSync(join(root,'data/recortes.json'),JSON.stringify([{id:'c001',estado:'revisado',caminho:'crop.png'},{id:'c002',estado:'pendente_renderizacao',caminho:'original.pdf'}]));
    assert.equal(resolveDocument(root,{caminho:'../outside.txt'}),null);
    assert.equal(resolveDocument(root,{caminho:'escape.txt'}),null);
    assert.equal(resolveDocument(root,{caminho:'missing.pdf'}),null);
    assert.equal(sourceLinks(root,{id:'f002',url:'javascript:alert(1)'}).length,0);
    assert.equal(sourceLinks(root,{id:'f001',caminho:'original.pdf',url:'https://example.org/record'},'tree').length,2);
    async function request(url,method='GET') {
      const chunks=[],headers={};
      const res=new Writable({write(chunk,encoding,done){chunks.push(chunk);done();}});
      res.setHeader=(key,value)=>{headers[key]=value;};
      const finished=new Promise((resolve,reject)=>{res.on('finish',resolve);res.on('error',reject);});
      documentMiddleware(dir)({url,method},res,()=>{res.statusCode=999;res.end();});
      await finished;
      return {status:res.statusCode??200,headers,body:Buffer.concat(chunks).toString()};
    }
    const pdf=await request('/trees/tree/documents/f001');
    assert.equal(pdf.status,200);assert.equal(pdf.body,'%PDF-test');
    assert.equal(pdf.headers['Content-Type'],'application/pdf');
    assert.equal(pdf.headers['Cache-Control'],'private, no-store');
    assert.equal((await request('/trees/tree/documents/f001','HEAD')).body,'');
    assert.equal((await request('/trees/tree/documents/f001','POST')).status,405);
    assert.equal((await request('/trees/tree/documents/f099')).status,404);
    assert.equal((await request('/trees/tree/documents/%2e%2e%2foutside.txt')).status,404);
    assert.equal((await request('/people/p001/')).status,999);
    const capture=await request('/trees/tree/excerpts/c001');
    assert.equal(capture.body,'crop fixture'); assert.equal(capture.headers['Content-Type'],'image/png');
    assert.equal((await request('/trees/tree/excerpts/c002')).status,404);
    assert.equal((await request('/trees/tree/excerpts/%2e%2e%2foutside.txt')).status,404);
  } finally { rmSync(dir,{recursive:true,force:true}); }
});

test('fontes têm documento local real ou acervo online, sem copiar originais ao build', () => {
  for (const { root, fontes: sources, slug } of allTrees()) {
  for(const source of sources) {
    const links=sourceLinks(root,source,slug);
    assert.ok(links.length,`${source.id}: sem documento local nem acervo online`);
    if(!source.caminho) continue;
    assert.ok(resolveDocument(root,source),source.id);
    assert.ok(links.some((link)=>link.href===`/trees/${slug}/documents/${source.id}`),source.id);
  }
  }
});


test('recortes revisados: integridade, limites, relações e reutilização por perfil', () => {
  for (const { root, relacoes: relations, fontes: sources } of allTrees()) {
  const records=readEvidence(root);
  const hash=(path)=>createHash('sha256').update(readFileSync(path)).digest('hex');
  assert.equal(new Set(records.map((r)=>r.id)).size,records.length);
  for(const record of records.filter((r)=>r.estado==='revisado')) {
    assert.ok(Number.isInteger(record.pagina_pdf)&&record.pagina_pdf>=1);
    const original=resolveDocument(root,sources.find((s)=>s.id===record.fonte));
    assert.equal(hash(original),record.sha256_original);
    assert.equal(hash(resolveDocument(root,{caminho:record.imagem_origem})),record.sha256_imagem_origem);
    assert.equal(hash(resolveDocument(root,record)),record.sha256_recorte);
    const [x,y,w,h]=record.regiao_pixels;
    assert.ok(x>=0&&y>=0&&w>0&&h>0&&x+w<=record.dimensoes_origem.largura&&y+h<=record.dimensoes_origem.altura);
    for(const id of record.relacoes) {
      const relation=relations.find((r)=>r.id===id);
      assert.ok(relation?.fontes.some((f)=>f.id===record.fonte));
      for(const personId of relation.tipo==='filiacao'?[relation.progenitor,relation.filho]:relation.pessoas) {
        assert.ok(evidenceForPerson(root,personId,relations).some((r)=>r.id===record.id));
      }
    }
  }

  }
});

test('referências antigas a source/ resolvem para inbox/ sem sair da árvore', () => {
  const root = mkdtempSync(join(tmpdir(), 'aidams-inbox-'));
  try {
    mkdirSync(join(root, 'inbox/Exemplo Family'), { recursive: true });
    writeFileSync(join(root, 'inbox/Exemplo Family/voz.m4a'), 'audio');
    assert.equal(resolveDocument(root, { caminho: 'source/Exemplo Family/voz.m4a' }), join(root, 'inbox/Exemplo Family/voz.m4a'));
    assert.equal(resolveDocument(root, { caminho: 'inbox/Exemplo Family/voz.m4a' }), join(root, 'inbox/Exemplo Family/voz.m4a'));
    assert.equal(resolveDocument(root, { caminho: 'source/../../fora.txt' }), null);
    assert.equal(resolveDocument(root, { caminho: 'source/inexistente.pdf' }), null);
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});
