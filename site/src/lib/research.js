export const priorityLabels = { alta: 'Alta', media: 'Média', baixa: 'Baixa' };
export const statusLabels = { aberta: 'A fazer', em_andamento: 'Em andamento', bloqueada: 'Bloqueada', concluida: 'Concluída', cancelada: 'Cancelada' };
export const isActive = (task) => !['concluida', 'cancelada'].includes(task.estado);
export const normalize = (value) => String(value ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLocaleLowerCase('pt-BR');
export const channelLabels = { online: 'Consulta online', local: 'Acervo local', instituicao: 'Consultar instituição' };

export function destinationHref(value) {
  // Control characters are rejected on purpose: they never belong in a local document path.
  // eslint-disable-next-line no-control-regex
  if (typeof value !== 'string' || /[\s\\\u0000-\u001f\u007f]/.test(value)) return null;
  if (value.startsWith('/') && !value.startsWith('//')) return value;
  try {
    const url = new URL(value);
    return url.protocol === 'https:' && !url.username && !url.password ? value : null;
  } catch { return null; }
}

// Recorded ancestry includes uncertain and adoptive links; never infer biology.
export function ancestorIds(root, relations) {
  const result = new Set();
  const visited = new Set([root]);
  const pending = [root];
  while (pending.length) {
    const child = pending.pop();
    for (const relation of relations) {
      if (relation.tipo !== 'filiacao' || relation.filho !== child || visited.has(relation.progenitor)) continue;
      visited.add(relation.progenitor);
      result.add(relation.progenitor);
      pending.push(relation.progenitor);
    }
  }
  return result;
}
export const concernsAncestors = (task, ancestors) => (task.pessoas ?? []).some((id) => ancestors.has(id));
export function rankTasks(tasks, ancestors) {
  const priority = { alta: 0, media: 1, baixa: 2 };
  return [...tasks].sort((a, b) =>
    Number(concernsAncestors(b, ancestors)) - Number(concernsAncestors(a, ancestors)) ||
    (priority[a.prioridade] ?? 3) - (priority[b.prioridade] ?? 3) || a.id.localeCompare(b.id, 'pt-BR')
  );
}
export function matchesTask(task, { query = '', priority = '', status = 'ativas', ancestorsOnly = false } = {}) {
  return (!priority || task.priority === priority) &&
    (status === 'todas' || (status === 'ativas' ? task.active : task.status === status)) &&
    (!ancestorsOnly || task.ancestor) && normalize(task.search).includes(normalize(query).trim());
}
