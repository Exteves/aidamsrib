"""Pistas derivadas para revisão humana. Nunca altera o grafo oficial."""
from collections import defaultdict
from difflib import SequenceMatcher
from itertools import combinations
import re
import unicodedata

from genealogia import require
from investigacao import source_ids


def fold(value):
  return ' '.join(unicodedata.normalize('NFKD', value).encode('ascii', 'ignore').decode().lower().split())


def check_tools(plan, state, data, kits):
  sources = {s['id'] for s in data['fontes']}
  people = {p['id'] for p in data['pessoas']}
  if 'faixas' in plan:
    require(isinstance(plan['faixas'], list), 'Informe faixas de referência.')
    for item in plan['faixas']:
      require(set(item) == {'grau', 'minimo', 'maximo', 'fonte'} and item['fonte'] in sources
        and isinstance(item['grau'], str) and item['grau'].strip() and all(type(item[k]) in (float, int) for k in ('minimo', 'maximo'))
        and 0 <= item['minimo'] <= item['maximo'] <= 8000, 'Faixa de referência inválida.')
    state['faixas'] = plan['faixas']
  for entry in plan.get('alternativas', []):
    require(set(entry) == {'pessoa', 'pergunta', 'candidato', 'favor', 'contra', 'teste'}, 'Campos da hipótese inválidos.')
    require(entry['pessoa'] in people and all(isinstance(entry[k], str) and entry[k].strip() for k in ('pergunta', 'candidato', 'teste')), 'Hipótese incompleta.')
    for side in ('favor', 'contra'):
      require(isinstance(entry[side], list) and set(entry[side]) <= sources, 'Fonte desconhecida.')
    require(not set(entry['favor']) & set(entry['contra']), 'Revise a direção das evidências.')
    if entry not in state.setdefault('alternativas', []): state['alternativas'].append(entry)
  for row in plan.get('linhagens', []):
    require(set(row) == {'teste', 'pista', 'caminho', 'fontes', 'consentimento'}, 'Campos da linhagem inválidos.')
    require(row['consentimento'] is True and row['pista'] in kits[row['teste']]['pistas'], 'Confirme consentimento e pista.')
    require(isinstance(row['caminho'], list) and row['caminho'] and all(isinstance(x, str) and re.fullmatch('[a-z][a-z0-9-]{0,39}', x) for x in row['caminho']), 'Use códigos locais no caminho.')
    require(len(set(row['caminho'])) == len(row['caminho']) and isinstance(row['fontes'], list) and len(row['fontes']) == len(row['caminho']) and set(row['fontes']) <= sources, 'Cada passo requer uma fonte e não pode formar ciclos.')
    if row not in state.setdefault('linhagens', []): state['linhagens'].append(row)


def intersections(state, tests):
  # Only explicitly reconciled ancestor aliases can bridge two private pedigrees.
  matches = {(t['id'], m['id']): m for t in tests if not t['duplicado_de'] for m in t['pistas'] if not m['duplicada_de']}
  by_ancestor = defaultdict(dict)
  for row in state.get('linhagens', []):
    key = row['teste'], row['pista']
    if key not in matches: continue
    for index, ancestor in enumerate(row['caminho']):
      by_ancestor[ancestor][' / '.join(key)] = {'passos': row['caminho'][:index + 1], 'fontes': row['fontes'][:index + 1]}
  return [{'ancestral': key, 'ramos': paths} for key, paths in by_ancestor.items() if len(paths) > 1]


def compare(a, b, parents, normalized):
  def birth(p, key):
    return fold(str(((p.get('nascimento') or {}).get(key) or {}).get('valor') or ''))
  names = [normalized[p['id']] for p in (a, b)]
  if not all(names): return
  common = parents[a['id']] & parents[b['id']]
  matcher = SequenceMatcher(None, *names)
  if matcher.real_quick_ratio() < 0.83 or matcher.quick_ratio() < 0.83: return
  similar = matcher.ratio()
  if similar < 0.83: return
  support = ['Nome igual' if names[0] == names[1] else 'Grafias semelhantes']
  against = []
  for key, label in [('data', 'Data de nascimento'), ('local', 'Lugar de nascimento')]:
    x, y = birth(a, key), birth(b, key)
    if x and y:
      if x == y: support.append(label + ' coincidente')
      elif not (key == 'data' and (x.startswith(y) or y.startswith(x))): against.append(label + ' diferente')
  if common: support.append('Filiação em comum')
  elif parents[a['id']] and parents[b['id']]: against.append('Filiações distintas a conferir')
  if len(support) == 1 and not against and names[0] != names[1]: return
  return {'par': [a['id'], b['id']], 'favor': support, 'contra': against,
    'fontes': sorted(source_ids([a['nome'], b['nome'], a.get('nascimento'), b.get('nascimento')]))}


def tools_view(data, state, tests):
  parents, children = defaultdict(set), defaultdict(set)
  for r in data['relacoes']:
    if r['tipo'] == 'filiacao' and r['estado'] in ('documentado', 'relato'):
      parents[r['filho']].add(r['progenitor'])
      children[r['progenitor']].add(r['filho'])
  def siblings(pid):
    return {s for parent in parents[pid] for s in children[parent]} - {pid}
  collateral = []
  for person in data['pessoas']:
    pid = person['id']
    uncles = {s for parent in parents[pid] for s in siblings(parent)} - parents[pid] - {pid}
    cousins = {c for u in uncles for c in children[u]} - siblings(pid) - {pid}
    collateral.append({'id': pid, 'irmaos': sorted(siblings(pid)), 'tios': sorted(uncles), 'primos': sorted(cousins)})
  normalized = {p['id']: fold(p['nome']['valor']) for p in data['pessoas']}
  pairs = [result for a, b in combinations(data['pessoas'], 2) if (result := compare(a, b, parents, normalized))]
  alternatives = [dict(row) for row in state.get('alternativas', [])]
  for h in data.get('hipoteses', []):
    if h.get('estado') != 'hipotese': continue
    for pid in h.get('pessoas', []):
      alternatives.append({'pessoa': pid, 'pergunta': 'Hipótese registrada', 'candidato': h['descricao'],
        'favor': [], 'contra': [], 'fontes': sorted(source_ids(h)), 'teste': h.get('acao')})
  for pair in pairs:
    a, b = pair['par']
    for label, test in [('Mesma pessoa', 'Comparar os registros originais de nascimento e os pais.'),
                        ('Pessoas distintas', 'Verificar eventos simultâneos incompatíveis e homônimos.')]:
      alternatives.append({'pessoa': a, 'outra': b, 'pergunta': 'Identidade', 'candidato': label, 'teste': test,
        'favor': [], 'contra': [], 'fontes': pair['fontes'], 'sinais': pair['favor'] if label == 'Mesma pessoa' else pair['contra']})
  return {'colaterais': collateral, 'pares': pairs, 'alternativas': alternatives, 'intersecoes': intersections(state, tests)}


def import_metrics(root, filename):
  """Only a normalized export of matches, never a raw genotype file."""
  import csv
  from atomic_io import safe_path
  path = safe_path(root, filename)
  require(path == root / filename and path.parent == root / 'research/dna' and path.suffix == '.csv', 'Use um CSV de correspondências em research/dna.')
  with path.open(encoding='utf-8-sig', newline='') as stream:
    reader = csv.DictReader(stream, delimiter=';')
    require(reader.fieldnames == ['teste', 'pista', 'data', 'cm', 'segmento', 'compartilhadas'], 'Cabeçalho de correspondências inválido. Não use o DNA bruto.')
    rows = []
    seen = set()
    for row in reader:
      key = row['teste'], row['pista']
      require(None not in row and None not in row.values() and key not in seen, 'Linha incompleta ou repetida.')
      seen.add(key)
      for field in ('cm', 'segmento'):
        if row[field]: row[field] = float(row[field].replace(',', '.'))
        else: del row[field]
      if row['compartilhadas']: row['compartilhadas'] = row['compartilhadas'].split(',')
      else: del row['compartilhadas']
      rows.append(row)
    require(rows, 'CSV vazio.')
    return {'medidas': rows}


def simulate(tests, ranges):
  for kit in tests:
    for match in kit['pistas']:
      value = match['cm']
      match['graus'] = [r for r in ranges if value is not None and r['minimo'] <= value <= r['maximo']]
