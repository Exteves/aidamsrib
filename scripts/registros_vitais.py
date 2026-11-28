"""Inventário explícito de registros próprios; menções não comprovam posse de certidões."""
import genealogia as g

TYPES = ('nascimento', 'casamento', 'obito')
LABELS = {
  'disponivel': 'Registro próprio disponível',
  'parcial': 'Registro próprio parcial',
  'substituto': 'Declaração de óbito disponível',
  'identidade_pendente': 'Documento candidato; identidade pendente',
  'arquivo_pendente': 'Certidão em posse do usuário; arquivo pendente',
  'referencia': 'Apenas referência ou averbação',
  'nao_localizado': 'Registro próprio não localizado',
}
NATURES = ('registro_civil', 'registro_paroquial', 'declaracao_obito', 'averbacao', 'edital', 'relato_posse')
OWN = ('registro_civil', 'registro_paroquial')


def validate_catalog(data):
  people = {p['id'] for p in data['pessoas']}
  for source in data['fontes']:
    catalog = source.get('registros_vitais')
    if catalog is None:
      continue
    g.require(isinstance(catalog, dict) and catalog.get('versao') == 1, 'Inventário vital: versão inválida')
    g.require(isinstance(catalog.get('itens'), list), 'Inventário vital: itens deve ser array')
    ids = set()
    for item in catalog['itens']:
      iid = item.get('id')
      g.require(isinstance(iid, str) and iid and iid not in ids, 'Inventário vital: ID ausente ou repetido na fonte')
      ids.add(iid)
      g.require(item.get('tipo') in TYPES and item.get('natureza') in NATURES, 'Inventário vital: tipo/natureza inválidos')
      g.require(item.get('integridade') in ('completo', 'parcial', 'referencia'), 'Inventário vital: integridade inválida')
      g.require(item['natureza'] not in OWN or item['integridade'] in ('completo', 'parcial'), 'Registro próprio exige reprodução completa ou parcial')
      g.require(item['natureza'] != 'declaracao_obito' or item['tipo'] == 'obito', 'Declaração de óbito não é registro de outro evento')
      g.require(item['natureza'] != 'relato_posse' or item['integridade'] == 'referencia', 'Relato de posse não comprova integridade do documento')
      for key in ('pessoas', 'candidatos'):
        values = item.get(key)
        g.require(isinstance(values, list) and len(values) == len(set(values)) and all(v in people for v in values), 'Inventário vital: pessoa inexistente ou repetida')
      g.require(not set(item['pessoas']) & set(item['candidatos']), 'Inventário vital: titular não pode também ser candidato')
      for key in ('titular_literal', 'localizador', 'limites'):
        g.require(isinstance(item.get(key), str) and item[key].strip(), 'Inventário vital: ' + key + ' obrigatório')
      if item.get('pagina_pdf') is not None:
        g.require(type(item['pagina_pdf']) is int and item['pagina_pdf'] > 0, 'Inventário vital: página física inválida')
      if str(source.get('caminho', '')).lower().endswith('.pdf'):
        g.require(item.get('pagina_pdf') is not None, 'Inventário vital: PDF exige página física')


def inventory(data, selected, paths):
  """Only curated source entries establish possession; preferred facts never do."""
  import investigacao as inv
  validate_catalog(data)
  entries = []
  for source in data['fontes']:
    for item in source.get('registros_vitais', {}).get('itens', []):
      entries.append({**item, 'fonte': source['id'], 'arquivo': source.get('caminho'), 'titulo': source.get('titulo', source['id'])})
  rows = []
  for person in data['pessoas']:
    pid = person['id']
    if pid not in selected:
      continue
    cells = {}
    for kind in TYPES:
      owned = [e for e in entries if e['tipo'] == kind and pid in e['pessoas']]
      candidates = [e for e in entries if e['tipo'] == kind and pid in e['candidatos']]
      formal = [e for e in owned if e['natureza'] in OWN]
      if any(e['integridade'] == 'completo' for e in formal):
        state = 'disponivel'
      elif formal:
        state = 'parcial'
      elif any(e['natureza'] == 'declaracao_obito' for e in owned):
        state = 'substituto'
      elif candidates:
        state = 'identidade_pendente'
      elif any(e['natureza'] == 'relato_posse' for e in owned):
        state = 'arquivo_pendente'
      elif owned:
        state = 'referencia'
      else:
        state = 'nao_localizado'
      cells[kind] = {'estado': state, 'rotulo': LABELS[state], 'registros': owned, 'candidatos': candidates}
    has_record = any(c['estado'] in ('disponivel', 'parcial') for c in cells.values())
    tasks = [t for t in data.get('tarefas', []) if t['estado'] not in ('concluida', 'cancelada')
      and any(pid in target['pessoas'] for target in t.get('documentos_alvo', []))]
    rows.append({'pessoa': pid, 'nome': person['nome']['valor'], 'geracao': len(paths[pid]) if pid in paths else None,
      'grupo': 'com_registro' if has_record else 'sem_registro', 'documentos': cells,
      'fontes_mencionam': sorted(inv.source_ids(person)),
      'tarefas': [{'id': t['id'], 'pergunta': t['pergunta']} for t in tasks]})
  rows.sort(key=lambda r: (r['geracao'] is None, r['geracao'] or 0, r['nome']))
  summary = {kind: {state: sum(r['documentos'][kind]['estado'] == state for r in rows) for state in LABELS} for kind in TYPES}
  actions = []
  for task in data.get('tarefas', []):
    targets = task.get('documentos_alvo', [])
    if task['estado'] in ('concluida', 'cancelada') or not any(set(t['pessoas']) & selected for t in targets):
      continue
    actions.append({'id': task['id'], 'pergunta': task['pergunta'], 'prioridade': task['prioridade'],
      'pessoas': [p for p in task['pessoas'] if p in selected], 'documentos_alvo': targets,
      'destinos': task.get('destinos', []), 'proximo_passo': task['proximo_passo'],
      'fontes': task['fontes'], 'ascendente': any(p in paths for p in task['pessoas'])})
  actions.sort(key=lambda a: (not a['ascendente'], {'alta': 0, 'media': 1, 'baixa': 2}[a['prioridade']], a['id']))
  return {'pessoas': rows, 'com_registro': sum(r['grupo'] == 'com_registro' for r in rows),
    'posse_informada': sum(any(c['estado'] == 'arquivo_pendente' for c in r['documentos'].values()) for r in rows),
    'sem_registro': sum(r['grupo'] == 'sem_registro' for r in rows), 'por_tipo': summary, 'proximos_documentos': actions,
    'fontes_classificadas': [s['id'] for s in data['fontes'] if 'registros_vitais' in s],
    'limite': 'Inventário do acervo local catalogado. Nomes, datas documentadas, GEDCOM, índices e perfis do FamilySearch não substituem registro próprio. Declaração médica, averbação, edital, fragmento e identidade candidata permanecem distintos. Ausência significa não localizado neste inventário, não inexistência do documento. Casamento ou óbito ausente não implica que o evento ocorreu ou que seja preciso pedi-lo. Revisão de conteúdo e posse são avaliações separadas.'}
