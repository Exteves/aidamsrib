import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { resolve } from 'node:path';

const project = typeof __AIDAMS_PROJECT_ROOT__ !== 'undefined' ? __AIDAMS_PROJECT_ROOT__ : fileURLToPath(new URL('../../', import.meta.url));
export function loadReports(tree) {
  const run = spawnSync('python3', [resolve(project, 'scripts/python_env.py'), resolve(project, 'scripts/relatorios.py'), '--arvore', tree.root, 'gerar', '--stdout'], { cwd: project, encoding: 'utf8', timeout: 60000, maxBuffer: 16 * 1024 * 1024 });
  if (run.error || run.status !== 0) throw new Error(`Relatórios de ${tree.slug} indisponíveis. Execute npm run setup:analysis na raiz e valide os dados. ${run.stderr || run.error?.message || ''}`);
  const report = JSON.parse(run.stdout);
  if (report.versao !== 1 || report.arvore !== tree.slug) throw new Error('Relatório incompatível com a genealogia solicitada');
  return report;
}
