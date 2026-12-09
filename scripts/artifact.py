"""Gera HTML de uma genealogia e prepara uma mensagem com o link hospedado."""

import argparse
from hashlib import sha256
from html import escape
from ipaddress import ip_address
from pathlib import Path
from string import Template
from urllib.parse import quote, urlencode, urlsplit
import re
import sys

import genealogia as g

TEMPLATE = Path(__file__).resolve().parents[1] / 'site/artifact/index.html'
EVIDENCE = {
  'documentado': 'Documentado', 'relato': 'Relato',
  'hipotese': 'Hipótese', 'nao_avaliada': 'Não avaliado',
}


def html(value):
  return escape(str(value), quote=True)


def fact(value):
  return value if isinstance(value, dict) else {'valor': value}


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
  return ' · '.join(links)


def annotation(record, cited):
  state = EVIDENCE.get(record.get('estado'), 'Não avaliado')
  links = source_links(record.get('fontes'), cited)
  return f'<small>{state}' + (f' · {links}' if links else '') + '</small>'


def item(label, value, cited):
  record = fact(value)
  if record.get('valor') in (None, ''):
    return ''
  return f'<li>{html(label)}: {html(record["valor"])}{annotation(record, cited)}</li>'


def render(data, ids, title):
  all_people = {person['id']: person for person in data['pessoas']}
  unknown = set(ids) - all_people.keys()
  if unknown:
    raise ValueError('Pessoas inexistentes: ' + ', '.join(sorted(unknown)))
  people = {pid: all_people[pid] for pid in dict.fromkeys(ids)}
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

  def person_link(pid, parent=False):
    marker = ' data-parent' if parent else ''
    return f'<a href="#{html(pid)}"{marker}>{html(names[pid])}</a>'

  profiles = []
  for pid, person in people.items():
    birth = person.get('nascimento') or {}
    facts = item('Nascimento', birth.get('data'), cited) + item('Local de nascimento', birth.get('local'), cited)
    for event in person.get('eventos', []):
      label = event['tipo'].replace('_', ' ').capitalize()
      for key, prefix in [('data', label), ('local', f'{label} (local)')]:
        if event.get(key):
          field = {'estado': event.get('estado'), 'fontes': event.get('fontes'), **fact(event[key])}
          facts += item(prefix, field, cited)
    groups = []
    for heading, relations in connections[pid].items():
      rows = []
      for other, relation in relations:
        nature = relation.get('natureza')
        role = {'pai': 'Pai', 'mae': 'Mãe'}.get(relation.get('papel')) if heading == 'Pais' else None
        detail = ' · '.join(html(field) for field in (role, nature) if field)
        rows.append(f'<li>{person_link(other, parent=heading == "Pais")}{f"<small>{detail}</small>" if detail else ""}{annotation(relation, cited)}</li>')
      if rows:
        groups.append(f'<section><h3>{heading}</h3><ul>{"".join(rows)}</ul></section>')
    facts_html = f'<ul>{facts}</ul>' if facts else ''
    groups_html = f'<div class="connections">{"".join(groups)}</div>' if groups else '<p>Sem vínculos neste recorte.</p>'
    profiles.append(f'<article id="{html(pid)}"><h2>{html(names[pid])}</h2>{annotation(fact(person["nome"]), cited)}{facts_html}<div data-ancestry></div>{groups_html}</article>')

  bibliography = {entry['id']: entry for entry in data['fontes']}
  rows = []
  for sid in sorted(cited):
    entry = bibliography.get(sid)
    if entry is None:
      raise ValueError(f'Fonte referenciada inexistente: {sid}')
    label = entry.get('titulo') or entry.get('tipo') or sid
    rows.append(f'<li id="fonte-{html(sid)}">{html(label)} <small>{html(sid)}</small></li>')
  scope = f'{len(people)} pessoas neste recorte. As referências identificam as evidências citadas.'
  result = Template(TEMPLATE.read_text(encoding='utf-8')).substitute(
    title=html(title), scope=html(scope), index=''.join(f'<li>{person_link(pid)}</li>' for pid in people),
    profiles=''.join(profiles), sources=f'<ol>{"".join(rows)}</ol>' if rows else '<p>Sem fontes citadas neste recorte.</p>',
  )
  return result, len(people), len(rows)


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


def main(argv=None):
  parser = argparse.ArgumentParser(description=__doc__)
  commands = parser.add_subparsers(dest='command', required=True)
  generate = commands.add_parser('gerar', help='Simula ou grava o HTML privado')
  generate.add_argument('--arvore', type=Path, required=True)
  scope = generate.add_mutually_exclusive_group(required=True)
  scope.add_argument('--pessoa', action='append', help='ID de uma pessoa do recorte. Pode repetir.')
  scope.add_argument('--toda-arvore', action='store_true')
  generate.add_argument('--titulo', default='Árvore genealógica')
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
    root = args.arvore.resolve()
    data = g.read_tree(root)
    g.validate(data, root)
    ids = args.pessoa
    if args.toda_arvore:
      root_id = data['arvore']['raiz']
      ids = [root_id, *(p['id'] for p in data['pessoas'] if p['id'] != root_id)]
    result, people, sources = render(data, ids, args.titulo)
    version = sha256(result.encode('utf-8')).hexdigest()[:16]
    output = root / 'research' / 'exports' / f'artefato-{version}' / 'dist' / 'index.html'
    if args.gravar:
      g.atomic(output, result.encode('utf-8'))
    print(f'{"Artefato gravado" if args.gravar else "Simulação"} — {people} pessoas, {sources} fontes.\n{output}')
    return 0
  except (ValueError, KeyError, OSError) as exc:
    print(f'Erro: {exc}', file=sys.stderr)
    return 1


if __name__ == '__main__':
  sys.exit(main())
