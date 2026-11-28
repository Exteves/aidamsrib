import { test } from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import { coletarPortal } from '../scripts/coleta-portais.mjs';

const profileText = 'Name • 0 Sources\nPessoa de teste\nSex • 0 Sources\nMale\nParents and Siblings\nADD PARENT\nOther Relationships';
const snap = (more = {}) => ({ titulo: 'Fixture', texto: profileText, links: [], linhas: [], proxima: false, paginacao: true, pagina_selecionada: '1', periodos: ['2026'], periodo_atual: '2026', ...more });
class FakePage {
  constructor(pages) { this.pages = pages; this.at = 0; this.waitChecks = 0; this.visits = []; this.clicks = []; }
  url() { return this.currentUrl; }
  async waitForLoadState() {}
  async goto(url) { this.currentUrl = this.redirect ?? url; this.visits.push(url); this.at = 0; }
  async waitForFunction(fn, args, options) {
    assert.equal(options.polling,250,'Esperas devem funcionar em aba em segundo plano');
    this.waitChecks++;
    if (this.timeout) throw new Error('timeout');
    const text = this.pages[this.at].texto;
    // Run the real readiness predicate against a minimal browser fixture.
    if (args?.kind) {
      const document = { body: {innerText: text}, querySelector: selector => selector === 'main' ? { innerText: text } : selector === 'tbody tr' && this.pages[this.at].linhas.length ? {} : null, querySelectorAll: selector => selector === 'tbody tr' ? this.pages[this.at].linhas.map(row => ({querySelector: () => ({innerText:row.campos[0]})})) : [] };
      const ready = vm.runInNewContext(`(${fn.toString()})(arg)`, { arg: args, document, location: {href: this.currentUrl} });
      if (!ready) throw new Error('fixture ainda incompleta');
    }
    if (args?.ids) {
      const document = { querySelectorAll: selector => selector === 'tbody tr' ? this.pages[this.at].linhas.map(row => ({querySelector: () => ({innerText:row.campos[0]})})) : [] };
      const ready = vm.runInNewContext(`(${fn.toString()})(arg)`, { arg: args, document, URL });
      if (!ready) throw new Error('tabela transitória não carregada');
    }
  }
  async evaluate() { return this.pages[this.at]; }
  locator(selector) {
    const self = this;
    return { count: async () => 0, first() {return this;}, getByRole() {return this;}, async scrollIntoViewIfNeeded() {}, async getAttribute() {return 'true';}, async evaluate() {if (selector.includes('next page')) {self.clicks.push(selector);self.at = Math.min(self.at + 1, self.pages.length - 1);}}, filter() {return this;}, async click() {self.clicks.push(selector);self.at = Math.min(self.at + 1, self.pages.length - 1);} };
  }
}

test('perfis são somente leitura e têm escopo explícito', async () => {
  const page = new FakePage([snap()]);
  const data = await coletarPortal(page, {portal:'familysearch',ids:['ABCD-123','ABCD-123']});
  assert.equal(data.estado,'completa_no_escopo');
  assert.equal(data.paginas.length,1);
  assert.deepEqual(page.clicks,[]);
  assert.equal(page.waitChecks,2);
});
test('sessão expirada para sem tentar login nem capturar senha', async () => {
  const page = new FakePage([snap()]);page.redirect='https://ident.familysearch.org/en/identity/login/';
  const data=await coletarPortal(page,{portal:'familysearch',ids:['ABCD-123','ABCD-124']});
  assert.equal(data.estado,'sessao_expirada');assert.equal(page.visits.length,1);assert.equal(data.paginas.length,0);
});
test('famílias com filhos ainda em placeholder não contam como perfil lido', async () => {
  const page=new FakePage([snap({texto:profileText.replace('ADD PARENT','Children (2)\nADD CHILD\nADD PARENT')})]);
  const data=await coletarPortal(page,{portal:'familysearch',ids:['ABCD-123']});
  assert.equal(data.estado,'incompleta');assert.equal(data.paginas.length,0);
});
test('paginação visita todas as páginas sem pagamentos nem pedidos novos', async () => {
  const page=new FakePage([snap({texto:'Nº da busca',linhas:[{campos:['1'],url:null}],proxima:true}),snap({texto:'Nº da busca',linhas:[{campos:['2'],url:null}],pagina_selecionada:'2'})]);
  const data=await coletarPortal(page,{portal:'civil-registry',secoes:['buscas']});
  assert.equal(data.paginas.length,2);assert.equal(data.estado,'completa_no_escopo');assert.ok(page.clicks.every(c=>c.includes('next page')));
});
test('limite e repetição de páginas não viram cobertura completa', async () => {
  const page=new FakePage([snap({texto:'Nº da busca',linhas:[{campos:['1'],url:null}],proxima:true})]);
  const limited=await coletarPortal(page,{portal:'civil-registry',secoes:['buscas'],maxPaginas:1});
  assert.equal(limited.estado,'incompleta');assert.equal(limited.paginas.length,1);
  const repeated=await coletarPortal(page,{portal:'civil-registry',secoes:['buscas']});
  assert.equal(repeated.estado,'incompleta');assert.ok(repeated.erros.length > 0);
});
test('links de detalhes são limitados e sem link não significa resultado negativo', async () => {
  const page=new FakePage([snap({texto:'Nº da busca',linhas:[{campos:['1','Pendente'],url:null}]})]);
  const data=await coletarPortal(page,{portal:'civil-registry',secoes:['buscas'],detalhes:true});
  assert.equal(data.escopo.itens_sem_link_de_detalhe,1);assert.equal(data.detalhes.length,0);
});
test('IDs, seções e limites inválidos são recusados antes de navegar', async () => {
  const page=new FakePage([snap()]);
  await assert.rejects(coletarPortal(page,{portal:'familysearch',ids:['../login']}));
  await assert.rejects(coletarPortal(page,{portal:'civil-registry',secoes:['pagar']}));
  await assert.rejects(coletarPortal(page,{portal:'familysearch',ids:['ABCD-123'],maxPaginas:0}));
  assert.equal(page.visits.length,0);
});

test('tabela vazia durante paginação não é aceita como página lida', async()=>{const p=new FakePage([snap({texto:'Nº da busca',linhas:[{campos:['1'],url:null}],proxima:true}),snap({texto:'Nº da busca',linhas:[],pagina_selecionada:'2'})]);const d=await coletarPortal(p,{portal:'civil-registry',secoes:['buscas']});assert.equal(d.estado,'incompleta');assert.equal(d.paginas.length,1);});

test('expansão de apresentação familiar é restaurada após capturar', async()=>{
  const p=new FakePage([snap()]);let checked=false;let changes=0;const original=p.locator.bind(p);
  p.locator = selector => {
    const base = original(selector);
    return {
      ...base,
      getByRole(role) {
        return role === 'switch' ? {
          async getAttribute() { return String(checked); },
          async evaluate() { checked = !checked; changes++; }
        } : base;
      }
    };
  };
  const d=await coletarPortal(p,{portal:'familysearch',ids:['ABCD-123']});
  assert.equal(d.estado,'completa_no_escopo');assert.equal(checked,false);assert.equal(changes,2);
});
