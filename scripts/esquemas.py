#!/usr/bin/env python3
"""Valida os arquivos de data/ contra os esquemas JSON de schemas/.

Implementa o subconjunto do JSON Schema 2020-12 usado pelos esquemas do harness (type, required,
properties, additionalProperties, items, enum, const, pattern, minLength, minimum, anyOf, $ref
local), sem dependências externas. As regras entre arquivos (IDs referenciados, hashes, ciclos)
ficam no validador de genealogia.py.
"""
import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = ROOT / 'schemas'
TYPES = {'object': dict, 'array': list, 'string': str, 'boolean': bool, 'null': type(None)}


def schema_for(name):
  path = SCHEMAS / f'{name}.schema.json'
  return json.loads(path.read_text()) if path.is_file() else None


def available():
  return sorted(p.name[:-len('.schema.json')] for p in SCHEMAS.glob('*.schema.json'))


def type_ok(value, expected):
  if expected == 'integer':
    return type(value) is int
  if expected == 'number':
    return type(value) in (int, float)
  return isinstance(value, TYPES[expected])


def check(value, schema, root, pointer, errors):
  if '$ref' in schema:
    ref = schema['$ref']
    if not ref.startswith('#/$defs/'):
      raise ValueError(f'Referência de esquema não suportada: {ref}')
    schema = {**root['$defs'][ref.split('/')[-1]], **{k: v for k, v in schema.items() if k != '$ref'}}
  if 'anyOf' in schema:
    if not any(not check(value, option, root, pointer, []) for option in schema['anyOf']):
      errors.append(f'{pointer or "/"}: não corresponde a nenhuma forma permitida')
      return errors
  expected = schema.get('type')
  if expected:
    options = expected if isinstance(expected, list) else [expected]
    if not any(type_ok(value, option) for option in options):
      errors.append(f'{pointer or "/"}: esperado {" ou ".join(options)}')
      return errors
  if 'const' in schema and value != schema['const']:
    errors.append(f'{pointer or "/"}: deve ser {schema["const"]!r}')
  if 'enum' in schema and value not in schema['enum']:
    errors.append(f'{pointer or "/"}: valor {value!r} fora de {schema["enum"]}')
  if isinstance(value, str):
    if len(value) < schema.get('minLength', 0):
      errors.append(f'{pointer or "/"}: texto vazio')
    if 'pattern' in schema and not re.search(schema['pattern'], value):
      errors.append(f'{pointer or "/"}: formato inválido ({value[:40]!r})')
  if type(value) in (int, float) and not isinstance(value, bool) and 'minimum' in schema and value < schema['minimum']:
    errors.append(f'{pointer or "/"}: menor que {schema["minimum"]}')
  if isinstance(value, dict):
    for key in schema.get('required', []):
      if key not in value:
        errors.append(f'{pointer}/{key}: campo obrigatório ausente')
    properties = schema.get('properties', {})
    for key, child in value.items():
      if key in properties:
        check(child, properties[key], root, f'{pointer}/{key}', errors)
      elif schema.get('additionalProperties') is False:
        errors.append(f'{pointer}/{key}: campo não previsto')
      elif isinstance(schema.get('additionalProperties'), dict):
        check(child, schema['additionalProperties'], root, f'{pointer}/{key}', errors)
  if isinstance(value, list) and 'items' in schema:
    for index, child in enumerate(value):
      check(child, schema['items'], root, f'{pointer}/{index}', errors)
  return errors


def validate(name, value):
  schema = schema_for(name)
  return [] if schema is None else check(value, schema, schema, '', [])


def validate_tree(root):
  # Every data/*.json with a schema; files without one are covered by the Python validators.
  errors = []
  for name in available():
    path = root / 'data' / f'{name}.json'
    if path.is_file():
      errors += [f'data/{name}.json{error}' for error in validate(name, json.loads(path.read_text()))]
  return errors


def main(argv=None):
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument('--arvore', type=Path, required=True)
  args = parser.parse_args(argv)
  errors = validate_tree(args.arvore.resolve())
  for error in errors[:200]:
    print(error, file=sys.stderr)
  print(f'{len(errors)} divergências dos esquemas.' if errors else 'Todos os arquivos conferem com os esquemas.')
  return 1 if errors else 0


if __name__ == '__main__':
  sys.exit(main())
