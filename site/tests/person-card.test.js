import assert from 'node:assert/strict';
import test from 'node:test';
import { renderCardBack, renderPersonCard } from '../src/lib/person-card.mjs';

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
  for (const text of ['>c. 1830<', '>PARATY<', '>03/02/1901 (?), Cunha (?)<', '>Ourives<', 'class="sex-feminino"']) assert.ok(svg.includes(text), text);
  assert.doesNotMatch(svg, />ÓBITO<|>SEXO<|>feminino</);
  assert.doesNotMatch(svg, /[¹²³⁴]/);
  for (const text of ['Paraty (Documentado)', '1830 (Relato)', 'Cunha (Hipótese)']) assert.ok(svg.includes(text), text);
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
  assert.doesNotMatch(svg, /1930|Lugar fictício|texto privado|feminino|>PROFISSÃO<|>ÓBITO<|Local do óbito/);
  assert.ok(svg.includes('>Data desconhecida<') && svg.includes('>LOCAL DESCONHECIDO<'));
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

test('a carta tem tamanho fixo e reduz o texto longo até caber', () => {
  const size = svg => svg.match(/^<svg[^>]*width="(\d+)" height="(\d+)"/).slice(1).join('x');
  const ordinary = renderPersonCard({ nome: documented('Nome breve') }, options);
  const long = renderPersonCard({
    nome: documented('Alexandria '.repeat(22)),
    nascimento: { data: documented('1850-01-02'), local: documented('W'.repeat(150)) },
    ocupacao: documented('Professora de Ciências e de Matemática '.repeat(6)),
    sexo: documented('feminino'),
    eventos: [{ tipo: 'obito', data: '1920', local: 'Lugar '.repeat(40), estado: 'documentado' }],
    resumo_vida: documented('Viveu muitos anos ensinando e viajando pelo sertão. '.repeat(12)),
    conquistas: Array.from({ length: 8 }, (_, i) => documented(`Conquista longa número ${i} com descrição extensa`)),
  }, options);
  assert.equal(size(ordinary), '360x660');
  assert.equal(size(long), size(ordinary));
  assert.equal(size(renderCardBack()), size(ordinary));
  for (const [tag] of long.matchAll(/<text [^>]*textLength[^>]*>/g)) {
    const attr = name => tag.match(new RegExp(` ${name}="([^"]+)"`))?.[1];
    const [x, y, length] = ['x', 'y', 'textLength'].map(name => Number(attr(name)));
    const start = { middle: x - length / 2, end: x - length }[attr('text-anchor')] ?? x;
    assert.ok(start >= 30 && start + length <= 330, `texto fora da borda em ${x},${y}`);
    assert.ok(y < 646, `texto abaixo da borda em ${y}`);
  }
  assert.match(long, /…</);
  const nameSize = svg => Number(svg.match(/font-size="([\d.]+)"[^>]*font-weight="bold" text-anchor="middle"/)[1]);
  assert.ok(nameSize(long) < nameSize(ordinary));
});

test('nascimento fica no topo: estrela e data à esquerda, local à direita', () => {
  const svg = renderPersonCard({ nome: documented('Pessoa'), nascimento: { data: documented('1890-05-04'), local: documented('Paraty') } }, options);
  const date = svg.match(/<text x="([\d.]+)" y="([\d.]+)"[^>]*>04\/05\/1890</);
  const place = svg.match(/<text x="([\d.]+)" y="([\d.]+)"[^>]*text-anchor="end"[^>]*>PARATY</);
  assert.ok(date && place && Number(date[2]) < 60 && Number(place[2]) < 60);
  assert.ok(Number(date[1]) < Number(place[1]));
  assert.match(svg, /<path d="M58\.00 /);
});

test('inteiros no campo valor preservam o ano, e objetos vazios não geram afirmações', () => {
  const person = { nome: documented('Nome de exemplo') };
  const numeric = renderPersonCard({ ...person, nascimento: { data: documented(1875) } }, options);
  assert.equal(numeric, renderPersonCard({ ...person, nascimento: { data: documented('1875') } }, options));
  assert.match(numeric, />1875</);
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

test('profissão leva o ícone e o sexo vira símbolo na mesma linha; a profissão longa quebra na própria coluna', () => {
  const person = { nome: documented('Pessoa de exemplo'), sexo: documented('feminino') };
  const short = renderPersonCard({ ...person, ocupacao: documented('Docente') }, options);
  const long = renderPersonCard({ ...person, ocupacao: documented('Professora de Ciências e de Matemática do Ensino Fundamental') }, options);
  const at = (svg, mark) => Number(svg.match(new RegExp('class="' + mark + '" transform="translate\\([\\d.]+ ([\\d.]+)\\)'))[1]);
  for (const svg of [short, long]) {
    assert.ok(Math.abs(at(svg, 'icon-profissao') - at(svg, 'sex-feminino')) < 4);
    assert.doesNotMatch(svg, />PROFISSÃO<|>SEXO</);
  }
  assert.ok(/Professora[^<]*<\/text><text x="46"/.test(long));
  const doubtful = renderPersonCard({ ...person, sexo: { valor: 'masculino', estado: 'hipotese' } }, options);
  assert.ok(doubtful.includes('class="sex-masculino"') && doubtful.includes('>(?)<'));
  assert.ok(renderPersonCard({ ...person, sexo: documented('intersexo') }, options).includes('>intersexo<'));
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

test('rodapé traz o local do óbito e a cruz só com fé cristã registrada', () => {
  const person = { id: 'p1', nome: documented('Pessoa de exemplo'), eventos: [{ tipo: 'obito', data: '1901', local: 'Cunha', estado: 'documentado' }] };
  const cross = svg => /<path d="M[\d.]+ [\d.]+h3\.2v4\.2/.test(svg);
  const plain = renderPersonCard(person, options);
  assert.ok(plain.includes('>1901, Cunha<') && !cross(plain));
  assert.doesNotMatch(plain, />ÓBITO</);
  const baptized = { ...person, eventos: [...person.eventos, { tipo: 'batismo', data: '1840', estado: 'documentado' }] };
  assert.ok(cross(renderPersonCard(baptized, options)));
  assert.ok(cross(renderPersonCard({ ...person, religiao: documented('Católica') }, options)));
  assert.ok(cross(renderPersonCard({ ...person, ocupacao: documented('Padre') }, options)));
  assert.ok(!cross(renderPersonCard({ ...person, religiao: { valor: 'Católica', estado: 'hipotese' } }, options)));
  const living = renderPersonCard({ ...baptized, eventos: [{ tipo: 'batismo', data: '1990', estado: 'documentado' }] }, options);
  assert.ok(!cross(living) && !living.includes('Data e local desconhecidos'));
  assert.ok(renderPersonCard({ nome: documented('X'), estado_vital: documented('Falecida') }, options).includes('>Data e local desconhecidos<'));
});

test('verso do baralho traz a marca', () => {
  const back = renderCardBack();
  assert.ok(back.includes('Até Adão') && back.includes('AIDAM’S RIB'));
});

test('traços físicos registrados mudam a figura e aparecem na linha do olho', () => {
  const person = { id: 'p1', nome: documented('Pessoa de exemplo') };
  const neutral = renderPersonCard(person, options);
  assert.doesNotMatch(neutral, /icon-aparencia/);
  // Without sex or traits the hair still shows, in ink, over the paper-toned face.
  assert.ok(portrait(neutral).includes('M133 128q-16-6-17-24'));
  const traits = {
    cor_cabelo: documented('ruivo'), tipo_cabelo: documented('cacheado'), cor_olhos: documented('azuis'),
    cor_pele: documented('parda'), pelos_faciais: documented('barba'), estatura: documented('1,70 m'),
    sinais_particulares: { valor: 'cicatriz na testa', estado: 'hipotese' },
  };
  const svg = renderPersonCard({ ...person, caracteristicas_fisicas: traits }, options);
  const art = portrait(svg);
  for (const colour of ['#a4532c', '#4f7fa6', '#c8956a']) assert.ok(art.includes(colour), colour);
  assert.ok(art.includes('M150 113q3 16 14 24'), 'barba');
  assert.ok(svg.includes('class="icon-aparencia"') && !svg.includes('APARÊNCIA'));
  const text = [...svg.matchAll(/<text [^>]*>([^<]*)<\/text>/g)].map(m => m[1]).join(" ");
  assert.ok(text.includes("Cabelo ruivo, cacheado · olhos azuis · pele parda") && text.includes("cicatriz na testa (?)"), text);
  assert.ok(svg.includes('cor pele — parda (Documentado)'));
  const doubtful = renderPersonCard({ ...person, caracteristicas_fisicas: { cor_cabelo: { valor: 'ruivo', estado: 'hipotese' } } }, options);
  assert.equal(portrait(doubtful), portrait(neutral));
  assert.ok(doubtful.includes('ruivo (?)'));
});

test('resumo da vida e conquistas ficam no corpo da carta, sem esconder profissões nem o óbito do rodapé', () => {
  const person = {
    nome: documented('Pessoa de exemplo'),
    ocupacao: documented('Padre; proprietário; professor'),
    eventos: [{ tipo: 'obito', data: '1930', estado: 'documentado' }, { tipo: 'ocupacao', valor: 'Lavrador', estado: 'relato' }],
    resumo_vida: { valor: 'Lecionou na Escola Normal e administrou as terras da família.', estado: 'relato', fontes: [] },
    conquistas: [documented('Nomeado lente da Escola Normal'), { valor: 'Fundou a escola da vila', estado: 'hipotese' }, null, documented(' ')],
  };
  const svg = renderPersonCard(person, options);
  const text = [...svg.matchAll(/<text [^>]*>([^<]*)<\/text>/g)].map(m => m[1]).join(' ');
  for (const icon of ['icon-profissao', 'icon-vida', 'icon-conquista']) assert.ok(svg.includes(`class="${icon}"`), icon);
  assert.ok(!/PROFISS|VIDA|CONQUISTA|APARÊNCIA/.test(text), text);
  assert.ok(text.includes('Padre; proprietário; professor · Lavrador'), text);
  assert.ok(text.includes('Fundou a escola da vila (?)'), text);
  assert.match(svg, /font-style="italic"[^>]*>Lecionou/);
  for (const d of ['Resumo da vida — Lecionou na Escola Normal e administrou as terras da família. (Relato)', 'Conquista — Fundou a escola da vila (Hipótese)']) assert.ok(svg.includes(d), d);
  const single = renderPersonCard({ nome: documented('X'), ocupacao: documented('Costureira'), conquistas: [documented('Abriu oficina')] }, options);
  assert.ok(single.includes('class="icon-profissao"') && single.includes('class="icon-conquista"'));
  const crowded = renderPersonCard({ ...person, resumo_vida: documented('Texto longo da vida. '.repeat(60)) }, options);
  assert.ok(crowded.includes('>01/01/1930<') || crowded.includes('>1930<'));
  assert.ok(/>Padre; proprietário;/.test(crowded) && /Lecionou|Texto longo/.test(crowded) && crowded.includes('…'));
  assert.doesNotMatch(renderPersonCard({ nome: documented('X') }, options), /icon-vida|icon-profissao|icon-conquista/);
});
