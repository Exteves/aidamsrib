"""Private research plans, institutional coverage, project sessions and match clusters."""
from collections import defaultdict
from datetime import date
from urllib.parse import urlsplit

import genealogia as g
from investigacao import normalized
from planejamento import queue
from registros_vitais import OWN


def ids(row, key, allowed, required=False):
  values = row.get(key, [])
  g.require(isinstance(values, list) and all(isinstance(v, str) and v in allowed for v in values)
    and len(set(values)) == len(values) and (values or not required), 'Confira as referências de ' + key)
  return values


def save(state, row, data, today, root):
  from workbench import code, text, digest
  kind = row['tipo']
  key = code(row, 'id')
  folder = {'acervo': 'acervos', 'projeto': 'projetos', 'objetivo': 'objetivos', 'pista': 'triagem'}[kind]
  records = state.setdefault(folder, {})
  previous = records.get(key)
  g.require(row.get('base') == (digest(previous) if previous else None), 'Registro já existente ou alterado. Reabra a ficha.')
  tasks = {t['id'] for t in data.get('tarefas', [])}
  sources = {s['id'] for s in data['fontes']}
  item = {'id': key}
  if kind == 'acervo':
    for field in ('instituicao', 'lugar', 'registro', 'indice', 'acesso', 'referencia', 'verificado', 'cobertura', 'modalidade'):
      item[field] = text(row, field)
    low, high = row['inicio'], row['fim']
    g.require(type(low) is int and type(high) is int and 1 <= low <= high <= 9999, 'Período de cobertura inválido.')
    g.require(date.fromisoformat(item['verificado']) <= date.fromisoformat(today), 'Verificação no futuro.')
    url = text(row, 'url', True)
    if url:
      parsed = urlsplit(url)
      g.require(parsed.scheme == 'https' and parsed.hostname and not parsed.username and not parsed.password and not parsed.query
        and not parsed.fragment and not any(c.isspace() or c == '\\' for c in url), 'Use URL pública HTTPS sem sessão, parâmetros ou credenciais.')
    item.update(inicio=low, fim=high, url=url)
    message = 'Guardar a cobertura informada para ' + item['instituicao'] + ' nesta genealogia.'
  elif kind == 'objetivo':
    item.update(documento=text(row, 'documento'), tarefas=ids(row, 'tarefas', tasks, True),
      acervos=ids(row, 'acervos', state.get('acervos', {})), custo=row.get('custo'))
    g.require(item['custo'] is None or type(item['custo']) is int and 0 <= item['custo'] <= 100000000, 'Custo estimado inválido.')
    message = f"Planejar {item['documento']} para {len(item['tarefas'])} pergunta(s). A fila será recalculada sem executar pedidos."
  elif kind == 'pista':
    g.require(row['estado'] in ('investigar', 'descartada', 'inconclusiva'), 'Decisão de triagem inválida.')
    from research_evidence import lead_rows
    lead = next((r for r in lead_rows(data, root) if r['id'] == key), None)
    g.require(lead and lead['assinatura'] == row['assinatura'], 'Pista alterada. Atualize a lista.')
    item.update(assinatura=lead['assinatura'], estado=row['estado'], motivo=text(row, 'motivo'), data=today, fontes=lead['fontes'])
    message = 'Registrar a triagem sem confirmar identidade nem criar parentesco.'
  else:
    item.update(titulo=text(row, 'titulo'), objetivo=text(row, 'objetivo'), pessoas=ids(row, 'pessoas', {p['id'] for p in data['pessoas']}, True),
      tarefas=ids(row, 'tarefas', tasks, True), fontes=ids(row, 'fontes', sources), sessoes=(previous or {}).get('sessoes', [])[:])
    session = {k: text(row, k, k in ('hipoteses', 'pendencias', 'conclusao', 'contra', 'favor', 'limites')) for k in
      ('resumo', 'hipoteses', 'pendencias', 'proxima', 'conclusao', 'contra', 'favor', 'limites')}
    session.update(data=today, fontes=item['fontes'], tarefas=item['tarefas'], pessoas=item['pessoas'])
    if session['conclusao']:
      g.require(item['fontes'] and session['limites'], 'Uma conclusão exige fontes e limites explícitos.')
    item['sessoes'].append(session)
    message = 'Acrescentar sessão a ' + item['titulo'] + '. Conclusões ficam em estudo.'
  records[key] = item
  return message


def planning(data, contacts, people, today, state):
  from research_center import WAIT
  agenda = queue(data, data['arvore'].get('raiz'), limit=None)
  gaps = {p['id'] for p in people if p['pais'] < 2}
  conflicts = {d['pessoa'] for d in data.get('conciliacao', {}).get('divergencias', [])
    if not d.get('data_resolucao') and d.get('situacao', {}).get('pesquisa', 'aberta') == 'aberta'}
  result, waiting = [], []
  groups = defaultdict(set)
  docs = {}
  for obj in state.get('objetivos', {}).values():
    key = ('plano', obj['id'])
    docs[key] = obj
    groups[key].update(obj['tarefas'])
  for task in agenda['fila'] + agenda['aguardando']:
    tid = task['id']
    latest = contacts.get(tid, [{}])[-1]
    people_ids = set(task['pessoas'])
    plan = task['planejamento']
    reasons = {**task['criterios_prioridade'], 'filiação incompleta': 15 if people_ids & gaps else 0,
      'divergência': 8 if people_ids & conflicts else 0, 'pista de DNA': 8 if tid.startswith('dna-') else 0,
      'acesso disponível': 5 if plan['acesso'] == 'disponivel' else 0, 'buscas anteriores': -min(10, task['total_buscas'] * 2)}
    target = latest.get('rever_em') or plan.get('rever_em')
    blocked = task.get('motivo_espera')
    if latest.get('estado') in WAIT:
      blocked = 'Conferir o histórico do contato antes de novo pedido.' if latest['estado'] != 'incorporado' else 'Resposta incorporada. Rever o encerramento.'
    elif target and target > today.isoformat():
      blocked = blocked or 'Aguardar a data prevista para revisão.'
    row = {'id': tid, 'pergunta': task['pergunta'], 'acervo': task['acervo'], 'passo': task['proximo_passo'],
      'motivos': reasons, 'rever_em': target, 'documentos': [], 'pessoas': task['pessoas'], 'estado': task['estado'],
      'prioridade': task['prioridade'], 'direta': bool(task['linha_direta']), 'periodo': task['periodo'],
      'anterior': (task['ultima_busca'] or {}).get('resultado'), 'espera': blocked}
    (waiting if blocked else result).append(row)
    for ref in task.get('documentos_alvo', []):
      key = ('vital', ref['tipo'], tuple(sorted(ref['pessoas'])))
      groups[key].add(tid)
      docs[key] = {'documento': ref['tipo'], 'titulares': sorted(ref['pessoas'])}
    if plan.get('documento_alvo'):
      key = ('texto', normalized(plan['documento_alvo']), tuple(sorted(task['pessoas'])), normalized(task['periodo']), normalized(task['acervo']))
      groups[key].add(tid)
      docs[key] = {'documento': plan['documento_alvo']}
  active = {r['id'] for r in result}
  by_id = {r['id']: r for r in result + waiting}
  available = defaultdict(set)
  for source in data['fontes']:
    for record in source.get('registros_vitais', {}).get('itens', []):
      if source.get('caminho') and record['natureza'] in OWN and record['integridade'] == 'completo':
        available[record['tipo'], tuple(sorted(record['pessoas']))].add(source['id'])
  for key, members in groups.items():
    doc = docs[key]
    local = sorted(available[key[1:]]) if key[0] == 'vital' else []
    for tid in sorted(members & by_id.keys()):
      by_id[tid]['documentos'].append({**doc, 'perguntas': sorted(members & active), 'locais': local})
  def gain(doc):
    cost = doc.get('custo')
    return {'perguntas em comum': min(24, max(0, len(doc['perguntas']) - 1) * 6),
      'original no acervo': 12 if doc['locais'] else 0,
      'custo estimado': 0 if cost is None else 3 if cost == 0 else -min(12, 1 + cost // 2500)}
  for row in by_id.values():
    row['documentos'].sort(key=lambda d: -sum(gain(d).values()))
    if row['documentos']:
      row['motivos'].update(gain(row['documentos'][0]))
      if row['documentos'][0]['locais'] and not row['espera']:
        row['passo'] = 'Conferir primeiro o registro já catalogado. ' + row['passo']
    row['motivos'] = {k: v for k, v in row['motivos'].items() if v}
    row['pontos'] = sum(row['motivos'].values())
  def order(row): return (-row['pontos'], row['id'])
  ordered = sorted(result, key=order)
  candidates = [(r, d) for r in ordered for d in r['documentos'] if len(d['perguntas']) > 1]
  recommendation = None
  if candidates:
    task, doc = max(candidates, key=lambda pair: (sum(gain(pair[1]).values()), len(pair[1]['perguntas']), pair[0]['pontos']))
    recommendation = {'tarefa': task['id'], 'documento': doc}
  return {'recomendacao': recommendation, 'fila': ordered, 'espera': sorted(waiting, key=order), 'omitidos': agenda['omitidos']}


def clusters(tests, families, data):
  from research_center import groups
  result = []
  tested = {t['pessoa'] for t in tests}
  for kit in tests:
    if kit['duplicado_de']: continue
    matches = {m['id']: m for m in kit['pistas'] if not m['duplicada_de']}
    edges = {i: set(m['compartilhadas']) & matches.keys() for i, m in matches.items()}
    labels = groups(edges)
    for i, links in edges.items():
      for other in links: edges[other].add(i)
    nodes = []
    for i, match in matches.items():
      group = labels.get(i)
      sides = {m['ramo'] for j, m in matches.items() if (j == i or group and labels.get(j) == group) and m['ramo'] in ('materno', 'paterno', 'ambos')}
      nodes.append({'id': i, 'grupo': group, 'vizinhas': sorted(edges[i]), 'ramo': match['ramo'],
        'sinais': sorted(sides), 'familias': [f['id'] for f in families if f.get('teste') == kit['id'] and f.get('pista') == i]})
    relatives = [r['progenitor'] for r in data['relacoes'] if r.get('filho') == kit['pessoa'] and r.get('estado') in ('documentado', 'relato')
      and normalized(r.get('natureza') or '') in ('biologica', 'genetica') and r['progenitor'] not in tested]
    result.append({'teste': kit['id'], 'pessoa': kit['pessoa'], 'pistas': sorted(nodes, key=lambda m: (m['grupo'] or '~', m['id'])),
      'comparar': sorted(set(relatives))})
  return result


def enrich(data, state, report):
  from workbench import digest
  for key in ('acervos', 'projetos', 'objetivos'):
    report[key] = [{**row, 'base': digest(row)} for row in state.get(key, {}).values()]
  report['roteiro'] = review_plan(report['revisoes'], report['catalogo'])
  report['grupos'] = clusters(report['testes'], report['familias'], data)
  report['encerradas'] = [{'id': t['id'], 'pergunta': t['pergunta']} for t in data.get('tarefas', []) if t['estado'] in ('concluida', 'cancelada')]
  for project in report['projetos']:
    tasks = set(project['tarefas'])
    project['custo'] = sum(rows[-1]['centavos'] for tid, rows in report['pedidos'].items() if tid in tasks and rows)
    project['ordem'] = [r['id'] for r in report['fila'] if r['id'] in tasks]
    project['espera'] = [r['id'] for r in report['espera'] if r['id'] in tasks]


def review_plan(reviews, catalog):
  # Greedy marginal coverage. A claim counts once even if several originals cite it.
  links = {s['id']: set() for s in catalog if s['ext'] in ('.pdf', '.jpg', '.jpeg', '.png', '.webp', '.tif', '.tiff')}
  for r in reviews:
    for sid in set(r['fontes']) & links.keys(): links[sid].add(r['id'])
  seen, chosen, steps = set(), set(), []
  while links and len(steps) < 5:
    sid = min(links, key=lambda k: (-len(links[k] - seen), k))
    new = links.pop(sid) - seen
    if not new: break
    chosen.add(sid)
    seen.update(new)
    steps.append({'fonte': sid, 'novas': len(new), 'total': len(seen),
      'integrais': sum(bool(r['fontes']) and set(r['fontes']) <= chosen for r in reviews)})
  return steps
