// Original woodcut-style figures. The palette uses print colours for the entire
// scene. Without recorded traits the face keeps the paper tone and the hair the
// ink; recorded hair, eye and skin colours, hair type and facial hair replace
// them. The figure still illustrates a period, not a likeness.
const periods = {
  early:          { sky: '#bd855a', hill: '#877655', cloth: '#824b46', light: '#b57960' },
  nineteenth:     { sky: '#c99b58', hill: '#797e65', cloth: '#365e5c', light: '#6f9182' },
  'early-modern': { sky: '#a3b2a1', hill: '#707e68', cloth: '#7d4d45', light: '#ba8063' },
  'mid-century':  { sky: '#d3a16c', hill: '#8d8667', cloth: '#405c70', light: '#809398' },
  contemporary:   { sky: '#a8bdb2', hill: '#718a76', cloth: '#37655f', light: '#70968a' },
  unknown:        { sky: '#c4b28a', hill: '#898875', cloth: '#666455', light: '#9b9679' },
};

const ink = '#342f29';
const paper = '#ecd5a4';
const shadow = '#bd956c';
const plain = value => String(value ?? '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().trim();

const skinTones = [
  [/\b(pret|negr|escur|retint)/, ['#8a5c3c', '#633f28']],
  [/\b(indigen|cabocl|acobread)/, ['#b98159', '#8c5a3a']],
  [/\b(pard|moren|mulat|trigueir|mestic|fusc)/, ['#c8956a', '#9b6a45']],
  [/\b(amarel)/, ['#e8cc95', '#bb9563']],
  [/\b(branc|clar|alv)/, ['#f0dbb4', '#c79f74']],
];
const hairColours = [
  [/\b(grisalh)/, '#8f8b83'],
  [/\b(branc|nevad)/, '#e6e0d2'],
  [/\b(ruiv|arruivad|vermelh)/, '#a4532c'],
  [/\b(loir|lour)/, '#c9a650'],
  [/castanh\S* escur/, '#4a3527'],
  [/castanh\S* clar/, '#86623f'],
  [/\b(castanh)/, '#5e4130'],
  [/\b(pret|negr)/, '#2a2420'],
];
const eyeColours = [
  [/\b(azu)/, '#4f7fa6'],
  [/\b(verde)/, '#5f8a55'],
  [/\b(cinz|garc)/, '#858c92'],
  [/\b(mel|avela)/, '#a0772f'],
  [/\b(castanh)/, '#5a3a22'],
  [/\b(pret|negr|escur)/, ink],
];
const lookup = (table, value) => table.find(([pattern]) => pattern.test(plain(value)))?.[1];
const lightHair = colour => ['#8f8b83', '#e6e0d2', '#c9a650'].includes(colour);

// Translates the recorded words into drawing choices. Words the tables do not
// know keep the neutral print tones.
export function figureTraits({ hairColour = '', hairType = '', eyeColour = '', skin = '', facialHair = '' } = {}) {
  const [tone, toneShadow] = lookup(skinTones, skin) ?? [paper, shadow];
  const type = plain(hairType);
  const beard = plain(facialHair);
  return {
    skin: tone,
    skinShadow: toneShadow,
    hair: lookup(hairColours, hairColour) ?? ink,
    eyes: lookup(eyeColours, eyeColour) ?? ink,
    bald: /\b(calv|carec|sem cabelo|raspad)/.test(type) || /\b(calv|carec)/.test(plain(hairColour)),
    texture: /\b(cresp|carapinh|pixaim|encarapinh)/.test(type) ? 'coily' : /\b(cachead|anelad|encaracol)/.test(type) ? 'curly' : /\b(ondulad)/.test(type) ? 'wavy' : 'straight',
    beard: /\b(barb|cavanhaqu|suic)/.test(beard) && !/^sem barba/.test(beard),
    moustache: /\b(bigod)/.test(beard) && !/\bsem bigode/.test(beard),
  };
}

function path(d, fill, width = 1.7) {
  return `<path d="${d}" fill="${fill}" stroke="${ink}" stroke-width="${width}"/>`;
}

function cuts(d, color = ink, width = 1.1) {
  return `<path d="${d}" fill="none" stroke="${color}" stroke-width="${width}"/>`;
}

function hills(p) {
  // Unnamed landscape, drawn in successive layers like the background plates
  // of a colour print. The alternating long and broken lines follow the hills.
  return `<rect width="300" height="300" fill="${p.sky}"/>
    <circle cx="231" cy="74" r="39" fill="${paper}" stroke="${ink}" stroke-width="1.2"/>
    ${cuts('M229 27v-11m13 13 3-11m7 16 6-10m3 18 9-8m-3 18 11-6m-8 17 11-2m-12 13 12 2m-89-21-10-3m14-8-9-6m16-3-7-9m17 4-4-11', ink, 0.8)}
    ${cuts('M0 24h54m6 0h22m-74 4h25m-33 33h37m6 0h34m-63 4h41m-55 35h58m8 0h23m-80 5h41m202-89h48m-33 4h33m-28 81h28m-39 5h29', ink, 0.65)}
    ${path('M-8 176Q38 150 64 151t54-13q25-15 46-8t49-5q36-20 66-21l30 1v201H-8Z', p.hill, 1.4)}
    ${cuts('M0 174q28-15 56-17m-37 15 53-15m116-20q29-3 51-15t64-13m-81 26q44-20 76-22m-29 8 27-4', paper, 0.9)}
    ${path('M-5 195q38-18 75-11t63 7q49-4 78-22t94-25v160H-5Z', p.cloth, 1.5)}
    ${cuts('M207 177l4-4m0 3 5-5m1 2 6-5m1 3 6-6m1 4 6-6m1 3 6-5m2 2 5-4m1 2 5-4m1 3 6-5m1 3 5-3m2 2 6-4m1 3 5-3m-272 40 4-3m0 3 5-4m1 3 4-3m1 2 4-3', ink, .7)}
    ${cuts('M-8 202q36-21 76-12m-67 16q31-14 51-12m149-14q37-22 96-28m-80 29q35-16 84-23m-55 15 49-8m-7 8 13-2', paper, 1.1)}
    ${path('M-6 251q34-30 85-25l85 17q37 2 72-21t70-29v112H-6Z', ink)}
    ${cuts('M-1 259q30-25 67-28m-62 32 36-20m177 2q47-33 84-43m-60 38q28-20 60-30m-42 26 38-18m-26 18 26-12', p.hill, 1.5)}`;
}

// The hand-cut foliage in the foreground frames the figure. It also gives
// each end of a diagonal something to lead the eye towards.
const foliage = `<g fill="${ink}">
  <path d="M4 300q18-49 12-119 9 42-2 95 18-39 29-52-16 28-22 51-5 18-5 25Z"/>
  <path d="M16 226Q1 215 2 198q13 8 14 28Zm3 4q1-23 17-33-1 17-17 33Zm-2 23Q3 247 0 233q12 3 17 20Zm5-46q0-17 9-27 2 15-9 27Zm-7-3q-12-13-10-25 11 8 10 25Zm9 65q6-18 22-23-3 13-22 23Z"/>
  <path d="M291 298q-19-45-12-99-1 45 9 63 4-23 12-38-7 26-8 45l8 24v7Z"/>
  <path d="M280 238q-13-10-15-23 12 4 15 23Zm1 10q1-16 15-28-2 15-15 28Zm-1-28q-7-18-3-29 8 12 3 29Zm7 46q-15-4-22-18 15 3 22 18Z"/>
</g>`;

const hairShapes = {
  feminine: 'M131 115q-14-7-12-26-6-15 2-23t24-13q25-9 39 7 5 6 4 15-13-2-19-8-6 13-22 19l-2 23-6 9Z',
  masculine: 'M128 113q-10-10-9-33 0-20 22-27 14-7 27-2 20-2 24 11-4 13-17 14l-7-5q-6 10-19 11l-5 14-1 14-6-4-3 10Z',
  // Without a recorded sex: hair to the jaw, with no bun and no short crop.
  neutral: 'M133 128q-16-6-17-24-6-18 3-30t25-14q25-8 38 8 5 7 3 15-13-2-19-9-7 14-22 19l-1 21 1 11Z',
  bald: 'M128 113q-9-9-9-22l6-4q4 13 10 15l-1 10-3 7Z',
};
const curls = {
  wavy: 'M122 78q5-4 7 1t7 0m-14 14q5-4 7 1t7 0m10-36q4-4 7 0t7-1m10-2q4-3 7 1',
  curly: 'M121 76a3 3 0 1 1 5 3m-4 9a3 3 0 1 1 5 3m-5 10a3 3 0 1 1 5 3m6-41a3 3 0 1 1 5 2m6-6a3 3 0 1 1 5 2m7-2a3 3 0 1 1 5 3m6 0a3 3 0 1 1 5 3',
  coily: 'M120 74a2 2 0 1 1 3 2m-1 6a2 2 0 1 1 3 2m-3 6a2 2 0 1 1 3 2m-2 6a2 2 0 1 1 3 2m3-40a2 2 0 1 1 3 2m3-6a2 2 0 1 1 3 2m4-3a2 2 0 1 1 3 2m4-1a2 2 0 1 1 3 2m3 1a2 2 0 1 1 3 2m-36 3a2 2 0 1 1 3 2m4-4a2 2 0 1 1 3 2',
};

function face(style, child, t) {
  const jaw = child ? 'Q190 133 180 137Q172 141 165 140' : 'Q188 138 181 142Q175 146 167 144';
  const shape = t.bald ? 'bald' : style;
  const highlight = lightHair(t.hair) ? '#6b5a45' : '#a59474';
  const volume = !t.bald && t.texture === 'coily' && style !== 'feminine'
    ? path('M126 116q-16-8-15-30-2-22 16-31 18-11 39-6 20 4 25 20-12 3-22-3-6 13-22 19l-2 23-6 9Z', t.hair) : '';
  const brow = t.hair === ink ? path('M169 92q8-7 16-2l-1 3q-8-3-15 2Z', ink, 0) : path('M169 92q8-7 16-2l-1 3q-8-3-15 2Z', t.hair, 0.6);
  const eye = t.eyes === ink
    ? `<ellipse cx="180" cy="97.5" rx="1.55" ry="1.8" fill="${ink}"/>`
    : `<ellipse cx="180" cy="97.5" rx="2.1" ry="2.2" fill="${t.eyes}" stroke="${ink}" stroke-width=".5"/><circle cx="180.2" cy="97.6" r=".8" fill="${ink}"/>`;
  return `
    ${path('M131 79q0-21 22-24 26-4 34 15 3 8 0 21-1 5 1 8l8 10q2 3-2 4l-6 2 1 4-3 3 2 4-2 4' + jaw + 'l-1 18-28 17-16-16q13-15 15-35-13-13-13-35Z', t.skin, 2.2)}
    ${path('M139 115q6 17 20 21l10 6-4 1-1 15-24 13q6-13 6-22-6-9-7-34Z', t.skinShadow, 0)}
    ${path('M185 94q-2 7 2 11l5 5-6 2-3-2 2-2-2-7Zm-10 9 9-1q-1 4-6 5Zm-3 27q5 3 11-1-3 8-12 8Z', t.skinShadow, 0)}
    ${cuts('M167 144q-10-2-18-10m-2-4 5 4m34-16-8 1 7 2m-2 5-4 1m9-17 4 1', ink, 1.3)}
    ${brow}
    ${cuts('M171 98q6-4 13-1-5 4-11 2m10 4-5 1m-11-10-3 4', ink, 1.25)}
    ${eye}
    ${cuts('M161 108l7-3m-7 6 10-4m-9 7 9-4m-8 7 5-2', t.skinShadow, 1)}
    ${t.beard ? path('M150 113q3 16 14 24 9 7 17 6 7-1 9-8l1-7q-6 3-11 1-5-2-9 1-8-3-12-11-4-7-9-6Z', t.hair, 1.5) + cuts('M157 125l3 5m4-2 2 5m5-2 1 5m5-3v4', highlight, .9) : ''}
    ${t.moustache ? path('M180 120q6-4 13-1 3 1 4 4-6-1-9 0-5 1-8-3Z', t.hair, 1.2) : ''}
    ${volume}
    ${path(hairShapes[shape], t.hair)}
    ${path('M144 100q-4-8-9-4-5 5 1 14 3 5 8 4', t.skin, 1.35)}
    ${cuts('M136 101q4-3 5 5l-3 1 3 3', ink, 0.9)}
    ${t.bald ? '' : cuts('M120 79q5-13 19-17m-18 22q8-14 20-18m8-7q15-6 25 3m-28 3q14-7 22-4', highlight, 0.9)}
    ${!t.bald && curls[t.texture] ? cuts(curls[t.texture], highlight, 1) : ''}
    ${style === 'feminine' && !t.bald ? path('M127 99q-14-12-22-1-8 13 5 20 10 6 21-3Z', t.hair) + cuts(t.texture === 'straight' ? 'M109 110q-4-7 2-11m0 14q-3-8 4-13m-1 14q0-6 4-9' : 'M108 104a3 3 0 1 1 5 2m0 6a3 3 0 1 1 5 2', highlight, 1) : ''}
  `;
}

function headwear(era, p, feminine, child) {
  if (child || !['early', 'nineteenth', 'early-modern'].includes(era)) return '';
  if (era === 'early') {
    return path('M116 91q-10-12-6-31 2-11 16-14 13-15 35-8 17 5 25 23l-14-1q-26 3-48 26Z', p.light) +
      path('M113 81q28-28 70-27l4 9q-36 1-68 27Z', paper) +
      cuts('M117 72q0-15 12-22m-5 23q1-13 13-24m-3 20q7-14 15-17m-31 29q27-22 59-23', ink);
  }
  if (era === 'nineteenth') {
    return path(feminine
      ? 'M116 76q-3-19 7-33 10-14 32-11 21 3 32 23l10 5q3 6-16 5-35-8-65 11Z'
      : 'M114 77q-15 5-22 1-2-4 16-11l7-31q12-7 20-3l11 4 12-4q8 1 11 8l13 15q21-2 25 3-3 5-28 8-38-1-65 10Z', p.light) +
      path('M116 64q27-12 62-9l5 7q-43-2-70 12Z', ink) +
      cuts('M120 57q3-13 8-18m-4 18q3-12 7-17m8 4q11 4 18-2m-14 5 9 1m14 3 7 1', paper, 1.0);
  }
  return path('M113 78q-11-8-7-17 10-21 35-24 26-2 43 19l10 2q3 4-5 7l-19 2q-34-2-57 11Z', p.cloth) +
    cuts('M116 66q8-17 26-23m-21 22q9-13 20-18m6-2q14-2 25 7m-53 21q34-13 65-12', paper, 1);
}

function body(p) {
  return `
    ${path('M123 146q9 11 21 13 12-1 20-10l9 10q28 7 39 29 10 25 18 56l13 56H41q10-47 22-86 10-29 30-45l21-10Z', p.cloth, 2.3)}
    ${path('M111 169q-19 14-27 33l-10 31q17 8 34 7l17 6 17-8-19-13q-13-7-29-5 5-20 17-51Z', p.light, 0)}
    ${path('M172 172q20 12 27 33l6 29q-18-2-25-12-4-28-8-50Z', p.light, 0)}
    ${cuts('M110 171q-18 26-20 47m11-29q-9 18-11 31m-5-22-7 23m-4 9q12-8 23-6m-24 12q18-9 34-4m-36 8 15-3m98-47 10 24m-6-10 7 18m-12-13 5 15m15-14 8 30m-25-9q13 0 23 12', ink, 1.45)}
    ${cuts('M115 202l-4 11m7-12-4 13m7-12-4 13m7-11-3 12m7-10-3 11m7-8-3 10m7-8-2 9m-57-9-4 7m34 3-7 3m13-1-6 3m70-16 3 7m0-12 5 11m-2-16 5 12m3 2 4 10', ink, .85)}
    ${cuts('M104 176q-13 17-17 32m-8 28 12-3m97-37 8 19m-7-6 5 13m-16-50 8 11', paper, 1)}
  `;
}

function costume(era, p, feminine, specified) {
  const highCollar = path('M117 146l18 15 16 4 14-18 8 11-12 22-12-9-12 8-24-20Z', paper);
  const buttons = '<g fill="' + ink + '"><circle cx="154" cy="189" r="2"/><circle cx="156" cy="202" r="2"/><circle cx="157" cy="215" r="2"/></g>';
  switch (era) {
    case 'early':
      return path('M117 148q22 22 47 0l12 13q-25 33-65 1Z', paper) +
        cuts('M115 159l3-4m1 8 4-6m1 9 4-6m0 8 5-7m1 8 3-6m3 6 2-5m4 5v-6m6 5-1-6m7 4-2-6m7 3-2-6m7 2-3-4', ink, 1.3) +
        path('M111 156q-23 11-40 36 15-4 31-3l27-16Z', p.light) +
        cuts('M112 165q10 23 29 40m-22-34q14 26 35 36m-70-21 18-6', ink, 1.25);
    case 'nineteenth':
      if (!specified) {
        return path('M115 149q24 23 50 0l14 13q-16 21-42 36-17-16-34-33Z', p.light) +
          cuts('M111 163q14 13 27 24 16-9 31-23m-50 6 16 13', ink);
      }
      if (feminine) {
        return highCollar + path('M111 157l33 24 30-23 8 7q-13 24-35 43-24-14-46-40Z', p.light) +
          cuts('M109 165q17 20 38 32l28-29m-60 4 13 11m12 13 9 6 15-15', ink, 1.1) + buttons;
      }
      return path('M118 150l24 16 22-18 14 16-26 63-39-61Z', paper) +
        path('M137 166l10-3 11 3-4 8 5 28-8 13-7-12 4-29Z', ink) +
        path('M112 154l-13 18 16 3-8 7 43 44-22-57Zm56 0 16 9-6 10 4 5-28 47 11-43Z', p.light);
    case 'early-modern':
      return highCollar +
        path(feminine ? 'M117 158q17 16 29 18l17-10 9 2q-8 22-23 33-18-18-36-26Z'
          : 'M112 154l10 11 16 63-18-6-6-24-13-12Zm55 3 10 1-12 65-10 3 6-42Z', p.light) + buttons +
        cuts('M115 174l8 25m-4-23 9 30m40-29-6 32', ink);
    case 'mid-century':
      return path('M122 149l22 14 21-13 9 10-10 23-17-14-13 17-21-26Z', paper) +
        cuts('M146 170l8 60m-14-44 3 15m24-9 19-1-1 15-15 3Z', ink, 1.5) +
        '<circle cx="150" cy="187" r="1.6"/><circle cx="152" cy="202" r="1.6"/>';
    case 'contemporary':
      return path('M118 150q25 25 49-1l6 12q-28 36-62-1Z', p.light) +
        cuts('M116 157q26 26 53-1m-59 8q-3 19-16 27m84-26 13 20', ink, 1.45) +
        cuts('M118 159l-2 4m6-1-2 4m7-1-1 4m6-3-1 4m7-2v4m6-4v4m6-6 1 4m5-6 1 3m4-6 2 3', ink, 0.9);
    default:
      return cuts('M115 157q26 23 54-1m-39 16 7 34m-12-35 6 25m32-26-2 17', ink, 1.45);
  }
}

function sleeves(p, t) {
  return `
    ${path('M188 255q3-13 13-11 17 0 24 13l-1 23q-7 19-35 20H84q17-16 45-22Z', p.light, 1.9)}
    ${path('M70 233q13-6 31 0l56 17-6 28q-32 2-67-9-23-6-21-21Z', p.cloth, 2)}
    ${path('M149 248l13 3-5 29-12-3Z', p.light)}
    ${path('M162 253q8-5 15-9l10-6q6-2 6 2l-10 9 14-7q6-2 6 2l-15 10 14-7q6-2 5 2l-15 10 10-5q5-3 5 1l-12 10q-9 6-20 5l-17 3Z', t.skin, 1.65)}
    ${cuts('M167 258l9-6m-2 12 10-5m-119-14q17-6 32-1m-33 4q16-5 26-1m-19 11q25 8 49 9m-24-5 37 7m10 2 4-14m-1 18 5-15m23 25 22-7m-14 8q17-2 27-10m-74 19 23-6m-2 8 16-5', ink, 1.25)}
    ${cuts('M76 237q11-2 20 1m-4 22 22 5m75 22 15-6', paper, 1)}
  `;
}

function studio(p, writing, books) {
  const wall = writing ? '#abb8aa' : '#c4a071';
  const trim = writing ? '#566b66' : '#78604a';
  const shelves = writing
    ? path('M0 27h80v119H0Z', trim) +
      path('M0 34h72v40H0Zm0 47h72v53H0Z', '#c6b187') +
      cuts('M4 72V41h8v31m4 0V36h6v36m5-1 4-29 7 1-4 29m7 0V39h7v33m4 0 9-36 5 2-9 34M3 130v-31h8v31m5 0 2-42 6 1-2 41m5 0 8-39 6 2-8 37m7 0v-29h10v29m3 0 6-41 5 1-6 40', ink, 2) +
      cuts('M5 46h6m6 0h4m7 12 7 1m7-12h6m-43 64h7m6-7h5m18 10h9', paper, 1.8)
    : path('M0 31h65v5H0Zm0 40h75v6H0Z', trim) +
      path('M8 70l1-20h14l2 20Zm27 0 2-27h18l2 27Zm23 0 1-15h8l2 15Z', p.cloth) +
      cuts('M8 51h17m-18 17h20m9-24h20m-21 24h23m1-12h10m-57 0 9-1m-10 4 10-1m-10 4 10-1m16-11 16-2m-17 6 17-2m-17 6 18-2m-18 6 18-2', paper, 1.3);
  const window = path('M193 16h92v139h-92Z', trim, 2) +
    path('M199 22h77v124h-77Z', '#d7c597') +
    path(writing
      ? 'M200 145V104h11V83h10v20h10V73h17v21h11V62h16v83Z'
      : 'M199 145v-18q12-8 21-10 9-19 15-18 7 1 10 13 13-24 31-27v60Z', p.hill) +
    path('M231 20h4v127h-4Zm-32 60h77v4h-77Z', trim, 1.0) +
    cuts('M203 29l17-4m-17 10 12-3m22-1 20-5m-52 32 15-4m16 7 30-7m-26 37 22-5', paper);
  return `<rect width="300" height="300" fill="${wall}"/>
    ${cuts('M2 8h122m9 0h40m-85 4h35m34 87h20m-169 24h52m-36 4h15m116 16h21m109-98h16m-15 84h14', trim, .75)}
    ${shelves}${books ? path('M188 24h100v109H188Z', trim, 2) +
      path('M193 29h90v97h-90Z', '#51645b') +
      cuts('M200 47h40m-40 5h19m38-1 8-12 9 13Zm-57 21q8-9 13 0t12 0m-35 13h53m-53 6h23m-23 9h15m25-5 12-24 10 24Zm12 0V75', paper, 1) : window}
    ${path('M0 155h300v149H0Z', trim)}
    ${cuts('M0 163h300M8 173v127m7-127v126m12-125v122m12-123v126m12-122v121m206-125v127m15-126v126m12-126v127m9-126v126', '#b3916b', 1)}
  `;
}

// A needle, the stretched thread and the drape make a continuous line from
// the raised hand to the lower supporting hand and the work on the bench.
function sewing(p, fullSleeve, t) {
  const cuff = '#af7358';
  return `
    ${path('M178 164q26 10 31 36l9 30-11 13-19-8q3-29-12-51Z', p.cloth)}
    ${path('M178 242q15-9 27-9l21 2q9 0 13 8l-8 17-46 5Z', paper)}
    ${path('M-4 285q62-26 120-20 44-25 86-24 48 2 103 32v30H-4Z', '#8c5543', 2.2)}
    ${path('M94 276q15-10 51-22l34-12q13-5 30-4 29-3 36 9t19 14q16 3 31 15l-7 27H71q20-11 23-27Z', '#be875e', 2)}
    ${path('M129 277q35-25 63-28-22 7-33 19-11 8-30 9Zm50 26q16-21 40-26-13 9-23 26Zm61-55q-8 5-10 10 12-6 23-2Z', '#825441', 0)}
    ${cuts('M76 298q23-15 45-19m-13 16q37-36 81-46m-43 31q25-21 50-26m-31 22 22-12m9-11q13-5 19-3m9 26q19-16 42-10m-24 6 15-3m-51 31 21-14m4 8 18-11m3 8 15-10', ink, 1.25)}
    ${cuts('M101 280l5-3m4-1 5-3m4-1 5-2m4-1 5-3m69-24 4-1m4 0h4m4 0 4 1m-99 46 5-3m4-2 5-4m5-1 4-4', paper, 1.8)}
    ${path(fullSleeve
      ? 'M111 169q-20-14-35 2-13 11-13 23-12 17-6 34 3 12 17 16 9 5 17 0l34-12 17-19-11-14-27 13q12-24 7-43Z'
      : 'M109 165q-22-1-33 25l-13 37q-2 14 12 16l25-7 38-21-7-17-32 12Z', p.light, 2)}
    ${path('M126 201l11-7 12 18-12 11Z', cuff)}
    ${path('M138 197l9-13 6-12q2-4 5-2 4 3 0 11l12-13q4-3 6 0l-6 12 6-5q4-2 5 1l-8 13-11 9-14 12Z', t.skin)}
    ${cuts('M151 188l6-6m6 7 6-9m-3 12 7-8m-25 15 6-5m58 47 8 4 4 5m-3-9q9 0 13 7m-8-8 8 4m-100-35 6 9m-63-37q-10 9-10 29m12-19q-5 9-5 20m13-26-6 15m-13 17q10 4 20-1m-17 7q12 2 27-5m-21 8 13-3m20-44 6-8m-3 13 5-7m77-13 9 22m-6-9 5 13', ink, 1.35)}
    ${cuts('M71 192q3-12 12-18m-19 48 3 5m11 9 13-3m22-21 10-7m64-14 8 14', paper, 1.25)}
    ${cuts('M166 174l17-16', ink, 1.8)}
    ${cuts('M180 160q34-21 33 2-2 18-21 39t9 37', ink, 1.15)}
  `;
}

function tillage(p, t) {
  return `
    ${path('M169 168q19-8 31 21l1 3-1-35 16-4 8 53q2 18-12 22-15 4-23-13l-17-25Z', p.cloth, 2)}
    ${path('M196 154l20-6 6 20-22 6Z', p.light)}
    ${path('M100 300 256 60q2-4 6-2t2 6L109 304Z', '#ae8051', 2)}
    ${path('M257 67l-6-7q-7-6-13-5l-5 17q-9 10-25 7l12-36q14-3 22 5 10 0 18 6l7 6-5 9Z', '#688079', 2.1)}
    ${path('M196 154l-2-9-4-7q-2-4 1-6 3-1 7 5l4-7q2-4 6-2l9 6q5 4 2 9l-7 9-9 6Z', t.skin)}
    ${cuts('M201 135l9 6m-4-9 9 6m-16 3 8 5m-1 5 6-3', ink, 1.15)}
    ${cuts('M213 76l10-30 8-1m-13 26 7-19m2-4 4 1m25 18-71 108m-39 66-28 43', ink, 1.1)}
    ${path('M105 171q-25-6-35 22l-12 35q-5 19 10 28 9 5 21-1l54-23-5-21-45 13 12-28Z', p.cloth, 2.1)}
    ${path('M119 213l19-8 10 25-16 10Z', p.light)}
    ${path('M140 209l11-14q3-6 7-4 3 2 1 9l10-9q4-4 7-1l-8 12 7-6q5-1 5 3l-10 12 4-2q4 0 3 3l-11 11-20 6Z', t.skin)}
    ${cuts('M145 215l8-9m4 12 12-15m-9 17 10-10m-6 11 8-7m-40 5 7 13m-61-44q-10 13-13 27m17-20-4 11m-1 11-8 5m-6 13q8-5 22-7m-21 11q19-8 34-9m-29 12 12-3m20-17 15-8m64-19 8 17m5 6 9 12m7-11 10-15m-106 68 7-7m-13 6 5-5', ink, 1.45)}
    ${cuts('M73 199l6-10m-12 49 10-5m22-8 12-5m80-26 6 11m29-2 6-13', paper, 1.1)}
  `;
}

function reporting(p, contemporary, t) {
  const jacket = contemporary ? path('M111 154l16 6 16 23 15 60-19 42-34 13 3-57-29-13 13-55Zm59 1 16 7 17 15 11 35-20 26-14 60h-24l7-87Z', p.light, 1.8) +
    path('M108 159l14 3 15 45-17-12-6 2 1-14-10-5Zm62 0 12 8-1 7 5 5-19 23Z', p.cloth) +
    cuts('M128 187l14 44m-11-27 8 30m46-52 6 14m-90 37-3 24m11-31 8 4m50-19-3 22', ink) : '';
  return `${jacket}
    ${path('M184 202q15-4 23 14l12 26 12-12 12 9-11 20q-7 14-19 5l-29-33Z', p.cloth)}
    ${path('M150 229l59-30 49 16-61 43Z', '#80584a', 2.2)}
    ${path('M151 224l55-30 46 16 4 5-60 38-45-24Z', paper, 1.6)}
    ${path('M155 225l52-28 18 7-51 30Z', '#f7e6be', .8)}
    ${cuts('M173 234l51-30m-45 33 42-25m-38 27 26-16m-23 18 41-24m-69 4 37-20m-31 23 32-17', '#8b7f62', .9)}
    ${path('M100 183q-18-6-27 16l-10 31q-4 14 9 20l16 1 46-18-5-20-35 9 9-22Z', p.cloth, 2)}
    ${path('M118 215l15-6 8 22-15 7Z', p.light)}
    ${path('M134 213l17-15 14-3q5 0 6 4l10 6q4 3 2 6l-8-2 6 4q2 3-1 4l-12-4-9 5-17 10Z', t.skin, 1.65)}
    ${path('M226 246l8-10q5-8 8-6l-2 8 8-9q4-4 7-1l-4 7 4-3q5-3 5 0l-8 12q-7 6-19 9Z', t.skin)}
    ${path('M158 178l4-2 20 38 1 6-5-4Z', ink, 1)}
    ${cuts('M137 217l10-8m13-6q4-5 10-2l8 3m-13 4q4-3 10 1m-13-27 6 12m77 45 6-7m-2 9 5-6m-60-27 5 11m-9-17 8 18m-124-14 9-14m-6 19 10-18m-16 47q12-8 24-9m-18 12 13-4m8-3 18-8m6-3 5 12', ink, 1.15)}
    ${cuts('M160 179l6 12m-93 36 7-4m20 8 7-2m19-14 4 8', paper, 1)}
  `;
}

function occupationScene(occupation) {
  const label = String(occupation || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  if (/\bjornalist/.test(label)) return 'reporting';
  if (/\b(lavrador|agricultor|campones|agricultora|lavradora|trabalhador rural|trabalhadora rural|agropecuar)/.test(label)) return 'farming';
  if (/\b(professor|educador|docente|escritor|bibliotec)/.test(label)) return 'books';
  if (/\b(costur|alfaiat|bordad|modist)/.test(label)) return 'sewing';
  if (/\b(marceneir|carpint|pedreir|arquitet|engenheir)/.test(label)) return 'drawing';
  if (/\b(music|violin|pianist|cantor|compositor)/.test(label)) return 'music';
  return '';
}

function emblem(scene) {
  const engravings = {
    books: 'M-13-8q7-3 13 2 7-5 13-2V9q-7-2-13 3-6-5-13-3Zm13 2v18m-10-16 7 1m6 0 7-1m-20 7 7 1m6 0 7-1',
    drawing: 'M-11 11 11-11v22Zm6-3 11-11V8Zm6-14 3 3m-6 0 3 3m-6 0 3 3',
    music: 'M-6 6v-14l17-4V3m-17-7 17-4m-17 14q-7-3-8 3t8 2Zm17-3q-7-3-8 3t8 2Z',
  };
  const engraving = engravings[scene];
  if (!engraving) return '';
  return `<g transform="translate(260 252)">
    <circle r="21" fill="${paper}" stroke="${ink}" stroke-width="2"/>
    <circle r="17.6" fill="none" stroke="${ink}" stroke-width=".65"/>
    ${cuts(engraving, ink, 1.5)}</g>`;
}

export function renderCardArt({ era = 'unknown', occupation = '', sex = '', child = false, variant = 0, traits = {} } = {}) {
  const period = Object.hasOwn(periods, era) ? era : 'unknown';
  const palette = periods[period];
  const feminine = /^(f|feminin[oa]|female|mulher)$/i.test(String(sex).trim());
  const specified = feminine || /^(m|masculin[oa]|male|homem)$/i.test(String(sex).trim());
  const t = figureTraits(traits);
  const scene = child ? '' : occupationScene(occupation);
  const workHat = path('M105 72q6-12 11-33 6-11 14-11l15 4 8-2q8-3 13 5l14 19q15-2 24 2l12 4q-20 10-42 6-34 2-62 12-18 7-27 4 1-5 20-10Z', '#c69d63', 2) +
    path('M110 62q29-13 65-11l4 6q-38 1-69 13Z', ink) +
    cuts('M119 54l8-18m-4 17 6-14m4 9 3-9m2 8 4-8m12 2 6 5m-4-7 7 6m-39-1 12-3m-16 8 12-3m36 16 20-1m-55 4-26 8', paper, 1.15);
  // Hats sit above the hairline, so the recorded hair always shows.
  const head = face(feminine ? 'feminine' : specified ? 'masculine' : 'neutral', child, t) +
    (scene === 'farming' && period !== 'unknown' ? workHat :
      scene === 'sewing' ? '' : headwear(period, palette, feminine, child));
  let action = sleeves(palette, t);
  let headAngle = '';
  if (scene === 'sewing') {
    action = sewing(palette, period === 'nineteenth' || period === 'early', t);
    headAngle = 'rotate(21 142 150)';
  } else if (scene === 'farming') {
    action = tillage(palette, t);
    headAngle = 'rotate(-9 145 153)';
  } else if (scene === 'reporting' || scene === 'books') {
    action = reporting(palette, period === 'contemporary', t);
    headAngle = 'rotate(14 144 151)';
  }
  const interior = scene === 'sewing' || scene === 'reporting' || scene === 'books';
  const setting = interior ? studio(palette, scene !== 'sewing', scene === 'books') : hills(palette);
  const plate = Number.isSafeInteger(variant) ? Math.abs(variant) % 4 : 0;
  const mirror = 'translate(300 0) scale(-1 1)';
  return `<svg x="0" y="0" width="300" height="300" viewBox="0 0 300 300" overflow="hidden" aria-hidden="true">
    <g transform="${plate % 2 ? mirror : ''}" stroke-linejoin="round" stroke-linecap="round">
      <g transform="${plate >= 2 ? mirror : ''}">${setting}</g>
      <g transform="${child ? 'translate(28 78) scale(.78)' : 'translate(-12 -9) scale(1.08)'}">
        ${body(palette)}
        <g transform="${child ? 'translate(-15 -11) scale(1.10)' : headAngle}">${head}</g>
        ${costume(period, palette, feminine, specified)}
        ${action}
      </g>
      ${interior ? '' : foliage}
      ${emblem(scene)}
    </g></svg>`;
}
