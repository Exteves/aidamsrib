"""Projeções de leitura para o livro, a cobertura e o território."""
from collections import defaultdict
import re

from investigacao import seed, source_ids
from planejamento import ancestry
from registros_vitais import inventory

DOCUMENTS = [
  ('nascimento', 'Nascimento em inteiro teor', 'Registro civil ou arquivo competente', 'Conferir declarantes, filiação e avós.'),
  ('batismo', 'Batismo', 'Paróquia ou arquivo diocesano', 'Comparar pais e padrinhos com os registros civis.'),
  ('casamento', 'Assento de casamento', 'Registro civil', 'Conferir naturalidade e nomes anteriores.'),
  ('habilitacao', 'Habilitação matrimonial', 'Cartório do casamento ou arquivo judicial', 'Localizar certidões anexas e qualificação dos pais.'),
  ('proclamas', 'Proclamas', 'Hemeroteca e cartório', 'Verificar residências anteriores dos nubentes.'),
  ('religioso', 'Casamento religioso', 'Arquivo paroquial ou diocesano', 'Buscar testemunhas e dispensas matrimoniais.'),
  ('averbacao', 'Averbações', 'Cartório do assento original', 'Conferir alterações posteriores e referências cruzadas.'),
  ('obito', 'Assento de óbito', 'Registro civil ou arquivo competente', 'Verificar declarante, cônjuge e local de sepultamento.'),
  ('inventario', 'Inventário', 'Arquivo judicial ou tabelionato', 'Confrontar herdeiros, cônjuge e bens.')]
PHOTOS = {'foto', 'fotografia', 'retrato'}
RECORD_KEYS = {('nascimento', 'registro_paroquial'): 'batismo', ('casamento', 'registro_paroquial'): 'religioso',
  ('casamento', 'edital'): 'proclamas'}


def suggestions(cells, married, deceased):
  targets = {'nascimento', 'batismo'}
  if married: targets.update(('casamento', 'habilitacao', 'proclamas', 'religioso'))
  if deceased: targets.update(('obito', 'inventario'))
  result = []
  for kind, cell in cells.items():
    if cell['estado'] == 'identidade_pendente':
      result.append(('Conferir candidato de ' + kind, 'Acervo local', 'Comparar identidade e filiação antes de solicitar outra via.'))
      targets.discard(kind)
    if cell['estado'] == 'arquivo_pendente':
      result.append(('Receber certidão de ' + kind, 'Caixa de entrada', 'A família informou que possui este documento.'))
      targets.discard(kind)
    for record in cell['registros']:
      nature = record['natureza']
      if nature == 'averbacao':
        targets.discard('averbacao')
        continue
      if nature not in ('registro_civil', 'registro_paroquial', 'edital'): continue
      key = RECORD_KEYS.get((kind, nature), kind)
      targets.discard(key)
      if record['integridade'] == 'parcial':
        result.append(('Completar ' + key, record['fonte'], 'Conferir o trecho faltante na mesma coleção.'))
  if (married or deceased or cells['nascimento']['registros']) and not any(
      r['natureza'] == 'averbacao' for c in cells.values() for r in c['registros']): targets.add('averbacao')
  return result + [row[1:] for row in DOCUMENTS if row[0] in targets]


def quality(items):
  if not items: return 'lacuna'
  levels = {x.get('estado') for x in items}
  if levels == {'documentado'} and all(x.get('fontes') for x in items): return 'documentado'
  if levels == {'relato'}: return 'relato'
  return 'revisar'


def profiles(data, contexts):
  data = seed(data)
  sources = {s['id']: s for s in data['fontes']}
  names = {p['id']: p['nome']['valor'] for p in data['pessoas']}
  fs = {c['pessoa']: c for c in data.get('conciliacao', {}).get('correspondencias', [])}
  paths = ancestry(data, data['arvore']['raiz'])
  records = {r['pessoa']: r for r in inventory(data, set(names), paths)['pessoas']}
  places = {p['id']: {**{k: p.get(k) for k in ('id', 'nome_original', 'identidade', 'variantes', 'jurisdicoes', 'fontes')},
    'ocorrencias': []} for p in data['lugares']}
  events = defaultdict(list)
  for e in data['eventos']:
    for part in e['participantes']:
      pid = part.get('pessoa')
      if pid not in names: continue
      events[pid].append((e, part['papel']))
      if e.get('lugar') in places:
        places[e['lugar']]['ocorrencias'].append({'pessoa': pid, 'tipo': e['tipo'], 'papel': part['papel'],
          'data': e['data'].get('literal'), 'estado': e['estado'], 'fontes': e['fontes']})
  result = []
  for p in data['pessoas']:
    pid = p['id']
    family = [r for r in data['relacoes'] if pid in (r.get('filho'), r.get('progenitor')) or pid in r.get('pessoas', [])]
    parents = [r for r in family if r.get('filho') == pid and r['tipo'] == 'filiacao']
    unions = [r for r in family if r['tipo'].startswith('casamento')]
    birth = p.get('nascimento', {})
    facts = []
    def add(text, claim, level=None):
      ids = sorted(source_ids(claim) & sources.keys())
      if ids: facts.append({'texto': text, 'estado': level or claim.get('estado', 'nao_avaliada'), 'fontes': ids})
    add('O nome registrado na pesquisa é ' + names[pid] + '.', p['nome'])
    for key, label in [('data', 'O nascimento é situado em'), ('local', 'O lugar de nascimento indicado é')]:
      claim = birth.get(key)
      if isinstance(claim, dict) and claim.get('valor'): add(f"{label} {claim['valor']}.", claim)
    occupation = p.get('ocupacao')
    if isinstance(occupation, dict) and occupation.get('valor'): add('A ocupação registrada é ' + occupation['valor'] + '.', occupation)
    for r in family:
      if r['tipo'] == 'filiacao':
        child, parent = names[r['filho']], names[r['progenitor']]
        add(f"{child} tem filiação registrada na árvore com {parent} ({r.get('natureza') or 'natureza não especificada'}).", r)
      else:
        add(r['tipo'].replace('_', ' ').capitalize() + ' — ' + ' e '.join(names[i] for i in r.get('pessoas', [])), r)
    deaths, route = [], []
    married = bool(unions)
    for event, role in sorted(events[pid], key=lambda pair: pair[0]['data'].get('inicio') or '9999'):
      kind = event['tipo']
      place = places.get(event.get('lugar'), {}).get('nome_original')
      when = event['data'].get('literal')
      if role in ('titular', 'falecido', 'falecida') and kind in ('obito', 'falecimento'): deaths.append(event)
      if role in ('titular', 'noivo', 'noiva') and kind.startswith('casamento'): married = True
      if place and event['data'].get('inicio') and role == 'titular':
        route.append({'local': place, 'data': when, 'fontes': event['fontes']})
      if kind == 'nascimento' and event.get('origem_registro'): continue
      text = kind.replace('_', ' ').capitalize()
      if role != 'titular': text += f' ({role})'
      if event['data'].get('precisao') == 'aproximada' and when: when = 'cerca de ' + when
      add(' · '.join(filter(None, [text, when, place])), event)
    for ctx in contexts:
      if ctx['pessoa'] == pid: add(ctx['texto'] + ' (' + ctx['localizador'] + ')', ctx, 'contexto')
    cells = records[pid]['documentos']
    ids = {i for f in facts for i in f['fontes']} | {r['fonte'] for c in cells.values() for r in c['registros']}
    types = {sources[i].get('tipo', '') for i in ids}
    searches = [b for t in data.get('tarefas', []) if pid in t['pessoas'] for b in t['buscas']]
    online = any(re.search('internet|google|online|https?://|familysearch|hemeroteca', b['acervo'], re.I) for b in searches)
    checked = fs.get(pid, {})
    known = len({r['progenitor'] for r in parents if r['estado'] in ('relato', 'documentado')})
    birth_claims = [birth[k] for k in ('data', 'local') if isinstance(birth.get(k), dict)]
    coverage = {'Identidade': quality([p['nome']]), 'Nascimento': quality(birth_claims) if len(birth_claims) != 1 else 'parcial',
      'Filiação': 'parcial' if known == 1 else quality(parents), 'Casamento': quality(unions) if unions else 'revisar' if married else 'lacuna',
      'Óbito': quality(deaths), 'Ocupação': quality([occupation]) if isinstance(occupation, dict) else 'lacuna',
      'Foto': 'presente' if types & PHOTOS else 'lacuna',
      'Documentos': 'presente' if records[pid]['grupo'] == 'com_registro' else 'lacuna',
      'Internet': 'consultado' if online or any('online' in t for t in types) else 'lacuna',
      'FamilySearch': 'consultado' if checked.get('ultima_consulta') else 'revisar' if checked.get('ids_familysearch') else 'lacuna'}
    result.append({'id': pid, 'nome': names[pid], 'geracao': len(paths[pid]) if pid in paths else None,
      'pais': known, 'cobertura': coverage, 'fatos': facts, 'percurso': route,
      'fontes': [{'id': i, 'titulo': sources[i].get('titulo') or sources[i].get('tipo', i).replace('_', ' '),
        'foto': sources[i].get('tipo') in PHOTOS and bool(re.search(r'\.(png|jpe?g)$', sources[i].get('caminho') or '', re.I))} for i in sorted(ids)],
      'documentos': suggestions(cells, married or bool(cells['casamento']['registros']), bool(deaths or cells['obito']['registros']))})
  return result, [place for place in places.values() if place['ocorrencias'] or place['jurisdicoes']]
