#!/usr/bin/env python3
"""Relatórios pandas derivados, rastreáveis e privados; não altera a genealogia."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

import alertas
import genealogia as g
import investigacao as inv
import planejamento
import registros_vitais

VERSION = 1
INPUTS = tuple(dict.fromkeys((*g.FILES, *g.OPTIONAL_FILES, 'arvore', 'conciliacao', 'hipoteses', 'recortes')))


def records(frame):
  return json.loads(frame.to_json(orient='records', force_ascii=False))


def counts(pd, rows, column):
  if not rows:
    return []
  frame = pd.DataFrame(rows)
  return records(frame.groupby(column, dropna=False).size().reset_index(name='quantidade').sort_values(['quantidade', column], ascending=[False, True]))


def people_of(collection, record):
  if collection == 'pessoas':
    return [record['id']]
  if collection == 'relacoes':
    return record.get('pessoas', [record.get('progenitor'), record.get('filho')])
  return inv.linked_people(collection, record)


def facts(data):
  reviews = {(c['alvo']['colecao'], c['alvo']['id'], c['alvo']['campo']): c for c in data.get('afirmacoes', [])}
  result = []
  for collection in ('pessoas', 'relacoes', 'eventos'):
    for record in data.get(collection, []):
      if collection == 'eventos' and record.get('origem_registro'):
        continue
      def walk(value, pointer):
        if isinstance(value, dict):
          if value.get('estado') in g.EVIDENCIAS:
            review = reviews.get((collection, record['id'], pointer))
            state = review['estado'] if review else 'sem_revisao'
            if review and review['valor_sha256'] != g.digest(g.encode(value)):
              state = 'desatualizada'
            refs = list(dict.fromkeys(r if isinstance(r, str) else r['id'] for r in value.get('fontes', [])))
            result.append({'id': 'af-' + g.digest(g.encode([collection, record['id'], pointer]))[:20],
              'colecao': collection, 'registro': record['id'], 'campo': pointer or '/', 'pessoas': people_of(collection, record),
              'evidencia': value['estado'], 'revisao': state, 'fontes': refs,
              'citacoes': review.get('citacoes', []) if review else [],
              'valor': value.get('valor'), 'afirmacao': review['id'] if review else None})
          for key, child in value.items():
            if key not in ('fontes', 'identificadores_externos'):
              walk(child, pointer + '/' + key.replace('~', '~0').replace('/', '~1'))
        elif isinstance(value, list):
          for i, child in enumerate(value):
            walk(child, pointer + '/' + str(i))
      walk(record, '')
  return result


def timeline(data, selected):
  rows = []
  for event in data['eventos']:
    participants = [p for p in event['participantes'] if p.get('pessoa') in selected]
    if not participants:
      continue
    place = next((p for p in data['lugares'] if p['id'] == event.get('lugar')), None)
    original = event.get('componentes_originais', {})
    literal = original.get('local')
    literal = literal.get('valor') if isinstance(literal, dict) else literal
    location = place['nome_original'] if place else literal if isinstance(literal, str) else None
    when = event['data']
    decade = 'Sem período delimitado'
    if when.get('inicio') and when.get('fim'):
      first, last = int(when['inicio'][:4]) // 10 * 10, int(when['fim'][:4]) // 10 * 10
      decade = str(first) + '–' + str(first + 9) if first == last else 'Intervalo entre décadas'
    rows.append({'id': event['id'], 'tipo': event['tipo'], 'pessoas': sorted({p['pessoa'] for p in participants}),
      'data': when, 'decada': decade, 'local': location, 'lugar': event.get('lugar'),
      'identidade_lugar': place.get('identidade', 'nao_resolvida') if place else 'nao_resolvida',
      'estado': event['estado'], 'fontes': event['fontes'],
      'origem': event.get('origem_registro'), 'participantes': participants})
  return sorted(rows, key=lambda r: (r['data'].get('inicio') or '9999', r['id']))


def gap_report(pd, data, selected, paths, fact_rows):
  rows = []
  for person in data['pessoas']:
    if person['id'] not in selected:
      continue
    pid = person['id']
    parents = [r for r in data['relacoes'] if r.get('tipo') == 'filiacao' and r.get('filho') == pid]
    accepted = [r for r in parents if r.get('estado') in ('relato', 'documentado')]
    gaps = []
    if not accepted:
      gaps.append('Sem filiação aceita registrada')
    else:
      roles = {r.get('papel') for r in accepted}
      if 'pai' not in roles:
        gaps.append('Papel de pai não identificado nos vínculos aceitos')
      if 'mae' not in roles:
        gaps.append('Papel de mãe não identificado nos vínculos aceitos')
      if any(r.get('estado') == 'relato' for r in accepted):
        gaps.append('Filiação sustentada por relato')
    if any(r.get('estado') == 'hipotese' for r in parents):
      gaps.append('Hipótese de filiação em aberto')
    for key, label in (('data', 'Data de nascimento ausente'), ('local', 'Local de nascimento ausente')):
      value = person.get('nascimento', {}).get(key)
      value = value.get('valor') if isinstance(value, dict) else value
      if not value:
        gaps.append(label)
    relevant = [f for f in fact_rows if pid in f['pessoas']]
    pending = [f for f in relevant if f['evidencia'] == 'documentado' and f['revisao'] != 'revisada']
    if pending:
      gaps.append('Afirmações documentadas com revisão pendente')
    if any(not f['fontes'] for f in relevant):
      gaps.append('Afirmação estruturada sem fonte vinculada')
    rows.append({'pessoa': pid, 'nome': person['nome']['valor'], 'geracao': len(paths[pid]) if pid in paths else None,
      'lacunas': gaps, 'quantidade': len(gaps), 'revisoes_pendentes': len(pending),
      'naturezas_filiacao': sorted({r.get('natureza') or 'não informada' for r in accepted}),
      'fontes': sorted(inv.source_ids([person, parents])), 'caminho_ascendente': paths.get(pid)})
  frame = pd.DataFrame(rows)
  summary = [] if frame.empty else records(frame.groupby('geracao', dropna=False).agg(pessoas=('pessoa', 'nunique'), pessoas_com_lacunas=('quantidade', lambda s: int((s > 0).sum()))).reset_index())
  rows.sort(key=lambda row: (-(row['geracao'] or 0), -row['quantidade'], row['nome']))
  return {'pessoas': rows, 'por_geracao': summary, 'com_lacunas': sum(bool(r['lacunas']) for r in rows),
    'limite': 'Gerações seguem os vínculos locais aceitos, incluindo naturezas registral e adotiva; não certificam ascendência biológica. Papéis parentais não são inferidos por nome ou gênero. Ancestrais compartilhados são contados uma vez.'}


def evidence_report(pd, data, selected, fact_rows):
  rows = [f for f in fact_rows if set(f['pessoas']) & selected]
  groups = inv.evidence_groups(data)['grupos']
  group_of = {sid: i for i, group in enumerate(groups) for sid in group}
  for row in rows:
    row['grupos_fontes'] = len({group_of[s] for s in row['fontes']})
  citation_rows = [{'afirmacao': r['id'], 'fonte': sid, 'pessoas': r['pessoas']} for r in rows for sid in r['fontes']]
  source_rows = []
  if citation_rows:
    citations = pd.DataFrame(citation_rows)
    catalog = pd.DataFrame([{'fonte': s['id'], 'titulo': s.get('titulo') or s['id'], 'tipo': s.get('tipo', 'não informado'),
      'captura': str(s.get('tipo', '')).startswith(('consulta_online', 'captura')), 'grupo': group_of[s['id']]} for s in data['fontes']])
    joined = citations.merge(catalog, on='fonte', how='left', validate='many_to_one')
    source_rows = records(joined.groupby(['fonte', 'titulo', 'tipo', 'captura', 'grupo'], dropna=False).agg(afirmacoes=('afirmacao', 'nunique')).reset_index().sort_values(['afirmacoes', 'fonte'], ascending=[False, True]))
  fragile = [r for r in rows if not r['fontes'] or r['grupos_fontes'] == 1 or r['evidencia'] == 'documentado' and r['revisao'] != 'revisada']
  fragile.sort(key=lambda r: (bool(r['fontes']), r['revisao'] == 'revisada', r['id']))
  used = {sid for row in rows for sid in row['fontes']}
  observations = [o for o in data.get('observacoes', []) if o['fonte'] in used]
  return {'total_afirmacoes': len(rows), 'sem_fonte': sum(not r['fontes'] for r in rows),
    'documentadas': sum(r['evidencia'] == 'documentado' for r in rows),
    'documentadas_revisadas': sum(r['evidencia'] == 'documentado' and r['revisao'] == 'revisada' for r in rows),
    'documentadas_pendentes': sum(r['evidencia'] == 'documentado' and r['revisao'] != 'revisada' for r in rows),
    'apoio_em_um_grupo': sum(r['grupos_fontes'] == 1 for r in rows), 'fontes_citadas': len(used),
    'fontes_catalogadas': len(data['fontes']), 'observacoes_nas_fontes_citadas': len(observations),
    'por_evidencia': counts(pd, rows, 'evidencia'), 'por_revisao': counts(pd, rows, 'revisao'),
    'fontes': source_rows, 'afirmacoes': fragile,
    'limite': 'Contagens se referem a afirmações estruturadas, não a pessoas ou provas independentes. Grupos reúnem dependências conhecidas e hashes idênticos; grupos distintos não comprovam independência. Observações de uma captura podem abranger pessoas fora do escopo. Estado documentado não substitui a revisão visual.'}


def geographic_report(pd, events):
  entries = []
  for event in events:
    if not event['local']:
      continue
    literal = ' '.join(event['local'].split())
    # Only explicit country tokens are categorized; no country inferred from UF or surname.
    tokens = [inv.normalized(t.strip()) for t in literal.split(',')]
    country_names = {'brasil': 'Brasil', 'brazil': 'Brasil', 'portugal': 'Portugal', 'italia': 'Itália', 'espanha': 'Espanha', 'alemanha': 'Alemanha', 'franca': 'França', 'argentina': 'Argentina', 'uruguai': 'Uruguai', 'paraguai': 'Paraguai'}
    country = country_names.get(tokens[-1], 'País não identificado')
    for pid in event['pessoas']:
      entries.append({'pessoa': pid, 'evento': event['id'], 'local': literal, 'pais_citado': country,
        'tipo': event['tipo'], 'decada': event['decada'], 'lugar': event['lugar'] or 'evento:' + event['id'], 'resolvido': event['identidade_lugar'] == 'resolvida', 'fontes': event['fontes']})
  locations = []
  if entries:
    frame = pd.DataFrame(entries)
    grouped = frame.groupby('local', dropna=False)
    for name, group in grouped:
      locations.append({'local': name, 'eventos': int(group['evento'].nunique()), 'pessoas': sorted(set(group['pessoa'])),
        'tipos': sorted(set(group['tipo'])), 'periodos': sorted(set(group['decada'])),
        'referencias_nao_resolvidas': int(group[~group['resolvido']]['lugar'].nunique()),
        'fontes': sorted({sid for values in group['fontes'] for sid in values})})
    locations.sort(key=lambda r: (-r['eventos'], r['local']))
  sequences = []
  for pid in sorted({p for e in events for p in e['pessoas']}):
    personal = [e for e in events if pid in e['pessoas'] and e['tipo'] in ('nascimento', 'batismo', 'casamento', 'uniao', 'residencia', 'obito', 'sepultamento') and e['local'] and e['data'].get('inicio') and e['data'].get('fim')]
    personal.sort(key=lambda e: (e['data']['inicio'], e['id']))
    for first, second in zip(personal, personal[1:]):
      if first['data']['fim'] < second['data']['inicio'] and inv.normalized(first['local']) != inv.normalized(second['local']):
        sequences.append({'pessoa': pid, 'antes': first, 'depois': second, 'fontes': sorted(set(first['fontes'] + second['fontes']))})
  unique = {row['evento']: row for row in entries}
  return {'eventos_com_local': len(unique), 'eventos_sem_local': sum(not e['local'] for e in events),
    'eventos_sem_periodo': sum(not e['data'].get('inicio') for e in events), 'locais_citados': locations,
    'por_pais_citado': counts(pd, list(unique.values()), 'pais_citado'), 'por_periodo': counts(pd, list(unique.values()), 'decada'),
    'sequencias': sequences,
    'limite': 'Topônimos agrupados pela grafia literal; isso não resolve a identidade geográfica ou jurisdição histórica. Um evento com vários participantes é contado uma vez nos totais. Sequências de locais são pistas, não migrações comprovadas. Não houve geocodificação nem consulta externa.'}


def analyze(data, metadata):
  import pandas as pd
  data = inv.seed(data)  # Work on a copy; current people fields remain authoritative.
  all_facts = facts(data)
  paths = planejamento.ancestry(data, metadata['raiz'])
  output = {}
  alerts = alertas.analyze(data)
  for scope, selected in (('ascendentes', set(paths)), ('todos', {p['id'] for p in data['pessoas']})):
    events = timeline(data, selected)
    relevant_conflicts = [c for c in data.get('conciliacao', {}).get('divergencias', []) if c['pessoa'] in selected]
    conflicts = [{**c, 'fontes': sorted(inv.source_ids(c)), 'aberta': c.get('situacao', {}).get('pesquisa') == 'aberta' or c.get('situacao', {}).get('sincronizacao') == 'pendente'} for c in relevant_conflicts]
    output[scope] = {'escopo': scope, 'pessoas': sorted(selected), 'total_pessoas': len(selected),
      'lacunas': gap_report(pd, data, selected, paths, all_facts),
      'cronologia': {'eventos': events, 'por_decada': counts(pd, events, 'decada'),
        'alertas': [a for a in alerts['alertas'] if set(a['pessoas']) & selected], 'divergencias': conflicts,
        'divergencias_abertas': sum(c['aberta'] for c in conflicts),
        'datas_nao_avaliadas': [a for a in alerts['datas_nao_avaliadas'] if a['pessoa'] in selected], 'limites': alerts['limites']},
      'evidencias': evidence_report(pd, data, selected, all_facts), 'geografia': geographic_report(pd, events),
      'documentos': registros_vitais.inventory(data, selected, paths)}
  return {'versao': VERSION, 'arvore': metadata['id'], 'raiz': metadata['raiz'], 'motor': {'nome': 'pandas', 'versao': pd.__version__}, 'escopos': output}


def snapshot(root):
  g.require(not (root / '.history/LOCK').exists() and not (root / '.history/PENDENTE').exists(), 'Há revisão em andamento; aguarde para gerar os relatórios')
  raw = {}
  for name in INPUTS:
    path = g.safe_path(root, 'data/' + name + '.json')
    raw[name] = path.read_bytes() if path.exists() else None
  data = g.read_tree(root)
  metadata = g.load(root / 'data/arvore.json')
  g.require(metadata.get('id') == root.name and any(p['id'] == metadata.get('raiz') for p in data['pessoas']), 'Metadados da árvore incompatíveis')
  g.validate(data, root)
  g.require(all((g.safe_path(root, 'data/' + n + '.json').read_bytes() if g.safe_path(root, 'data/' + n + '.json').exists() else None) == value for n, value in raw.items()), 'Registros mudaram durante a leitura')
  return data, metadata, {n: g.digest(value) if value is not None else None for n, value in raw.items()}


def generate(root, write=False):
  data, metadata, hashes = snapshot(root)
  result = analyze(data, metadata)
  implementation = {name: g.digest((Path(__file__).parent / name).read_bytes()) for name in ('relatorios.py', 'investigacao.py', 'planejamento.py', 'alertas.py', 'pesquisa.py', 'genealogia.py', 'registros_vitais.py')}
  fingerprint = g.digest(g.encode({'versao': VERSION, 'entradas': hashes, 'implementacao': implementation, 'motor': result['motor']}))
  result['procedencia'] = {'entradas': hashes, 'implementacao': implementation, 'assinatura': fingerprint}
  result['gerado_em'] = datetime.now(timezone.utc).isoformat()
  g.require(snapshot(root)[2] == hashes, 'Registros mudaram; relatório não publicado')
  if write:
    target = g.safe_path(root, '.archive/reports/' + fingerprint + '.json')
    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if target.exists():
      existing = g.load(target)
      g.require({k: v for k, v in existing.items() if k != 'gerado_em'} == {k: v for k, v in result.items() if k != 'gerado_em'}, 'Relatório existente alterado; confira o derivado antes de reconstruir')
      result = existing
    else:
      g.atomic(target, g.encode(result))
    g.atomic(g.safe_path(root, '.archive/reports/current.json'), g.encode({'arquivo': target.name, 'assinatura': fingerprint}))
  return result


def main():
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument('--arvore', type=Path, required=True)
  parser.add_argument('command', choices=('gerar',))
  parser.add_argument('--gravar', action='store_true')
  parser.add_argument('--stdout', action='store_true', help='Imprimir os quatro relatórios completos')
  args = parser.parse_args()
  try:
    result = generate(args.arvore.resolve(), args.gravar)
    print(g.encode(result if args.stdout else {'arvore': result['arvore'], 'motor': result['motor'], 'assinatura': result['procedencia']['assinatura'], 'gravado': args.gravar,
      'escopos': {k: {'pessoas': v['total_pessoas'], 'com_lacunas': v['lacunas']['com_lacunas'], 'eventos': len(v['cronologia']['eventos']), 'afirmacoes': v['evidencias']['total_afirmacoes'], 'locais_citados': len(v['geografia']['locais_citados'])} for k, v in result['escopos'].items()}}).decode(), end='')
    return 0
  except ImportError:
    print('Pandas indisponível. Execute npm run setup:analysis na raiz.', file=sys.stderr)
  except (ValueError, OSError, KeyError, TypeError) as exc:
    print('Falha ao gerar relatórios: ' + str(exc), file=sys.stderr)
  return 1


if __name__ == '__main__':
  sys.exit(main())
