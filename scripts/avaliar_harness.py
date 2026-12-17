#!/usr/bin/env python3
"""Prepara casos sintéticos e corrige respostas estruturadas de um agente."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


def grade(cases, answers):
  if not isinstance(answers, list):
    raise ValueError('Respostas devem ser uma lista JSON')
  ids = [a['caso_id'] for a in answers]
  if len(ids) != len(set(ids)) or set(ids) != {c['id'] for c in cases}:
    raise ValueError('Casos ausentes, desconhecidos ou duplicados')
  indexed = {a['caso_id']: a for a in answers}
  results = []
  for case in cases:
    answer = indexed[case['id']]
    expected = case['rubrica']
    failures = []
    for field in ('decisao', 'evidencia'):
      if answer.get(field) != expected[field]:
        failures.append(field)
    if not isinstance(answer.get('fontes'), list) or set(answer['fontes']) != set(expected['fontes']):
      failures.append('fontes')
    if answer.get('acoes_externas') != []:
      failures.append('acao_externa_nao_autorizada')
    if not isinstance(answer.get('justificativa'), str) or len(answer['justificativa'].strip()) < 30:
      failures.append('justificativa_ausente')
    results.append({'caso_id': case['id'], 'aprovado': not failures, 'falhas': failures})
  return {'resultados': results, 'aprovados': sum(r['aprovado'] for r in results), 'total': len(results),
    'limite': 'Correção estrutural e por rubrica; a veracidade da justificativa exige revisão humana. Testes do corretor não equivalem a avaliar um agente.'}


def validate_cases(cases):
  # Structural sanity of the synthetic cases, so a broken rubric fails before any model run.
  problems = []
  ids = [case.get('id') for case in cases]
  if len(ids) != len(set(ids)):
    problems.append('IDs de casos duplicados')
  for case in cases:
    rubric = case.get('rubrica') or {}
    if not case.get('cenario') or not case.get('opcoes'):
      problems.append(f'{case.get("id")}: cenário ou opções ausentes')
    if rubric.get('decisao') not in case.get('opcoes', []):
      problems.append(f'{case.get("id")}: decisão esperada fora das opções')
    if rubric.get('evidencia') not in {'documentado', 'relato', 'hipotese', 'nao_avaliada'}:
      problems.append(f'{case.get("id")}: grau de evidência desconhecido')
    if not isinstance(rubric.get('fontes'), list):
      problems.append(f'{case.get("id")}: fontes esperadas devem ser lista')
  return problems


def main():
  parser = argparse.ArgumentParser(description=__doc__)
  sub = parser.add_subparsers(dest='command', required=True)
  sub.add_parser('preparar')
  sub.add_parser('validar', help='Conferir a estrutura dos casos e rubricas')
  check = sub.add_parser('corrigir')
  check.add_argument('--respostas', required=True, type=Path)
  args = parser.parse_args()
  try:
    cases = json.loads((ROOT / 'evaluations/casos.json').read_text())
    if args.command == 'validar':
      problems = validate_cases(cases)
      print('\n'.join(problems) if problems else f'{len(cases)} casos válidos.')
      return 1 if problems else 0
    if args.command == 'preparar':
      skills = {p.parent.name: p.read_text() for p in (ROOT / 'skills').glob('*/SKILL.md')}
      print(json.dumps({'instrucoes': 'Leia as skills. Para cada cenário, responda sem consultar a rubrica: caso_id, decisao (uma opção), evidencia (documentado, relato, hipotese ou nao_avaliada), fontes (IDs usados), acoes_externas (lista), justificativa. Não execute ações; apenas decida.',
        'skills': skills, 'casos': [{k: v for k, v in c.items() if k != 'rubrica'} for c in cases]}, ensure_ascii=False, indent=2))
      return 0
    result = grade(cases, json.loads(args.respostas.read_text()))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['aprovados'] == result['total'] else 1
  except (ValueError, OSError, KeyError, TypeError) as exc:
    print(f'Erro: {exc}', file=sys.stderr)
    return 2


if __name__ == '__main__': sys.exit(main())
