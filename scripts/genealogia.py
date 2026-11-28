#!/usr/bin/env python3
"""Validação, conciliação e revisões locais; nunca acessa serviços externos."""
import argparse
import copy
import csv
import io
import json
from pathlib import Path
import re
import sys
from datetime import date

import esquemas

from atomic_io import atomic, digest, encode, fsync_directory, load, partial_upload, require, safe_path  # noqa: F401
# Re-exported so callers keep using genealogia.commit, genealogia.atomic and friends.
from history import HISTORY_STORAGE, commit, history_head, load_object, object_path, recover, restore_before, snapshot_before, store_object, tool_version, undo_files  # noqa: F401

FILES = ('pessoas', 'relacoes', 'fontes')
INVESTIGATION_FILES = ('mencoes', 'observacoes', 'eventos', 'lugares', 'dependencias')
OPTIONAL_FILES = ('tarefas', 'afirmacoes', 'hipoteses', 'recortes', *INVESTIGATION_FILES)
# Written by their own tools (import ledger, portal capture, imports); validated here, never planned.
LEDGER_FILES = ('documentos', 'registro-civil', 'importacoes', 'revisoes')
IDENTIDADES = {'nao_avaliada', 'candidata', 'confirmada_por_relato', 'confirmada_documentalmente', 'descartada'}
EVIDENCIAS = {'nao_avaliada', 'relato', 'hipotese', 'documentado'}
SINCRONIZACAO = {'nao_verificada', 'pendente', 'conciliada', 'nao_aplicavel'}
PESQUISA = {'aberta', 'concluida'}








def read_tree(root):
  folder = 'data' if (root / 'data').is_dir() else 'dados'
  data = {name: load(root / folder / f'{name}.json') for name in FILES}
  path = root / folder / 'conciliacao.json'
  if path.exists():
    data['conciliacao'] = load(path)
  for name in OPTIONAL_FILES:
    path = root / folder / f'{name}.json'
    if path.exists():
      data[name] = load(path)
  if 'observacoes' in data:
    path = root / folder / 'capturas.json'
    data['observacoes'] = hydrate_captures(data['observacoes'], load(path) if path.exists() else [])
  path = root / folder / 'arvore.json'
  if path.exists():
    data['arvore'] = load(path)
  return data


def validate_links(data, root, people, relations, sources):
  # Cross-file references of the files that have no dedicated validator.
  tree = data.get('arvore')
  if tree is not None:
    require(tree.get('raiz') in people, 'arvore.json: raiz inexistente em pessoas')
    if root.parent.name == 'trees':
      require(tree.get('id') == root.name, f'arvore.json: id {tree.get("id")!r} difere da pasta {root.name!r}')
  for hypothesis in index(data.get('hipoteses', []), 'hipoteses').values():
    missing = [p for p in hypothesis.get('pessoas', []) if p not in people]
    require(not missing, f'{hypothesis["id"]}: pessoas inexistentes {missing}')
  for crop in index(data.get('recortes', []), 'recortes').values():
    require(crop.get('fonte') in sources, f'{crop["id"]}: fonte inexistente {crop.get("fonte")}')
    missing = [r for r in crop.get('relacoes', []) if r not in relations] + [p for p in crop.get('pessoas', []) if p not in people]
    require(not missing, f'{crop["id"]}: relações ou pessoas inexistentes {missing}')
  folder = root / ('data' if (root / 'data').is_dir() else 'dados')
  ledgers = {name: load(folder / f'{name}.json') for name in LEDGER_FILES if (folder / f'{name}.json').is_file()}
  for name, value in ledgers.items():
    errors = esquemas.validate(name, value)
    require(not errors, f'{name}.json não confere com o esquema: ' + '; '.join(errors[:5]))
  for entry in ledgers.get('documentos', {}).get('entradas', []):
    require(entry.get('fonte') is None or entry['fonte'] in sources, f'documentos.json: fonte inexistente {entry.get("fonte")}')
  civil = ledgers.get('registro-civil', {})
  for request in civil.get('pedidos', []):
    require(request.get('pessoa') is None or request['pessoa'] in people, f'registro-civil.json: pedido {request.get("id")} cita pessoa inexistente')
  for ref in [*civil.get('fontes', []), *(item.get('fonte') for item in civil.get('buscas', []) + civil.get('pedidos', []))]:
    require(ref is None or ref in sources, f'registro-civil.json: fonte inexistente {ref}')
  for item in ledgers.get('importacoes', []):
    require(item.get('fonte') in sources, f'importacoes.json: fonte inexistente {item.get("fonte")}')


def capture_id(capture):
  return 'cap-' + digest(json.dumps(capture, ensure_ascii=False, sort_keys=True).encode())[:16]


def hydrate_captures(observations, captures):
  # Storage keeps each portal capture once in capturas.json; in memory every observation carries its full block.
  by_id = {c['id']: {k: v for k, v in c.items() if k != 'id'} for c in captures}
  result = []
  for observation in observations:
    ref = observation.get('captura')
    if isinstance(ref, str):
      require(ref in by_id, f'Captura inexistente em capturas.json: {ref}')
      observation = {**observation, 'captura': copy.deepcopy(by_id[ref])}
    result.append(observation)
  return result


def split_captures(observations):
  captures, stored = {}, []
  for observation in observations:
    capture = observation.get('captura')
    require(isinstance(capture, dict), f'Observação sem bloco de captura: {observation.get("id")}')
    cid = capture_id(capture)
    captures[cid] = {'id': cid, **capture}
    stored.append({**observation, 'captura': cid})
  return stored, [captures[k] for k in sorted(captures)]




def index(records, label):
  require(isinstance(records, list), f'{label}: esperado array')
  result = {}
  for record in records:
    require(isinstance(record, dict) and isinstance(record.get('id'), str), f'{label}: ID ausente')
    require(record['id'] not in result, f'{label}: ID duplicado {record["id"]}')
    result[record['id']] = record
  return result




def validate(data, root, check_files=True):
  people = index(data['pessoas'], 'pessoas')
  relations = index(data['relacoes'], 'relacoes')
  sources = index(data['fontes'], 'fontes')
  from registros_vitais import validate_catalog
  validate_catalog(data)
  for source in sources.values():
    # A source is something consultable: a local file or an online record. Unobtained documents become tasks.
    require(source.get('caminho') or source.get('url'), f'{source["id"]}: fonte sem caminho nem url')
    if source.get('caminho'):
      path = safe_path(root, source['caminho'])
      if check_files:
        require(path.is_file(), f'{source["id"]}: arquivo inexistente')
        if source.get('sha256'):
          require(digest(path.read_bytes()) == source['sha256'], f'{source["id"]}: hash divergente')
  edges = {key: [] for key in people}
  for person in people.values():
    birth = person.get('nascimento', {}).get('data')
    birth = birth.get('valor') if isinstance(birth, dict) else birth
    for event in person.get('eventos', []):
      end = event.get('data')
      end = end.get('valor') if isinstance(end, dict) else end
      if event.get('tipo') == 'obito' and isinstance(birth, str) and isinstance(end, str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}', birth) and re.fullmatch(r'\d{4}-\d{2}-\d{2}', end):
        require(date.fromisoformat(birth) <= date.fromisoformat(end), f'{person["id"]}: óbito anterior ao nascimento')
    require(isinstance(person.get('nome'), dict) and person['nome'].get('valor'), f'{person["id"]}: nome ausente')
  for rel in relations.values():
    if rel.get('tipo') == 'filiacao':
      require(rel.get('progenitor') in people and rel.get('filho') in people, f'{rel["id"]}: pessoa inexistente')
      edges[rel['filho']].append(rel['progenitor'])
    else:
      require(isinstance(rel.get('pessoas'), list) and all(p in people for p in rel['pessoas']), f'{rel["id"]}: participantes inválidos')
  visiting, visited = set(), set()
  def visit(person):
    require(person not in visiting, f'Ciclo de ascendência em {person}')
    if person in visited:
      return
    visiting.add(person)
    for parent in edges[person]:
      visit(parent)
    visiting.remove(person)
    visited.add(person)
  for person in people:
    visit(person)
  def citations(value):
    if isinstance(value, list):
      for child in value:
        citations(child)
    elif isinstance(value, dict):
      refs = value.get('fontes', [])
      require(isinstance(refs, list), 'fontes deve ser array')
      for ref in refs:
        sid = ref if isinstance(ref, str) else ref.get('id') if isinstance(ref, dict) else None
        require(sid in sources, f'Fonte inexistente: {sid}')
      for key, child in value.items():
        if key != 'fontes':
          citations(child)
  citations(data['pessoas'])
  citations(data['relacoes'])
  # Schema first (types, required fields, vocabularies), then the links between files.
  for name in ('arvore', *FILES, *OPTIONAL_FILES):
    if name in data:
      errors = esquemas.validate(name, data[name])
      require(not errors, f'{name}.json não confere com o esquema: ' + '; '.join(errors[:5]))
  citations(data.get('hipoteses', []))
  validate_links(data, root, people, relations, sources)
  if any(name in data for name in OPTIONAL_FILES):
    from pesquisa import validate as validate_research
    validate_research(data, root, check_files)
  if any(name in data for name in INVESTIGATION_FILES):
    from investigacao import validate as validate_investigation
    validate_investigation(data, root, check_files)
  if 'conciliacao' not in data:
    return
  state = data['conciliacao']
  require(state.get('versao') == 1, 'Versão de conciliação não suportada')
  matches = index(state.get('correspondencias'), 'correspondencias')
  conflicts = index(state.get('divergencias'), 'divergencias')
  owners = {}
  require(len({m.get('pessoa') for m in matches.values()}) == len(matches), 'Pessoa com correspondências duplicadas')
  for match in matches.values():
    require(match.get('pessoa') in people, f'{match["id"]}: pessoa inexistente')
    require(match.get('identidade') in IDENTIDADES, f'{match["id"]}: identidade inválida')
    ids = match.get('ids_familysearch')
    require(isinstance(ids, list) and len(ids) == len(set(ids)) and all(re.fullmatch(r'[A-Z0-9]{4}-[A-Z0-9]{3}', p) for p in ids), 'IDs FamilySearch inválidos')
    if match['identidade'].startswith('confirmada'):
      require(len(ids) == 1 and match.get('fontes'), 'Identidade confirmada exige um ID e fontes')
      require(ids[0] not in owners, f'Perfil confirmado para duas pessoas: {ids[0]}')
      owners[ids[0]] = match['pessoa']
  for conflict in conflicts.values():
    require(conflict.get('pessoa') in people, f'{conflict["id"]}: pessoa inexistente')
    require(conflict.get('campo') and conflict.get('decisao') and conflict.get('fontes'), f'{conflict["id"]}: campo, decisão e fontes obrigatórios')
    states = conflict.get('situacao', {})
    for field, allowed in [('identidade', IDENTIDADES), ('evidencia', EVIDENCIAS), ('sincronizacao', SINCRONIZACAO), ('pesquisa', PESQUISA)]:
      require(states.get(field) in allowed, f'{conflict["id"]}: situação {field} inválida')
    if states['sincronizacao'] == 'conciliada':
      require(conflict.get('data_resolucao') or conflict.get('resolvida_em'), f'{conflict["id"]}: conciliação sem data')
  citations(state)


def migrate(data, legacy, comparison=None):
  require('conciliacao' not in data, 'Conciliação já existe; inicialização não sobrescreve')
  mapping = (comparison or {}).get('mapeamento_candidatos', {})
  matches = []
  for person in data['pessoas']:
    refs = [r for r in person.get('identificadores_externos', []) if r.get('sistema') == 'FamilySearch']
    confirmed = next((r for r in refs if r.get('estado') == 'relato'), None)
    ids = [confirmed['xref']] if confirmed else mapping.get(person['id'], [])
    matches.append({'id': 'fs-' + person['id'], 'pessoa': person['id'], 'ids_familysearch': ids,
      'identidade': 'confirmada_por_relato' if confirmed else 'candidata' if ids else 'nao_avaliada',
      'fontes': [{'id': confirmed['fonte']}] if confirmed else []})
  conflicts = copy.deepcopy(legacy)
  for conflict in conflicts:
    status = conflict.get('estado', '')
    reconciled = status in {'conciliada_por_relato', 'resolvida_por_relato'}
    conflict['situacao'] = {
      'identidade': 'confirmada_por_relato' if conflict.get('identidade') == 'confirmada_por_relato' else 'nao_avaliada',
      'evidencia': 'relato' if 'relato' in status else 'nao_avaliada',
      'pesquisa': 'concluida' if status.startswith(('resolvida', 'conciliada')) else 'aberta',
      'sincronizacao': 'conciliada' if reconciled else 'pendente' if conflict.get('ultima_verificacao_familysearch') else 'nao_verificada'}
    if reconciled and not conflict.get('data_resolucao'):
      conflict['data_resolucao'] = conflict.get('resolvida_em')
  data['conciliacao'] = {'versao': 1, 'correspondencias': matches, 'divergencias': conflicts,
    'cobertura': {'descricao': 'Migração dos registros locais; nenhuma consulta online executada por este comando.',
      'consulta_historica': (comparison or {}).get('data'), 'perfis_na_consulta_historica': (comparison or {}).get('perfis_consultados')}}
  return data


def report_files(state):
  out = ['# Conciliação — estado atual', '', 'Gerado de `data/conciliacao.json`. Capturas e relatórios de consultas anteriores são históricos.', '',
    'Identidade, evidência e sincronização são avaliadas separadamente. Este relatório não representa uma nova consulta online.', '', '## Correspondências', '']
  for match in state['correspondencias']:
    out.append(f'- {match["pessoa"]}: {", ".join(match["ids_familysearch"]) or "sem perfil identificado"} · {match["identidade"]}')
  out += ['', '## Divergências e conclusões', '']
  stream = io.StringIO(newline='')
  fields = ['id', 'pessoa', 'campo', 'identidade', 'evidencia', 'pesquisa', 'sincronizacao', 'decisao', 'proximo_passo']
  writer = csv.DictWriter(stream, fieldnames=fields)
  writer.writeheader()
  for conflict in state['divergencias']:
    states = conflict['situacao']
    out += [f'### {conflict["id"]} · {conflict["pessoa"]} · {conflict["campo"]}', '',
      f'Identidade: {states["identidade"]} · Evidência: {states["evidencia"]} · Pesquisa: {states["pesquisa"]} · Sincronização: {states["sincronizacao"]}', '',
      conflict['decisao'], '', f'Próximo passo: {conflict.get("proximo_passo") or "Não registrado."}', '']
    writer.writerow({**{key: conflict.get(key, '') for key in fields if key not in states}, **states})
  return {'data/conciliacao-atual.md': ('\n'.join(out) + '\n').encode(), 'data/conciliacao-atual.csv': stream.getvalue().encode(),
    'data/divergencias.json': encode(state['divergencias'])}


def outputs(data):
  result = {f'data/{name}.json': encode(data[name]) for name in FILES}
  result['data/conciliacao.json'] = encode(data['conciliacao'])
  result.update({f'data/{name}.json': encode(data[name]) for name in OPTIONAL_FILES if name in data})
  if 'observacoes' in data:
    stored, captures = split_captures(data['observacoes'])
    result['data/observacoes.json'] = encode(stored)
    result['data/capturas.json'] = encode(captures)
  if 'arvore' in data:
    result['data/arvore.json'] = encode(data['arvore'])
  result.update(report_files(data['conciliacao']))
  return result






def apply_plan(data, plan):
  require(isinstance(plan.get('motivo'), str) and plan['motivo'].strip(), 'Plano exige motivo')
  require(isinstance(plan.get('alteracoes'), list) and (plan['alteracoes'] or 'cobertura' in plan or 'arvore' in plan), 'Plano sem alterações')
  result = copy.deepcopy(data)
  seen = set()
  for change in plan['alteracoes']:
    collection, rid = change['colecao'], change['id']
    require(collection in (*FILES, *OPTIONAL_FILES, 'divergencias', 'correspondencias'), 'Coleção não permitida')
    require((collection, rid) not in seen, 'Registro repetido no plano')
    seen.add((collection, rid))
    records = result['conciliacao'][collection] if collection in ('divergencias', 'correspondencias') else result.setdefault(collection, [])
    current = next((record for record in records if record['id'] == rid), None)
    require('antes' in change and current == change['antes'], f'Plano desatualizado: {collection}/{rid}')
    after = change.get('depois')
    require(isinstance(after, dict) and after.get('id') == rid, 'ID deve permanecer estável; exclusão não suportada')
    if collection == 'eventos':
      require(not after.get('origem_registro') and not (current or {}).get('origem_registro'), 'Evento projetado acompanha o campo original da pessoa; edite esse campo, não a projeção')
    def has_sources(value):
      if isinstance(value, dict):
        return bool(value.get('fontes')) or any(has_sources(child) for child in value.values())
      return isinstance(value, list) and any(has_sources(child) for child in value)
    require(has_sources(after) or collection in ('fontes', 'tarefas', 'afirmacoes', 'recortes'), 'Alteração exige fontes')
    if collection == 'tarefas' and current:
      require(after.get('buscas', [])[:len(current.get('buscas', []))] == current.get('buscas', []), 'Buscas anteriores são imutáveis; acrescente uma retificação')
    if collection == 'observacoes' and current:
      require({k: v for k, v in after.items() if k != 'decisoes'} == {k: v for k, v in current.items() if k != 'decisoes'}, 'Observação extraída é imutável; acrescente outra observação')
      require(after.get('decisoes', [])[:len(current.get('decisoes', []))] == current.get('decisoes', []), 'Decisões anteriores são imutáveis; acrescente uma retificação')
    if current is None:
      records.append(copy.deepcopy(after))
    else:
      records[records.index(current)] = copy.deepcopy(after)
  if 'arvore' in plan:
    # Tree metadata is a single object: same optimistic check as coverage, and the ID never changes.
    change = plan['arvore']
    require(isinstance(change, dict) and 'antes' in change and change['antes'] == result.get('arvore'), 'Plano desatualizado: arvore')
    after = change.get('depois')
    require(isinstance(after, dict) and after.get('id') == (result.get('arvore') or {}).get('id', after.get('id')), 'arvore.json: o id da genealogia não muda')
    result['arvore'] = copy.deepcopy(after)
  if 'cobertura' in plan:
    coverage = plan['cobertura']
    require(isinstance(coverage, dict) and 'antes' in coverage, 'Cobertura exige estado anterior')
    require(coverage['antes'] == result['conciliacao'].get('cobertura'), 'Plano desatualizado: cobertura')
    require(isinstance(coverage.get('depois'), dict) and coverage['depois'].get('fontes'), 'Cobertura exige objeto e fontes')
    result['conciliacao']['cobertura'] = copy.deepcopy(coverage['depois'])
  if 'eventos' in result:
    from investigacao import seed
    result = seed(result)
  return result


def snapshots(root):
  names = [f'data/{name}.json' for name in (*FILES, *OPTIONAL_FILES)] + ['data/arvore.json', 'data/capturas.json', 'data/conciliacao.json', 'data/divergencias.json', 'data/conciliacao-atual.md', 'data/conciliacao-atual.csv']
  return {name: (root / name).read_bytes() if (root / name).exists() else None for name in names}


def run(args):
  root = args.arvore.resolve()
  require((root / 'data').is_dir(), 'Pasta da genealogia sem data/')
  if args.command == 'recuperar':
    if recover(root) == 'concluida':
      print('Revisão já concluída; limpando marcador remanescente.')
    return
  require(not (root / '.history/PENDENTE').exists(), 'Revisão interrompida: execute recuperar')
  expected = snapshots(root)
  data = read_tree(root)
  if args.command == 'planejar':
    collection = args.colecao
    records = data['conciliacao'][collection] if collection in ('divergencias', 'correspondencias') else data.get(collection, [])
    before = next((r for r in records if r['id'] == args.id), None)
    plan = {'motivo': args.motivo, 'alteracoes': [{'colecao': collection, 'id': args.id, 'antes': before, 'depois': load(args.depois)}]}
    validate(apply_plan(data, plan), root)
    print(encode(plan).decode(), end='')
    return
  if args.command == 'iniciar':
    data = migrate(data, load(root / 'data/divergencias.json') if (root / 'data/divergencias.json').exists() else [], load(args.comparacao) if args.comparacao else None)
  elif args.command == 'aplicar':
    data = apply_plan(data, load(args.plano))
  elif args.command == 'desfazer':
    files = undo_files(root, args.revisao, expected)
    if args.gravar:
      print('Revisão:', commit(root, files, 'Desfazer ' + args.revisao, expected))
    else:
      print('Simulação: revisão pode ser desfeita. Use --gravar.')
    return
  validate(data, root)
  if args.command == 'validar':
    require('conciliacao' in data, 'Execute iniciar primeiro')
    for name, content in report_files(data['conciliacao']).items():
      require((root / name).exists() and (root / name).read_bytes() == content, f'Projeção desatualizada: {name}; execute relatorio --gravar')
    print(f'Válido: {len(data["pessoas"])} pessoas, {len(data["relacoes"])} relações, {len(data["conciliacao"]["divergencias"])} divergências.')
    return
  require('conciliacao' in data, 'Execute iniciar primeiro')
  files = outputs(data)
  changed = [name for name, content in files.items() if content != expected[name]]
  print('Arquivos a atualizar:', ', '.join(changed) or 'nenhum')
  if args.gravar and changed:
    reason = load(args.plano)['motivo'] if args.command == 'aplicar' else 'Regravar dados no formato atual de armazenamento' if args.command == 'formatar' else args.command
    print('Revisão:', commit(root, files, reason, expected))
  elif changed:
    print('Simulação validada; nada gravado. Use --gravar para aplicar.')


def main():
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument('--arvore', type=Path, required=True)
  sub = parser.add_subparsers(dest='command', required=True)
  sub.add_parser('validar')
  planner = sub.add_parser('planejar')
  planner.add_argument('--colecao', choices=(*FILES, *OPTIONAL_FILES, 'divergencias', 'correspondencias'), required=True)
  planner.add_argument('--id', required=True)
  planner.add_argument('--depois', type=Path, required=True)
  planner.add_argument('--motivo', required=True)
  for command in ['iniciar', 'relatorio', 'formatar', 'aplicar', 'desfazer']:
    p = sub.add_parser(command)
    p.add_argument('--gravar', action='store_true')
    if command == 'iniciar':
      p.add_argument('--comparacao', type=Path)
    if command == 'aplicar':
      p.add_argument('--plano', type=Path, required=True)
    if command == 'desfazer':
      p.add_argument('--revisao', required=True)
  sub.add_parser('recuperar')
  try:
    run(parser.parse_args())
  except (ValueError, KeyError, OSError, TypeError) as exc:
    print(f'Erro: {exc}', file=sys.stderr)
    return 1
  return 0


if __name__ == '__main__':
  sys.exit(main())
