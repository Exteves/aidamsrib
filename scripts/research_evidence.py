"""Read-only document leads, scoped search and proof packets for the local desk."""
from collections import defaultdict
import json
import re
import sqlite3

import genealogia as g
from investigacao import evidence_groups, normalized, source_ids
from workbench import DESK, digest, read, text


def literal(value):
  if isinstance(value, dict):
    return ' · '.join(f'{k} {literal(v)}' for k, v in value.items() if v is not None)[:600]
  if isinstance(value, list): return ', '.join(map(literal, value))[:600]
  return str(value if value is not None else '')[:600]


ROLE = re.compile(r'\b(avós?(?: paternos?| maternos?)?|padrinhos?|madrinhas?|testemunhas?|declarantes?|nome(?: de solteira| de casada)?|endere[çc]o|residente (?:em|na|no)|contraente|mãe|pai)\s*[:–-]?\s+([^,;\n.]{3,100})', re.I)
NAME = re.compile(r'\b[A-ZÀ-Ý][a-zà-ÿA-ZÀ-Ý]+(?: (?:(?:da|do|das|dos|de) )?[A-ZÀ-Ý][a-zà-ÿA-ZÀ-Ý]+){1,5}\b')


def indexed(root, add):
  import acervo
  try:
    db, manifest = acervo.open_index(root)
    try:
      for payload, body in db.execute("SELECT d.payload,b.texto FROM documentos d JOIN busca b ON b.rowid=d.rid WHERE d.colecao='trechos'"):
        if not ROLE.search(body): continue
        item = json.loads(payload)
        if g.digest(body.encode()) != item['sha256_texto']: raise ValueError('Trecho desatualizado.')
        item['fontes'] = [item['fonte']]
        for index, hit in enumerate(ROLE.finditer(body)):
          role = normalized(hit[1])
          extract = body[max(0, hit.start() - 45):hit.end() + 40]
          entry = {**item, 'id': item['id'] + '-' + str(index)}
          if role.startswith(('endereco', 'residente')):
            add('Endereço', hit[2].strip(), entry, extract)
          else:
            for name in NAME.findall(hit[2]):
              add('Nome a identificar', name, entry, extract)
              if not role.startswith('nome'): add('Possível papel · ' + role, name, entry, extract)
      return manifest['total_trechos']
    finally:
      db.close()
  except (ValueError, sqlite3.Error, OSError):
    return None


def lead_rows(data, root=None, coverage=None):
  groups = defaultdict(dict)
  titles = {}
  def add(kind, label, item, excerpt, people=()):
    key = (kind, normalized(label))
    titles.setdefault(key, label)
    groups[key][item['id']] = {'id': item['id'], 'trecho': excerpt[:650], 'fontes': item['fontes'],
      'onde': literal(item.get('localizador')), 'pessoas': list(people), 'base': digest(item)}
  if root:
    hits = []
    count = indexed(root, lambda *args: hits.append(args))
    if coverage is not None: coverage['trechos'] = count
    if count is not None:
      for hit in hits: add(*hit)
  mentions = {m['id']: m for m in data.get('mencoes', [])}
  for m in mentions.values():
    candidates = m.get('candidatos', [])
    if any(c['estado'] == 'confirmada' for c in candidates): continue
    ids = [c['pessoa'] for c in candidates if c['estado'] == 'candidata']
    for name in [m['nome_original'], *m.get('variantes', [])]:
      add('Nome a identificar', name, m, m['trecho'], ids)
    for field, value in m.get('atributos_observados', {}).items():
      if isinstance(value, str) and value.strip() and re.search('endereco|residencia|logradouro', normalized(field)):
        add('Endereço', value, m, m['trecho'], ids)
  for o in data.get('observacoes', []):
    if o['decisoes']: continue
    field = normalized(o['campo'])
    value = literal(o['valor_original'])
    if not value: continue
    category = 'Endereço' if re.search('endereco|residencia|logradouro', field) else 'Observação · ' + o['campo']
    add(category, value, o, value, o.get('pessoas', []))
  names = {p['id']: p['nome']['valor'] for p in data['pessoas']}
  for e in data.get('eventos', []):
    for part in e['participantes']:
      role = normalized(part['papel'])
      if not re.search(r'^(?:padrinh|madrinh|testemunh|declarant|avo\b)', role): continue
      m = mentions.get(part.get('mencao'), {})
      name = names.get(part.get('pessoa')) or m.get('nome_original')
      if name:
        add(part['papel'], name, e, e['tipo'] + ' · ' + m.get('trecho', literal(e.get('data'))),
          [part['pessoa']] if 'pessoa' in part else [])
  result = []
  for key, entries in groups.items():
    refs = sorted({sid for r in entries.values() for sid in r['fontes']})
    category, label = key
    question = 'Confrontar datas, locais e informantes antes de propor uma identidade.'
    if category == 'Endereço': question = 'Conferir o período de residência e a numeração histórica.'
    elif category.startswith('Observação'): question = 'Comparar a captura com a árvore e procurar o documento de origem.'
    elif category != 'Nome a identificar': question = 'Investigar o papel em cada evento. Participação não estabelece parentesco.'
    elif len(label.split()) > 1:
      question = 'Conferir variantes e nomes de solteira e de casada nos registros de casamento e filiação.'
    result.append({'id': 'p-' + digest(key)[:24], 'assinatura': digest(entries), 'tipo': category,
      'titulo': titles[key], 'fontes': refs, 'total': len(entries), 'itens': list(entries.values())[:12], 'pergunta': question})
  return sorted(result, key=lambda r: (r['tipo'].startswith('Observação'), -len(r['fontes']), r['titulo']))


def leads(data, state, row, root):
  coverage = {}
  rows = []
  query = normalized(text(row, 'busca', True))
  for lead in lead_rows(data, root, coverage):
    decision = state.get('triagem', {}).get(lead['id'])
    if decision:
      lead.update(base=digest(decision), decisao=decision, reaberta=decision['assinatura'] != lead['assinatura'])
    if row.get('pendentes', True) and decision and not lead['reaberta']: continue
    if query and query not in normalized(' '.join([lead['titulo'], lead['tipo'], *lead['fontes']])): continue
    rows.append(lead)
  offset = row.get('inicio', 0)
  g.require(type(offset) is int and offset >= 0, 'Posição inválida.')
  return {**coverage, 'total': len(rows), 'pistas': rows[offset:offset + 20]}


def proof(data, state, row):
  import pesquisa
  project = state.get('projetos', {}).get(row['id'])
  g.require(project, 'Projeto inexistente.')
  people = set(project['pessoas'])
  tasks = [t for t in data.get('tarefas', []) if t['id'] in project['tarefas']]
  refs = set(project['fontes']) | source_ids(tasks)
  targets = people | {r['id'] for r in data['relacoes'] if people.intersection([r.get('filho'), r.get('progenitor'), *r.get('pessoas', [])])}
  targets.update(e['id'] for e in data.get('eventos', []) if any(x.get('pessoa') in people for x in e['participantes']))
  for session in project['sessoes']: refs.update(session['fontes'])
  claims = []
  for a in pesquisa.seed(data)['afirmacoes']:
    target = a['alvo']
    if target['id'] not in targets: continue
    citations = [c for c in a['citacoes'] if c['fonte'] in refs]
    if not citations: continue
    value = pesquisa.resolve(data, target)
    claims.append({'alvo': target, 'valor': literal(value.get('valor') or value.get('tipo')), 'citacoes': citations,
      'estado': a['estado'] if digest(value) == a['valor_sha256'] else 'desatualizada'})
  conflicts = [d for d in data.get('conciliacao', {}).get('divergencias', []) if d['pessoa'] in people]
  refs.update(source_ids(conflicts))
  return {'projeto': project, 'recortes': [r['id'] for r in data.get('recortes', []) if r.get('estado') == 'revisado' and r['fonte'] in refs], 'perguntas': tasks, 'afirmacoes': claims,
    'fontes': [{'id': f['id'], 'titulo': f.get('titulo', f['id']), 'procedencia': f.get('procedencia')} for f in data['fontes'] if f['id'] in refs],
    'conflitos': conflicts, 'dependencias': evidence_groups(data, refs),
    'motivos': [d['motivo'] for d in data.get('dependencias', []) if d['fonte'] in refs]}


def consult(root, row):
  data = g.read_tree(root)
  if row['tipo'] == 'leitura':
    from document_reader import inspect
    return inspect(root, data, row)
  if row['tipo'] == 'consulta':
    from archive_query import query
    return query(root, data, row)
  state = json.loads(read(root, DESK) or '{}')
  return proof(data, state, row) if row['tipo'] == 'dossie' else leads(data, state, row, root)
