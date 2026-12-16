// Prints, as JSON, the card portrait of each person of a tree: {"p001": "<svg…>"}. Used by the timeline map.
// --tree reads a genealogy folder; --stdin reads {"pessoas", "relacoes", "ids"} from the timeline generator.
// --cards prints {"portraits": {...}, "cards": {...}} instead, with each person's whole card for the tree artifact.
import { readFileSync } from 'node:fs';
import { basename, dirname, resolve } from 'node:path';
import { parseArgs } from 'node:util';
import { loadTree } from '../lib/genealogies.js';
import { renderPersonCard, renderPortrait } from '../src/lib/person-card.mjs';

try {
  const { values } = parseArgs({ options: { tree: { type: 'string' }, person: { type: 'string', multiple: true }, stdin: { type: 'boolean' }, cards: { type: 'boolean' } } });
  let tree;
  let wanted = values.person ? new Set(values.person) : null;
  if (values.stdin) {
    const input = JSON.parse(readFileSync(0, 'utf8'));
    tree = { pessoas: input.pessoas ?? [], relacoes: input.relacoes ?? [] };
    if (Array.isArray(input.ids)) wanted = new Set(input.ids);
  } else {
    if (!values.tree) throw new Error('Informe --tree trees/<árvore> ou --stdin.');
    const folder = resolve(values.tree);
    tree = loadTree(basename(folder), dirname(folder));
  }
  const portraits = {};
  const cards = {};
  const context = { people: tree.pessoas, relations: tree.relacoes };
  for (const person of tree.pessoas) {
    if (wanted && !wanted.has(person.id)) continue;
    portraits[person.id] = renderPortrait(person, context);
    if (values.cards) cards[person.id] = renderPersonCard(person, context);
  }
  process.stdout.write(JSON.stringify(values.cards ? { portraits, cards } : portraits));
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
