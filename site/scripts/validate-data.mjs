import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { discoverTrees, treeRoot } from '../lib/genealogies.js';
const validator = fileURLToPath(new URL('../../scripts/genealogia.py', import.meta.url));
for (const { slug } of discoverTrees()) {
  const result = spawnSync('python3', [validator, '--arvore', treeRoot(slug), 'validar'], { stdio: 'inherit' });
  if (result.status !== 0) process.exit(result.status ?? 1);
}
