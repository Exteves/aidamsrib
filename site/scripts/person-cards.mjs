import { lstatSync, mkdirSync, mkdtempSync, renameSync, rmSync, writeFileSync } from 'node:fs';
import { basename, dirname, join, resolve } from 'node:path';
import { parseArgs } from 'node:util';
import { loadTree } from '../lib/genealogies.js';
import { printCard, renderCardBack, renderPersonCard } from '../src/lib/person-card.mjs';

try {
  const { values } = parseArgs({ options: {
    tree: { type: 'string' }, person: { type: 'string' }, write: { type: 'boolean' }, print: { type: 'boolean' },
  } });
  if (!values.tree) throw new Error('Informe --tree trees/<árvore>.');
  const folder = resolve(values.tree);
  const tree = loadTree(basename(folder), dirname(folder));
  const people = values.person === undefined ? tree.pessoas : tree.pessoas.filter((p) => p.id === values.person);
  if (values.person !== undefined && !people.length) throw new Error('Pessoa ausente na árvore selecionada.');
  const cards = people.map((person) => {
    if (!/^[A-Za-z0-9_.:-]+$/.test(person.id)) throw new Error('ID de pessoa inválido.');
    const svg = renderPersonCard(person, { people: tree.pessoas, relations: tree.relacoes });
    const back = renderCardBack();
    const files = [{ filename: person.id + '.svg', svg }, { filename: person.id + '-verso.svg', svg: back }];
    // --print adds the print-shop version, 63 x 88 mm with 3 mm of bleed.
    if (values.print) files.push({ filename: person.id + '-print.svg', svg: printCard(svg) }, { filename: person.id + '-verso-print.svg', svg: printCard(back) });
    return files;
  }).flat();
  const perCard = values.print ? 4 : 2;
  const archive = join(tree.root, '.archive');
  const target = join(archive, 'person-cards');
  if (values.write) {
    for (const dir of [archive, target]) {
      if (!lstatSync(dir, { throwIfNoEntry: false })) mkdirSync(dir, { mode: 0o700, recursive: true });
      if (!lstatSync(dir).isDirectory()) throw new Error('O destino precisa ser um diretório local da árvore.');
    }
    const staging = mkdtempSync(join(target, '.export-'));
    try {
      for (const { filename, svg } of cards) writeFileSync(join(staging, filename), svg, { mode: 0o600 });
      for (const { filename } of cards) renameSync(join(staging, filename), join(target, filename));
    } finally {
      rmSync(staging, { recursive: true, force: true });
    }
  }
  console.log(`${values.write ? 'Exportação concluída' : 'Simulação'} · ${cards.length / perCard} carta(s) com verso${values.print ? ', também em versão para gráfica (63 × 88 mm, sangria de 3 mm)' : ''} · ${target}`);
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
