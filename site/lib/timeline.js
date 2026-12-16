import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { resolve } from 'node:path';

const project = typeof __AIDAMS_PROJECT_ROOT__ !== 'undefined' ? __AIDAMS_PROJECT_ROOT__ : fileURLToPath(new URL('../../', import.meta.url));
// The same Python generator renders the site page and the exported artifact.
export function loadTimeline(tree) {
  const run = spawnSync('python3', [resolve(project, 'scripts/timeline_map.py'), '--arvore', tree.root, '--stdout'], { cwd: project, encoding: 'utf8', timeout: 60000, maxBuffer: 16 * 1024 * 1024 });
  if (run.error || run.status !== 0) throw new Error(`Linha do tempo de ${tree.slug} indisponível. Valide os dados da genealogia. ${run.stderr || run.error?.message || ''}`);
  const timeline = JSON.parse(run.stdout);
  if (timeline.versao !== 1 || timeline.arvore !== tree.slug) throw new Error('Linha do tempo incompatível com a genealogia solicitada');
  return timeline;
}
