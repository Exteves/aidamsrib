"""Private research notes and explicit evidence review. No online access."""
import argparse
from datetime import date
import json
from pathlib import Path
import re
import sys

import genealogia as g
from investigacao import source_ids, normalized
import pesquisa
import revisar

DESK = 'research/workbench.json'
CENTER = 'research/center.json'


def digest(obj):
  return g.digest(g.encode(obj))


def read(root, name):
  path = g.safe_path(root, name)
  g.require(path == root / name, 'Não use links simbólicos.')
  return path.read_bytes() if path.exists() else None


def text(obj, key, optional=False):
  value = obj.get(key, '')
  g.require(isinstance(value, str) and len(value) <= 4000 and (optional or value.strip()), 'Confira o campo ' + key)
  return value.strip()


def code(obj, key):
  value = text(obj, key)
  g.require(re.fullmatch('[a-z][a-z0-9-]{0,59}', value), 'Código local inválido.')
  return value


def decision_basis(data, people, refs):
  people = set(people)
  related = [r for r in data['relacoes'] if people.intersection([r.get('progenitor'), r.get('filho'), *r.get('pessoas', [])])]
  records = [p for p in data['pessoas'] if p['id'] in people]
  events = [e for e in data.get('eventos', []) if any(x.get('pessoa') in people for x in e['participantes'])]
  evidence = source_ids([related, records, events]) | set(refs)
  targets = people | {r['id'] for r in related + events}
  claims = [a for a in data.get('afirmacoes', []) if a['alvo']['id'] in targets]
  return digest([related, records, events, claims, [s for s in data['fontes'] if s['id'] in evidence]])


def memory(data, state, tools):
  rows = {}
  targets = [(r, 'par-' + '-'.join(sorted(r['par'])), r['par']) for r in tools['pares']]
  for row in tools['alternativas']:
    if row.get('outra'):
      targets.append((row, 'par-' + '-'.join(sorted([row['pessoa'], row['outra']])), [row['pessoa'], row['outra']]))
    else:
      identity = [row[k] for k in ('pessoa', 'pergunta', 'candidato')]
      targets.append((row, 'caso-' + digest(identity)[:24], [row['pessoa']]))
  for item, key, pids in targets:
    item['chave'] = key
    rows.setdefault(key, {'chave': key, 'pessoas': sorted(pids), 'evidencias': []})
    rows[key]['evidencias'].append([item.get(k, []) for k in ('fontes', 'favor', 'contra')])
  for target in rows.values():
    evidence = target.pop('evidencias')
    refs = {sid for group in evidence for side in group for sid in side}
    target['base'] = digest([decision_basis(data, target['pessoas'], refs), evidence])
  for item, key, _ in targets:
    previous = state.get('decisoes', {}).get(key, [])
    if previous:
      item['decisao'] = previous[-1]
      item['reaberta'] = previous[-1]['base'] != rows[key]['base']
  return rows


def progress(book):
  # A later inspection may resolve a previously unreadable page.
  pages = {}
  for row in book['leituras']:
    for page in range(row['inicio'], row['fim'] + 1):
      pages[page] = row['estado']
  gaps = []
  cursor = 1
  for page in sorted(pages) + [book['total'] + 1]:
    if cursor < page: gaps.append([cursor, page - 1])
    cursor = page + 1
  return {**book, 'lacunas': gaps, 'examinadas': len(pages), 'ilegiveis': sorted(k for k, v in pages.items() if v == 'ilegivel'),
    'proxima': gaps[0][0] if gaps else None}


def compare_families(families, tests=()):
  from itertools import combinations
  results = []
  for a, b in combinations(families, 2):
    def shared(field):
      def terms(family):
        return {normalized(v) for p in family['pessoas'] for v in p.get(field, []) if v.strip()}
      return sorted(terms(a) & terms(b))
    common = {key: shared(key) for key in ('locais', 'nomes', 'casamentos', 'ancestrais')}
    common['fontes'] = sorted(source_ids(a['pessoas']) & source_ids(b['pessoas']))
    if a.get('teste') and a.get('teste') == b.get('teste'):
      common['teste'] = [a['teste']]
      kit = next((t for t in tests if t['id'] == a['teste']), None)
      if kit:
        links = {m['id']: set(m['compartilhadas']) for m in kit['pistas']}
        left, right = a['pista'], b['pista']
        if right in links.get(left, set()) or left in links.get(right, set()):
          common['compartilhadas'] = [left, right]
    if any(common.values()):
      results.append({'familias': [a['id'], b['id']], **common})
  return results


def validate_family(row, sources, tests):
  code(row, 'id')
  g.require(row['consentimento'] is True, 'É preciso consentimento para a pesquisa.')
  g.require(set(row) <= {'id', 'pessoas', 'consentimento', 'teste', 'pista'}, 'Campos de família inválidos.')
  if 'teste' in row or 'pista' in row:
    g.require(any(t['id'] == row['teste'] and any(m['id'] == row['pista'] for m in t['pistas']) for t in tests), 'Correspondência inexistente.')
  nodes = g.index(row['pessoas'], 'pessoas')
  g.require(nodes and len(nodes) <= 500, 'Use de 1 a 500 pessoas por família em estudo.')
  remaining = set(nodes)
  for p in nodes.values():
    code(p, 'id')
    g.require(set(p) <= {'id', 'pais', 'locais', 'nomes', 'casamentos', 'ancestrais', 'fontes', 'localizador'}, 'Campo de pessoa desconhecido.')
    text(p, 'localizador')
    g.require(isinstance(p['fontes'], list) and p['fontes'] and set(p['fontes']) <= sources, 'Informe as fontes do perfil.')
    for key in ('pais', 'nomes', 'locais', 'casamentos', 'ancestrais'):
      values = p.get(key, [])
      g.require(isinstance(values, list) and all(isinstance(v, str) and v.strip() for v in values), 'Lista inválida.')
    g.require(set(p.get('pais', [])) <= nodes.keys(), 'Pai ou mãe fora da família em estudo.')
  while remaining:
    leaves = {i for i in remaining if not remaining.intersection(nodes[i].get('pais', []))}
    g.require(leaves, 'Ciclo na família em estudo.')
    remaining -= leaves


def edit(state, row, data, report, today):
  kind = row['tipo']
  sources = {s['id'] for s in data['fontes']}
  if kind == 'familia':
    family = row['familia']
    validate_family(family, sources, report['testes'])
    families = state.setdefault('familias', {})
    previous = families.get(family['id'])
    if previous:
      g.require(row.get('base') == digest(previous), 'Família já existe. Atualize a partir da versão vigente.')
      g.require({p['id'] for p in previous['pessoas']} <= {p['id'] for p in family['pessoas']}, 'Preserve as pessoas já registradas.')
    families[family['id']] = family
    return 'Guardar árvore independente ' + family['id'] + ' sem incorporar pessoas à genealogia.'
  if kind == 'livro':
    key = code(row, 'id')
    total = row['total']
    g.require(type(total) is int and 1 <= total <= 100000, 'Total inválido.')
    info = {'id': key, 'titulo': text(row, 'titulo'), 'total': total, 'alvo': text(row, 'alvo')}
    book = state.setdefault('livros', {}).setdefault(key, {**info, 'leituras': []})
    g.require(all(book[k] == v for k, v in info.items()), 'Código já usado para outro livro ou pesquisa.')
    start, end = row['inicio'], row['fim']
    g.require(type(start) is int and type(end) is int and 1 <= start <= end <= total, 'Intervalo fora do livro.')
    g.require(row['estado'] in ('legivel', 'ilegivel'), 'Leitura inválida.')
    record = {'inicio': start, 'fim': end, 'estado': row['estado'], 'nota': text(row, 'nota'), 'data': today}
    if not book['leituras'] or book['leituras'][-1] != record: book['leituras'].append(record)
    status = progress(book)
    return f"{info['titulo']} · imagens {start}–{end} ({row['estado']}). Próxima imagem não examinada: {status['proxima'] or 'nenhuma'}. Ilegíveis: {len(status['ilegiveis'])}."
  if kind == 'decisao':
    target = memory(data, state, report).get(row['chave'])
    g.require(target, 'Hipótese indisponível. Atualize a central.')
    choices = ('distintas', 'possivel_duplicata', 'inconclusivo') if row['chave'].startswith('par-') else ('descartada', 'inconclusivo', 'sustentada')
    g.require(row['estado'] in choices, 'Decisão inválida.')
    original = next((a for a in report['alternativas'] if a['chave'] == row['chave']), None)
    label = 'Identidade' if row['chave'].startswith('par-') else original['candidato']
    item = {**target, 'assunto': label, 'estado': row['estado'], 'motivo': text(row, 'motivo'), 'data': today}
    state.setdefault('decisoes', {}).setdefault(row['chave'], []).append(item)
    return 'Registrar a decisão ' + row['estado'] + ' sem alterar identidades ou vínculos.'
  if kind == 'territorio':
    g.require(row['fonte'] in sources and type(row['inicio']) is int and type(row['fim']) is int and 1 <= row['inicio'] <= row['fim'] <= 9999, 'Confira fonte e período.')
    item = {k: text(row, k, k in ('vizinhos', 'anterior', 'paroquia', 'comarca', 'cartorio', 'emancipacao')) for k in
      ('local', 'referencia', 'anterior', 'paroquia', 'comarca', 'cartorio', 'vizinhos', 'emancipacao', 'localizador')}
    item.update({k: row[k] for k in ('inicio', 'fim', 'fonte')})
    from timeline_map import resolve_part
    g.require(resolve_part(item['referencia']).get('precisao') == 'municipio', 'Informe município atual, UF, Brasil.')
    if item not in state.setdefault('territorios', []): state['territorios'].append(item)
    return 'Incluir referência histórica com fonte, sem alterar lugares oficiais.'
  raise ValueError('Operação desconhecida.')


def review_list(data):
  pending = []
  for claim in pesquisa.seed(data)['afirmacoes']:
    value = pesquisa.resolve(data, claim['alvo'])
    if not isinstance(value, dict) or value.get('estado') != 'documentado': continue
    stale = digest(value) != claim['valor_sha256']
    if not stale and claim['estado'] == 'revisada': continue
    target = claim['alvo']
    people = [value.get('filho'), value.get('progenitor'), *value.get('pessoas', [])]
    if target['colecao'] == 'pessoas': people = [target['id']]
    if target['colecao'] == 'eventos':
      event = next(e for e in data['eventos'] if e['id'] == target['id'])
      people = [part.get('pessoa') for part in event['participantes']]
    pending.append({'id': claim['id'], 'alvo': target, 'pessoas': [p for p in people if p],
      'valor': str(value.get('valor') or value.get('tipo') or target['campo']), 'estado': 'desatualizada' if stale else claim['estado'],
      'fontes': sorted({c['fonte'] for c in claim['citacoes']})})
  return pending


def recent(root):
  head = g.history_head(root / '.history')
  rows = []
  while head and len(rows) < 8:
    name = head['revisao']
    if not re.fullmatch(r'[0-9]{8}T[0-9]{6}-[a-f0-9]+', name): break
    raw = read(root, '.history/' + name + '/revisao.json')
    if not raw or g.digest(raw) != head['sha256']: break
    meta = json.loads(raw)
    rows.append({'data': meta['criado_em'][:10], 'motivo': meta['motivo']})
    head = meta.get('anterior')
  return rows


def enrich(root, data, report, today, state):
  memory(data, state, report)
  families = list(state.get('familias', {}).values())
  names = {p['id']: p['nome']['valor'] for p in data['pessoas']}
  from planejamento import ancestry
  branches = []
  for rel in data['relacoes']:
    if rel.get('filho') != data['arvore']['raiz'] or rel['estado'] not in ('documentado', 'relato'): continue
    ids = ancestry(data, rel['progenitor'])
    branches.append({'nome': names[rel['progenitor']], 'total': len(ids),
      'comPais': sum(p['pais'] >= 2 for p in report['pessoas'] if p['id'] in ids)})
  from timeline_map import resolve_part
  for place in report['lugares']:
    point = resolve_part(place['nome_original'])
    if point.get('precisao') == 'municipio': place['ponto'] = point
  territories = [{**row, 'ponto': resolve_part(row['referencia'])} for row in state.get('territorios', [])]
  report['alvos'] = {a['id']: a['alvo'] for a in data.get('afirmacoes', []) if a['id'] in state.get('qualidade', {})}
  report.update(hoje=today.isoformat(), historico=recent(root), ramos=branches, familias=[{**family, 'base': digest(family)} for family in families], coincidencias=compare_families(families, report['testes']),
    livros=[progress(b) for b in state.get('livros', {}).values()], territorios=territories, decisoes=state.get('decisoes', {}),
    revisoes=review_list(data), pedidos=state.get('pedidos', {}), qualidade=state.get('qualidade', {}),
    tarefas=[{'id': t['id'], 'pergunta': t['pergunta']} for t in data.get('tarefas', []) if t['estado'] not in ('concluida', 'cancelada')],
    catalogo=[{'id': f['id'], 'titulo': f.get('titulo') or f['id'], 'ext': Path(f.get('caminho') or '').suffix.lower()} for f in data['fontes']])


def site_digest(root):
  # Same ordered input hashes as the rendered overview. No private names in the HTML digest.
  names = ('arvore', 'pessoas', 'relacoes', 'fontes', 'tarefas', 'afirmacoes', 'hipoteses', 'eventos', 'conciliacao')
  return g.digest(''.join(g.digest(read(root, 'data/' + name + '.json') or b'') for name in names).encode())


def maintenance(root, other=None):
  import doctor
  import acervo
  from collections import Counter
  result = doctor.diagnose(root, check_tools=False)
  findings = {item['codigo']: item['nivel'] for item in result['verificacoes']}
  try:
    data = g.read_tree(root)
  except (ValueError, OSError, KeyError, TypeError):
    return {'verificacoes': {**findings, 'dados': 'erro'}, 'indice': 'não verificado', 'entrada': {},
      'sem_associacao': [], 'links_locais_invalidos': [], 'revisao_pendente': [], 'incompleto': True}
  import backup
  known = {s['sha256'] for s in data['fontes'] if s.get('sha256')}
  for source in data['fontes']:
    if not source.get('caminho') or source.get('sha256'): continue
    try:
      path = g.safe_path(root, source['caminho'])
      if path.is_file(): known.add(backup.sha_file(path))
    except (OSError, ValueError):
      findings['dados'] = 'erro'
  used = source_ids([data.get(key) for key in ('pessoas', 'relacoes', 'eventos', 'tarefas', 'hipoteses', 'observacoes', 'lugares', 'mencoes', 'conciliacao', 'afirmacoes')])
  for key in (DESK, CENTER):
    try:
      state = json.loads(read(root, key) or '{}')
      state.pop('base', None)
      used |= source_ids(state)
      for case in state.get('alternativas', []):
        used.update(case['favor'] + case['contra'])
    except (ValueError, OSError, TypeError, KeyError, AttributeError):
      findings['notas_privadas'] = 'erro'
  try:
    pending = {sid for row in review_list(data) for sid in row['fontes']}
  except (KeyError, TypeError, AttributeError, ValueError):
    findings['revisao_documental'] = 'erro'
    pending = set()
  counts = Counter()
  inbox = root / 'inbox'
  if not inbox.is_symlink():
    for file in inbox.rglob('*'):
      if file.is_symlink() or not file.is_file() or file.name == '.gitkeep' or g.partial_upload(file.name): continue
      if file.stat().st_size > 100 * 1024 ** 2: counts['grande'] += 1
      else:
        sha = backup.sha_file(file)
        counts['duplicado' if sha in known else 'novo'] += 1
        known.add(sha)
  invalid = []
  for source in data['fontes']:
    if not source.get('caminho'): continue
    try:
      if not g.safe_path(root, source['caminho']).is_file(): invalid.append(source['id'])
    except (ValueError, OSError):
      invalid.append(source['id'])
  response = {'verificacoes': findings, 'revisao_pendente': sorted(pending), 'indice': acervo.status(root)['estado'], 'entrada': counts,
    'sem_associacao': [s['id'] for s in data['fontes'] if s['id'] not in used], 'links_locais_invalidos': invalid,
    'incompleto': 'erro' in findings.values()}
  if other:
    g.require((other / 'scripts/genealogia.py').is_file(), 'Informe a raiz da outra instalação do harness.')
    base = Path(__file__).resolve().parents[1]
    paths = ['package.json', 'site/package.json', 'site/package-lock.json']
    for folder in ('scripts', 'schemas', 'site/src', 'site/lib', 'site/plugins', 'skills'):
      for repo in (base, other):
        paths.extend(str(p.relative_to(repo)) for p in (repo / folder).rglob('*')
          if p.suffix in ('.py', '.js', '.json', '.mjs', '.astro', '.css', '.md') and p.is_file())
    paths = sorted(set(paths))
    def comparable(path):
      if not path.is_file(): return None
      if path.name in ('package.json', 'package-lock.json'):
        package = g.load(path)
        package.pop('license', None)
        package.get('packages', {}).get('', {}).pop('license', None)
        return package
      return path.read_bytes()
    response['diferencas'] = [p for p in paths if comparable(base / p) != comparable(other / p)]
  return response


def form_for(root, aid):
  form = revisar.prepare(root, aid, include_missing=True)
  linked = {cid for c in form['citacoes'] for cid in c['recortes']}
  quality = json.loads(read(root, DESK) or '{}').get('qualidade', {}).get(aid, [])
  return {'base': digest([form['base'], quality]), 'qualidade': quality, 'citacoes': [
    {k: c[k] for k in ('fonte', 'pagina_pdf', 'localizador', 'transcricao', 'recortes')} for c in form['citacoes']],
    'recortes': [{'fonte': resource['fonte'], **{k: crop[k] for k in ('id', 'pagina_pdf', 'estado', 'descricao')}}
      for resource in form['recursos'] for crop in resource['recortes_disponiveis'] if crop['id'] in linked
        or crop['id'] in resource['recortes_sugeridos_por_relacao']
        or (form['alvo']['colecao'] != 'relacoes' and (not crop['pessoas'] or form['alvo']['id'] in crop['pessoas']))]}


def prepare_review(root, state, row, today):
  aid = row['id']
  form = revisar.prepare(root, aid, include_missing=True)
  g.require(digest([form['base'], state.get('qualidade', {}).get(aid, [])]) == row['base'], 'Reabra a ficha para conferir alterações recentes.')
  g.require(len(form['citacoes']) == len(row['citacoes']), 'Confira todas as citações.')
  form['concluir'] = row['concluir']
  if form['concluir']:
    g.require(all(c.get('conferido') is True for c in row['citacoes']), 'Confira visualmente todas as citações antes de concluir.')
  quality = []
  for original, entry in zip(form['citacoes'], row['citacoes']):
    g.require(original['fonte'] == entry['fonte'], 'Citação trocada.')
    for field in ('localizador', 'transcricao', 'responsavel'):
      value = text(entry, field, optional=True)
      if field != 'transcricao' or value != (original[field] or '').strip():
        original[field] = value
    crops = entry.get('recortes', original['recortes'])
    g.require(isinstance(crops, list) and set(original['recortes']) <= set(crops) and len(crops) == len(set(crops)), 'Preserve os recortes vinculados.')
    original['recortes'] = crops
    original.update(conferido_visualmente=entry['conferido'], pagina_pdf=entry['pagina_pdf'], data=today, metodo='Inspeção visual na mesa de pesquisa')
    g.require(entry['conhecimento'] in ('direto', 'indireto', 'desconhecido'), 'Origem da informação inválida.')
    quality.append({'fonte': entry['fonte'], 'informante': text(entry, 'informante', True), 'conhecimento': entry['conhecimento'],
      'intervalo': text(entry, 'intervalo', True), 'nota': text(entry, 'nota', True)})
  state.setdefault('qualidade', {})[aid] = quality
  return revisar.plan(root, form, include_missing=True)


def request_update(data, state, center, row, today):
  import research_center as rc
  task = next(t for t in data['tarefas'] if t['id'] == row['tarefa'])
  g.require(task['estado'] not in ('concluida', 'cancelada'), 'Tarefa encerrada.')
  cost = row['centavos']
  g.require(type(cost) is int and 0 <= cost <= 100000000, 'Valor em centavos inválido.')
  entry = {key: text(row, key, True) for key in ('protocolo', 'exigencias', 'anexos', 'instituicao', 'assunto', 'requerente')}
  entry.update(centavos=cost, data=today, estado=row['estado'], rever_em=row.get('rever_em') or None)
  state.setdefault('pedidos', {}).setdefault(task['id'], []).append(entry)
  previous = rc.contact_history(task, center)
  if previous and task['id'] not in center.get('contatos', {}):
    center.setdefault('contatos', {})[task['id']] = [x for x in previous if x.get('data')]
  contact = {k: entry[k] for k in ('data', 'estado', 'rever_em')} | {'tarefa': task['id']}
  if row.get('fonte'):
    entry['fonte'] = row['fonte']
    contact['fonte'] = row['fonte']
  rc.update(center, {'contatos': [contact]}, data, {}, date.fromisoformat(today))
  changed = dict(task)
  if entry['estado'] in ('aguardando', 'enviado', 'sem_resposta'):
    changed.update(estado='bloqueada', proximo_passo='Aguardar resposta e rever o protocolo antes de novo contato.')
  elif entry['estado'] in ('respondido', 'incorporado'):
    changed.update(estado='em_andamento', proximo_passo='Conferir resposta, exigências e fontes antes de decidir sobre o encerramento.')
  return {'motivo': 'Atualizar protocolo e acompanhamento', 'alteracoes': [{'colecao': 'tarefas', 'id': task['id'], 'antes': task, 'depois': changed}]}


def execute(root, row, write=False, token=None):
  root = root.resolve()
  g.require((root / 'data/arvore.json').is_file(), 'Árvore inválida.')
  kind = row['tipo']
  if kind == 'manutencao':
    report = maintenance(root)
    if row.get('site'):
      report['verificacoes']['dados_do_site'] = 'ok' if site_digest(root) == row['site'] else 'aviso'
    return report
  g.require(not (root / '.history/PENDENTE').exists(), 'Revisão interrompida. Confira o histórico antes de continuar.')
  if kind in ('pistas', 'consulta', 'dossie', 'leitura'):
    from research_evidence import consult
    return consult(root, row)
  if kind == 'ficha': return form_for(root, row['id'])
  expected = g.snapshots(root)
  for key in (CENTER, DESK): expected[key] = read(root, key)
  state = json.loads(expected[DESK] or '{}')
  center = json.loads(expected[CENTER] or '{}')
  data = g.read_tree(root)
  today = date.today().isoformat()
  files, plan = {}, None
  if kind in ('projeto', 'objetivo', 'acervo', 'pista'):
    from research_hub import save
    message = save(state, row, data, today, root)
  elif kind == 'revisao':
    plan = prepare_review(root, state, row, today)
    message = 'Concluir revisão das citações conferidas.' if row['concluir'] else 'Guardar transcrição em revisão. Os fatos permanecem iguais.'
  elif kind == 'pedido':
    plan = request_update(data, state, center, row, today)
    files[CENTER] = g.encode(center)
    message = 'Atualizar a tarefa e o protocolo para ' + row['estado'] + '. Nenhuma mensagem será enviada.'
  else:
    import research_center as rc
    report = rc.run(root) if kind in ('decisao', 'familia') else {}
    message = edit(state, row, data, report, today)
  if plan:
    result = g.apply_plan(data, plan)
    g.validate(result, root)
    key = plan['alteracoes'][0]['colecao']
    files['data/' + key + '.json'] = g.encode(result[key])
  files[DESK] = g.encode(state)
  # Include the inputs as optimistic guards without reserializing unrelated records.
  guard = {k: v for k, v in expected.items() if v is not None}
  fingerprint = digest([row, today, {k: g.digest(v) for k, v in guard.items()}, {k: g.digest(v) for k, v in files.items()}])
  changed = any(expected[k] != v for k, v in files.items())
  if token is not None: g.require(token == fingerprint, 'A base mudou. Simule novamente.')
  revision = g.commit(root, {**expected, **files}, 'Mesa de pesquisa · ' + kind, expected) if changed and write else None
  return {'mensagem': message if changed else 'Nenhuma alteração.', 'simulacao': fingerprint, 'gravado': revision, 'mudou': changed}


def main():
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument('--arvore', type=Path, required=True)
  parser.add_argument('--comparar', type=Path)
  parser.add_argument('--plano', type=Path)
  parser.add_argument('--gravar', action='store_true')
  parser.add_argument('--web', action='store_true')
  args = parser.parse_args()
  root = args.arvore.resolve()
  if args.web:
    request = json.load(sys.stdin)
    token = request.get('confirmacao')
    result = execute(root, request['dados'], token is not None, token)
  elif args.plano: result = execute(root, g.load(args.plano), args.gravar)
  else: result = maintenance(root, args.comparar)
  print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
  try: main()
  except (ValueError, TypeError, AttributeError, KeyError, OSError, StopIteration) as exc:
    if '--web' in sys.argv:
      print(json.dumps({'erro': str(exc) if isinstance(exc, ValueError) else 'Dados inválidos ou indisponíveis.'}))
      sys.exit(1)
    sys.exit(f'Erro na mesa: {exc}')
