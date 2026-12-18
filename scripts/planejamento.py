"""Planejamento e ordenação explicável de pesquisas, sem executar consultas externas."""
import copy
from datetime import date

import genealogia as g
from investigacao import normalized, refs, text, validate_interval


def empty_plan():
  return {'versao': 1, 'estado': 'por_delimitar', 'objetivo': None, 'hipoteses': [], 'documento_alvo': None,
    'criterios': {'confirmar': None, 'descartar': None, 'inconclusivo': None},
    'cobertura_acervo': {'estado': 'desconhecida', 'descricao': None, 'fontes': []},
    'acesso': 'a_verificar', 'ganho_esperado': 'desconhecido'}


def validate(plan, data):
  g.require(isinstance(plan, dict) and plan.get('versao') == 1, 'Versão do planejamento inválida')
  g.require(plan.get('estado') in ('por_delimitar', 'delimitado'), 'Estado do planejamento inválido')
  g.require(isinstance(plan.get('hipoteses'), list) and all(isinstance(v, str) and v.strip() for v in plan['hipoteses']), 'Hipóteses de pesquisa inválidas')
  g.require(isinstance(plan.get('criterios'), dict), 'Critérios de encerramento obrigatórios')
  coverage = plan.get('cobertura_acervo', {})
  g.require(coverage.get('estado') in ('verificada', 'parcial', 'desconhecida', 'nao_cobre'), 'Cobertura do acervo inválida')
  refs(coverage.get('fontes'), {s['id'] for s in data['fontes']}, 'Fontes da cobertura')
  if coverage['estado'] != 'desconhecida':
    text(coverage.get('descricao'), 'Descrição da cobertura')
    g.require(coverage['fontes'], 'Cobertura conhecida exige fontes')
  g.require(plan.get('acesso') in ('disponivel', 'indisponivel', 'a_verificar'), 'Acesso do planejamento inválido')
  g.require(plan.get('ganho_esperado') in ('alto', 'medio', 'baixo', 'desconhecido'), 'Ganho esperado inválido')
  if plan['estado'] == 'delimitado':
    for key in ('objetivo', 'documento_alvo'):
      text(plan.get(key), 'Planejamento/' + key)
    for key in ('confirmar', 'descartar', 'inconclusivo'):
      text(plan['criterios'].get(key), 'Critério/' + key)
  if plan.get('periodo') is not None:
    validate_interval(plan['periodo'])
  refs(plan.get('lugares', []), {p['id'] for p in data.get('lugares', [])}, 'Lugares da pesquisa')
  if plan.get('rever_em') is not None:
    date.fromisoformat(plan['rever_em'])


def seed(data):
  result = copy.deepcopy(data)
  for task in result.get('tarefas', []):
    task.setdefault('planejamento', empty_plan())
  return result


def ancestry(data, root):
  """Paths follow accepted local filiation; legal/adoptive nature remains explicit."""
  people = {p['id'] for p in data['pessoas']}
  g.require(root in people, 'Pessoa raiz inexistente')
  paths = {root: []}
  pending = [root]
  while pending:
    child = pending.pop(0)
    for relation in data['relacoes']:
      if relation.get('tipo') != 'filiacao' or relation.get('filho') != child or relation.get('estado') not in ('relato', 'documentado'):
        continue
      pid = relation['progenitor']
      if pid not in paths:
        paths[pid] = paths[child] + [{'relacao': relation['id'], 'estado': relation['estado'], 'natureza': relation.get('natureza')}]
        pending.append(pid)
  return paths


def queue(data, root=None, person=None, limit=20):
  if limit is None: limit = max(1, len(data.get('tarefas', [])))
  else: g.require(1 <= limit <= 100, 'Limite da fila: 1–100')
  people = {p['id'] for p in data['pessoas']}
  g.require(person is None or person in people, 'Pessoa da fila inexistente')
  paths = ancestry(data, root) if root else {}
  candidates, waiting = [], []
  history = {}
  for task in data.get('tarefas', []):
    for search in task['buscas']:
      key = tuple(normalized(search[k]) for k in ('acervo', 'periodo', 'consulta'))
      history.setdefault(key, []).append({'tarefa': task['id'], **search})
  for task in data.get('tarefas', []):
    if task['estado'] in ('concluida', 'cancelada') or person and person not in task['pessoas']:
      continue
    plan = task.get('planejamento') or empty_plan()
    direct = [p for p in task['pessoas'] if p in paths]
    reasons = ['Pessoa na linha ascendente aceita localmente.' if direct else 'Sem ligação ascendente aceita com a raiz selecionada.' if root else 'Raiz não informada; ascendência não priorizada.']
    score = {'linha_direta': 100 if direct else 0,
      'prioridade': {'alta': 30, 'media': 20, 'baixa': 10}[task['prioridade']],
      'ganho_esperado': {'alto': 20, 'medio': 10, 'baixo': 0, 'desconhecido': 0}[plan['ganho_esperado']],
      'cobertura': {'verificada': 10, 'parcial': 5, 'desconhecida': 0, 'nao_cobre': -20}[plan['cobertura_acervo']['estado']],
      'planejamento_delimitado': 5 if plan['estado'] == 'delimitado' else 0}
    repetitions = []
    for search in task['buscas']:
      key = tuple(normalized(search[k]) for k in ('acervo', 'periodo', 'consulta'))
      others = [s for s in history[key] if (s['tarefa'], s['id']) != (task['id'], search['id'])]
      if others:
        repetitions.append({'busca': search['id'], 'ocorrencias': others})
    missing = [key for key in ('objetivo', 'documento_alvo') if not plan.get(key)]
    missing += ['criterios/' + k for k in ('confirmar', 'descartar', 'inconclusivo') if not plan['criterios'].get(k)]
    missing += ['cobertura_acervo'] if plan['cobertura_acervo']['estado'] == 'desconhecida' else []
    item = {**{k: v for k, v in task.items() if k != 'buscas'}, 'total_buscas': len(task['buscas']),
      'ultima_busca': task['buscas'][-1] if task['buscas'] else None, 'historico_completo': 'data/tarefas.json#' + task['id'],
      'planejamento': plan, 'pontuacao': sum(score.values()), 'criterios_prioridade': score,
      'linha_direta': [{'pessoa': p, 'caminho': paths[p]} for p in direct], 'motivos': reasons,
      'lacunas_planejamento': missing, 'consultas_repetidas': repetitions}
    if task['estado'] == 'bloqueada' or plan['acesso'] == 'indisponivel' or plan['cobertura_acervo']['estado'] == 'nao_cobre':
      item['motivo_espera'] = 'Acesso indisponível ou tarefa bloqueada; aguardar e revisar o mesmo destino.' if plan['cobertura_acervo']['estado'] != 'nao_cobre' else 'O acervo delimitado não cobre a pergunta; revisar o planejamento antes de consultar.'
      waiting.append(item)
    else:
      candidates.append(item)
  candidates.sort(key=lambda x: (-x['pontuacao'], x['id']))
  waiting.sort(key=lambda x: (-x['pontuacao'], x['id']))
  return {'versao': 1, 'raiz': root, 'fila': candidates[:limit], 'aguardando': waiting[:limit],
    'omitidos': {'fila': max(0, len(candidates) - limit), 'aguardando': max(0, len(waiting) - limit)},
    'limites': ['Pontuação ordena tarefas; não mede probabilidade de parentesco.',
      'Linha direta segue filiações locais em estado relato/documentado, preservando sua natureza; não certifica ascendência biológica.',
      'Consultas iguais sinalizam possível repetição; a cobertura e o resultado precisam ser comparados.',
      'Nenhuma consulta externa foi executada, encerrada ou substituída por outro portal.']}
