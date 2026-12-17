#!/usr/bin/env python3
"""Prepara fichas e planos de revisão; nunca presume conferência visual."""
import argparse
import copy
from datetime import datetime, timezone
import os
from pathlib import Path
import sys

import genealogia as g
import pesquisa
import documentos
import re
import subprocess


def private_json(root, target, value):
  target = target.resolve()
  g.require(target.is_relative_to((root / 'data').resolve()) and target.suffix == '.json', 'Saída deve ser um JSON dentro de data/ da árvore')
  target.parent.mkdir(parents=True, exist_ok=True)
  descriptor = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
  with os.fdopen(descriptor, 'wb') as stream:
    stream.write(g.encode(value))
  return target


def context(root, aid, include_missing=False):
  g.require(not (root / '.history/PENDENTE').exists(), 'Revisão interrompida; execute recuperar')
  data = g.read_tree(root)
  g.validate(data, root)
  claims = pesquisa.seed(data)['afirmacoes'] if include_missing else data.get('afirmacoes', [])
  claim = next((a for a in claims if a['id'] == aid), None)
  g.require(claim is not None, 'Afirmação inexistente; inicialize a pesquisa ou consulte listar')
  return data, claim


def fingerprint(root, data, claim):
  sources = {s['id']: s for s in data['fontes']}
  originals = {}
  for citation in claim['citacoes']:
    sid = citation['fonte']
    source = sources[sid]
    originals[sid] = g.digest(g.safe_path(root, source['caminho']).read_bytes()) if source.get('caminho') else None
  crops = root / 'data/recortes.json'
  return {'afirmacao_sha256': g.digest(g.encode(claim)), 'valor_sha256': g.digest(g.encode(pesquisa.resolve(data, claim['alvo']))),
    'originais': originals, 'catalogo_recortes_sha256': g.digest(crops.read_bytes()) if crops.exists() else None}


def prepare(root, aid, include_missing=False):
  data, claim = context(root, aid, include_missing)
  sources = {s['id']: s for s in data['fontes']}
  crops_file = root / 'data/recortes.json'
  crops = g.load(crops_file) if crops_file.exists() else []
  citations, resources = [], []
  for citation in claim['citacoes']:
    sid = citation['fonte']
    source = sources[sid]
    candidates = [c for c in crops if c['fonte'] == sid]
    suggested = [c for c in candidates if claim['alvo']['colecao'] == 'relacoes' and claim['alvo']['id'] in c.get('relacoes', [])]
    page = citation.get('pagina_pdf')
    if page is None and suggested and len({c.get('pagina_pdf') for c in suggested}) == 1:
      page = suggested[0].get('pagina_pdf')
    images = []
    # Only cataloged processing manifests are exposed as page resources.
    processing = source.get('processamento_documental', {})
    if processing.get('manifesto'):
      manifest_path = g.safe_path(root, processing['manifesto'])
      if manifest_path.is_file():
        for item in g.load(manifest_path).get('arquivos', []):
          if item['caminho'].lower().endswith('.png'):
            image = g.safe_path(root, item['caminho'])
            if image.is_file() and g.digest(image.read_bytes()) == item['sha256']:
              images.append(item['caminho'])
    resources.append({'fonte': sid, 'original': source.get('caminho'), 'url': source.get('url'),
      'imagens_processadas': images, 'recortes_disponiveis': [{k: c.get(k) for k in ('id', 'pagina_pdf', 'localizador', 'descricao', 'relacoes', 'pessoas', 'caminho', 'estado')} for c in candidates],
      'recortes_sugeridos_por_relacao': [c['id'] for c in suggested], 'limite': 'Sugestão técnica não é conferência nem identificação de pessoas.'})
    citations.append({'fonte': sid, 'pagina_pdf': page, 'localizador': citation.get('localizador', ''),
      'transcricao': citation.get('transcricao'), 'recortes': citation.get('recortes', []), 'imagem': citation.get('imagem'),
      'conferido_visualmente': False, 'responsavel': '', 'data': '', 'metodo': ''})
  return {'versao': 1, 'afirmacao': aid, 'alvo': claim['alvo'], 'valor_atual': pesquisa.resolve(data, claim['alvo']),
    'base': fingerprint(root, data, claim), 'concluir': False, 'citacoes': citations, 'recursos': resources,
    'instrucoes': 'Abra o original/página/recorte, transcreva literalmente e marque conferido_visualmente somente após inspeção. concluir=true exige todas as citações conferidas e válidas. Gere e simule o plano antes de aplicar.'}


def plan(root, form, include_missing=False):
  g.require(form.get('versao') == 1, 'Versão da ficha inválida')
  data, claim = context(root, form.get('afirmacao'), include_missing)
  g.require(form.get('base') == fingerprint(root, data, claim), 'Ficha desatualizada: afirmação, valor, original ou catálogo de recortes mudou; prepare novamente')
  g.require(type(form.get('concluir')) is bool, 'concluir deve ser booleano')
  g.require(isinstance(form.get('citacoes'), list) and form['citacoes'], 'Ficha sem citações')
  # All original citations must remain accounted for, even if some are still pending.
  from collections import Counter
  g.require(Counter(c['fonte'] for c in form['citacoes']) == Counter(c['fonte'] for c in claim['citacoes']), 'A ficha deve preservar as fontes e a quantidade de citações da afirmação')
  proposal = copy.deepcopy(claim)
  proposal['valor_sha256'] = form['base']['valor_sha256']
  proposal['estado'] = 'revisada' if form['concluir'] else 'em_revisao'
  proposal['citacoes'] = []
  source_map = {source['id']: source for source in data['fontes']}
  page_totals = {}
  for index, citation in enumerate(form['citacoes']):
    g.require(type(citation.get('conferido_visualmente')) is bool, 'Conferência deve ser booleano explícito')
    item = {k: citation.get(k) for k in ('fonte', 'pagina_pdf', 'localizador', 'transcricao', 'recortes')}
    if citation.get('imagem'):
      item['imagem'] = citation['imagem']
    source = source_map[citation['fonte']]
    if item.get('pagina_pdf') is not None and source.get('caminho', '').lower().endswith('.pdf'):
      if source['id'] not in page_totals:
        g.require(documentos.shutil.which('pdfinfo'), 'pdfinfo ausente; execute npm run setup')
        info = documentos.run_tool(['pdfinfo', str(g.safe_path(root, source['caminho']))]).decode(errors='replace')
        total = re.search(r'^Pages:\s+(\d+)', info, re.M)
        g.require(total is not None, 'Total de páginas não identificado')
        page_totals[source['id']] = int(total[1])
      g.require(type(item['pagina_pdf']) is int and 1 <= item['pagina_pdf'] <= page_totals[source['id']], 'Página fora do PDF original')
    item['revisao_visual'] = {'estado': 'pendente'}
    if citation['conferido_visualmente']:
      g.require(form['base']['originais'].get(citation['fonte']), 'Fonte sem original local; não é possível declarar conferência')
      visual = {'estado': 'conferida', 'sha256_original': form['base']['originais'][citation['fonte']],
        **{key: citation.get(key) for key in ('responsavel', 'data', 'metodo')}}
      if item.get('imagem'):
        visual['sha256_imagem'] = g.digest(g.safe_path(root, item['imagem']).read_bytes())
      item['revisao_visual'] = visual
    elif include_missing:
      # Editing a different citation must not silently reset an existing visual check.
      previous = claim['citacoes'][index]
      if previous.get('revisao_visual', {}).get('estado') == 'conferida' and all(previous.get(k) == item.get(k) for k in ('fonte', 'pagina_pdf', 'localizador', 'transcricao', 'imagem', 'recortes')):
        item['revisao_visual'] = previous['revisao_visual']
    proposal['citacoes'].append(item)
  result = {'motivo': 'Revisão documental guiada de ' + claim['id'],
    'alteracoes': [{'colecao': 'afirmacoes', 'id': claim['id'], 'antes': claim if claim in data.get('afirmacoes', []) else None, 'depois': proposal}]}
  g.validate(g.apply_plan(data, result), root)
  return result


def guide(root, aid, read=input, emit=print):
  form = prepare(root, aid)
  emit('Alvo: ' + str(form['alvo']))
  emit('Valor: ' + str(form['valor_atual']))
  for citation, resource in zip(form['citacoes'], form['recursos']):
    emit('Original: ' + str(resource['original']))
    for image in resource['imagens_processadas']:
      emit('Página renderizada disponível: ' + image)
    for crop in resource['recortes_disponiveis']:
      emit(f'Recorte {crop["id"]}: página {crop["pagina_pdf"]}; {crop["descricao"]}; {crop["caminho"]}; {crop["estado"]}')
    value = read(f'Página física do PDF [{citation["pagina_pdf"] or "sem página"}]: ').strip()
    if value:
      g.require(value.isdigit() and int(value) >= 1, 'Página deve ser um inteiro positivo')
      citation['pagina_pdf'] = int(value)
    value = read(f'Localizador [{citation["localizador"]}]: ').strip()
    if value:
      citation['localizador'] = value
    value = read('IDs dos recortes conferidos, separados por vírgula (Enter mantém): ').strip()
    if value:
      citation['recortes'] = [v.strip() for v in value.split(',') if v.strip()]
    value = read('Transcrição literal (uma linha; use a ficha para texto multilinha): ').strip()
    if value:
      citation['transcricao'] = value
    value = read('Caminho relativo da imagem conferida, se necessário (Enter mantém): ').strip()
    if value:
      citation['imagem'] = value
    confirm = read('Você conferiu visualmente o original e o trecho que sustenta esta afirmação? [sim/não]: ').strip().casefold()
    g.require(confirm in ('sim', 'não', 'nao'), 'Responda explicitamente sim ou não')
    citation['conferido_visualmente'] = confirm == 'sim'
    if confirm == 'sim':
      citation['responsavel'] = read('Responsável pela conferência: ').strip()
      citation['data'] = datetime.now(timezone.utc).isoformat()
      citation['metodo'] = read('Como conferiu a página/recorte e o vínculo: ').strip()
  confirm = read('Concluir a revisão de todas as citações? [sim/não]: ').strip().casefold()
  g.require(confirm in ('sim', 'não', 'nao'), 'Responda explicitamente sim ou não')
  form['concluir'] = confirm == 'sim'
  return plan(root, form)


def main():
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument('--arvore', type=Path, required=True)
  sub = parser.add_subparsers(dest='command', required=True)
  sub.add_parser('listar')
  for name in ('preparar', 'guiar'):
    cmd = sub.add_parser(name)
    cmd.add_argument('--afirmacao', required=True)
    cmd.add_argument('--saida', type=Path, required=True)
  cmd = sub.add_parser('planejar')
  cmd.add_argument('--ficha', type=Path, required=True)
  cmd.add_argument('--saida', type=Path, required=True)
  args = parser.parse_args()
  try:
    root = args.arvore.resolve()
    if args.command == 'listar':
      data = g.read_tree(root)
      g.validate(data, root)
      print(g.encode([{'id': c['id'], 'alvo': c['alvo'], 'estado': c['estado'], 'fontes': [r['fonte'] for r in c['citacoes']]} for c in data.get('afirmacoes', []) if c['estado'] != 'revisada']).decode(), end='')
      return 0
    if args.command == 'preparar':
      value = prepare(root, args.afirmacao)
    elif args.command == 'planejar':
      value = plan(root, g.load(args.ficha))
    else:
      value = guide(root, args.afirmacao)
    path = private_json(root, args.saida, value)
    print('Ficha criada:' if args.command == 'preparar' else 'Plano criado:', path)
    print('Nenhuma afirmação foi aplicada. Simule o plano com genealogia aplicar antes de gravar.')
    return 0
  except (ValueError, KeyError, TypeError, OSError, EOFError, subprocess.SubprocessError) as exc:
    print(f'Erro: {exc}', file=sys.stderr)
    return 1
  except KeyboardInterrupt:
    print('\nRevisão interrompida; nenhum plano aplicado.', file=sys.stderr)
    return 130


if __name__ == '__main__': sys.exit(main())
