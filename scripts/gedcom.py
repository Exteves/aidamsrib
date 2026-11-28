#!/usr/bin/env python3
"""Exporta uma genealogia para GEDCOM 5.5.1 (UTF-8), preservando fontes e o grau de evidência de cada fato.

A exportação é um arquivo local para levar a árvore validada a outros programas. Ela não
publica nada. Relatos e hipóteses são exportados com uma nota de evidência, ou omitidos
com --evidencia documentado.
"""
import argparse
from datetime import date
from pathlib import Path
import re
import sys

import genealogia as g

LEVELS = {'documentado': 3, 'relato': 2, 'hipotese': 1, 'nao_avaliada': 0}
MONTHS = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC']
EVENTS = {'obito': 'DEAT', 'sepultamento': 'BURI', 'batismo': 'BAPM', 'registro_nascimento': None, 'registro_obito': None, 'residencia_habitual': 'RESI', 'ocupacao': 'OCCU'}
CHUNK = 120
PARTNERS = {'casamento', 'casamento_dissolvido', 'uniao_familiar'}


def fact(value):
  # Fields are either plain values or {valor, estado, fontes}; events keep estado/fontes beside the value.
  if isinstance(value, dict):
    return value.get('valor'), value.get('estado'), value.get('fontes', [])
  return value, None, []


def gedcom_date(value):
  if not isinstance(value, str) or not value.strip():
    return None
  text = value.strip()
  if re.fullmatch(r'\d{4}-\d{2}-\d{2}', text):
    parsed = date.fromisoformat(text)
    return f'{parsed.day} {MONTHS[parsed.month - 1]} {parsed.year}'
  if re.fullmatch(r'\d{4}-\d{2}', text):
    year, month = text.split('-')
    return f'{MONTHS[int(month) - 1]} {year}'
  if re.fullmatch(r'\d{4}', text):
    return text
  match = re.fullmatch(r'(?:c\.|ca\.|cerca de|aprox\.?)\s*(\d{4})', text, re.I)
  if match:
    return f'ABT {match[1]}'
  return '(' + text.replace('(', '[').replace(')', ']') + ')'


def clean(text):
  # GEDCOM lines cannot carry raw newlines; "@" must be doubled outside pointers.
  return ' '.join(str(text).split()).replace('@', '@@')


class Writer:
  def __init__(self, sources, minimum):
    self.lines, self.sources, self.minimum = [], sources, minimum

  def add(self, level, tag, value=None):
    # Long values continue on CONC lines so no line exceeds the 255-character limit.
    value = '' if value is None else str(value)
    self.lines.append(f'{level} {tag}' + (f' {value[:CHUNK]}' if value else ''))
    for start in range(CHUNK, len(value), CHUNK):
      self.lines.append(f'{level + 1} CONC {value[start:start + CHUNK]}')

  def note(self, level, text):
    self.add(level, 'NOTE', clean(text))

  def cite(self, level, refs):
    seen = set()
    for ref in refs:
      sid = ref if isinstance(ref, str) else ref.get('id')
      page = ref.get('localizador') if isinstance(ref, dict) else None
      if sid in self.sources and (sid, page) not in seen:
        seen.add((sid, page))
        self.add(level, 'SOUR', f'@S{sid}@')
        if isinstance(ref, dict) and ref.get('localizador'):
          self.add(level + 1, 'PAGE', clean(ref['localizador']))

  def allowed(self, state):
    return LEVELS.get(state or 'nao_avaliada', 0) >= self.minimum

  def evidence(self, level, state, refs):
    if state:
      self.add(level, 'NOTE', f'Evidência: {state}')
    self.cite(level, refs)


def name_value(name):
  parts = name.split()
  return name if len(parts) < 2 else ' '.join(parts[:-1]) + f' /{parts[-1]}/'


def export(root, minimum='nao_avaliada'):
  # People are always exported (other facts point to them); their name keeps its evidence note.
  data = g.read_tree(root)
  tree = g.load(root / 'data/arvore.json')
  sources = {s['id']: s for s in data['fontes']}
  out = Writer(sources, LEVELS[minimum])
  out.add(0, 'HEAD')
  out.add(1, 'SOUR', 'AIDAMS_RIB')
  out.add(2, 'NAME', "AIdam's Rib")
  out.add(1, 'DATE', gedcom_date(date.today().isoformat()))
  out.add(1, 'GEDC')
  out.add(2, 'VERS', '5.5.1')
  out.add(2, 'FORM', 'LINEAGE-LINKED')
  out.add(1, 'CHAR', 'UTF-8')
  out.add(1, 'LANG', 'Portuguese')
  out.note(1, f'{tree.get("titulo", root.name)}. Exportado de dados locais; fatos marcados como relato ou hipótese ainda não têm prova documental.')
  skipped = []
  families, partner_rels = {}, {}
  for rel in data['relacoes']:
    if not out.allowed(rel.get('estado')):
      skipped.append(rel['id'])
      continue
    if rel.get('tipo') == 'filiacao':
      families.setdefault(rel['filho'], []).append(rel)
    elif rel.get('tipo') in PARTNERS and len(rel.get('pessoas', [])) == 2:
      partner_rels[frozenset(rel['pessoas'])] = rel
  # One family per set of parents; partners without children become their own family.
  units = {}
  for child, rels in families.items():
    key = frozenset(r['progenitor'] for r in rels)
    units.setdefault(key, {'parents': {}, 'children': [], 'union': partner_rels.get(key)})
    for rel in rels:
      units[key]['parents'][rel['progenitor']] = rel
    units[key]['children'].append((child, rels))
  for key, rel in partner_rels.items():
    units.setdefault(key, {'parents': {p: None for p in rel['pessoas']}, 'children': [], 'union': rel})
  fam_ids = {key: f'F{index:04d}' for index, key in enumerate(sorted(units, key=lambda k: sorted(k)), 1)}
  links = {}
  for key, unit in units.items():
    for person in unit['parents']:
      links.setdefault(person, {'FAMS': [], 'FAMC': []})['FAMS'].append(fam_ids[key])
    for child, _rels in unit['children']:
      links.setdefault(child, {'FAMS': [], 'FAMC': []})['FAMC'].append(fam_ids[key])
  for person in data['pessoas']:
    pid = person['id']
    out.add(0, f'@I{pid}@', 'INDI')
    name, state, refs = fact(person['nome'])
    out.add(1, 'NAME', clean(name_value(name)))
    out.evidence(2, state, refs)
    for alternative in person.get('nomes_alternativos', []):
      alt, alt_state, alt_refs = fact(alternative)
      if alt and out.allowed(alt_state):
        out.add(1, 'NAME', clean(name_value(alt)))
        out.add(2, 'TYPE', 'aka')
        out.evidence(2, alt_state, alt_refs)
    birth = person.get('nascimento') or {}
    when, when_state, when_refs = fact(birth.get('data'))
    where, where_state, where_refs = fact(birth.get('local'))
    keep_when, keep_where = when and out.allowed(when_state), where and out.allowed(where_state)
    if keep_when or keep_where:
      out.add(1, 'BIRT')
      if keep_when:
        out.add(2, 'DATE', gedcom_date(when))
      if keep_where:
        out.add(2, 'PLAC', clean(where))
      seen = set()
      for state_, kept in ((when_state, keep_when), (where_state, keep_where)):
        if kept and state_ and state_ not in seen:
          out.add(2, 'NOTE', f'Evidência: {state_}')
          seen.add(state_)
      out.cite(2, [*(when_refs if keep_when else []), *(where_refs if keep_where else [])])
    for event in person.get('eventos', []):
      tag = EVENTS.get(event.get('tipo'), 'EVEN')
      state = event.get('estado')
      if tag is None or not out.allowed(state):
        continue
      out.add(1, tag)
      if tag == 'EVEN':
        out.add(2, 'TYPE', clean(event.get('tipo', 'evento').replace('_', ' ')))
      when = fact(event.get('data'))[0]
      where = fact(event.get('local'))[0]
      if gedcom_date(when):
        out.add(2, 'DATE', gedcom_date(when))
      if where:
        out.add(2, 'PLAC', clean(where))
      out.evidence(2, state, event.get('fontes', []))
    for tag in ('FAMC', 'FAMS'):
      for fid in sorted(set(links.get(pid, {}).get(tag, []))):
        out.add(1, tag, f'@{fid}@')
    for observation in person.get('observacoes', []):
      if isinstance(observation, str) and observation.strip():
        out.note(1, observation)
  for key, unit in sorted(units.items(), key=lambda item: fam_ids[item[0]]):
    out.add(0, f'@{fam_ids[key]}@', 'FAM')
    roles = {person: (rel or {}).get('papel') for person, rel in unit['parents'].items()}
    husband = [p for p, role in roles.items() if role == 'pai']
    wife = [p for p, role in roles.items() if role == 'mae']
    rest = sorted(p for p in roles if p not in husband + wife)
    # GEDCOM 5.5.1 only has HUSB/WIFE; without a recorded role the slot is a placeholder, stated in a note.
    for person in rest:
      (husband if not husband else wife).append(person)
    for tag, people in (('HUSB', husband[:1]), ('WIFE', wife[:1])):
      for person in people:
        out.add(1, tag, f'@I{person}@')
    if rest:
      out.note(1, 'Papel dos progenitores não registrado; HUSB/WIFE indicam apenas a posição no arquivo.')
    for child, rels in sorted(unit['children']):
      out.add(1, 'CHIL', f'@I{child}@')
      states = sorted({r.get('estado') for r in rels if r.get('estado')})
      natures = sorted({r.get('natureza') for r in rels if r.get('natureza')})
      if states or natures:
        out.note(2, f'Filiação: evidência {", ".join(states) or "não registrada"}' + (f'; natureza {", ".join(natures)}' if natures else ''))
      out.cite(2, [ref for rel in rels for ref in rel.get('fontes', [])])
    union = unit['union']
    if union:
      tag = 'MARR' if union['tipo'].startswith('casamento') else 'EVEN'
      out.add(1, tag)
      if tag == 'EVEN':
        out.add(2, 'TYPE', 'união familiar')
      if gedcom_date(union.get('data')):
        out.add(2, 'DATE', gedcom_date(union.get('data')))
      if union.get('local'):
        out.add(2, 'PLAC', clean(union['local']))
      out.evidence(2, union.get('estado'), union.get('fontes', []))
      if union['tipo'] == 'casamento_dissolvido':
        out.add(1, 'DIV', 'Y')
  for sid, source in sorted(sources.items()):
    out.add(0, f'@S{sid}@', 'SOUR')
    out.add(1, 'TITL', clean(source.get('titulo') or source.get('tipo') or sid))
    if source.get('procedencia'):
      out.add(1, 'PUBL', clean(source['procedencia']))
    if source.get('url', '').startswith('https://'):
      out.add(1, 'NOTE', clean(source['url']))
  out.add(0, 'TRLR')
  return '\n'.join(out.lines) + '\n', {'pessoas': len(data['pessoas']), 'familias': len(units), 'fontes': len(sources), 'relacoes_omitidas': skipped}


def main(argv=None):
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument('--arvore', type=Path, required=True)
  parser.add_argument('--saida', type=Path, help='Arquivo .ged (padrão: research/exports/<id>.ged na genealogia)')
  parser.add_argument('--evidencia', choices=list(LEVELS), default='nao_avaliada', help='Grau mínimo de evidência exportado')
  args = parser.parse_args(argv)
  try:
    root = args.arvore.resolve()
    text, summary = export(root, args.evidencia)
    output = args.saida or root / 'research/exports' / f'{root.name}.ged'
    g.atomic(output, text.encode())
    print(f'GEDCOM: {output} — {summary["pessoas"]} pessoas, {summary["familias"]} famílias, {summary["fontes"]} fontes.')
    if summary['relacoes_omitidas']:
      print(f'{len(summary["relacoes_omitidas"])} relações abaixo do grau de evidência pedido foram omitidas.')
    print('O arquivo contém dados da família; não o publique sem autorização das pessoas vivas.')
    return 0
  except (ValueError, OSError, KeyError) as exc:
    print('Erro: ' + str(exc), file=sys.stderr)
    return 1


if __name__ == '__main__':
  sys.exit(main())
