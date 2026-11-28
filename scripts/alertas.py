#!/usr/bin/env python3
"""Heurísticas genealógicas locais: alertam, sem corrigir ou unir pessoas."""
import argparse
from datetime import date
from itertools import combinations
from pathlib import Path
import re
import sys
import unicodedata

import genealogia as g


def literal(value):
  return value.get('valor') if isinstance(value, dict) else value


def interval(value):
  if isinstance(value, dict) and (value.get('precisao') or value.get('precisao_data')) in ('aproximada', 'aproximado', 'incerta', 'intervalo'):
    return None
  value = literal(value)
  if not isinstance(value, str):
    return None
  try:
    if re.fullmatch(r'\d{4}', value):
      year = int(value)
      return date(year, 1, 1), date(year, 12, 31)
    if re.fullmatch(r'\d{4}-\d{2}', value):
      import calendar
      year, month = map(int, value.split('-'))
      return date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1])
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
      day = date.fromisoformat(value)
      return day, day
  except ValueError:
    pass
  return None


def normalized(value):
  value = literal(value)
  if not isinstance(value, str):
    return ''
  return ' '.join(''.join(c for c in unicodedata.normalize('NFD', value.casefold()) if not unicodedata.combining(c)).split())


def sources(*values):
  result = set()
  def walk(value):
    if isinstance(value, list):
      for item in value:
        walk(item)
    elif isinstance(value, dict):
      for ref in value.get('fontes', []):
        result.add(ref if isinstance(ref, str) else ref['id'])
      for key, child in value.items():
        if key != 'fontes':
          walk(child)
  for value in values:
    walk(value)
  return sorted(result)


def event_dates(person, kind):
  result = []
  if kind == 'nascimento' and person.get('nascimento', {}).get('data'):
    result.append(('/nascimento/data', person['nascimento']['data']))
  for i, event in enumerate(person.get('eventos', [])):
    if event.get('tipo') == kind and event.get('data'):
      if event.get('precisao_data') in ('aproximada', 'aproximado', 'incerta', 'intervalo'):
        continue
      result.append((f'/eventos/{i}/data', event))
  return [(pointer, value.get('data') if isinstance(value, dict) and 'tipo' in value else value,
    interval(value.get('data') if isinstance(value, dict) and 'tipo' in value else value), value) for pointer, value in result]


def analyze(data, minimum_age=12, maximum_age=70):
  g.require(0 <= minimum_age < maximum_age <= 120, 'Limites etários inválidos')
  people = {p['id']: p for p in data['pessoas']}
  alerts = []
  seen = set()
  skipped = []
  def add(kind, ids, fields, evidence, message, relation=None, severity='aviso'):
    key = {'tipo': kind, 'pessoas': sorted(ids), 'campos': fields, 'relacao': relation}
    aid = 'av-' + g.digest(g.encode(key))[:16]
    if aid in seen:
      return
    seen.add(aid)
    alerts.append({'id': aid, **key, 'nivel': severity, 'fontes': sources(*evidence),
      'justificativa': message, 'proximo_passo': 'Conferir datas, precisão, identidade e natureza dos vínculos nas fontes originais; registrar decisão na investigação.'})
  births = {}
  for pid, person in people.items():
    dates = {kind: [d for d in event_dates(person, kind) if d[2]] for kind in ('nascimento', 'obito', 'batismo', 'sepultamento', 'registro_nascimento', 'registro_obito')}
    births[pid] = dates['nascimento']
    for kind in dates:
      for pointer, _value, bounds, _raw in event_dates(person, kind):
        if not bounds:
          skipped.append({'pessoa': pid, 'campo': pointer, 'motivo': 'data ausente, aproximada ou formato não interpretado'})
    for left, right, kind in [('nascimento', 'obito', 'obito_antes_nascimento'), ('nascimento', 'batismo', 'batismo_antes_nascimento'), ('obito', 'sepultamento', 'sepultamento_antes_obito'), ('nascimento', 'registro_nascimento', 'registro_antes_evento'), ('obito', 'registro_obito', 'registro_antes_evento')]:
      for a in dates[left]:
        for b in dates[right]:
          if b[2][1] < a[2][0]:
            add(kind, [pid], [a[0], b[0]], [a[3], b[3]], f'{right} termina antes do início possível de {left}, considerando a precisão registrada.')
          elif right.startswith('registro_') and (b[2][0] - a[2][1]).days > 365:
            add('registro_tardio', [pid], [a[0], b[0]], [a[3], b[3]], 'Registro ocorreu mais de um ano após o evento. Preservar as duas datas; não substituir uma pela outra.', severity='informacao')
    # Some trees store the registration separately inside the birth object.
    registered = person.get('nascimento', {}).get('data_registro')
    reg_bounds = interval(registered)
    if reg_bounds:
      for born in dates['nascimento']:
        if reg_bounds[1] < born[2][0]:
          add('registro_antes_evento', [pid], [born[0], '/nascimento/data_registro'], [born[3], registered], 'A lavratura informada antecede o nascimento.')
        elif (reg_bounds[0] - born[2][1]).days > 365:
          add('registro_tardio', [pid], [born[0], '/nascimento/data_registro'], [born[3], registered], 'Nascimento e lavratura têm intervalo superior a um ano; manter datas distintas.', severity='informacao')
    for a, b in combinations(dates['nascimento'], 2):
      if a[2][1] < b[2][0] or b[2][1] < a[2][0]:
        add('nascimentos_conflitantes', [pid], [a[0], b[0]], [a[3], b[3]], 'As datas de nascimento registradas não se sobrepõem.')
  parents = {pid: set() for pid in people}
  for relation in data['relacoes']:
    if relation.get('tipo') != 'filiacao':
      continue
    parent, child = relation.get('progenitor'), relation.get('filho')
    if parent not in people or child not in people:
      continue
    parents[child].add(parent)
    if normalized(relation.get('natureza', '')) in ('adotiva', 'socioafetiva', 'adocao', 'afinidade'):
      continue
    for p in births[parent]:
      for c in births[child]:
        low = (c[2][0] - p[2][1]).days / 365.2425
        high = (c[2][1] - p[2][0]).days / 365.2425
        if high < minimum_age or low > maximum_age:
          add('idade_parental_incomum', [parent, child], [p[0], c[0]], [relation, p[3], c[3]],
            f'Idade possível do progenitor no nascimento: {low:.1f}–{high:.1f} anos, fora da faixa heurística {minimum_age}–{maximum_age}. Isso não invalida a filiação.', relation['id'])
        for death in event_dates(people[parent], 'obito'):
          if death[2] and (c[2][0] - death[2][1]).days > 370:
            add('obito_parental_anterior', [parent, child], [death[0], c[0]], [relation, death[3], c[3]], 'Óbito do progenitor antecede o nascimento em mais de 370 dias; conferir identidade e natureza da filiação.', relation['id'])
  groups = {}
  for person in people.values():
    name = normalized(person['nome'])
    if len(name.split()) >= 2:
      groups.setdefault(name, []).append(person)
  for group in groups.values():
    for a, b in combinations(group, 2):
      common_parent = parents[a['id']] & parents[b['id']]
      place_a = normalized(a.get('nascimento', {}).get('local'))
      place_b = normalized(b.get('nascimento', {}).get('local'))
      overlap = any(x[2][0] <= y[2][1] and y[2][0] <= x[2][1] for x in births[a['id']] for y in births[b['id']])
      if overlap and (common_parent or (place_a and place_a == place_b)):
        add('possivel_duplicata', [a['id'], b['id']], ['/nome', '/nascimento'], [a, b], 'Nomes completos normalizados coincidem, datas de nascimento se sobrepõem e há local igual ou progenitor compartilhado. Pode ser homonímia; não unir automaticamente.')
  return {'versao': 1, 'alertas': alerts, 'datas_nao_avaliadas': skipped,
    'parametros': {'idade_minima': minimum_age, 'idade_maxima': maximum_age, 'registro_tardio_dias': 365, 'obito_parental_dias': 370},
    'limites': ['Heurísticas de triagem, sem valor probatório ou correção automática.', 'Anos e meses são intervalos; datas aproximadas não geram comparações cronológicas.', 'Duplicatas exigem nome completo, datas sobrepostas e contexto; o resultado não comprova identidade.']}


def main():
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument('--arvore', type=Path, required=True)
  parser.add_argument('--idade-minima', type=int, default=12)
  parser.add_argument('--idade-maxima', type=int, default=70)
  args = parser.parse_args()
  try:
    print(g.encode(analyze(g.read_tree(args.arvore.resolve()), args.idade_minima, args.idade_maxima)).decode(), end='')
    return 0
  except (ValueError, OSError, KeyError, TypeError) as exc:
    print(f'Erro: {exc}', file=sys.stderr)
    return 1


if __name__ == '__main__': sys.exit(main())
