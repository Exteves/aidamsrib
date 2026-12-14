import assert from 'node:assert/strict';
import test from 'node:test';
import { renderPersonCard } from '../src/lib/person-card.mjs';

const documented = valor => ({ valor, estado: 'documentado' });
const portrait = svg => svg.match(/<svg x="30"[^>]*>([\s\S]*?)<\/svg>/)[1];
const options = { currentYear: 2026 };

test('carta exibe cada afirmação com o próprio estado e mantém qualificadores de data', () => {
  const svg = renderPersonCard({
    nome: documented('Pessoa de exemplo'),
    nascimento: { data: { valor: '1830', estado: 'relato', precisao: 'aproximada' }, local: documented('Paraty') },
    eventos: [{ tipo: 'obito', data: '1901-02-03', local: 'Cunha', estado: 'hipotese' }],
    ocupacao: documented('Ourives'),
    sexo: { valor: 'feminino', estado: 'relato' },
  }, options);
  for (const text of ['c. 1830²', 'Paraty¹', '03/02/1901³', 'Cunha³', 'Ourives¹', 'feminino²']) assert.ok(svg.includes(text), text);
  assert.ok(svg.includes('¹ Documentado') && svg.includes('² Relato') && svg.includes('³ Hipótese'));
});

test('dados ausentes e eventos de registro não produzem nascimento, morte, sexo ou profissão', () => {
  const person = { id: 'p001', nome: documented('Rosa') };
  const svg = renderPersonCard({
    ...person,
    eventos: [{ tipo: 'registro_obito', data: '1930' }, { tipo: 'sepultamento', local: 'Lugar fictício' }],
    afirmacoes_importadas: [{ tipo: 'sexo', valor: 'feminino' }],
    observacoes: ['texto privado de pesquisa'],
  }, options);
  assert.equal(svg, renderPersonCard(person, options));
  assert.doesNotMatch(svg, /1930|Lugar fictício|texto privado|feminino|NASCIMENTO|PROFISSÃO|ÓBITO/);
  assert.equal(portrait(svg), portrait(renderPersonCard({ ...person, nome: documented('Rui') }, options)));
});

test('texto e hipóteses são escapados e a arte não presume época por hipótese', () => {
  const person = { id: 'p001', nome: documented('A & B <script>') };
  const svg = renderPersonCard({ ...person, nascimento: { data: { valor: '1875', estado: 'hipotese' } } }, options);
  assert.match(svg, /A &amp; B &lt;script&gt;/);
  assert.doesNotMatch(svg, /<script>/);
  assert.equal(portrait(svg), portrait(renderPersonCard(person, options)));
  assert.notEqual(portrait(svg), portrait(renderPersonCard({ ...person, nascimento: { data: documented('1875') } }, options)));
});

test('nomes e lugares extensos cabem em linhas adicionais e o SVG cresce', () => {
  const person = { nome: documented('Nome breve') };
  const ordinary = renderPersonCard(person, options);
  const long = renderPersonCard({
    nome: documented('Alexandria '.repeat(22)),
    nascimento: { local: documented('W'.repeat(150)) },
  }, options);
  const height = svg => Number(svg.match(/width="360" height="(\d+)"/)[1]);
  assert.ok(height(long) > height(ordinary));
  assert.ok([...long.matchAll(/textLength="([\d.]+)"/g)].every(m => Number(m[1]) <= 300));
});

test('inteiros no campo valor preservam o ano, e objetos vazios não geram afirmações', () => {
  const person = { nome: documented('Nome de exemplo') };
  const numeric = renderPersonCard({ ...person, nascimento: { data: documented(1875) } }, options);
  assert.equal(numeric, renderPersonCard({ ...person, nascimento: { data: documented('1875') } }, options));
  assert.match(numeric, /1875¹/);
  assert.equal(renderPersonCard({ ...person, nascimento: { data: {}, local: { valor: null } }, ocupacao: {} }, options), renderPersonCard(person, options));
});

test('anos contestados, futuros ou invertidos não definem um traje nem a infância', () => {
  const person = { nome: documented('Nome de exemplo') };
  const neutral = portrait(renderPersonCard(person, options));
  const birth = { data: documented(1875) };
  const death = data => ({ tipo: 'obito', data, estado: 'relato' });
  const cases = [
    { nascimento: birth, eventos: [death('1878'), death('1920')] },
    { nascimento: birth, eventos: [{ tipo: 'nascimento', data: '1876', estado: 'documentado' }, death('1878')] },
    { nascimento: birth, eventos: [death('2100')] },
    { nascimento: birth, eventos: [death('1850')] },
    { nascimento: { data: documented(2099) } },
  ];
  for (const dates of cases) assert.equal(portrait(renderPersonCard({ ...person, ...dates }, options)), neutral);
});

test('profissão e sexo dividem uma linha quando os valores cabem', () => {
  const person = { nome: documented('Pessoa de exemplo'), sexo: documented('feminino') };
  const short = renderPersonCard({ ...person, ocupacao: documented('Docente') }, options);
  const long = renderPersonCard({ ...person, ocupacao: documented('Professora de Ciências e de Matemática do Ensino Fundamental') }, options);
  const labelY = (svg, label) => svg.match(new RegExp('<text x="\\d+" y="(\\d+)"[^>]*>' + label + '</text>'))[1];
  assert.equal(labelY(short, 'PROFISSÃO'), labelY(short, 'SEXO'));
  assert.notEqual(labelY(long, 'PROFISSÃO'), labelY(long, 'SEXO'));
});

test('papel registrado de mãe ou pai e nascimento do filho orientam só a figura', () => {
  const parent = { id: 'p1', nome: documented('Pessoa de exemplo') };
  const child = { id: 'c1', nome: documented('Filha de exemplo'), nascimento: { data: documented('1880') } };
  const filiation = (papel, estado) => ({ tipo: 'filiacao', progenitor: 'p1', filho: 'c1', papel, estado });
  const render = (relations, person = parent) => renderPersonCard(person, { ...options, people: [parent, child], relations });
  const died1880 = sexo => portrait(renderPersonCard({ ...parent, ...(sexo && { sexo: documented(sexo) }), eventos: [{ tipo: 'obito', data: '1880', estado: 'documentado' }] }, options));
  const mother = render([filiation('mae', 'documentado')]);
  assert.equal(portrait(mother), died1880('feminino'));
  assert.equal(portrait(render([filiation('pai', 'relato')])), died1880('masculino'));
  assert.doesNotMatch(mother, /SEXO|[Ff]eminino|1880|Filha/);
  assert.equal(portrait(render([filiation('mae', 'hipotese')])), portrait(renderPersonCard(parent, options)));
  assert.equal(portrait(render([filiation('mae', 'documentado'), filiation('pai', 'documentado')])), died1880());
  assert.equal(portrait(render([filiation('mae', 'documentado')], { ...parent, sexo: documented('masculino') })), died1880());
});
