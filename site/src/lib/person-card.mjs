import { formatDate } from './model.js';
import { renderCardArt } from './person-card-art.mjs';

const ink = '#332b25';
const paper = '#f5e7c8';
const evidence = {
  documentado: ['¹', 'Documentado'],
  relato: ['²', 'Relato'],
  hipotese: ['³', 'Hipótese'],
  nao_avaliada: ['⁴', 'Sem avaliação'],
};
// Documented and reported facts may shape the illustration; hypotheses may not.
const reliable = new Set(['documentado', 'relato']);

function fact(raw, inheritedState) {
  const atom = raw && typeof raw === 'object' ? raw.valor : raw;
  const value = Number.isSafeInteger(atom) ? String(atom) : atom;
  if (typeof value !== 'string' || !value.trim()) return null;
  const state = raw?.estado ?? inheritedState;
  return { value: value.trim(), state: Object.hasOwn(evidence, state) ? state : 'nao_avaliada' };
}

function dateFact(raw, event) {
  const date = fact(raw, event?.estado);
  if (!date) return null;
  const precision = raw?.precisao ?? event?.precisao_data;
  const value = /^(aproximad[ao]|estimad[ao])$/.test(precision) && /^\d{4}(?:-\d{2}){0,2}$/.test(date.value)
    ? `c. ${formatDate(date.value)}` : formatDate(date.value);
  return { ...date, value };
}

function eventFacts(event) {
  if (typeof event === 'string') return [dateFact(event)].filter(Boolean);
  return [dateFact(event?.data ?? event?.data_literal, event), fact(event?.local ?? event?.local_literal, event?.estado)].filter(Boolean);
}

// Only recorded life events can date the allegory: the person's own, or the
// birth of a child they took part in as a parent. Dates of certificates,
// burials, other relatives and imported alternatives have other meanings.
function usableYear(raw, event) {
  const date = fact(raw, event?.estado);
  if (!date || !reliable.has(date.state)) return null;
  const match = /^(?:(?:c\.|ca\.|cerca de|aprox\.?)\s*)?(\d{4})(?:-\d{2}){0,2}$/i.exec(date.value);
  return match ? Number(match[1]) : null;
}

function recordedYears(events) {
  return [...new Set(events.map(e => usableYear(e?.data ?? e?.data_literal ?? e, e)).filter(Boolean))];
}

function lifeEvents(person, type) {
  const events = Array.isArray(person?.eventos) ? person.eventos : [];
  return [person?.[type], ...events.filter(e => e?.tipo === type)].filter(Boolean);
}

function sexOf(value) {
  const text = String(value ?? '').trim().toLocaleLowerCase('pt-BR');
  if (/^(f|feminin[oa]|female|mulher)$/.test(text)) return 'feminino';
  if (/^(m|masculin[oa]|male|homem)$/.test(text)) return 'masculino';
  return '';
}

// A documented or reported role of mother or father records the person's sex,
// and the birth of that child places the person in adult life. Neither is
// printed as a new claim: both only guide the illustration.
function parentage(person, { people = [], relations = [] }) {
  const roles = new Set();
  const childBirths = [];
  if (typeof person.id !== 'string' || !Array.isArray(relations)) return { sex: '', childBirths };
  for (const relation of relations) {
    if (relation?.tipo !== 'filiacao' || relation.progenitor !== person.id || !reliable.has(relation.estado)) continue;
    if (relation.papel === 'mae') roles.add('feminino');
    if (relation.papel === 'pai') roles.add('masculino');
    const child = Array.isArray(people) ? people.find(p => p?.id === relation.filho) : null;
    const years = child ? recordedYears(lifeEvents(child, 'nascimento')) : [];
    if (years.length === 1) childBirths.push(years[0]);
  }
  return { sex: roles.size === 1 ? [...roles][0] : '', childBirths };
}

function artworkPeriod(births, deaths, events, currentYear, childBirths) {
  const birthYears = recordedYears(births);
  const deathYears = recordedYears(deaths);
  const [birth] = birthYears;
  const [death] = deathYears;
  const end = death ?? currentYear;
  if (birthYears.length > 1 || deathYears.length > 1 || birth > end || end > currentYear) {
    return { era: 'unknown', child: false };
  }
  let year = birth ? Math.min(birth + 25, end) : null;
  if (!year) {
    // Without a birth year, the earliest record of adult life sets the period.
    const adult = recordedYears(events.filter(e => ['casamento', 'casamento_registrado', 'ocupacao', 'residencia_habitual'].includes(e.tipo)));
    const anchors = [death, ...(adult.length === 1 ? adult : []), ...childBirths].filter(Boolean);
    if (anchors.length) year = Math.min(...anchors);
  }
  let era = 'unknown';
  if (year && year <= currentYear) {
    if (year < 1800) era = 'early';
    else if (year < 1900) era = 'nineteenth';
    else if (year < 1945) era = 'early-modern';
    else if (year < 1980) era = 'mid-century';
    else era = 'contemporary';
  }
  return { era, child: Boolean(birth && end - birth < 16) };
}

function xml(value) {
  return value.replace(/[^\t\n\r\u0020-\uD7FF\uE000-\uFFFD\u{10000}-\u{10FFFF}]/gu, '').replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');
}

// Approximate serif advances for line breaks. Each line also gets an explicit
// advance in SVG so font substitution cannot overflow the printed border.
function advance(char) {
  if (/[\p{Mark}]/u.test(char)) return 0;
  if (/[ ilI.,'’¹²³⁴]/.test(char)) return 0.32;
  if (/[mwMW@%]/.test(char)) return 0.88;
  if (/\p{Uppercase_Letter}/u.test(char)) return 0.68;
  if (/\p{Script=Latin}|\p{Number}/u.test(char)) return 0.53;
  return 1;
}
function textWidth(text, size) {
  return [...text].reduce((sum, char) => sum + advance(char), 0) * size;
}
function wrap(text, size, width) {
  const lines = [];
  let current = '';
  for (const word of text.split(/\s+/u)) {
    const joined = current ? current + ' ' + word : word;
    if (textWidth(joined, size) <= width) {
      current = joined;
      continue;
    }
    if (current) lines.push(current);
    current = '';
    for (const char of word) {
      if (current && textWidth(current + char, size) > width) {
        lines.push(current);
        current = '';
      }
      current += char;
    }
  }
  if (current) lines.push(current);
  return lines;
}

function leafCorner(x, y, flip) {
  return `<g transform="translate(${x} ${y}) scale(${flip} 1)" fill="none" stroke="${ink}" stroke-width="1.3" stroke-linecap="round">
    <path d="M0 31V7Q0 0 7 0h24M5 25Q6 8 25 5M8 15Q4 12 5 7q6 1 6 5m1 0q1-8 9-8-1 6-9 8M5 25q8-3 10-11-8 3-10 11Z"/>
    <circle cx="27" cy="5" r="1.25" fill="${ink}"/></g>`;
}

function sectionRule(y) {
  return `<g stroke="#9d835a" fill="none"><path d="M27 ${y}H165m30 0h138"/><path d="m171 ${y} 4-2 5 2-5 2Zm9 0 5-2 4 2-4 2Z"/></g>`;
}

// Pass the tree's people and relations to let a recorded parental role guide
// the figure; the printed facts always come from the person's own record.
export function renderPersonCard(person, { currentYear = new Date().getUTCFullYear(), people = [], relations = [] } = {}) {
  const events = Array.isArray(person.eventos) ? person.eventos : [];
  const births = lifeEvents(person, 'nascimento');
  const deaths = lifeEvents(person, 'obito');
  const name = fact(person.nome);
  const title = name?.value ?? 'Pessoa sem nome registrado';
  const rows = [];
  function add(label, facts) {
    const values = facts.filter(Boolean);
    if (!values.length) return;
    if (!rows.some(row => row.label === label && JSON.stringify(row.values) === JSON.stringify(values))) rows.push({ label, values });
  }
  for (const event of births) add('Nascimento', eventFacts(event));
  for (const event of deaths) add('Óbito', eventFacts(event));
  const occupations = [fact(person.ocupacao), ...events.filter(e => e.tipo === 'ocupacao').map(e => fact(e.valor ?? e.ocupacao, e.estado))].filter(Boolean);
  occupations.forEach(job => add('Profissão', [job]));
  const sex = fact(person.sexo);
  add('Sexo', [sex]);
  const usedStates = new Set([name, ...rows.flatMap(row => row.values)].filter(Boolean).map(value => value.state));
  const label = value => value.value + evidence[value.state][0];
  const heading = name ? label(name) : title;
  const nameSize = textWidth(heading, 28) > 560 ? 24 : 28;
  const nameLines = wrap(heading, nameSize, 284);
  const portraitY = 49 + nameLines.length * (nameSize + 1);
  const factsY = portraitY + 315;
  let y = factsY;
  function lines(text, x, size, width, centered = false) {
    return wrap(text, size, width).map(line => {
      const baseline = y;
      y += size + 3;
      return `<text x="${x}" y="${baseline}" font-size="${size}" textLength="${textWidth(line, size).toFixed(1)}" lengthAdjust="spacingAndGlyphs"${centered ? ' text-anchor="middle"' : ''}>${xml(line)}</text>`;
    }).join('');
  }
  const rowText = row => row.values.map(label).join(' · ');
  function field(row, x, width, top) {
    const subhead = `<text x="${x}" y="${top}" font-family="sans-serif" font-size="9.5" letter-spacing="1.6" font-weight="bold" fill="#725638">${row.label.toLocaleUpperCase('pt-BR')}</text>`;
    y = top + 18;
    return subhead + lines(rowText(row), x, 16, width);
  }
  const cells = [];
  for (let i = 0; i < rows.length; i++) {
    const row = rows[i];
    const next = rows[i + 1];
    const top = y + 12;
    if (row.label === 'Profissão' && next?.label === 'Sexo' && textWidth(rowText(row), 16) <= 177 && textWidth(rowText(next), 16) <= 100) {
      cells.push(field(row, 31, 177, top), field(next, 228, 100, top));
      i++;
    } else {
      cells.push(field(row, 31, 298, top));
    }
  }
  const dividerY = y + 2;
  y += 19;
  const legend = lines(Object.keys(evidence).filter(state => usedStates.has(state)).map(state => evidence[state].join(' ')).join('   ·   '), 180, 12.5, 300, true);
  const height = Math.ceil(y + 13);
  const desc = [name && `Nome ${name.value} (${evidence[name.state][1]})`, ...rows.map(row => row.label + ' — ' + row.values.map(f => `${f.value} (${evidence[f.state][1]})`).join(', ')), 'A figura é uma ilustração simbólica.'].filter(Boolean).join('. ');
  const identity = typeof person.id === 'string' ? person.id : '';
  const variant = [...identity].reduce((sum, c) => (sum * 31 + c.codePointAt(0)) >>> 0, 0);
  const family = parentage(person, { people, relations });
  const sexes = new Set([sex && reliable.has(sex.state) ? sexOf(sex.value) : '', family.sex].filter(Boolean));
  const art = renderCardArt({
    ...artworkPeriod(births, deaths, events, currentYear, family.childBirths),
    occupation: occupations.find(f => reliable.has(f.state))?.value ?? '',
    sex: sexes.size === 1 ? [...sexes][0] : '',
    variant,
  });
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="360" height="${height}" viewBox="0 0 360 ${height}" role="img" xml:lang="pt-BR" font-family="Georgia, 'Times New Roman', serif" fill="${ink}">
  <title>Carta de ${xml(title)}</title><desc>${xml(desc)}</desc>
  <rect x="1" y="1" width="358" height="${height - 2}" rx="14" fill="${paper}" stroke="${ink}" stroke-width="2"/>
  <rect x="7" y="7" width="346" height="${height - 14}" rx="9" fill="none" stroke="#967a52"/>
  <rect x="11" y="11" width="338" height="${height - 22}" rx="6" fill="none" stroke="${ink}" stroke-width="1.7"/>
  ${leafCorner(15, 15, 1)}${leafCorner(345, 15, -1)}
  <g text-anchor="middle"><text x="180" y="35" font-family="sans-serif" font-size="10" font-weight="bold" letter-spacing="2.2" fill="#78593c">CARTA DE FAMÍLIA</text>
  ${nameLines.map((line, i) => `<text x="180" y="${39 + (i + 1) * (nameSize + 1)}" font-size="${nameSize}" font-weight="bold" textLength="${textWidth(line, nameSize).toFixed(1)}" lengthAdjust="spacingAndGlyphs">${xml(line)}</text>`).join('')}</g>
  <rect x="26" y="${portraitY - 4}" width="308" height="308" fill="${ink}"/><rect x="28" y="${portraitY - 2}" width="304" height="304" fill="#c39658"/>
  <svg x="30" y="${portraitY}" width="300" height="300" viewBox="0 0 300 300" overflow="hidden">${art}</svg>
  ${cells.join('')}${sectionRule(dividerY)}${legend}
  </svg>\n`;
  // Empty interpolations leave blank, indented lines in the template.
  return svg.replace(/[ \t]+$/gm, '').replace(/\n{2,}/g, '\n');
}
