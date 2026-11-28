import { readFileSync } from 'node:fs';
const args = process.argv.slice(2);
if (args.length !== 2 || args[0] !== '--config') {
  console.error('Uso: npm run coleta:preparar -- --config trees/<id>/research/config/coleta-config.json');
  process.exit(1);
}
const config = JSON.parse(readFileSync(args[1], 'utf8'));
if (!['familysearch', 'civil-registry'].includes(config.portal)) throw new Error('Portal inválido');
const body = readFileSync(new URL('./coleta-portais.mjs', import.meta.url), 'utf8').replace('export async function', 'async function');
// Feed this function to browser_run_code using the existing authenticated Page.
process.stdout.write(`async (page) => {\n${body}\nreturn await coletarPortal(page, ${JSON.stringify(config)});\n}\n`);
