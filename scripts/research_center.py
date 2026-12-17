"""Central local. Os registros oficiais são lidos, nunca alterados."""
import argparse
from datetime import date, timedelta
import json
from pathlib import Path
import re
import sys
import time

import dna
from investigation_tools import check_tools, tools_view, import_metrics, simulate
import genealogia as g
from research_profiles import profiles
from planejamento import queue

STATE = 'research/center.json'
STAGES = ('identificado', 'preparado', 'enviado', 'aguardando', 'respondido', 'incorporado', 'sem_resposta')
WAIT = ('enviado', 'aguardando', 'sem_resposta', 'incorporado')


def private_file(root, name):
  path = g.safe_path(root, name)
  g.require(path == root / name, 'Caminho privado inválido.')
  return path


def legacy_metrics(root, kits):
  # Only one unambiguous inventory. Never read the contact column into the response.
  if len(kits) != 1: return {}
  result = {}
  for path in sorted(private_file(root, 'research/dna').glob('match-review-????-??-??.md')):
    if path.is_symlink() or not path.is_file(): continue
    for line in path.read_text().splitlines():
      match = re.fullmatch(r'\|\s*([a-z][a-z0-9-]*)\s*\|[^|]*\|\s*(\d+(?:[,.]\d+)?) cM\s*\|', line)
      if match:
        result[match[1]] = float(match[2].replace(',', '.'))
  return result


def task_id(kit, ref):
  return 'dna-' + g.digest(g.encode([kit, ref]))[:16]


def contact_history(task, state):
  entries = state.get('contatos', {}).get(task['id'], [])
  searches = task.get('buscas', [])
  sent = [{'estado': 'enviado', 'data': b['data'], 'origem': 'relato'} for b in searches
    if b.get('resultado', '').casefold().startswith('envio informado pelo usuário')]
  if entries:
    return [s for s in sent if s['data'] < entries[0]['data']] + entries
  if task['estado'] == 'bloqueada' and re.search(r'aguard\w* (?:a )?(?:resposta|retorno)', task['proximo_passo'], re.I):
    return sent + [{'estado': 'aguardando', 'data': searches[-1]['data'] if searches else None, 'origem': 'tarefa'}]
  if sent: return sent
  return [{'estado': 'identificado', 'data': None}] if task['id'].startswith('dna-') and task['estado'] == 'aberta' else []


def groups(edges):
  graph = {key: set() for key in edges}
  for key, links in edges.items():
    for other in links:
      if other in graph:
        graph[key].add(other)
        graph[other].add(key)
  result = {}
  for key in sorted(graph):
    if not graph[key] or key in result: continue
    pending = [key]
    while pending:
      ref = pending.pop()
      if ref not in result:
        result[ref] = key
        pending.extend(graph[ref])
  return result


def tests_view(kits, state, legacy):
  views = []
  for key, kit in kits.items():
    metrics = state.get('medidas', {}).get(key, {})
    links = {ref: metrics.get(ref, {}).get('compartilhadas', []) for ref in kit['pistas']}
    clusters = groups(links)
    matches = []
    for ref, item in kit['pistas'].items():
      values = metrics.get(ref, {})
      matches.append({'id': ref, 'portal': item['portal'], 'data': values.get('data', item['data']),
        'tarefa': task_id(key, ref), 'grupo': clusters.get(ref), 'cm': values.get('cm', legacy.get(ref)),
        'segmento': values.get('segmento'), 'ramo': values.get('ramo'), 'duplicada_de': values.get('duplicada_de'),
        'compartilhadas': links[ref], 'revisao_anterior': 'cm' not in values and ref in legacy})
    matches.sort(key=lambda m: (-(m['cm'] or 0), m['id']))
    views.append({k: kit[k] for k in ('id', 'pessoa', 'laboratorio', 'ramo')} | {'pistas': matches,
      'duplicado_de': state.get('duplicados', {}).get(key)})
  return views


def update(state, plan, data, kits, today):
  g.require(plan and set(plan) <= {'contatos', 'medidas', 'intervalo', 'duplicados', 'contextos', 'alternativas', 'linhagens', 'faixas'}, 'Plano inválido.')
  check_tools(plan, state, data, kits)
  tasks = {t['id']: t for t in data.get('tarefas', [])}
  for item in plan.get('contatos', []):
    tid = item['tarefa']
    g.require(tid in tasks and item['estado'] in STAGES and set(item) <= {'tarefa', 'estado', 'data', 'fonte', 'rever_em'}, 'Contato inválido.')
    history = state.setdefault('contatos', {}).setdefault(tid, [])
    when = date.fromisoformat(item['data'])
    g.require(when <= today and (not history or when >= date.fromisoformat(history[-1]['data'])), 'Confira a data do contato.')
    if item.get('rever_em'): g.require(date.fromisoformat(item['rever_em']) >= when, 'Retorno anterior ao contato.')
    if 'fonte' in item or item['estado'] == 'incorporado':
      g.require(any(f['id'] == item.get('fonte') for f in data['fontes']), 'Indique a fonte catalogada.')
    if not history or history[-1] != item: history.append(item)
  for item in plan.get('medidas', []):
    key, ref = item['teste'], item['pista']
    refs = set(kits[key]['pistas'])
    g.require(ref in refs and set(item) <= {'teste', 'pista', 'cm', 'segmento', 'ramo', 'compartilhadas', 'duplicada_de', 'data'}, 'Pista inválida.')
    values = state.setdefault('medidas', {}).setdefault(key, {})
    row = values.setdefault(ref, {})
    g.require(date.fromisoformat(row.get('data', item['data'])) <= date.fromisoformat(item['data']) <= today, 'Data de consulta inválida.')
    row.update(item)
    for field in ('cm', 'segmento'):
      if field in row: g.require(type(row[field]) in (int, float) and 0 < row[field] <= 8000, 'cM inválido.')
    g.require(row.get('segmento', 0) <= row.get('cm', 8000), 'Segmento maior que o total.')
    g.require(row.get('ramo') in (None, 'materno', 'paterno', 'ambos', 'indefinido'), 'Ramo inválido.')
    g.require(isinstance(row.get('compartilhadas', []), list) and set(row.get('compartilhadas', [])) <= refs - {ref}, 'Pista compartilhada inválida.')
    if row.get('duplicada_de') is not None:
      g.require(row['duplicada_de'] in refs - {ref}, 'Duplicata inválida.')
  for key, other in plan.get('duplicados', {}).items():
    g.require(key in kits and (other is None or (other != key and kits[key]['pessoa'] == kits[other]['pessoa'])), 'Titulares distintos.')
    state.setdefault('duplicados', {})[key] = other
  for mapping in [state.get('duplicados', {})] + [{k: v.get('duplicada_de') for k, v in m.items()} for m in state.get('medidas', {}).values()]:
    g.require(not any(mapping.get(target) for target in mapping.values()), 'Indique uma duplicata direta, sem ciclos.')
  for entry in plan.get('contextos', []):
    g.require(set(entry) == {'pessoa', 'fonte', 'texto', 'localizador'} and all(isinstance(v, str) and v.strip() for v in entry.values())
      and any(p['id'] == entry['pessoa'] for p in data['pessoas']) and any(f['id'] == entry['fonte'] for f in data['fontes']), 'Contexto sem pessoa, fonte ou localização.')
    if entry not in state.setdefault('contextos', []): state['contextos'].append(entry)
  if 'intervalo' in plan:
    days = plan['intervalo']
    g.require(type(days) is int and 0 <= days <= 3650, 'Intervalo em dias inválido.')
    state.update(intervalo=days, inicio=today.isoformat())


def snapshot(root, data, tests, state):
  def hashes(rows):
    return {row['id']: g.digest(g.encode(row)) for row in rows}
  inbox = private_file(root, 'inbox')
  files = {g.digest(str(p.relative_to(inbox)).encode()): str((p.stat().st_size, p.stat().st_mtime_ns))
    for p in inbox.rglob('*') if not p.is_symlink() and p.is_file() and not p.name.startswith('.')}
  captures = private_file(root, 'data/capturas.json')
  portals = g.load(captures) if captures.exists() else []
  return {'capturas': hashes([c for c in portals if 'familysearch' in c.get('portal', '').casefold()]),
    'fontes': hashes(data['fontes']), 'pessoas': hashes(data['pessoas']), 'relações': hashes(data['relacoes']),
    'DNA': hashes(tests), 'FamilySearch': hashes(data.get('conciliacao', {}).get('correspondencias', [])),
    'divergências': hashes(data.get('conciliacao', {}).get('divergencias', [])), 'entrada': files,
    'tarefas': hashes(data.get('tarefas', [])), 'contatos': {k: g.digest(g.encode(v)) for k, v in state.get('contatos', {}).items()}}


def review(state, current, today):
  days = state.get('intervalo', 0)
  last = state.get('ultima')
  due = date.fromisoformat(max(last or '', state['inicio'])) + timedelta(days=days) if days else None
  changes = {}
  for category, rows in current.items():
    old = state.get('base', {}).get(category, {})
    changed = sorted(k for k, v in rows.items() if old.get(k) != v)
    if changed: changes[category] = len(changed) if category == 'entrada' else changed
  return {'intervalo': days, 'ultima': last, 'proxima': due and due.isoformat(), 'vencida': bool(due and due <= today),
    'mudancas': changes if 'base' in state else {}}


def priorities(data, contacts, people, today):
  agenda = queue(data, data['arvore'].get('raiz'), limit=100)
  gaps = {p['id'] for p in people if p['pais'] < 2}
  conflicts = {d['pessoa'] for d in data.get('conciliacao', {}).get('divergencias', []) if not d.get('data_resolucao')}
  result, waiting = [], []
  for task in agenda['fila'] + agenda['aguardando']:
    tid = task['id']
    latest = contacts.get(tid, [{}])[-1]
    ids = set(task['pessoas'])
    plan = task['planejamento']
    reasons = {**task['criterios_prioridade'], 'filiação incompleta': 15 if ids & gaps else 0,
      'divergência': 8 if ids & conflicts else 0, 'pista de DNA': 8 if tid.startswith('dna-') else 0,
      'acesso disponível': 5 if plan['acesso'] == 'disponivel' else 0, 'buscas anteriores': -min(10, task['total_buscas'] * 2)}
    target = latest.get('rever_em') or plan.get('rever_em')
    blocked = task.get('motivo_espera') or latest.get('estado') in WAIT or (target and target > today.isoformat())
    row = {'id': tid, 'pergunta': task['pergunta'], 'acervo': task['acervo'], 'passo': task['proximo_passo'],
      'pontos': sum(reasons.values()), 'motivos': {k: v for k, v in reasons.items() if v}, 'rever_em': target,
      'anterior': (task['ultima_busca'] or {}).get('resultado'), 'espera': task.get('motivo_espera')}
    (waiting if blocked else result).append(row)
  return {'fila': sorted(result, key=lambda r: -r['pontos']), 'espera': waiting, 'omitidos': agenda['omitidos']}


def run(root, plan=None, finish=False, write=False, today=None):
  root = root.resolve()
  today = today or date.today()
  path = private_file(root, STATE)
  before = path.read_bytes() if path.exists() else None
  state = json.loads(before) if before else {}
  register = private_file(root, dna.REGISTER)
  kits = g.load(register) if register.exists() else {}
  data = g.read_tree(root)
  if plan is not None: update(state, plan, data, kits, today)
  tests = tests_view(kits, state, legacy_metrics(root, kits))
  current = snapshot(root, data, tests, state)
  simulate(tests, state.get('faixas', []))
  if finish or (plan and plan.get('intervalo') and 'base' not in state):
    state['base'] = current
  if finish: state['ultima'] = today.isoformat()
  people, places = profiles(data, state.get('contextos', []))
  contacts = {t['id']: history for t in data.get('tarefas', []) if (history := contact_history(t, state))}
  result = {**tools_view(data, state, tests), 'revisao': review(state, current, today), 'testes': tests, 'pessoas': people, 'lugares': places,
    'contatos': [{'id': t['id'], 'assunto': t['pergunta'], 'historico': contacts[t['id']]} for t in data.get('tarefas', []) if t['id'] in contacts],
    **priorities(data, contacts, people, today)}
  from workbench import enrich
  enrich(root, data, result, today)
  if plan is not None:
    result['simulacao'] = {k: len(v) if isinstance(v, (list, dict)) else v for k, v in plan.items()}
  if finish or plan is not None:
    content = g.encode(state)
    result['gravado'] = False
    if write and content != before:
      result['gravado'] = g.commit(root, {STATE: content}, 'Atualizar central privada de investigação', {STATE: before})
  return result


def main():
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument('--arvore', type=Path, required=True)
  action = parser.add_mutually_exclusive_group()
  action.add_argument('--csv', help='CSV normalizado de correspondências por pista')
  action.add_argument('--plano', type=Path)
  action.add_argument('--concluir', action='store_true')
  action.add_argument('--monitorar', action='store_true', help='Verificar a agenda a cada hora e emitir o relatório local quando vencer.')
  parser.add_argument('--gravar', action='store_true')
  args = parser.parse_args()
  if args.gravar and not (args.plano or args.csv or args.concluir): parser.error('Informe o plano ou a conclusão.')
  previous = None
  while True:
    report = run(args.arvore, import_metrics(args.arvore.resolve(), args.csv) if args.csv else g.load(args.plano) if args.plano else None, args.concluir, args.gravar)
    schedule = report['revisao']
    if not args.monitorar or (schedule['vencida'] and schedule != previous):
      if args.monitorar:
        from workbench import maintenance
        report['manutencao'] = maintenance(args.arvore.resolve())
      print(json.dumps(report, ensure_ascii=False), flush=True)
    if not args.monitorar: break
    g.require(schedule['intervalo'], 'Escolha o intervalo antes de monitorar.')
    previous = schedule
    time.sleep(3600)


if __name__ == '__main__':
  try: main()
  except (ValueError, TypeError, KeyError, OSError, AttributeError) as exc:
    sys.exit(f'Erro na central: {exc}')
