import researchApi from './plugins/research-api.js';
import { defineConfig } from 'astro/config';
import localDocuments from './plugins/local-documents.js';
import inboxUpload from './plugins/inbox-upload.js';
import proposalsApi from './plugins/proposals-api.js';
import { treesRoot } from './lib/genealogies.js';
import { fileURLToPath } from 'node:url';
const projectRoot = fileURLToPath(new URL('../', import.meta.url));
export default defineConfig({
  output: 'static',
  vite: {
    define: { __AIDAMS_TREES_ROOT__: JSON.stringify(treesRoot), __AIDAMS_PROJECT_ROOT__: JSON.stringify(projectRoot) },
    plugins: [researchApi({ treesRoot, projectRoot }), localDocuments(treesRoot), inboxUpload({ treesRoot, projectRoot }), proposalsApi({ treesRoot, projectRoot })]
  }
});
