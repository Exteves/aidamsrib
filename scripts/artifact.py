"""Gera HTML de uma genealogia e prepara uma mensagem com o link hospedado."""

import argparse
from base64 import b64encode
from collections import deque
from hashlib import sha256
from html import escape
from ipaddress import ip_address
from pathlib import Path
from string import Template
from urllib.parse import quote, urlencode, urlsplit
import re
import sys

import genealogia as g
import timeline_map

SITE = Path(__file__).resolve().parents[1] / 'site'
TEMPLATE = SITE / 'artifact/index.html'
TIMELINE_TEMPLATE = SITE / 'artifact/timeline.html'
EVIDENCE = {
  'documentado': 'Documentado', 'relato': 'Relato',
  'hipotese': 'Hipótese', 'nao_avaliada': 'Não avaliado',
}


def html(value):
  return escape(str(value), quote=True)


def fact(value):
  return value if isinstance(value, dict) else {'valor': value}


def display_date(value):
  if isinstance(value, str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
    return '/'.join(reversed(value.split('-')))
  return value


def source_links(refs, cited):
  links = []
  for ref in refs or []:
    sid = ref if isinstance(ref, str) else ref['id']
    locator = '' if isinstance(ref, str) else ref.get('localizador') or (
      f'página {ref["pagina_pdf"]}' if ref.get('pagina_pdf') else ''
    )
    cited.add(sid)
    text = f'Fonte {sid}' + (f' ({locator})' if locator else '')
    links.append(f'<a href="#fonte-{html(sid)}">{html(text)}</a>')
  return ' '.join(links)


def annotation(record, cited):
  state = EVIDENCE.get(record.get('estado'), 'Não avaliado')
  links = source_links(record.get('fontes'), cited)
  return f'<small class="evidence">{state}' + (f' <span>{links}</span>' if links else '') + '</small>'


def item(label, value, cited, date=False):
  record = fact(value)
  content = record.get('valor')
  if content in (None, ''):
    return ''
  if date:
    content = display_date(content)
  return (
    f'<li><span class="fact-label">{html(label)}</span>'
    f'<span class="fact-value">{html(content)}</span>{annotation(record, cited)}</li>'
  )


COL, ROW = 164, 196  # Pixels between node centres and between generations in the tree.
NODE_W, NODE_H = 148, 136
PAD = 24
UNION_TYPES = {'casamento': 'Casamento', 'casamento_dissolvido': 'Casamento dissolvido', 'uniao_familiar': 'União'}


def year(value):
  match = re.match(r'(\d{4})', str(fact(value).get('valor') or ''))
  return match.group(1) if match else ''


def life_years(person):
  born = year((person.get('nascimento') or {}).get('data'))
  died = next((year(e.get('data')) for e in person.get('eventos', []) if e.get('tipo') == 'obito' and year(e.get('data'))), '')
  if born and died:
    return f'{born}–{died}'
  return f'n. {born}' if born else (f'f. {died}' if died else '')


def initials(name):
  return timeline_map.initials(name)


def pedigree(root, parents_of):
  """One occurrence per path from the root, oldest generation on top; a person met twice (pedigree collapse) repeats."""
  occurrences = []

  def visit(pid, depth, path, child, relation):
    occurrence = {'id': len(occurrences), 'pessoa': pid, 'depth': depth, 'child': child, 'relation': relation, 'parents': []}
    occurrences.append(occurrence)
    for parent, link in parents_of.get(pid, []):
      if parent not in path:
        occurrence['parents'].append(visit(parent, depth + 1, path | {pid}, occurrence['id'], link))
    return occurrence['id']

  visit(root, 0, frozenset(), None, None)

  def place(index, left):
    occurrence = occurrences[index]
    if not occurrence['parents']:
      occurrence['x'] = left + 0.5
      return left + 1
    for parent in occurrence['parents']:
      left = place(parent, left)
    xs = [occurrences[parent]['x'] for parent in occurrence['parents']]
    occurrence['x'] = sum(xs) / len(xs)
    return left

  columns = place(0, 0)
  return occurrences, columns, max(o['depth'] for o in occurrences)


def portrait_svg(pid, name, drawn, radius=30):
  inner = (f'<g clip-path="url(#node-clip)"><use href="#retrato-{html(pid)}" x="{-radius + 3}" y="{-radius + 3}" width="{2 * radius - 6}" height="{2 * radius - 6}"/></g>'
    if pid in drawn else f'<text class="node-initials" y="6">{html(initials(name))}</text>')
  return (f'<svg class="node-portrait" viewBox="{-radius} {-radius} {2 * radius} {2 * radius}" width="{2 * radius}" height="{2 * radius}" aria-hidden="true">'
    f'<circle class="node-ring" r="{radius - 1.5}"/>{inner}</svg>')


def history(people, names, ordered, depth, relations):
  """A factual summary built only from the records in the selection."""
  root = ordered[0]
  births = []
  for pid in ordered:
    birth = people[pid].get('nascimento') or {}
    born = year(birth.get('data'))
    if born:
      births.append((born, pid, fact(birth.get('local')).get('valor')))
  births.sort()
  generations = depth + 1
  lines = [f'Este recorte reúne {len(ordered)} {"pessoa" if len(ordered) == 1 else "pessoas"} em {generations} '
    f'{"geração" if generations == 1 else "gerações"} da ascendência de {names[root]}.']
  if births:
    born, pid, where = births[0]
    lines.append(f'O nascimento mais antigo registrado é o de {names[pid]}, em {born}' + (f', em {where}.' if where else '.'))
  regions = []
  for _, _pid, where in births:
    for place in timeline_map.resolve(where):
      region = place.get('nome') if place.get('precisao') in ('estado', 'pais') else timeline_map.gazetteer()[1].get(timeline_map.fold(place.get('uf', '')), {}).get('nome')
      if region and region not in regions:
        regions.append(region)
  if len(regions) > 1:
    lines.append('Pela ordem dos nascimentos, os registros passam por ' + ', '.join(regions[:-1]) + f' e {regions[-1]}.')
  root_birth = next((b for b in births if b[1] == root), None)
  if root_birth and len(births) > 1:
    lines.append(f'{names[root]} nasceu em {root_birth[0]}' + (f', em {root_birth[2]}.' if root_birth[2] else '.'))
  links = [r for r in relations if r['tipo'] == 'filiacao' and r['progenitor'] in people and r['filho'] in people]
  if links:
    documented = sum(1 for r in links if r.get('estado') == 'documentado')
    lines.append(f'{documented} dos {len(links)} vínculos de filiação são documentados; os demais aparecem na árvore como relato ou hipótese.')
  return [' '.join(lines)]


def history_of(data, ids):
  """The automatic summary for a selection, as the artifact prints it."""
  people = {p['id']: p for p in data['pessoas'] if p['id'] in set(ids)}
  ordered = [pid for pid in dict.fromkeys(ids) if pid in people]
  names = {pid: fact(people[pid]['nome'])['valor'] for pid in ordered}
  parents_of = {}
  for relation in data['relacoes']:
    if relation['tipo'] == 'filiacao' and relation['progenitor'] in people and relation['filho'] in people:
      parents_of.setdefault(relation['filho'], []).append((relation['progenitor'], relation))
  _, _, depth = pedigree(ordered[0], parents_of)
  return history(people, names, ordered, depth, data['relacoes'])


def render(data, ids, title, summary=None):
  """Render the shareable family artifact: cards, the couple-to-child tree, the timeline and the sources."""
  all_people = {person['id']: person for person in data['pessoas']}
  unknown = set(ids) - all_people.keys()
  if unknown:
    raise ValueError('Pessoas inexistentes: ' + ', '.join(sorted(unknown)))
  people = {pid: all_people[pid] for pid in dict.fromkeys(ids)}
  if not people:
    raise ValueError('Escolha ao menos uma pessoa para o recorte.')
  ordered = list(people)
  names = {pid: fact(person['nome'])['valor'] for pid, person in people.items()}
  cited = set()
  connections = {pid: {'Pais': [], 'Filhos': [], 'Uniões': []} for pid in people}
  parents_of = {}
  for relation in data['relacoes']:
    if relation['tipo'] == 'filiacao':
      parent, child = relation['progenitor'], relation['filho']
      if parent in people and child in people:
        connections[parent]['Filhos'].append((child, relation))
        connections[child]['Pais'].append((parent, relation))
        parents_of.setdefault(child, []).append((parent, relation))
    else:
      members = relation.get('pessoas', [])
      # Uma união só entra no recorte quando todos os participantes estão incluídos.
      if all(pid in people for pid in members):
        for pid in members:
          connections[pid]['Uniões'].extend((other, relation) for other in members if other != pid)
  for found in parents_of.values():
    found.sort(key=lambda item: {'pai': 0, 'mae': 1}.get(item[1].get('papel'), 2))
  drawn, cards = timeline_map.illustrations(data, set(people), cards=True)

  def person_link(pid, parent=None):
    marker = ''
    if parent is not None:
      evidence = parent.get('estado')
      state = evidence if evidence in EVIDENCE else 'nao_avaliada'
      role = {'pai': 0, 'mae': 1}.get(parent.get('papel'), 2)
      marker = f' data-parent data-evidence="{state}" data-role="{role}"'
    return f'<a href="#{html(pid)}"{marker}>{html(names[pid])}</a>'

  # The tree: couples side by side, a bar joining them and a line down to the child they had.
  occurrences, columns, depth = pedigree(ordered[0], parents_of)
  width, height = columns * COL + 2 * PAD, depth * ROW + NODE_H + 2 * PAD
  def centre(o):
    return PAD + o['x'] * COL, PAD + (depth - o['depth']) * ROW
  nodes, links = [], []
  for o in occurrences:
    x, top = centre(o)
    pid = o['pessoa']
    kind = ' is-root' if o['id'] == 0 else ''
    child = f' data-child="{o["child"]}"' if o['child'] is not None else ''
    style = f' style="left:{x - NODE_W / 2:.0f}px;top:{top:.0f}px"'
    label = ', '.join(filter(None, [names[pid], life_years(people[pid])]))
    nodes.append(
      f'<button type="button" class="tree-node{kind}" data-person="{html(pid)}" data-occ="{o["id"]}"'
      f'{child}{style} aria-label="{html(label)}">'
      f'{portrait_svg(pid, names[pid], drawn)}<span class="node-name">{html(names[pid])}</span>'
      f'<span class="node-years">{html(life_years(people[pid]))}</span></button>')
    if o['parents']:
      child_top = top
      bar = child_top - (ROW - NODE_H) / 2
      xs = [centre(occurrences[i])[0] for i in o['parents']]
      middle = sum(xs) / len(xs)
      for i in o['parents']:
        parent = occurrences[i]
        px, ptop = centre(parent)
        state = parent['relation'].get('estado') if parent['relation'].get('estado') in EVIDENCE else 'nao_avaliada'
        links.append(f'<path class="link link-parent" data-from="{i}" data-to="{o["id"]}" data-evidence="{state}"'
          f' d="M{px:.0f} {ptop + NODE_H:.0f}V{bar:.0f}H{middle:.0f}"/>')
      links.append(f'<path class="link link-descent" data-to="{o["id"]}" d="M{middle:.0f} {bar:.0f}V{child_top:.0f}"/>')
  placed = {o['pessoa'] for o in occurrences}
  others = [pid for pid in ordered if pid not in placed]
  sprite = ''.join(timeline_map.symbol(pid, drawn[pid]) for pid in ordered if pid in drawn)
  tree = (
    f'<div class="tree-canvas" style="width:{width:.0f}px;height:{height:.0f}px">'
    f'<svg class="tree-links" width="{width:.0f}" height="{height:.0f}" aria-hidden="true">{"".join(links)}</svg>{"".join(nodes)}</div>')
  if others:
    tree += ('<div class="tree-others"><h3>Também neste recorte</h3><div class="tree-others-list">'
      + ''.join(f'<button type="button" class="tree-node is-loose" data-person="{html(pid)}">{portrait_svg(pid, names[pid], drawn)}'
        f'<span class="node-name">{html(names[pid])}</span><span class="node-years">{html(life_years(people[pid]))}</span></button>' for pid in others)
      + '</div></div>')

  profiles = []
  for pid, person in people.items():
    birth = person.get('nascimento') or {}
    facts = item('Nascimento', birth.get('data'), cited, date=True)
    facts += item('Local de nascimento', birth.get('local'), cited)
    for event in person.get('eventos', []):
      label = event['tipo'].replace('_', ' ').capitalize()
      for key, prefix in [('data', label), ('local', f'{label} (local)')]:
        if event.get(key):
          field = {'estado': event.get('estado'), 'fontes': event.get('fontes'), **fact(event[key])}
          facts += item(prefix, field, cited, date=key == 'data')
    # Who this person had each child with, drawn as the tree draws it: the couple on top, the child below.
    def unit_person(other, kind=''):
      return (f'<a class="unit-person{kind}" href="#{html(other)}">{portrait_svg(other, names[other], drawn)}'
        f'<span>{html(names[other])}</span></a>')

    def unit(top, bottom, caption):
      couple = '<span class="unit-join" aria-hidden="true"></span>'.join(top)
      return (f'<figure class="unit"><div class="unit-couple{" is-pair" if len(top) > 1 else ""}">{couple}</div>'
        f'<span class="unit-drop" aria-hidden="true"></span>{bottom}<figcaption>{caption}</figcaption></figure>')

    unions = {other: relation for other, relation in connections[pid]['Uniões']}
    units = []
    for child, relation in connections[pid]['Filhos']:
      role = {'pai': 'Pai', 'mae': 'Mãe'}.get(relation.get('papel'), 'Progenitor')
      partners = [other for other, _link in connections[child]['Pais'] if other != pid]
      caption = f'{role} de {person_link(child)}' + (' com ' + ' e '.join(person_link(o) for o in partners) if partners else '') + '.'
      for other in partners:
        if other in unions:
          kind = UNION_TYPES.get(unions[other].get('tipo'), 'União')
          caption += f'<span class="unit-union">{html(kind)} com {html(names[other])}: {annotation(unions[other], cited)}</span>'
        else:
          caption += f'<span class="unit-union">Sem registro de união com {html(names[other])} neste recorte.</span>'
      units.append(unit([unit_person(pid, ' is-self'), *(unit_person(o) for o in partners)], unit_person(child, ' is-child'), caption))
    if not units and connections[pid]['Pais']:
      parents = [other for other, _link in connections[pid]['Pais']]
      units.append(unit([unit_person(o) for o in parents], unit_person(pid, ' is-self'),
        'Filho ou filha de ' + ' e '.join(person_link(o) for o in parents) + '.'))
    groups = []
    for heading, relations in connections[pid].items():
      rows = []
      for other, relation in relations:
        nature = UNION_TYPES.get(relation.get('tipo')) if heading == 'Uniões' else relation.get('natureza')
        role = {'pai': 'Pai', 'mae': 'Mãe'}.get(relation.get('papel')) if heading == 'Pais' else None
        detail = ', '.join(html(field) for field in (role, nature) if field)
        rows.append(
          f'<li>{person_link(other, parent=relation if heading == "Pais" else None)}'
          f'{f"<small>{detail}</small>" if detail else ""}{annotation(relation, cited)}</li>'
        )
      if rows:
        groups.append(f'<section><h4>{heading}</h4><ul>{"".join(rows)}</ul></section>')
    card = (f'<figure class="person-card">{cards[pid]}<figcaption>A figura da carta é uma interpretação gráfica de época.</figcaption></figure>'
      if pid in cards else '')
    facts_html = f'<ul class="facts">{facts}</ul>' if facts else ''
    groups_html = f'<div class="connections">{"".join(groups)}</div>' if groups else '<p>Sem vínculos neste recorte.</p>'
    profiles.append(
      f'<article class="profile" id="{html(pid)}" aria-labelledby="nome-{html(pid)}">{card}<div class="profile-text">'
      f'<h3 id="nome-{html(pid)}" tabindex="-1">{html(names[pid])}</h3>'
      f'<p class="profile-years">{html(life_years(person))}</p>{annotation(fact(person["nome"]), cited)}'
      f'{"".join(units)}{facts_html}{groups_html}</div></article>'
    )

  model = timeline_map.build(data, set(people))
  timeline, timeline_summary, timeline_cited = timeline_map.render(
    model, f'Lugares de {title} por década', person_href=lambda pid: f'#{pid}', source_href=lambda sid: f'#fonte-{sid}',
    portraits=drawn, symbols=False)
  cited.update(timeline_cited)

  bibliography = {entry['id']: entry for entry in data['fontes']}
  rows = []
  for sid in sorted(cited):
    entry = bibliography.get(sid)
    if entry is None:
      raise ValueError(f'Fonte referenciada inexistente: {sid}')
    label = entry.get('titulo') or entry.get('tipo') or sid
    rows.append(f'<li id="fonte-{html(sid)}">{html(label)} <small>{html(sid)}</small></li>')
  paragraphs = summary or history(people, names, ordered, depth, data['relacoes'])
  first, last = timeline_summary['primeira_decada'], timeline_summary['ultima_decada']
  result = Template(TEMPLATE.read_text(encoding='utf-8')).substitute(
    title=html(title), root_name=html(names[ordered[0]]),
    history=''.join(f'<p>{html(text)}</p>' for text in paragraphs),
    people_count=len(people), people_label='pessoa' if len(people) == 1 else 'pessoas',
    generations=depth + 1, generations_label='geração' if depth == 0 else 'gerações',
    source_count=len(rows), source_label='fonte citada' if len(rows) == 1 else 'fontes citadas',
    span='' if first is None else f'De {first} a {last + 9}, década por década.',
    sprite=sprite, tree=tree, timeline=timeline,
    index=''.join(f'<li>{person_link(pid)}</li>' for pid in sorted(people, key=lambda pid: names[pid].casefold())),
    profiles=''.join(profiles),
    sources=f'<ol class="source-list">{"".join(rows)}</ol>' if rows else '<p>Sem fontes citadas neste recorte.</p>',
    mark=b64encode((SITE / 'public/brand/aidams-rib-symbol-or.svg').read_bytes()).decode('ascii'),
    font=b64encode(TEMPLATE.with_name('source-sans-3.woff2').read_bytes()).decode('ascii'),
    tokens=(SITE / 'src/styles/tokens.css').read_text(encoding='utf-8'),
    styles=TEMPLATE.with_name('artifact.css').read_text(encoding='utf-8') + (SITE / 'timeline/timeline.css').read_text(encoding='utf-8')
      + TEMPLATE.with_name('family.css').read_text(encoding='utf-8'),
    script=(SITE / 'timeline/timeline.js').read_text(encoding='utf-8') + TEMPLATE.with_name('artifact.js').read_text(encoding='utf-8'),
    font_license=(SITE / 'public/fonts/source-sans-3-OFL.txt').read_text(encoding='utf-8'),
  )
  return result, len(people), len(rows)


def render_timeline(data, ids, title):
  """Export the family timeline with the same generator as the site page."""
  people = {person['id'] for person in data['pessoas']}
  unknown = set(ids) - people
  if unknown:
    raise ValueError('Pessoas inexistentes: ' + ', '.join(sorted(unknown)))
  if not ids:
    raise ValueError('Escolha ao menos uma pessoa para o recorte.')
  model = timeline_map.build(data, set(ids))
  fragment, summary, cited = timeline_map.render(model, title, source_href=lambda sid: f'#fonte-{sid}',
    portraits=timeline_map.portraits(data, set(ids)))
  bibliography = {entry['id']: entry for entry in data['fontes']}
  rows = []
  for sid in cited:
    entry = bibliography.get(sid)
    if entry is None:
      raise ValueError(f'Fonte referenciada inexistente: {sid}')
    label = entry.get('titulo') or entry.get('tipo') or sid
    rows.append(f'<li id="fonte-{html(sid)}">{html(label)} <small>{html(sid)}</small></li>')
  first, last = summary['primeira_decada'], summary['ultima_decada']
  span = 'Nenhum evento tem década delimitada.' if first is None else f'De {first} a {last + 9}, década por década.'
  result = Template(TIMELINE_TEMPLATE.read_text(encoding='utf-8')).substitute(
    title=html(title), span=html(span), decades=summary['decadas'], places=summary['lugares_no_mapa'],
    events=summary['eventos_datados'], timeline=fragment,
    sources=f'<ol>{"".join(rows)}</ol>' if rows else '<p>Sem fontes citadas neste recorte.</p>',
    mark=b64encode((SITE / 'public/brand/aidams-rib-symbol-or.svg').read_bytes()).decode('ascii'),
    font=b64encode(TEMPLATE.with_name('source-sans-3.woff2').read_bytes()).decode('ascii'),
    tokens=(SITE / 'src/styles/tokens.css').read_text(encoding='utf-8'),
    styles=TEMPLATE.with_name('artifact.css').read_text(encoding='utf-8') + (SITE / 'timeline/timeline.css').read_text(encoding='utf-8'),
    script=(SITE / 'timeline/timeline.js').read_text(encoding='utf-8'),
    font_license=(SITE / 'public/fonts/source-sans-3-OFL.txt').read_text(encoding='utf-8'),
  )
  return result, summary, len(rows)


def whatsapp(url, phone=None):
  link = urlsplit(url)
  if link.scheme != 'https' or not link.hostname or link.username or link.password or re.search(r'[\s\\]', url):
    raise ValueError('Informe um link HTTPS do artefato hospedado.')
  hostname = link.hostname.rstrip('.')
  try:
    ip_address(hostname)
  except ValueError:
    if '.' not in hostname or hostname.endswith(('.localhost', '.local')):
      raise ValueError('A prévia local não pode ser aberta pelo destinatário.') from None
  else:
    raise ValueError('Informe o domínio de hospedagem do artefato.')
  number = ''
  if phone:
    if not re.fullmatch(r'\+?[1-9]\d{6,14}', phone, flags=re.ASCII):
      raise ValueError('Informe o telefone com país e DDD, em dígitos e com + opcional.')
    number = phone.lstrip('+')
  message = f'Compartilho a árvore genealógica interativa com perfis e referências às fontes.\n{url}'
  return message, f'https://wa.me/{number}?' + urlencode({'text': message}, quote_via=quote)


def branch_ids(data, root_id, generations=None):
  """Select registered ancestors, retaining alternative filiation paths."""
  if not any(person['id'] == root_id for person in data['pessoas']):
    raise ValueError(f'Pessoa inexistente para o ramo: {root_id}')
  if generations is not None and generations < 1:
    raise ValueError('--geracoes deve ser um inteiro positivo que inclui a pessoa inicial.')

  parents = {}
  for relation in data['relacoes']:
    if relation['tipo'] == 'filiacao':
      parents.setdefault(relation['filho'], []).append(relation['progenitor'])

  selected = {root_id: 1}
  pending = deque([root_id])
  while pending:
    child = pending.popleft()
    generation = selected[child]
    if generation == generations:
      continue
    for parent in parents.get(child, ()):
      if parent not in selected:
        selected[parent] = generation + 1
        pending.append(parent)
  return list(selected)


def main(argv=None):
  parser = argparse.ArgumentParser(description=__doc__)
  commands = parser.add_subparsers(dest='command', required=True)
  for name, help_text, default_title in (
    ('gerar', 'Simula ou grava o HTML privado da árvore', 'Árvore genealógica'),
    ('linha-do-tempo', 'Simula ou grava o HTML privado da linha do tempo com mapa', 'Linha do tempo da família'),
  ):
    generate = commands.add_parser(name, help=help_text)
    generate.add_argument('--arvore', type=Path, required=True)
    scope = generate.add_mutually_exclusive_group(required=True)
    scope.add_argument('--pessoa', action='append', help='ID de uma pessoa do recorte. Pode repetir.')
    scope.add_argument('--ramo', help='ID da pessoa inicial de um ramo ascendente.')
    scope.add_argument('--toda-arvore', action='store_true')
    generate.add_argument('--geracoes', type=int, help='Limite de gerações do ramo, incluindo a pessoa inicial. O padrão é todas.')
    generate.add_argument('--titulo', default=default_title)
    generate.add_argument('--gravar', action='store_true')
    if name == 'gerar':
      generate.add_argument('--resumo', type=Path,
        help='Texto do resumo da história do recorte, em parágrafos separados por linha em branco. Sem ele, o resumo é montado só com os registros.')
  share = commands.add_parser('whatsapp', help='Prepara o texto e o link para abrir a conversa')
  share.add_argument('--url', required=True)
  share.add_argument('--telefone')
  args = parser.parse_args(argv)
  try:
    if args.command == 'whatsapp':
      message, chat = whatsapp(args.url, args.telefone)
      print(f'{message}\n\nAbrir conversa: {chat}')
      return 0
    if args.geracoes is not None and args.ramo is None:
      raise ValueError('--geracoes só pode ser usado com --ramo.')
    root = args.arvore.resolve()
    data = g.read_tree(root)
    g.validate(data, root)
    ids = args.pessoa
    if args.toda_arvore:
      root_id = data['arvore']['raiz']
      ids = [root_id, *(p['id'] for p in data['pessoas'] if p['id'] != root_id)]
    elif args.ramo is not None:
      ids = branch_ids(data, args.ramo, args.geracoes)
    if args.command == 'linha-do-tempo':
      result, summary, sources = render_timeline(data, ids, args.titulo)
      version = sha256(result.encode('utf-8')).hexdigest()[:16]
      output = root / 'research' / 'exports' / f'timeline-{version}' / 'dist' / 'index.html'
      if args.gravar:
        g.atomic(output, result.encode('utf-8'))
      sources_label = 'fonte' if sources == 1 else 'fontes'
      print(
        f'{"Linha do tempo gravada" if args.gravar else "Simulação"}: {len(ids)} {"pessoa" if len(ids) == 1 else "pessoas"}, '
        f'{summary["decadas"]} décadas, {summary["lugares_no_mapa"]} lugares no mapa, {summary["eventos_datados"]} eventos datados, '
        f'{sources} {sources_label}. {summary["sem_decada"]} eventos com local e sem década delimitada.\n{output}'
      )
      return 0
    summary = None
    if args.resumo is not None:
      summary = [' '.join(block.split()) for block in re.split(r'\n\s*\n', args.resumo.read_text(encoding='utf-8')) if block.strip()]
      if not summary:
        raise ValueError('O arquivo do resumo está vazio.')
    result, people, sources = render(data, ids, args.titulo, summary)
    version = sha256(result.encode('utf-8')).hexdigest()[:16]
    output = root / 'research' / 'exports' / f'artifact-{version}' / 'dist' / 'index.html'
    if args.gravar:
      g.atomic(output, result.encode('utf-8'))
    people_label = 'pessoa' if people == 1 else 'pessoas'
    sources_label = 'fonte' if sources == 1 else 'fontes'
    shown = summary or history_of(data, ids)
    print(
      f'{"Artefato gravado" if args.gravar else "Simulação"} — '
      f'{people} {people_label}, {sources} {sources_label}.\n'
      f'Resumo{" (do arquivo)" if summary else " (montado com os registros)"}:\n' + '\n\n'.join(shown) + f'\n{output}'
    )
    return 0
  except (ValueError, KeyError, OSError) as exc:
    print(f'Erro: {exc}', file=sys.stderr)
    return 1


if __name__ == '__main__':
  sys.exit(main())
