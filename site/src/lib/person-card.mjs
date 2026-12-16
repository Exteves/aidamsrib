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

function eventDate(event) {
  return typeof event === 'string' ? dateFact(event) : dateFact(event?.data ?? event?.data_literal, event);
}

function eventPlace(event) {
  return typeof event === 'string' ? null : fact(event?.local ?? event?.local_literal, event?.estado);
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

const christianFaith = /\b(crist[aã]o?|catolic|evangelic|protestant|batista|metodista|presbiterian|luteran|anglican|ortodox|adventista|pentecostal|assembleia de deus|congregacional)/;
const christianOffice = /\b(padre|sacerdote|vigario|conego|frei|freira|monsenhor|bispo|pastora?|diacono|irma de caridade)\b/;
const christianRites = new Set(['batismo', 'crisma', 'primeira_comunhao', 'casamento_religioso', 'casamento_catolico']);
const plainText = value => value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();

// A cross needs a recorded faith, a Christian rite or a church office of the
// person; a surname, a region or a relative's faith never suffices.
function isChristian(person, events, occupations) {
  const religion = fact(person.religiao);
  if (religion && reliable.has(religion.state) && christianFaith.test(plainText(religion.value))) return true;
  if (events.some(e => christianRites.has(e?.tipo) && reliable.has(e.estado))) return true;
  return occupations.some(job => reliable.has(job.state) && christianOffice.test(plainText(job.value)));
}

// Label icons in a 10 x 10 box, drawn in the label ink: a hammer for the
// professions, an eye for the appearance, a sprout for the life summary and a
// trophy for the achievements. The SVG description keeps the words.
const labelInk = '#725638';
const labelIcons = {
  vida: '<path d="M5 10V4.6" stroke="' + labelInk + '" stroke-width="1.2" fill="none"/><path d="M5 6.2C5 3.4 3 2 .4 2C.4 4.6 2.4 6.2 5 6.2ZM5 4.8C5 2.2 6.9.4 9.6.4C9.6 3 7.6 4.8 5 4.8Z" fill="' + labelInk + '"/>',
  // A hammer, tilted so it does not read as a letter T.
  profissao: '<g transform="rotate(-35 5 5)"><path d="M1 .8h5.4c1.4 0 2.6.5 3.4 1.4l-.4.4c-.7-.4-1.5-.5-2.3-.5H6.4v1.9H1Z" fill="' + labelInk + '"/><path d="M2.9 4h1.9v6.2H2.9Z" fill="' + labelInk + '"/></g>',
};
Object.assign(labelIcons, {
  aparencia: '<path d="M.5 5C1.7 2.9 3.2 1.9 5 1.9S8.3 2.9 9.5 5C8.3 7.1 6.8 8.1 5 8.1S1.7 7.1.5 5Z" fill="none" stroke="' + labelInk + '" stroke-width="1.1" stroke-linejoin="round"/><circle cx="5" cy="5" r="1.7" fill="' + labelInk + '"/>',
  conquista: '<path d="M2.6.6h4.8v3.3C7.4 5.5 6.3 6.5 5 6.5S2.6 5.5 2.6 3.9Z" fill="' + labelInk + '"/><path d="M2.6 1.5H1.1c0 1.5.6 2.4 1.7 2.6M7.4 1.5h1.5c0 1.5-.6 2.4-1.7 2.6" fill="none" stroke="' + labelInk + '" stroke-width=".9"/><path d="M4.3 6.3h1.4v1.9H4.3ZM2.5 8.3h5v1.3h-5Z" fill="' + labelInk + '"/>',
});
const iconMark = (name, x, y) => `<g class="icon-${name}" transform="translate(${x} ${y.toFixed(1)})">${labelIcons[name]}</g>`;

// The recorded sex as its symbol, in a 10 x 12 box: ♀ or ♂.
const sexSymbols = {
  feminino: '<circle cx="5" cy="4" r="3.4"/><path d="M5 7.4V12M2.8 10h4.4"/>',
  masculino: '<circle cx="4.2" cy="7.8" r="3.4"/><path d="M6.6 5.4 10 2M7 2h3v3"/>',
};
const sexMark = (sex, x, y) => `<g class="sex-${sex}" transform="translate(${x} ${y.toFixed(1)})" fill="none" stroke="${ink}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round">${sexSymbols[sex]}</g>`;

function crossMark(x, y) {
  return `<path d="M${x - 1.6} ${y - 13}h3.2v4.2h4.2v3.2h-4.2v9.6h-3.2v-9.6h-4.2v-3.2h4.2Z" fill="${ink}"/>`;
}

// Every card of the deck has the same size, whatever the record holds: text
// shrinks, wraps and, at the smallest legible size, ends with an ellipsis.
// The deck is printed at the standard trading-card size, 63 x 88 mm: one unit
// is 0.175 mm, so 12 units of type are about 6 pt on paper.
export const CARD_WIDTH = 360;
export const CARD_HEIGHT = 503;
export const CARD_MM = [63, 88];
const NAME_BOX = [48, 94];
// The portrait is a landscape window on the square artwork, cropped around
// the head and shoulders.
const PORTRAIT_Y = 100;
const PORTRAIT_HEIGHT = 178;
const ART_TOP = 44;
const FACTS_BOX = [290, 449];
const FOOTER_RULE = 455;
const FOOTER_BASELINE = 478;

// Wraps text in at most maxLines; at minSize the last line is cut with "…".
function fit(text, { width, maxSize, minSize, step = 0.5, maxLines }) {
  for (let size = maxSize; size >= minSize; size -= step) {
    const lines = wrap(text, size, width);
    if (lines.length <= maxLines(size)) return { size, lines };
  }
  const lines = wrap(text, minSize, width);
  const kept = lines.slice(0, Math.max(1, maxLines(minSize)));
  if (kept.length < lines.length) {
    let last = kept.at(-1);
    while (last && textWidth(last + '…', minSize) > width) last = [...last].slice(0, -1).join('');
    kept[kept.length - 1] = last.trimEnd() + '…';
  }
  return { size: minSize, lines: kept };
}

function textLine(line, x, y, size, attrs = '') {
  return `<text x="${x}" y="${y.toFixed(1)}" font-size="${size}" textLength="${textWidth(line, size).toFixed(1)}" lengthAdjust="spacingAndGlyphs"${attrs}>${xml(line)}</text>`;
}

function star(cx, cy, r) {
  const points = Array.from({ length: 10 }, (_, i) => {
    const angle = -Math.PI / 2 + i * Math.PI / 5;
    const radius = i % 2 ? r * 0.45 : r;
    return `${(cx + radius * Math.cos(angle)).toFixed(2)} ${(cy + radius * Math.sin(angle)).toFixed(2)}`;
  });
  return `<path d="M${points.join('L')}Z" fill="#6c4f33"/>`;
}

// Top band: a star and the birth date on the left, the birthplace on the right,
// between the leaf corners. Both shrink together before the place wraps.
function birthBand(date, place) {
  const left = 52;
  const right = 308;
  const gap = 12;
  const iconWidth = 15;
  for (let size = 12.5; size >= 11; size -= 0.5) {
    if (iconWidth + textWidth(date, size) + gap + textWidth(place, size * 0.92) <= right - left) {
      return { size, dateLines: [date], placeLines: [place], placeSize: size * 0.92 };
    }
  }
  const dateFit = fit(date, { width: 96, maxSize: 11, minSize: 10.5, maxLines: () => 2 });
  const used = iconWidth + Math.max(...dateFit.lines.map(l => textWidth(l, dateFit.size)));
  const placeFit = fit(place, { width: right - left - used - gap, maxSize: 10.5, minSize: 10, maxLines: () => 2 });
  return { size: dateFit.size, dateLines: dateFit.lines, placeLines: placeFit.lines, placeSize: placeFit.size };
}

// Physical traits recorded in caracteristicas_fisicas, in printing order. Each
// is a fact with its evidence state; documented and reported ones also shape
// the figure.
const physicalTraits = [
  ['cor_cabelo', 'hairColour', 'cabelo'],
  ['tipo_cabelo', 'hairType', 'cabelo'],
  ['cor_olhos', 'eyeColour', 'olhos'],
  ['cor_pele', 'skin', 'pele'],
  ['pelos_faciais', 'facialHair', ''],
  ['estatura', '', ''],
  ['sinais_particulares', '', ''],
];

function physicalDescription(person) {
  const record = person.caracteristicas_fisicas && typeof person.caracteristicas_fisicas === 'object' ? person.caracteristicas_fisicas : {};
  const facts = [];
  const traits = {};
  for (const [key, trait, prefix] of physicalTraits) {
    const value = fact(record[key]);
    if (!value) continue;
    facts.push({ key, prefix, ...value });
    if (trait && reliable.has(value.state)) traits[trait] = value.value;
  }
  return { facts, traits };
}

// Pass the tree's people and relations to let a recorded parental role guide
// the figure; the printed facts always come from the person's own record.
const unique = values => [...new Map(values.filter(Boolean).map(v => [v.value + '\u0000' + v.state, v])).values()];

// The records that shape the illustration, shared by the card and the portrait.
function artRecords(person) {
  const events = Array.isArray(person.eventos) ? person.eventos : [];
  const occupations = unique([fact(person.ocupacao), ...events.filter(e => e.tipo === 'ocupacao').map(e => fact(e.valor ?? e.ocupacao, e.estado))]);
  return { events, births: lifeEvents(person, 'nascimento'), deaths: lifeEvents(person, 'obito'), occupations, sex: fact(person.sexo), physical: physicalDescription(person) };
}

function artFor(person, { currentYear, people, relations }, { events, births, deaths, occupations, sex, physical }) {
  const identity = typeof person.id === 'string' ? person.id : '';
  const variant = [...identity].reduce((sum, c) => (sum * 31 + c.codePointAt(0)) >>> 0, 0);
  const family = parentage(person, { people, relations });
  const sexes = new Set([sex && reliable.has(sex.state) ? sexOf(sex.value) : '', family.sex].filter(Boolean));
  return renderCardArt({
    ...artworkPeriod(births, deaths, events, currentYear, family.childBirths),
    occupation: occupations.find(f => reliable.has(f.state))?.value ?? '',
    sex: sexes.size === 1 ? [...sexes][0] : '',
    traits: physical.traits,
    variant,
  });
}

// Head and shoulders of the card's illustration, square, for avatars such as the timeline map's.
export const PORTRAIT_BOX = [66, 46, 164, 164];
export function renderPortrait(person, { currentYear = new Date().getUTCFullYear(), people = [], relations = [] } = {}) {
  const art = artFor(person, { currentYear, people, relations }, artRecords(person));
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${PORTRAIT_BOX.join(' ')}" aria-hidden="true"><rect x="0" y="0" width="300" height="300" fill="#c39658"/>${art}</svg>`;
}

export function renderPersonCard(person, { currentYear = new Date().getUTCFullYear(), people = [], relations = [] } = {}) {
  const records = artRecords(person);
  const { events, births, deaths, occupations, sex, physical } = records;
  const name = fact(person.nome);
  const title = name?.value ?? 'Pessoa sem nome registrado';
  const birthDates = unique(births.map(eventDate));
  const deathDates = unique(deaths.map(eventDate));
  const birthPlaces = [...new Map(births.map(eventPlace).filter(Boolean).map(p => [p.value, p])).values()];
  const deathPlaces = [...new Map(deaths.map(eventPlace).filter(Boolean).map(p => [p.value, p])).values()];
  const vital = fact(person.estado_vital);
  const deceased = deaths.length > 0 || Boolean(vital && /^falecid/.test(plainText(vital.value)));
  const summary = fact(person.resumo_vida);
  const achievements = unique((Array.isArray(person.conquistas) ? person.conquistas : []).map(a => fact(a)));
  // The card shows uncertainty with (?); the evidence grade of every value
  // stays in the description and on the profile.
  const label = value => value.value + (reliable.has(value.state) ? '' : ' (?)');
  const joined = values => values.map(label).join(' · ');

  const band = birthBand(
    birthDates.length ? joined(birthDates) : 'Data desconhecida',
    (birthPlaces.length ? joined(birthPlaces) : 'Local desconhecido').toLocaleUpperCase('pt-BR'),
  );
  const bandLine = Math.max(band.dateLines.length, band.placeLines.length) > 1 ? band.size + 1.5 : 0;
  const bandTop = 34 - bandLine / 2;
  const bandText = band.dateLines.map((line, i) => textLine(line, 67, bandTop + i * bandLine, band.size, ' font-weight="bold"')).join('')
    + band.placeLines.map((line, i) => textLine(line, 308, bandTop + i * (band.placeSize + 1.5), band.placeSize, ' font-family="sans-serif" font-weight="bold" text-anchor="end"')).join('');

  const heading = name ? label(name) : title;
  const nameHeight = NAME_BOX[1] - NAME_BOX[0];
  const nameFit = fit(heading, { width: 284, maxSize: 26, minSize: 15, maxLines: size => Math.floor(nameHeight / (size + 1)) });
  const nameBlock = nameFit.lines.length * (nameFit.size + 1);
  const nameTop = NAME_BOX[0] + (nameHeight - nameBlock) / 2;
  const nameText = nameFit.lines.map((line, i) => textLine(line, 180, nameTop + (i + 1) * (nameFit.size + 1) - nameFit.size * 0.22, nameFit.size, ' font-weight="bold" text-anchor="middle"')).join('');

  // Facts: professions with the sex symbol beside them, appearance, then the
  // life summary and achievements written in the person's record. The death
  // date and place sit in the footer.
  const blocks = [];
  const job = occupations.length ? { icon: 'profissao', text: joined(occupations) } : null;
  const indent = 15;
  // A recognised sex is drawn as its symbol, with (?) when uncertain; any
  // other recorded value is written as it stands.
  const symbol = sex ? sexOf(sex.value) : '';
  const sexCell = sex ? (symbol ? { symbol, text: reliable.has(sex.state) ? '' : '(?)' } : { text: label(sex) }) : null;
  if (job && sexCell) blocks.push([{ ...job, x: 31 + indent, width: 262 - indent }, { ...sexCell, x: symbol ? 309 : 230, width: symbol ? 20 : 99 }]);
  else if (job) blocks.push([{ ...job, x: 31 + indent, width: 298 - indent }]);
  else if (sexCell) blocks.push([{ ...sexCell, x: 31, width: 298 }]);
  if (physical.facts.length) {
    // Hair colour and type share the word "cabelo": "cabelo castanho, crespo".
    const parts = [];
    for (const trait of physical.facts) {
      const text = label(trait);
      const previous = parts.at(-1);
      if (trait.prefix && previous?.prefix === trait.prefix) previous.text += ', ' + text;
      else parts.push({ prefix: trait.prefix, text: trait.prefix ? `${trait.prefix} ${text}` : text });
    }
    const text = parts.map(part => part.text).join(' · ');
    blocks.push([{ icon: 'aparencia', text: text[0].toLocaleUpperCase('pt-BR') + text.slice(1), x: 31 + indent, width: 298 - indent }]);
  }
  if (summary) blocks.push([{ icon: 'vida', text: label(summary), x: 31 + indent, width: 298 - indent, italic: true }]);
  if (achievements.length) blocks.push([{ icon: 'conquista', text: joined(achievements), x: 31 + indent, width: 298 - indent }]);
  const room = FACTS_BOX[1] - FACTS_BOX[0];
  const gap = 5;
  const blockLines = cells => Math.max(...cells.map(c => Math.max(c.lines.length, c.symbol ? 1 : 0)));
  const lay = (cell, size, maxLines) => {
    if (cell.symbol) return cell.text ? [cell.text] : [];
    return maxLines ? fit(cell.text, { width: cell.width, maxSize: size, minSize: size, maxLines: () => maxLines }).lines : wrap(cell.text, size, cell.width);
  };
  // Each block is marked by an icon beside its first line, never a line of its own.
  const measure = (sized, size) => sized.reduce((sum, cells) => sum + blockLines(cells) * (size + 3), 0) + gap * Math.max(0, sized.length - 1);
  let layout;
  for (let size = 13; size >= 11.5; size -= 0.5) {
    const sized = blocks.map(cells => cells.map(cell => ({ ...cell, lines: lay(cell, size) })));
    layout = { size, sized, height: measure(sized, size) };
    if (layout.height <= room) break;
  }
  if (layout && layout.height > room) {
    // At the smallest size the longest blocks give up lines first, so a long
    // summary never hides the profession.
    const allowed = layout.sized.map(blockLines);
    const lineRoom = Math.floor((room - gap * (blocks.length - 1)) / (layout.size + 3));
    while (allowed.reduce((a, b) => a + b, 0) > Math.max(lineRoom, blocks.length)) {
      const longest = allowed.indexOf(Math.max(...allowed));
      if (allowed[longest] <= 1) break;
      allowed[longest] -= 1;
    }
    layout.sized = blocks.map((cells, b) => cells.map(cell => ({ ...cell, lines: lay(cell, layout.size, allowed[b]) })));
    layout.height = measure(layout.sized, layout.size);
  }
  let y = FACTS_BOX[0] + Math.max(0, (room - (layout?.height ?? 0)) / 2);
  const cells = [];
  for (const block of layout?.sized ?? []) {
    for (const cell of block) {
      const baseline = i => y + (i + 1) * (layout.size + 3) - 2;
      if (cell.icon) cells.push(iconMark(cell.icon, cell.x - indent, baseline(0) - Math.min(10, layout.size * 0.75)));
      if (cell.symbol) {
        cells.push(sexMark(cell.symbol, cell.x, baseline(0) - 10.5));
        if (cell.text) cells.push(textLine(cell.text, cell.x + 12, baseline(0), layout.size * 0.8));
        continue;
      }
      cell.lines.forEach((line, i) => cells.push(textLine(line, cell.x, baseline(i), layout.size, cell.italic ? ' font-style="italic"' : '')));
    }
    y += blockLines(block) * (layout.size + 3) + gap;
  }

  const christian = deceased && isChristian(person, events, occupations);
  let farewell = '';
  if (deceased) {
    // The footer holds the death: its date and place, beside the cross when
    // a Christian faith is recorded.
    const resting = [deathDates.length && joined(deathDates), deathPlaces.length && joined(deathPlaces)].filter(Boolean).join(', ') || 'Data e local desconhecidos';
    const width = christian ? 272 : 296;
    const footer = fit(resting, { width, maxSize: 14, minSize: 11, maxLines: size => (size > 12 ? 1 : 2) });
    const lineHeight = footer.size + 2;
    const first = FOOTER_BASELINE - (footer.lines.length - 1) * lineHeight / 2;
    farewell = footer.lines.map((line, i) => {
      const w = textWidth(line, footer.size);
      const shift = christian ? -8 : 0;
      const baseline = first + i * lineHeight;
      const cross = christian && i === footer.lines.length - 1 ? crossMark(180 + shift + w / 2 + 12, baseline) : '';
      return textLine(line, 180 + shift, baseline, footer.size, ' font-style="italic" text-anchor="middle"') + cross;
    }).join('');
  }

  const height = CARD_HEIGHT;
  const desc = [name && `Nome ${name.value} (${evidence[name.state][1]})`,
    ...birthDates.map(d => `Nascimento — ${d.value} (${evidence[d.state][1]})`),
    ...birthPlaces.map(p => `Local de nascimento — ${p.value} (${evidence[p.state][1]})`),
    ...deathDates.map(d => `Óbito — ${d.value} (${evidence[d.state][1]})`),
    ...occupations.map(o => `Profissão — ${o.value} (${evidence[o.state][1]})`),
    sex && `Sexo — ${sex.value} (${evidence[sex.state][1]})`,
    ...physical.facts.map(f => `${f.key.replaceAll('_', ' ')} — ${f.value} (${evidence[f.state][1]})`),
    summary && `Resumo da vida — ${summary.value} (${evidence[summary.state][1]})`,
    ...achievements.map(a => `Conquista — ${a.value} (${evidence[a.state][1]})`),
    ...deathPlaces.map(p => `Local do óbito — ${p.value} (${evidence[p.state][1]})`),
    christian && 'Cruz: fé cristã registrada', 'A figura é uma ilustração simbólica.'].filter(Boolean).join('. ');
  const art = artFor(person, { currentYear, people, relations }, records);
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${CARD_WIDTH}" height="${height}" viewBox="0 0 ${CARD_WIDTH} ${height}" role="img" xml:lang="pt-BR" font-family="Georgia, 'Times New Roman', serif" fill="${ink}">
  <title>Carta de ${xml(title)}</title><desc>${xml(desc)}</desc>
  <rect class="card-edge" x="1" y="1" width="358" height="${height - 2}" rx="14" fill="${paper}" stroke="${ink}" stroke-width="2"/>
  <rect x="7" y="7" width="346" height="${height - 14}" rx="9" fill="none" stroke="#967a52"/>
  <rect x="11" y="11" width="338" height="${height - 22}" rx="6" fill="none" stroke="${ink}" stroke-width="1.7"/>
  ${leafCorner(15, 15, 1)}${leafCorner(345, 15, -1)}
  ${star(58, bandTop - band.size * 0.36, 6.5)}<g fill="#6c4f33">${bandText}</g>
  ${nameText}
  <rect x="26" y="${PORTRAIT_Y - 4}" width="308" height="${PORTRAIT_HEIGHT + 8}" fill="${ink}"/><rect x="28" y="${PORTRAIT_Y - 2}" width="304" height="${PORTRAIT_HEIGHT + 4}" fill="#c39658"/>
  <svg x="30" y="${PORTRAIT_Y}" width="300" height="${PORTRAIT_HEIGHT}" viewBox="0 ${ART_TOP} 300 ${PORTRAIT_HEIGHT}" overflow="hidden">${art}</svg>
  ${cells.join('')}${deceased ? sectionRule(FOOTER_RULE) : ''}${farewell}
  </svg>\n`;
  // Empty interpolations leave blank, indented lines in the template.
  return svg.replace(/[ \t]+$/gm, '').replace(/\n{2,}/g, '\n');
}

// AIdam's Rib symbol, from site/public/brand/aidams-rib-symbol-or.svg.
const brandSymbol = '<path d="M128.00 51.00 A66.00 66.00 0 0 0 70.28 85.00 A8.00 8.00 0 0 0 84.27 92.76 A50.00 50.00 0 0 1 128.00 67.00 A8.00 8.00 0 0 0 128.00 51.00 Z"/><path d="M185.72 85.00 A66.00 66.00 0 0 0 128.00 51.00 A8.00 8.00 0 0 0 128.00 67.00 A50.00 50.00 0 0 1 171.73 92.76 A8.00 8.00 0 0 0 185.72 85.00 Z"/><path d="M128.00 89.00 A78.00 78.00 0 0 0 57.31 134.04 A8.00 8.00 0 0 0 71.81 140.80 A62.00 62.00 0 0 1 128.00 105.00 A8.00 8.00 0 0 0 128.00 89.00 Z"/><path d="M198.69 134.04 A78.00 78.00 0 0 0 128.00 89.00 A8.00 8.00 0 0 0 128.00 105.00 A62.00 62.00 0 0 1 184.19 140.80 A8.00 8.00 0 0 0 198.69 134.04 Z"/><path d="M128.00 129.00 A66.00 66.00 0 0 0 70.28 163.00 A8.00 8.00 0 0 0 84.27 170.76 A50.00 50.00 0 0 1 128.00 145.00 A8.00 8.00 0 0 0 128.00 129.00 Z"/><path d="M185.72 163.00 A66.00 66.00 0 0 0 128.00 129.00 A8.00 8.00 0 0 0 128.00 145.00 A50.00 50.00 0 0 1 171.73 170.76 A8.00 8.00 0 0 0 185.72 163.00 Z"/><rect x="120" y="41" width="16" height="170" rx="8"/>';

// The back is shared by every card of the "Até Adão" deck and has the
// front's fixed size, so both faces line up when the card turns.
export function renderCardBack() {
  const h = CARD_HEIGHT;
  const mid = h / 2;
  const green = '#173f35';
  const gold = '#efd16c';
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${CARD_WIDTH}" height="${h}" viewBox="0 0 ${CARD_WIDTH} ${h}" role="img" xml:lang="pt-BR" font-family="Georgia, 'Times New Roman', serif">
  <title>Até Adão</title><desc>Verso das cartas do baralho Até Adão, com o símbolo do AIdam’s Rib.</desc>
  <rect class="card-edge" x="1" y="1" width="358" height="${h - 2}" rx="14" fill="${paper}" stroke="${ink}" stroke-width="2"/>
  <rect x="11" y="11" width="338" height="${h - 22}" rx="6" fill="${green}" stroke="${ink}" stroke-width="1.7"/>
  <rect x="19" y="19" width="322" height="${h - 38}" rx="3" fill="none" stroke="${gold}" stroke-width="1.2"/>
  <rect x="24" y="24" width="312" height="${h - 48}" rx="2" fill="none" stroke="${gold}" stroke-width=".6"/>
  <text x="180" y="${mid - 46}" text-anchor="middle" font-size="44" font-weight="bold" fill="${gold}">Até Adão<tspan font-size="14" dy="-22">™</tspan></text>
  <path d="M120 ${mid - 26}h48m24 0h48" stroke="${gold}" stroke-width="1"/><path d="m173 ${mid - 26} 7-4 7 4-7 4Z" fill="${gold}"/>
  <svg x="125" y="${mid - 10}" width="110" height="110" viewBox="0 0 256 256" aria-hidden="true"><g fill="${gold}">${brandSymbol}</g></svg>
  <text x="180" y="${mid + 124}" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="bold" letter-spacing="2.4" fill="${gold}">AIDAM’S RIB</text>
</svg>\n`;
}

// Print version for a print shop: the card at 63 x 88 mm with 3 mm of bleed on
// every side (69 x 94 mm). The paper runs into the bleed and the dark edge line
// is dropped, since the cut, not a stroke, makes the edge; the die rounds the
// corners. Keep text and frames inside the inner frame, the safe area.
export const BLEED_MM = 3;
export function printCard(svg) {
  const bleed = BLEED_MM * CARD_WIDTH / CARD_MM[0];
  const [w, h] = [CARD_WIDTH + 2 * bleed, CARD_HEIGHT + 2 * bleed].map(v => +v.toFixed(3));
  const card = svg.trimEnd()
    .replace(/^<svg xmlns="http:\/\/www\.w3\.org\/2000\/svg" /, '<svg ')
    .replace(/(<rect class="card-edge"[^>]*?) stroke="[^"]*" stroke-width="[^"]*"/, '$1')
    .replace(/ rx="14"(?= fill="[^"]*"\/>)/, '');
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${CARD_MM[0] + 2 * BLEED_MM}mm" height="${CARD_MM[1] + 2 * BLEED_MM}mm" viewBox="${-bleed.toFixed(3)} ${-bleed.toFixed(3)} ${w} ${h}">
<rect x="${-bleed.toFixed(3)}" y="${-bleed.toFixed(3)}" width="${w}" height="${h}" fill="${paper}"/>
${card}
</svg>\n`;
}
