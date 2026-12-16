#!/usr/bin/env python3
"""Linha do tempo da família por década, com mapa offline; não altera a genealogia."""
import argparse
from functools import lru_cache
from html import escape
import json
import math
from pathlib import Path
import re
import sys
import unicodedata

import genealogia as g
import investigacao as inv
import relatorios

VERSION = 1
GEODATA = Path(__file__).resolve().parents[1] / 'geodata'
WIDTH, HEIGHT = 1000, 560
EVIDENCE = {'documentado': 'Documentado', 'relato': 'Relato', 'hipotese': 'Hipótese', 'nao_avaliada': 'Não avaliado'}
EVENT_LABELS = {
  'nascimento': 'Nascimento', 'batismo': 'Batismo', 'obito': 'Óbito', 'sepultamento': 'Sepultamento',
  'casamento': 'Casamento', 'casamento_registrado': 'Casamento registrado', 'registro_nascimento': 'Registro de nascimento',
  'registro_obito': 'Registro de óbito', 'trajetoria_relatada': 'Trajetória relatada', 'residencia_habitual': 'Residência habitual',
  'propriedade_rural': 'Propriedade rural', 'heranca': 'Herança',
}
METHOD = (
  'Cada ponto fica na sede atual do município citado imediatamente antes da UF, conforme o IBGE. '
  'Distritos, fazendas e bairros permanecem no texto do local. Quando o texto não nomeia um município atual daquela UF, '
  'o lugar aparece no estado ou no país, com contorno tracejado, sem atribuir um município pela grafia. '
  'Linhas ligam eventos seguintes da mesma pessoa em lugares diferentes; não comprovam deslocamento nem residência.'
)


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
      return {'chave': f'm:{code}', 'nome': name, 'precisao': 'municipio', 'lat': lat, 'lon': lon, 'ibge': code,
        'nota': f'Sede atual do município de {name} ({uf}), IBGE {code}.'}
    reason = 'Mais de um município citado' if '/' in written else f'“{written}” não é o nome de um município atual de {state["uf"]}'
    return {'chave': 'e:' + state['uf'], 'nome': state['nome'], 'precisao': 'estado', 'lat': state['lat'], 'lon': state['lon'],
      'nota': f'Estado: {state["nome"]}. {reason}; a localidade não tem posição exata.'}
  return {'chave': 'e:' + state['uf'], 'nome': state['nome'], 'precisao': 'estado', 'lat': state['lat'], 'lon': state['lon'],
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
  decades = []
  if dated:
    first, last = min(e['inicio_decada'] for e in dated), max(e['inicio_decada'] for e in dated)
    decades = list(range(first, last + 10, 10))
  # Paths join consecutive positioned events of the same person, drawn in the later event's decade.
  paths = []
  for pid in sorted(selected):
    own = [e for e in dated if pid in e['pessoas'] and any('chave' in p for p in e['lugares'])]
    stops = [(e, p) for e in own for p in e['lugares'] if 'chave' in p]
    for (_before, a), (after, b) in zip(stops, stops[1:]):
      if a['chave'] != b['chave']:
        paths.append({'pessoa': pid, 'decada': after['inicio_decada'], 'de': a, 'para': b})
  return {'eventos': events, 'decadas': decades, 'trajetos': paths}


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


def render(model, title, person_href=None, source_href=None):
  """Render the shared timeline fragment; the site and the artifact link people and sources differently."""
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

  layers, panels, ticks = [], [], []
  for index, decade in enumerate(decades):
    own = [e for e in events if e['inicio_decada'] == decade]
    places = {}
    for event in own:
      for place in event['lugares']:
        if 'chave' in place:
          places.setdefault(place['chave'], {'lugar': place, 'eventos': set()})['eventos'].add(event['id'])
    shapes = []
    for trip in (t for t in model['trajetos'] if t['decada'] == decade):
      (x1, y1), (x2, y2) = project(trip['de']['lon'], trip['de']['lat']), project(trip['para']['lon'], trip['para']['lat'])
      bend = 0.18
      cx, cy = (x1 + x2) / 2 - (y2 - y1) * bend, (y1 + y2) / 2 + (x2 - x1) * bend
      shapes.append(f'<path class="trail" pathLength="1" d="M{x1:.1f} {y1:.1f}Q{cx:.1f} {cy:.1f} {x2:.1f} {y2:.1f}"/>')
    for _key, entry in sorted(places.items(), key=lambda item: -len(item[1]['eventos'])):
      place, count = entry['lugar'], len(entry['eventos'])
      x, y = project(place['lon'], place['lat'])
      radius = 7 + 3.2 * math.sqrt(count - 1)
      exact = place['precisao'] == 'municipio'
      label = place['nome'] + (f' ({count})' if count > 1 else '')
      shapes.append(
        f'<g class="marker{"" if exact else " is-approximate"}" transform="translate({x:.1f} {y:.1f})">'
        f'<g class="marker-body"><circle r="{radius:.1f}"/><text class="marker-label" x="{radius + 5:.1f}" y="4">{html(label)}</text></g></g>')
    layers.append(f'<g class="decade-layer" data-decade="{index}">{"".join(shapes)}</g>')
    label = f'{decade}–{decade + 9}'
    summary = f'{len(own)} {"evento" if len(own) == 1 else "eventos"} em {len(places)} {"lugar" if len(places) == 1 else "lugares"} no mapa' if own else 'Nenhum evento datado nesta década.'
    ticks.append(f'<li><button type="button" data-decade-button="{index}" aria-controls="decada-{decade}"'
      f' style="--weight:{min(len(own), 6)}"><span>{decade}</span></button></li>')
    rows = ''.join(event_row(e, person_href, source_href) for e in own)
    panels.append(
      f'<section class="timeline-decade" id="decada-{decade}" data-decade-panel="{index}" data-label="{html(label)}"'
      f' data-summary="{html(summary)}" aria-labelledby="decada-{decade}-titulo">'
      f'<h2 id="decada-{decade}-titulo">Década de {decade}</h2><p class="timeline-decade-summary">{html(summary)}</p>'
      + (f'<ol class="timeline-events">{rows}</ol>' if rows else '') + '</section>')

  # Undated events with a place are listed; those with neither date nor place are only counted.
  outside = [e for e in events if e['inicio_decada'] is None and e['local']]
  blank = sum(1 for e in events if e['inicio_decada'] is None and not e['local'])
  unplaced = sum(1 for e in events if not any('chave' in p for p in e['lugares']))
  description = (f'Mapa com {len(positioned)} lugares em {len(decades)} décadas, de {decades[0]} a {decades[-1] + 9}.' if decades
    else 'Nenhum evento tem década delimitada para o mapa.')
  svg = (
    f'<svg class="timeline-svg" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-labelledby="timeline-map-title timeline-map-desc">'
    f'<title id="timeline-map-title">{html(title)}</title><desc id="timeline-map-desc">{html(description)}</desc>'
    f'<rect class="sea" width="{WIDTH}" height="{HEIGHT}"/><g class="land">{land}</g><g class="states">{borders}</g>'
    f'<g class="map-labels" aria-hidden="true">{"".join(labels)}</g><g class="layers" aria-hidden="true">{"".join(layers)}</g></svg>')
  legend = (
    '<ul class="timeline-legend">'
    '<li><svg width="18" height="18" aria-hidden="true"><circle class="key-exact" cx="9" cy="9" r="6"/></svg>Sede do município citado</li>'
    '<li><svg width="18" height="18" aria-hidden="true"><circle class="key-approximate" cx="9" cy="9" r="6"/></svg>Estado ou país, sem posição exata</li>'
    '<li><svg width="18" height="18" aria-hidden="true"><circle class="key-past" cx="9" cy="9" r="3.5"/></svg>Décadas anteriores</li>'
    '<li><svg width="26" height="18" aria-hidden="true"><path class="key-trail" d="M2 13Q13 1 24 13"/></svg>Eventos seguintes da mesma pessoa</li></ul>')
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


def event_row(event, person_href, source_href):
  kind = EVENT_LABELS.get(event['tipo'], event['tipo'].replace('_', ' ').capitalize())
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
    model = build(data, {p['id'] for p in data['pessoas']})
    fragment, summary, _ = render(model, f'Lugares da família {metadata.get("titulo", slug)} por década',
      person_href=lambda pid: f'/trees/{slug}/people/{pid}/', source_href=lambda sid: f'/trees/{slug}/sources/{sid}/')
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
