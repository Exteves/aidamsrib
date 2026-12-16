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


def render(data, ids, title):
  all_people = {person['id']: person for person in data['pessoas']}
  unknown = set(ids) - all_people.keys()
  if unknown:
    raise ValueError('Pessoas inexistentes: ' + ', '.join(sorted(unknown)))
  people = {pid: all_people[pid] for pid in dict.fromkeys(ids)}
  if not people:
    raise ValueError('Escolha ao menos uma pessoa para o recorte.')
  names = {pid: fact(person['nome'])['valor'] for pid, person in people.items()}
  cited = set()
  connections = {pid: {'Pais': [], 'Filhos': [], 'Uniões': []} for pid in people}
  for relation in data['relacoes']:
    if relation['tipo'] == 'filiacao':
      parent, child = relation['progenitor'], relation['filho']
      if parent in people and child in people:
        connections[parent]['Filhos'].append((child, relation))
        connections[child]['Pais'].append((parent, relation))
    else:
      members = relation.get('pessoas', [])
      # Uma união só entra no recorte quando todos os participantes estão incluídos.
      if all(pid in people for pid in members):
        for pid in members:
          connections[pid]['Uniões'].extend((other, relation) for other in members if other != pid)

  def person_link(pid, parent=None):
    marker = ''
    if parent is not None:
      evidence = parent.get('estado')
      state = evidence if evidence in EVIDENCE else 'nao_avaliada'
      role = {'pai': 0, 'mae': 1}.get(parent.get('papel'), 2)
      marker = f' data-parent data-evidence="{state}" data-role="{role}"'
    return f'<a href="#{html(pid)}"{marker}>{html(names[pid])}</a>'

  profiles = []
  for pid, person in people.items():
    birth = person.get('nascimento') or {}
    birth_date = display_date(fact(birth.get('data')).get('valor'))
    birth_place = fact(birth.get('local')).get('valor')
    birth_summary = f'Nasc. {birth_date}' if birth_date else birth_place or ''
    facts = item('Nascimento', birth.get('data'), cited, date=True)
    facts += item('Local de nascimento', birth.get('local'), cited)
    for event in person.get('eventos', []):
      label = event['tipo'].replace('_', ' ').capitalize()
      for key, prefix in [('data', label), ('local', f'{label} (local)')]:
        if event.get(key):
          field = {'estado': event.get('estado'), 'fontes': event.get('fontes'), **fact(event[key])}
          facts += item(prefix, field, cited, date=key == 'data')
    groups = []
    for heading, relations in connections[pid].items():
      rows = []
      for other, relation in relations:
        nature = relation.get('natureza')
        role = {'pai': 'Pai', 'mae': 'Mãe'}.get(relation.get('papel')) if heading == 'Pais' else None
        detail = ', '.join(html(field) for field in (role, nature) if field)
        rows.append(
          f'<li>{person_link(other, parent=relation if heading == "Pais" else None)}'
          f'{f"<small>{detail}</small>" if detail else ""}{annotation(relation, cited)}</li>'
        )
      if rows:
        groups.append(f'<section><h4>{heading}</h4><ul>{"".join(rows)}</ul></section>')
    facts_html = f'<ul class="facts">{facts}</ul>' if facts else ''
    groups_html = f'<div class="connections">{"".join(groups)}</div>' if groups else '<p>Sem vínculos neste recorte.</p>'
    profiles.append(
      f'<article class="profile" id="{html(pid)}" data-birth="{html(birth_summary)}"><div class="profile-body">'
      f'<div><h3 tabindex="-1">{html(names[pid])}</h3>{annotation(fact(person["nome"]), cited)}{facts_html}</div>'
      f'{groups_html}</div></article>'
    )

  bibliography = {entry['id']: entry for entry in data['fontes']}
  rows = []
  for sid in sorted(cited):
    entry = bibliography.get(sid)
    if entry is None:
      raise ValueError(f'Fonte referenciada inexistente: {sid}')
    label = entry.get('titulo') or entry.get('tipo') or sid
    rows.append(f'<li id="fonte-{html(sid)}">{html(label)} <small>{html(sid)}</small></li>')
  result = Template(TEMPLATE.read_text(encoding='utf-8')).substitute(
    title=html(title), root_name=html(names[next(iter(people))]),
    people_count=len(people), people_label='pessoa' if len(people) == 1 else 'pessoas',
    source_count=len(rows), source_label='fonte citada' if len(rows) == 1 else 'fontes citadas',
    index=''.join(f'<li>{person_link(pid)}</li>' for pid in sorted(people, key=lambda pid: names[pid].casefold())),
    profiles=''.join(profiles),
    sources=f'<ol class="source-list">{"".join(rows)}</ol>' if rows else '<p>Sem fontes citadas neste recorte.</p>',
    mark=b64encode((SITE / 'public/brand/aidams-rib-symbol-or.svg').read_bytes()).decode('ascii'),
    font=b64encode(TEMPLATE.with_name('source-sans-3.woff2').read_bytes()).decode('ascii'),
    styles=TEMPLATE.with_name('artifact.css').read_text(encoding='utf-8'),
    script=TEMPLATE.with_name('artifact.js').read_text(encoding='utf-8'),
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
    result, people, sources = render(data, ids, args.titulo)
    version = sha256(result.encode('utf-8')).hexdigest()[:16]
    output = root / 'research' / 'exports' / f'artifact-{version}' / 'dist' / 'index.html'
    if args.gravar:
      g.atomic(output, result.encode('utf-8'))
    people_label = 'pessoa' if people == 1 else 'pessoas'
    sources_label = 'fonte' if sources == 1 else 'fontes'
    print(
      f'{"Artefato gravado" if args.gravar else "Simulação"} — '
      f'{people} {people_label}, {sources} {sources_label}.\n{output}'
    )
    return 0
  except (ValueError, KeyError, OSError) as exc:
    print(f'Erro: {exc}', file=sys.stderr)
    return 1


if __name__ == '__main__':
  sys.exit(main())
