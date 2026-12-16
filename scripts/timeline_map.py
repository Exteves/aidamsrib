#!/usr/bin/env python3
"""Linha do tempo da família por década, com mapa offline; não altera a genealogia."""
import argparse
from functools import lru_cache
from html import escape
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import unicodedata

import genealogia as g
import investigacao as inv
import relatorios

VERSION = 1
GEODATA = Path(__file__).resolve().parents[1] / 'geodata'
PORTRAITS = Path(__file__).resolve().parents[1] / 'site/scripts/portraits.mjs'
WIDTH, HEIGHT = 1000, 560
EVIDENCE = {'documentado': 'Documentado', 'relato': 'Relato', 'hipotese': 'Hipótese', 'nao_avaliada': 'Não avaliado'}
EVENT_LABELS = {
  'nascimento': 'Nascimento', 'batismo': 'Batismo', 'obito': 'Óbito', 'sepultamento': 'Sepultamento',
  'casamento': 'Casamento', 'casamento_registrado': 'Casamento registrado', 'registro_nascimento': 'Registro de nascimento',
  'registro_obito': 'Registro de óbito', 'trajetoria_relatada': 'Trajetória relatada', 'residencia_habitual': 'Residência habitual',
  'propriedade_rural': 'Propriedade rural', 'heranca': 'Herança',
}
PRESUMED = 90  # Without a recorded death, years after birth a person stays at the last recorded place.
METHOD = (
  'Cada ponto fica na sede atual do município citado imediatamente antes da UF, conforme o IBGE. '
  'Distritos, fazendas e bairros permanecem no texto do local. Quando o texto não nomeia um município atual daquela UF, '
  'o lugar aparece no estado ou no país, com contorno tracejado, sem atribuir um município pela grafia. '
  'Cada seta vai de um registro da pessoa ao registro seguinte dela em outro lugar; mostra a ordem dos registros, '
  'não comprova o caminho, a data da mudança nem a residência. Entre um registro e outro, a pessoa continua no último lugar registrado, '
  f'com o anel tracejado; sem óbito registrado, sai do mapa {PRESUMED} anos depois do nascimento ou depois do último registro. '
  'O sinal † marca o óbito registrado. Os retratos são as ilustrações das cartas Até Adão, interpretações gráficas de época.'
)
AVATAR = 19  # Radius, in screen pixels, of a portrait on the map.
SHOWN = 4  # Portraits drawn beside one place before the rest become a count.
SPACING = 2 * AVATAR + 24  # Room for the name under each portrait.


def fold(text):
  text = unicodedata.normalize('NFKD', text.replace('’', "'").replace('`', "'"))
  return re.sub(r'\s+', ' ', ''.join(c for c in text if not unicodedata.combining(c))).strip().casefold()


@lru_cache(maxsize=1)
def gazetteer():
  municipalities = json.loads((GEODATA / 'brazil-municipalities.json').read_text(encoding='utf-8'))['municipios']
  states = json.loads((GEODATA / 'brazil-states.json').read_text(encoding='utf-8'))['estados']
  countries = json.loads((GEODATA / 'countries.json').read_text(encoding='utf-8'))['paises']
  by_name = {(fold(name), uf): (code, name, uf, lat, lon) for code, name, uf, lat, lon in municipalities}
  state_index = {}
  for state in states:
    state_index[fold(state['uf'])] = state
    state_index[fold(state['nome'])] = state
  country_index = {}
  for country in countries:
    for name in (country['nome'], country['nome_en']):
      country_index[fold(name)] = country
  country_index['brazil'] = country_index['brasil']
  return by_name, state_index, country_index, states, countries


def resolve_part(text):
  """Resolve one written place, never guessing a municipality from a historical spelling."""
  municipalities, states, countries, *_ = gazetteer()
  segments = [s.strip() for s in text.split(',') if s.strip()]
  if not segments:
    return {'motivo': 'Local sem texto.'}
  country = countries.get(fold(segments[-1]))
  if country is None:
    return {'motivo': 'O texto do local não termina com um país reconhecido.'}
  if country['iso'] != 'BR':
    return {'chave': 'p:' + country['iso'], 'nome': country['nome'], 'precisao': 'pais', 'lat': country['lat'], 'lon': country['lon'],
      'nota': f'País: {country["nome"]}. A localidade não tem posição exata nesta base.'}
  rest = segments[:-1]
  state = states.get(fold(rest[-1])) if rest else None
  if state is None:
    return {'chave': 'p:BR', 'nome': 'Brasil', 'precisao': 'pais', 'lat': country['lat'], 'lon': country['lon'],
      'nota': 'País: Brasil. O texto não identifica a UF.'}
  if len(rest) >= 2:
    written = rest[-2]
    found = None if '/' in written else municipalities.get((fold(written), state['uf']))
    if found:
      code, name, uf, lat, lon = found
      return {'chave': f'm:{code}', 'nome': name, 'uf': uf, 'precisao': 'municipio', 'lat': lat, 'lon': lon, 'ibge': code,
        'nota': f'Sede atual do município de {name} ({uf}), IBGE {code}.'}
    reason = 'Mais de um município citado' if '/' in written else f'“{written}” não é o nome de um município atual de {state["uf"]}'
    return {'chave': 'e:' + state['uf'], 'nome': state['nome'], 'precisao': 'estado', 'lat': state['lat'], 'lon': state['lon'],
      'nota': f'Estado: {state["nome"]}. {reason}; a localidade não tem posição exata.'}
  return {'chave': 'e:' + state['uf'], 'nome': state['nome'], 'precisao': 'estado', 'lat': state['lat'], 'lon': state['lon'], 'so_uf': True,
    'nota': f'Estado: {state["nome"]}. O texto não nomeia o município.'}


def resolve(literal):
  if not isinstance(literal, str) or not literal.strip():
    return []
  # A reported trajectory names every place it passes through, in order.
  return [{'texto': part.strip(), **resolve_part(part)} for part in literal.split('→') if part.strip()]


def decade_of(event):
  match = re.fullmatch(r'(\d{4})–\d{4}', event['decada'])
  return int(match.group(1)) if match else None


def build(data, selected):
  data = inv.seed(data)  # Work on a copy; the people fields stay authoritative.
  names = {p['id']: (p['nome'].get('valor') if isinstance(p['nome'], dict) else p['nome']) for p in data['pessoas']}
  events = []
  for event in relatorios.timeline(data, selected):
    events.append({**event, 'inicio_decada': decade_of(event), 'lugares': resolve(event['local']),
      'nomes': [names[pid] for pid in event['pessoas'] if pid in names]})
  dated = [e for e in events if e['inicio_decada'] is not None]
  support = support_events(data, selected, dated, names)
  decades = []
  if dated:
    first, last = min(e['inicio_decada'] for e in dated), max(e['inicio_decada'] for e in dated)
    decades = list(range(first, last + 10, 10))
  # Paths join consecutive positioned events of the same person, drawn in the later event's decade.
  paths = []
  ordered = sorted(dated + support, key=lambda e: (e['data'].get('inicio') or '9999', e['id']))
  for pid in sorted(selected):
    own = [e for e in ordered if pid in e['pessoas'] and any('chave' in p for p in e['lugares'])]
    stops = [(e, p) for e in own for p in e['lugares'] if 'chave' in p]
    for (before, a), (after, b) in zip(stops, stops[1:]):
      if a['chave'] != b['chave'] and not within(b, a):
        paths.append({'pessoa': pid, 'decada': after['inicio_decada'], 'de': a, 'para': b, 'evento_de': before, 'evento_para': after})
  return {'eventos': events, 'decadas': decades, 'trajetos': paths, 'apoio': support}


def within(broad, precise):
  """True when a record names only the state of the municipality already recorded, not another locality."""
  return bool(broad.get('so_uf')) and precise.get('precisao') == 'municipio' and broad.get('chave') == f'e:{precise.get("uf")}'


def support_events(data, selected, dated, names):
  """Records that place a person without being their own event: a mother at her child's birth, both spouses at a dated marriage.

  They move people on the map and in the presence model; the decade lists keep only each person's own events.
  """
  births = {e['pessoas'][0]: e for e in dated if e['tipo'] == 'nascimento' and len(e['pessoas']) == 1}
  extra = []
  for relation in data.get('relacoes', []):
    # Only a mother who gave birth was there: an adoptive or raising mother is not placed by the birth.
    if relation.get('tipo') == 'filiacao' and relation.get('papel') == 'mae' and relation.get('natureza') in (None, '', 'registral', 'biologica', 'biológica'):
      mother, child = relation.get('progenitor'), relation.get('filho')
      birth = births.get(child)
      if mother in selected and child in selected and birth:
        extra.append({**birth, 'id': f'{birth["id"]}:mae', 'tipo': 'nascimento_filho', 'pessoas': [mother], 'nomes': [names.get(mother, mother)],
          'rotulo': f'Nascimento de {names.get(child, child)}'})
    elif relation.get('tipo') in ('casamento', 'uniao_familiar') and isinstance(relation.get('data'), str) and isinstance(relation.get('local'), str):
      members = [pid for pid in relation.get('pessoas', []) if pid in selected]
      match = re.match(r'(\d{4})', relation['data'])
      if len(members) != len(relation.get('pessoas', [])) or not match:
        continue
      places = resolve(relation['local'])
      for pid in members:
        others = ' e '.join(names.get(o, o) for o in members if o != pid)
        extra.append({'id': f'{relation.get("id", "uniao")}:{pid}', 'tipo': 'casamento_relacao', 'pessoas': [pid], 'nomes': [names.get(pid, pid)],
          'data': {'inicio': relation['data'], 'literal': relation['data']}, 'inicio_decada': int(match.group(1)) // 10 * 10,
          'lugares': places, 'local': relation['local'], 'rotulo': f'Casamento com {others}' if others else 'Casamento'})
  return extra


def illustrations(data, ids, cards=False):
  """Card portraits (and, with cards, whole cards) drawn by the site's card generator; empty without Node."""
  if not any(p['id'] in ids for p in data['pessoas']):
    return ({}, {}) if cards else {}
  payload = json.dumps({'pessoas': data['pessoas'], 'relacoes': data.get('relacoes', []), 'ids': sorted(ids)}, ensure_ascii=False)
  empty = ({}, {}) if cards else {}
  try:
    done = subprocess.run(['node', str(PORTRAITS), '--stdin', *(['--cards'] if cards else [])], input=payload,
      capture_output=True, text=True, timeout=180, check=False)
  except (OSError, subprocess.SubprocessError):
    return empty
  if done.returncode != 0:
    return empty
  try:
    result = json.loads(done.stdout)
  except ValueError:
    return empty
  def clean(found):
    return {pid: svg for pid, svg in found.items() if isinstance(svg, str)}
  return (clean(result['portraits']), clean(result['cards'])) if cards else clean(result)


def portraits(data, ids):
  return illustrations(data, ids)


def place_name(place):
  """A place as the moves list writes it, so a state never reads as its capital."""
  if place['precisao'] == 'municipio':
    return f'{place["nome"]}, {place["uf"]}'
  return f'{place["nome"]} (estado)' if place['precisao'] == 'estado' else place['nome']


def symbol(pid, svg):
  match = re.fullmatch(r'<svg [^>]*viewBox="([\d. -]+)"[^>]*>(.*)</svg>', svg.strip(), re.S)
  if not match:
    return ''
  return f'<symbol id="retrato-{html(pid)}" viewBox="{match.group(1)}">{match.group(2)}</symbol>'


def initials(name):
  words = [w for w in re.split(r'\s+', name) if w and w[0].isalpha() and w.lower() not in {'da', 'de', 'do', 'das', 'dos', 'e'}]
  return ''.join(w[0] for w in (words[:1] + words[-1:] if len(words) > 1 else words)).upper()


def short_name(name):
  words = name.split()
  return (words[0], words[-1]) if len(words) > 1 else (name, '')


def avatar(pid, name, drawn, x=0.0, y=0.0, extra='', named=False, cross=False):
  """One portrait in a ring, with the name below on the map; coordinates are screen pixels inside a scaled group."""
  # The clip sits on a group centred on the avatar: browsers disagree on the user space of a clipped <use> with x and y.
  inner = (f'<g clip-path="url(#avatar-clip)"><use href="#retrato-{html(pid)}" x="{-AVATAR + 2}" y="{-AVATAR + 2}" width="{2 * AVATAR - 4}" height="{2 * AVATAR - 4}"/></g>'
    if pid in drawn else f'<text class="avatar-initials" y="4.5">{html(initials(name))}</text>')
  label = ''
  if named:
    first, last = short_name(name)
    label = (f'<text class="avatar-name" y="{AVATAR + 12}"><tspan x="0">{html(first)}</tspan>'
      + (f'<tspan x="0" dy="11.5">{html(last)}</tspan>' if last else '') + '</text>')
  mark = f'<text class="avatar-cross" x="{-AVATAR - 9}" y="6" aria-hidden="true">†</text>' if cross else ''
  return (f'<g class="avatar{extra}" data-person="{html(pid)}" transform="translate({x:.1f} {y:.1f})"><title>{html(name)}</title>'
    f'<g class="avatar-face"><circle class="avatar-ring" r="{AVATAR}"/>{inner}{label}</g>{mark}</g>')


MAP_UNITS_PER_PX = 0.85  # About what a desktop map shows; only used to keep portrait groups apart.


def cluster_box(x, y, radius, count, side, dx=0.0):
  k = MAP_UNITS_PER_PX
  half = count * SPACING / 2 * k
  x += dx * k
  height = (2 * AVATAR + 30) * k
  if side == 'below':
    top = y + (radius + 6) * k
  else:
    top = y - (radius + 2 * AVATAR + 30) * k
  return (x - half, top, x + half, top + height)


def overlap(a, b):
  return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))


def cluster_side(x, y, radius, count, taken, prefer_below=False):
  """Where a place's portraits go: above it, or below when an arrow arrives from above, shifted sideways when
  another group already sits there. Returns (side, dx), dx in screen pixels."""
  sides = ['below', 'above'] if prefer_below else ['above', 'below']
  width = count * SPACING
  shifts = [0.0, width * 0.6, -width * 0.6, width * 1.2, -width * 1.2]
  options = [(side, dx) for dx in shifts for side in sides]
  scored = [(sum(overlap(cluster_box(x, y, radius, count, side, dx), box) for box in taken), i, side, dx) for i, (side, dx) in enumerate(options)]
  _, _, side, dx = min(scored)
  taken.append(cluster_box(x, y, radius, count, side, dx))
  return side, dx


def presence_by_decade(events, decades):
  """{decade: {person: (place, state)}}: where each person is, from the first positioned record to the end.

  state is nascimento, obito or registro when the decade has a record of the person there, presumida when the
  person stays at the last recorded place, and saindo in the decade after the end when no death was recorded.
  """
  stops, deaths, births = {}, {}, {}
  for event in sorted(events, key=lambda e: (e['data'].get('inicio') or '9999', e.get('id', ''))):
    decade = event['inicio_decada']
    if decade is None:
      continue
    for pid in event['pessoas']:
      if event['tipo'] == 'obito':
        deaths.setdefault(pid, decade)
      if event['tipo'] == 'nascimento' and re.match(r'\d{4}', str(event['data'].get('inicio') or '')):
        births.setdefault(pid, int(event['data']['inicio'][:4]))
      for place in event['lugares']:
        if 'chave' in place:
          own = stops.setdefault(pid, [])
          # A record that only names the state keeps the person at the municipality already known there.
          if own and within(place, own[-1][1]):
            place = own[-1][1]
          own.append((decade, place, event['tipo']))
  result = {}
  if not decades:
    return result
  for pid, own in stops.items():
    died = pid in deaths
    if died:
      end = max(deaths[pid], own[-1][0])
    else:
      born = births.get(pid)
      end = max(own[-1][0], (born + PRESUMED) // 10 * 10 if born else own[-1][0])
      end = min(end, decades[-1])
    for decade in decades:
      if decade < own[0][0]:
        continue
      so_far = [stop for stop in own if stop[0] <= decade]
      place = so_far[-1][1]
      kinds = {kind for when, _place, kind in own if when == decade}
      if decade > end:
        if not died and decade == end + 10:
          result.setdefault(decade, {})[pid] = (place, 'saindo')
        continue
      if died and decade == deaths[pid]:
        state = 'obito'
      elif 'nascimento' in kinds:
        state = 'nascimento'
      else:
        state = 'registro' if kinds else 'presumida'
      result.setdefault(decade, {})[pid] = (place, state)
  return result


def view(points):
  if not points:
    points = [(-74.0, -34.0), (-34.8, 5.3)]  # Brazil when nothing is positioned.
  lons, lats = [p[0] for p in points], [p[1] for p in points]
  lon_c, lat_c = (min(lons) + max(lons)) / 2, (min(lats) + max(lats)) / 2
  cos = math.cos(math.radians(lat_c))
  span_x = max((max(lons) - min(lons)) * cos * 1.5, 6.0)
  span_y = max((max(lats) - min(lats)) * 1.5, 6.0)
  scale = min(WIDTH / span_x, HEIGHT / span_y)

  def project(lon, lat):
    return WIDTH / 2 + (lon - lon_c) * cos * scale, HEIGHT / 2 - (lat - lat_c) * scale
  bounds = (lon_c - WIDTH / scale / cos / 2, lon_c + WIDTH / scale / cos / 2, lat_c - HEIGHT / scale / 2, lat_c + HEIGHT / scale / 2)
  return project, bounds


def rings(geometry):
  if geometry['type'] == 'Polygon':
    return geometry['coordinates']
  return [ring for polygon in geometry['coordinates'] for ring in polygon]


def path_data(geometry, project, bounds, margin):
  west, east, south, north = bounds
  parts = []
  for ring in rings(geometry):
    if max(p[0] for p in ring) < west - margin or min(p[0] for p in ring) > east + margin:
      continue
    if max(p[1] for p in ring) < south - margin or min(p[1] for p in ring) > north + margin:
      continue
    points, last = [], None
    for lon, lat in ring:
      x, y = project(lon, lat)
      if last is None or abs(x - last[0]) + abs(y - last[1]) >= 1.2:
        points.append(f'{x:.1f} {y:.1f}')
        last = (x, y)
    if len(points) > 2:
      parts.append('M' + 'L'.join(points) + 'Z')
  return ''.join(parts)


def html(value):
  return escape(str(value), quote=True)


def display_date(when):
  literal = when.get('literal') or when.get('inicio') or ''
  if re.fullmatch(r'\d{4}-\d{2}-\d{2}', literal):
    return '/'.join(reversed(literal.split('-')))
  return literal or 'Data não informada'


def render(model, title, person_href=None, source_href=None, portraits=None, symbols=True):
  """Render the shared timeline fragment; the site and the artifact link people and sources differently.

  symbols=False leaves the portrait <symbol>s to a page that already defines them.
  """
  *_, states, countries = gazetteer()
  events, decades = model['eventos'], model['decadas']
  positioned = {p['chave']: p for e in events if e['inicio_decada'] is not None for p in e['lugares'] if 'chave' in p}
  project, bounds = view([(p['lon'], p['lat']) for p in positioned.values()])
  margin = (bounds[1] - bounds[0]) * 0.3
  land = ''.join(f'<path d="{d}"/>' for c in countries if (d := path_data(c['geometry'], project, bounds, margin)))
  borders = ''.join(f'<path d="{d}"/>' for s in states if (d := path_data(s['geometry'], project, bounds, margin)))
  labels = []
  for state in states:
    x, y = project(state['lon'], state['lat'])
    if 0 < x < WIDTH and 0 < y < HEIGHT:
      labels.append(f'<text class="uf-label" x="{x:.1f}" y="{y:.1f}">{html(state["uf"])}</text>')
  for country in countries:
    x, y = project(country['lon'], country['lat'])
    if country['iso'] != 'BR' and 0 < x < WIDTH and 0 < y < HEIGHT:
      labels.append(f'<text class="country-label" x="{x:.1f}" y="{y:.1f}">{html(country["nome"])}</text>')

  drawn = portraits or {}
  name_of = {pid: name for e in events for pid, name in zip(e['pessoas'], e['nomes'])}
  used = set()
  presence = presence_by_decade(events + model.get('apoio', []), decades)
  layers, panels, ticks = [], [], []
  for index, decade in enumerate(decades):
    own = [e for e in events if e['inicio_decada'] == decade]
    places = {}
    for event in own:
      for place in event['lugares']:
        if 'chave' in place:
          entry = places.setdefault(place['chave'], {'lugar': place, 'eventos': set(), 'pessoas': []})
          entry['eventos'].add(event['id'])
    # Everyone on the map this decade: where they have a record, or where their last record left them.
    for pid, (place, _state) in presence.get(decade, {}).items():
      entry = places.setdefault(place['chave'], {'lugar': place, 'eventos': set(), 'pessoas': []})
      if pid not in entry['pessoas']:
        entry['pessoas'].append(pid)
    trips = [t for t in model['trajetos'] if t['decada'] == decade]
    radius_of = {key: (7 + 3.2 * math.sqrt(len(entry['eventos']) - 1)) if entry['eventos'] else 4.5 for key, entry in places.items()}
    # A person who arrives by an arrow shows at the destination once the portrait has travelled.
    arriving = {(t['pessoa'], t['para']['chave']) for t in trips}
    trails, markers, travelers, moves = [], [], [], []
    from_above = set()  # Places an arrow reaches from above: their portraits go below, clear of the arrowhead.
    steps = {}
    for number, trip in enumerate(trips):
      pid, name = trip['pessoa'], name_of.get(trip['pessoa'], trip['pessoa'])
      # A person's moves in one decade play one after another.
      step = steps[pid] = steps.get(pid, -1) + 1
      used.add(pid)
      (x1, y1), (x2, y2) = project(trip['de']['lon'], trip['de']['lat']), project(trip['para']['lon'], trip['para']['lat'])
      # A short hop is a straight tick between the two rings: an arrowhead would be longer than the chord.
      short = math.hypot(x2 - x1, y2 - y1) < 45
      bend = 0 if short else 0.18
      cx, cy = (x1 + x2) / 2 - (y2 - y1) * bend, (y1 + y2) / 2 + (x2 - x1) * bend
      angle = math.degrees(math.atan2(y2 - cy, x2 - cx))
      if 20 < angle < 160 and not short:
        from_above.add(trip['para']['chave'])
      tip = radius_of.get(trip['para']['chave'], 7) + 2
      trail_id = f'trajeto-{decade}-{number}'
      head = '' if short else (f'<g class="arrowhead" transform="translate({x2:.1f} {y2:.1f}) rotate({angle:.1f})">'
        f'<path class="arrowhead-body" d="M{-tip:.1f} 0l-13 -7.5 4 7.5 -4 7.5z"/></g>')
      trails.append(
        f'<g class="trip" style="--step:{step}"><g transform="translate({x1:.1f} {y1:.1f})"><circle class="trip-origin" r="5"/></g>'
        f'<path class="trail" id="{trail_id}" pathLength="1" d="M{x1:.1f} {y1:.1f}Q{cx:.1f} {cy:.1f} {x2:.1f} {y2:.1f}"/>{head}</g>')
      travelers.append(f'<g class="traveler" data-trail="{trail_id}" data-step="{step}" transform="translate({x2:.1f} {y2:.1f})">'
        f'<g class="traveler-body">{avatar(pid, name, drawn, named=True)}</g></g>')
      who = f'<a href="{html(person_href(pid))}">{html(name)}</a>' if person_href else html(name)
      before, after = trip['evento_de'], trip['evento_para']
      moves.append(
        f'<li class="timeline-move"><svg class="move-avatar" viewBox="-16 -16 32 32" width="40" height="40" aria-hidden="true">{avatar(pid, name, drawn)}</svg>'
        f'<span class="move-who">{who}</span>'
        f'<span class="move-route">{html(place_name(trip["de"]))}'
        '<svg class="move-arrow" width="22" height="14" viewBox="0 0 22 14" aria-hidden="true"><path d="M1 7h17M13 2l6 5-6 5"/></svg>'
        f'{html(place_name(trip["para"]))}</span>'
        f'<small>{html(event_kind(before))}, {html(display_date(before["data"]))} → {html(event_kind(after))}, {html(display_date(after["data"]))}</small></li>')
    taken = []  # Portrait groups already placed, in map units, so neighbouring places do not stack faces.
    for key, entry in sorted(places.items(), key=lambda item: (-len(item[1]['eventos']), -len(item[1]['pessoas']))):
      place, count = entry['lugar'], len(entry['eventos'])
      x, y = project(place['lon'], place['lat'])
      radius = radius_of[key]
      exact = place['precisao'] == 'municipio'
      label = (place['nome'] if exact else place_name(place)) + (f' ({count})' if count > 1 else '')
      here = presence.get(decade, {})
      people = sorted(entry['pessoas'], key=lambda pid: here.get(pid, (None, 'registro'))[1] in ('presumida', 'saindo'))
      shown, rest = people[:SHOWN], len(people) - SHOWN
      spacing = SPACING
      left = -(len(shown) - 1 + (rest > 0)) * spacing / 2
      side, dx = cluster_side(x, y, radius, len(shown) + (rest > 0), taken, prefer_below=key in from_above) if shown else ('above', 0.0)
      top = (radius + AVATAR + 6) if side == 'below' else -(radius + AVATAR + 30)
      left += dx
      used.update(shown)
      faces = ''
      for i, pid in enumerate(shown):
        state = here.get(pid, (None, 'registro'))[1]
        extra = ' is-arriving' if (pid, key) in arriving else ''
        extra += {'nascimento': ' is-born', 'obito': ' is-dying', 'presumida': ' is-presumed', 'saindo': ' is-leaving'}.get(state, '')
        faces += avatar(pid, name_of.get(pid, pid), drawn, left + i * spacing, top, extra, named=True, cross=state == 'obito')
      if rest > 0:
        faces += (f'<g class="avatar-more" transform="translate({left + len(shown) * spacing:.1f} {top:.1f})">'
          f'<circle r="{AVATAR - 2}"/><text y="4.5">+{rest}</text></g>')
      # A group moved sideways keeps a thin line back to its place.
      leader = (f'<path class="avatar-leader" d="M0 {(radius if side == "below" else -radius):.1f}L{dx:.1f} {top + (-AVATAR if side == "below" else AVATAR + 26):.1f}"/>'
        if shown and dx else '')
      quiet = '' if entry['eventos'] else ' is-quiet'
      markers.append(
        f'<g class="marker{"" if exact else " is-approximate"}{quiet}" transform="translate({x:.1f} {y:.1f})">'
        f'<g class="marker-body"><circle r="{radius:.1f}"/><text class="marker-label" x="{radius + 5:.1f}" y="4">{html(label)}</text>'
        f'<g class="avatars">{leader}{faces}</g></g></g>')
    # The play button waits for the decade's moves and deaths before going on.
    endings = any(state in ('obito', 'saindo') for _place, state in presence.get(decade, {}).values())
    hold = max(3200, (max(steps.values(), default=-1) + 1) * 1600 + (2600 if endings else 0) + 1400)
    layers.append(f'<g class="decade-layer" data-decade="{index}" data-hold="{hold}">{"".join(trails + markers + travelers)}</g>')
    label = f'{decade}–{decade + 9}'
    summary = f'{len(own)} {"evento" if len(own) == 1 else "eventos"} em {len(places)} {"lugar" if len(places) == 1 else "lugares"} no mapa' if own else 'Nenhum evento datado nesta década.'
    ticks.append(f'<li><button type="button" data-decade-button="{index}" aria-controls="decada-{decade}"'
      f' style="--weight:{min(len(own), 6)}"><span>{decade}</span></button></li>')
    rows = ''.join(event_row(e, person_href, source_href) for e in own)
    move_list = ''
    if moves:
      move_list = (f'<section class="timeline-moves" aria-labelledby="decada-{decade}-mudancas"><h3 id="decada-{decade}-mudancas">Mudanças de lugar entre registros</h3>'
        f'<ul>{"".join(moves)}</ul></section>')
    panels.append(
      f'<section class="timeline-decade" id="decada-{decade}" data-decade-panel="{index}" data-label="{html(label)}"'
      f' data-summary="{html(summary)}" aria-labelledby="decada-{decade}-titulo">'
      f'<h2 id="decada-{decade}-titulo">Década de {decade}</h2><p class="timeline-decade-summary">{html(summary)}</p>'
      + move_list + (f'<ol class="timeline-events">{rows}</ol>' if rows else '') + '</section>')

  # Undated events with a place are listed; those with neither date nor place are only counted.
  outside = [e for e in events if e['inicio_decada'] is None and e['local']]
  blank = sum(1 for e in events if e['inicio_decada'] is None and not e['local'])
  unplaced = sum(1 for e in events if not any('chave' in p for p in e['lugares']))
  description = (f'Mapa com {len(positioned)} lugares em {len(decades)} décadas, de {decades[0]} a {decades[-1] + 9}.' if decades
    else 'Nenhum evento tem década delimitada para o mapa.')
  svg = (
    f'<svg class="timeline-svg" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-labelledby="timeline-map-title timeline-map-desc">'
    f'<title id="timeline-map-title">{html(title)}</title><desc id="timeline-map-desc">{html(description)}</desc>'
    f'<defs><clipPath id="avatar-clip"><circle r="{AVATAR - 2}"/></clipPath>{"".join(symbol(pid, drawn[pid]) for pid in sorted(used) if pid in drawn) if symbols else ""}</defs>'
    f'<rect class="sea" width="{WIDTH}" height="{HEIGHT}"/><g class="land">{land}</g><g class="states">{borders}</g>'
    f'<g class="map-labels" aria-hidden="true">{"".join(labels)}</g><g class="layers" aria-hidden="true">{"".join(layers)}</g></svg>')
  legend = (
    '<ul class="timeline-legend">'
    '<li><svg width="18" height="18" aria-hidden="true"><circle class="key-exact" cx="9" cy="9" r="6"/></svg>Sede do município citado</li>'
    '<li><svg width="18" height="18" aria-hidden="true"><circle class="key-approximate" cx="9" cy="9" r="6"/></svg>Estado ou país, sem posição exata</li>'
    '<li><svg width="18" height="18" aria-hidden="true"><circle class="key-past" cx="9" cy="9" r="3.5"/></svg>Décadas anteriores</li>'
    '<li><svg width="30" height="18" aria-hidden="true"><path class="key-trail" d="M2 14Q12 2 22 9"/><path class="key-arrow" d="M28 13l-8 -1.5 2.5 -2.5 -0.5 -3.5z"/></svg>Do registro anterior ao seguinte da mesma pessoa</li>'
    '<li><svg width="18" height="18" aria-hidden="true"><circle class="key-avatar" cx="9" cy="9" r="7.5"/></svg>Retrato da carta da pessoa</li>'
    '<li><svg width="18" height="18" aria-hidden="true"><circle class="key-avatar is-presumed" cx="9" cy="9" r="7.5"/></svg>Sem registro na década, no último lugar registrado</li>'
    '<li><svg width="18" height="18" aria-hidden="true"><text class="key-cross" x="9" y="14">†</text></svg>Óbito registrado</li></ul>')
  controls = (
    '<div class="timeline-controls" data-timeline-controls hidden>'
    '<div class="timeline-buttons">'
    '<button type="button" class="timeline-play" data-play aria-pressed="false">'
    '<svg class="icon-play" width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 4.5v15l12-7.5z"/></svg>'
    '<svg class="icon-pause" width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path d="M6.5 4.5h4v15h-4zM13.5 4.5h4v15h-4z"/></svg>'
    '<span data-play-label>Reproduzir</span></button>'
    '<button type="button" data-step="-1"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="m15 5-7 7 7 7"/></svg><span>Década anterior</span></button>'
    '<button type="button" data-step="1"><span>Próxima década</span><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="m9 5 7 7-7 7"/></svg></button>'
    '</div><p class="timeline-status" role="status" data-status></p>'
    f'<ol class="timeline-ruler" aria-label="Décadas">{"".join(ticks)}</ol></div>')
  outside_html = ''
  if outside or blank:
    outside_html = (
      '<details class="timeline-outside"><summary><h2>Eventos sem década delimitada'
      f' <span>({len(outside)})</span></h2></summary>'
      '<p>Datas ausentes ou que atravessam décadas ficam fora da animação. A data preservada aparece como foi registrada.'
      + (f' Outros {blank} {"evento" if blank == 1 else "eventos"} sem data nem local não aparecem nesta página.' if blank else '') + '</p>'
      + (f'<ol class="timeline-events">{"".join(event_row(e, person_href, source_href) for e in outside)}</ol>' if outside else '') + '</details>')
  fragment = (
    '<div class="timeline" data-timeline>'
    f'{controls}<figure class="timeline-map">{svg}<figcaption>{legend}</figcaption></figure>'
    f'<div class="timeline-decades">{"".join(panels)}</div>{outside_html}'
    f'<p class="timeline-method">{html(METHOD)}</p>'
    '<p class="timeline-attribution">Bases: municípios e estados do IBGE; países do Natural Earth.</p></div>')
  summary = {'decadas': len(decades), 'lugares_no_mapa': len(positioned), 'eventos_datados': sum(e['inicio_decada'] is not None for e in events),
    'sem_decada': len(outside), 'sem_data_nem_local': blank, 'sem_posicao': unplaced, 'primeira_decada': decades[0] if decades else None,
    'ultima_decada': decades[-1] if decades else None}
  cited = sorted({s for e in events for s in e['fontes']})
  return fragment, summary, cited


def event_kind(event):
  if event.get('rotulo'):
    return event['rotulo']
  return EVENT_LABELS.get(event['tipo'], event['tipo'].replace('_', ' ').capitalize())


def event_row(event, person_href, source_href):
  kind = event_kind(event)
  people = ', '.join(
    f'<a href="{html(person_href(pid))}">{html(name)}</a>' if person_href else html(name)
    for pid, name in zip(event['pessoas'], event['nomes']))
  notes = ''.join(f'<small>{html(p.get("nota") or "Sem posição no mapa: " + p["motivo"])}</small>' for p in event['lugares'])
  place = (f'{html(event["local"])}{notes}' if event['local'] else '<small>Local não informado.</small>')
  state = event['estado'] if event['estado'] in EVIDENCE else 'nao_avaliada'
  sources = ' '.join(
    f'<a href="{html(source_href(sid))}">Fonte {html(sid)}</a>' if source_href else f'Fonte {html(sid)}'
    for sid in event['fontes'])
  return (
    f'<li class="timeline-event"><span class="timeline-date">{html(display_date(event["data"]))}</span>'
    f'<span class="timeline-what"><strong>{html(kind)}</strong> {people}</span>'
    f'<span class="timeline-place">{place}</span>'
    f'<span class="badge {state}">{EVIDENCE[state]}</span>'
    + (f'<span class="source-links">{sources}</span>' if sources else '') + '</li>')


def load(root):
  data = g.read_tree(root)
  g.validate(data, root)
  metadata = g.load(root / 'data/arvore.json')
  return data, metadata


def main(argv=None):
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument('--arvore', type=Path, required=True)
  parser.add_argument('--stdout', action='store_true', help='Imprime o fragmento HTML e o resumo em JSON, para o site local')
  args = parser.parse_args(argv)
  try:
    root = args.arvore.resolve()
    data, metadata = load(root)
    slug = metadata['id']
    everyone = {p['id'] for p in data['pessoas']}
    model = build(data, everyone)
    fragment, summary, _ = render(model, f'Lugares da família {metadata.get("titulo", slug)} por década',
      person_href=lambda pid: f'/trees/{slug}/people/{pid}/', source_href=lambda sid: f'/trees/{slug}/sources/{sid}/',
      portraits=portraits(data, everyone) if args.stdout else None)
    if args.stdout:
      print(json.dumps({'versao': VERSION, 'arvore': slug, 'resumo': summary, 'html': fragment}, ensure_ascii=False))
    else:
      print(f'{summary["decadas"]} décadas, {summary["lugares_no_mapa"]} lugares no mapa, {summary["eventos_datados"]} eventos datados; '
        f'{summary["sem_decada"]} sem década delimitada e {summary["sem_posicao"]} sem posição.')
    return 0
  except (ValueError, KeyError, OSError) as exc:
    print(f'Erro: {exc}', file=sys.stderr)
    return 1


if __name__ == '__main__':
  sys.exit(main())
