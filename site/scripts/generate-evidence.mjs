// Reproduce only crops whose regions and relation links were visually reviewed.
import sharp from 'sharp';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { treeRoot } from '../lib/genealogies.js';
import { resolveDocument } from '../plugins/local-documents.js';
const flag = process.argv.indexOf('--arvore');
if (flag === -1 || !process.argv[flag + 1]) throw new Error('Informe --arvore <identificador>');
const root = treeRoot(process.argv[flag + 1]);
const records = JSON.parse(readFileSync(`${root}/data/recortes.json`, 'utf8'));
const sources = JSON.parse(readFileSync(`${root}/data/fontes.json`, 'utf8'));
const hash = (path) => createHash('sha256').update(readFileSync(path)).digest('hex');
for (const record of records.filter((r) => r.estado === 'revisado')) {
  const source = sources.find((s) => s.id === record.fonte);
  const original = resolveDocument(root, source);
  const image = resolveDocument(root, { caminho: record.imagem_origem });
  if (!original || !image || hash(original) !== record.sha256_original || hash(image) !== record.sha256_imagem_origem) throw new Error(`Origem ausente ou alterada: ${record.id}`);
  const metadata = await sharp(image).metadata();
  if (metadata.width !== record.dimensoes_origem.largura || metadata.height !== record.dimensoes_origem.altura) throw new Error(`Dimensões alteradas: ${record.id}`);
  const [left, top, width, height] = record.regiao_pixels;
  const target = `${root}/${record.caminho}`;
  if (!record.caminho.startsWith(`sources/${record.fonte}/excerpts/`)) throw new Error('Destino inválido');
  mkdirSync(`${root}/sources/${record.fonte}/recortes`, { recursive: true });
  await sharp(image).extract({ left, top, width, height }).png().toFile(target);
  record.sha256_recorte = hash(target);
  console.log(`${record.id}: ${width} × ${height}`);
}
writeFileSync(`${root}/data/recortes.json`, `${JSON.stringify(records, null, 2)}\n`);
