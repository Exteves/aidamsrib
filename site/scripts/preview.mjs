import researchApi from '../plugins/research-api.js';
// Serves the static build with the same local middlewares as `astro dev`: original documents,
// reviewed excerpts and the upload page. `astro preview` drops the project's Vite plugins
// (Astro 7 builds its preview server from its own plugin set), so it cannot serve them.
import { existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { preview } from 'vite';
import localDocuments from '../plugins/local-documents.js';
import inboxUpload from '../plugins/inbox-upload.js';
import { treesRoot } from '../lib/genealogies.js';

const root = fileURLToPath(new URL('../', import.meta.url));
const projectRoot = fileURLToPath(new URL('../../', import.meta.url));
const outDir = fileURLToPath(new URL('../dist/', import.meta.url));
if (!existsSync(outDir)) {
  console.error('Build ausente: execute npm run site:build antes da prévia.');
  process.exit(1);
}
const arg = (name, fallback) => { const index = process.argv.indexOf(name); return index > -1 ? process.argv[index + 1] : fallback; };
const server = await preview({
  configFile: false,
  root,
  appType: 'mpa',
  build: { outDir },
  preview: { host: arg('--host', '127.0.0.1'), port: Number(arg('--port', 4321)), strictPort: true },
  plugins: [researchApi({ treesRoot, projectRoot }), localDocuments(treesRoot), inboxUpload({ treesRoot, projectRoot })],
});
server.printUrls();
