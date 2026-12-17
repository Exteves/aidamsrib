#!/usr/bin/env python3
"""Mostra os próximos passos conforme o estado do repositório: site, genealogias e guia."""
import json
from pathlib import Path
import sys

from atomic_io import partial_upload

ROOT = Path(__file__).resolve().parents[1]
GUIDE = 'docs/getting-started.md'
FIRST_PROMPT = 'Quero criar a árvore genealógica da minha família, começando por mim.'
DOCUMENTS_PROMPT = 'Quero criar a árvore genealógica da minha família. Coloquei meus documentos na pasta inbox.'
KEEP = {'.gitkeep', 'LEIA-ME.md'}
EXAMPLE = 'familia-exemplo'


def trees(root=ROOT):
  found = []
  for path in sorted((root / 'trees').glob('*/data/arvore.json')) if (root / 'trees').is_dir() else []:
    try:
      meta = json.loads(path.read_text())
      found.append({'id': path.parent.parent.name, 'titulo': meta.get('titulo') or path.parent.parent.name})
    except (OSError, ValueError):
      found.append({'id': path.parent.parent.name, 'titulo': '(arvore.json ilegível)'})
  return found


def inbox_files(root=ROOT):
  folder = root / 'inbox'
  if not folder.is_dir() or folder.is_symlink():
    return 0
  return sum(1 for p in folder.rglob('*') if p.is_file() and p.name not in KEEP and not p.name.endswith(':Zone.Identifier') and not partial_upload(p.name))


def next_steps(root=ROOT):
  lines = ['', '== Próximos passos ==', '']
  step = 1
  if not (root / 'site/node_modules').is_dir():
    lines += [f'{step}. Instalar as dependências do site (Astro e Three.js). Peça ao agente: “Instale o site.”', '     (o agente executa: npm run site:install)', '']
    step += 1
  everything = trees(root)
  found = [t for t in everything if t['id'] != EXAMPLE]
  if not found:
    lines += [
      f'{step}. Crie uma conta gratuita no FamilySearch (obrigatória para iniciar a pesquisa):',
      '     https://www.familysearch.org',
      '   Recomendado: conta no Registro Civil, para localizar e pedir certidões:',
      '     https://www.registrocivil.org.br',
      '   Você faz login no seu navegador; o agente nunca pede senhas.',
      '']
    step += 1
    pending = inbox_files(root)
    if pending:
      lines += [
        f'{step}. Você já colocou {pending} arquivo(s) em inbox/. Abra o agente nesta pasta ({root}) e peça:',
        f'          “{DOCUMENTS_PROMPT}”',
        '     O agente começa com uma entrevista curta (uma pergunta por vez), depois faz o inventário,',
        '     lê os documentos (inclusive por OCR) e propõe as pessoas e os parentescos com a evidência',
        '     de cada um. Só grava depois da sua confirmação.',
        '']
    else:
      lines += [
        f'{step}. Crie sua primeira genealogia com um agente de código (Codex, Claude Code ou similar),',
        f'   aberto nesta pasta: {root}. Tudo começa com uma entrevista curta, uma pergunta por vez.',
        '   Escolha:',
        '',
        '   A) Com documentos (mais simples): coloque tudo o que tiver sobre a família em inbox/',
        '      (certidões, fotos, PDFs, áudios, GEDCOM, cartas), ou peça “Quero enviar meus documentos”',
        '      para arrastá-los numa página do site. Depois peça:',
        f'          “{DOCUMENTS_PROMPT}”',
        '',
        '   B) Sem documentos, só a entrevista: peça, com suas palavras, algo como:',
        f'          “{FIRST_PROMPT}”',
        '      O agente pergunta uma coisa por vez; “não sei” é uma resposta válida.',
        '',
        '   Nos dois casos, a árvore fica em trees/<identificador>/, fora do Git e somente no seu computador.',
        '']
    if len(everything) > len(found):
      lines += [f'   A genealogia fictícia de exemplo já está em trees/{EXAMPLE}/; apague a pasta quando não precisar mais dela.', '']
    else:
      lines += ['   Quer ver antes como fica? Peça: “Instale a árvore de exemplo.” (npm run exemplo -- instalar)', '']
    step += 1
    lines += [f'{step}. Depois, peça ao agente: “Abra o site da árvore.”', '     (o agente executa: npm run site:dev)', '']
  else:
    lines += [f'{step}. Genealogias encontradas:'] + [f'     - trees/{t["id"]} — {t["titulo"]}' for t in found] + ['']
    step += 1
    lines += [f'{step}. Para ver a árvore, peça ao agente: “Abra o site da árvore.”', '     (o agente executa: npm run site:dev)', '']
    step += 1
    from datetime import date
    from research_center import review, private_file, STATE
    for tree in found:
      try:
        path = private_file((root / 'trees' / tree['id']).resolve(), STATE)
        if path.is_file() and review(json.loads(path.read_text()), {}, date.today())['vencida']:
          lines.append(f"   Revisão periódica pendente em {tree['titulo']}. Peça ao agente para rever as oportunidades da árvore.")
      except (OSError, ValueError, KeyError, TypeError):
        lines.append('   Confira a configuração privada de revisão desta árvore.')
    first = found[0]['id']
    lines += [f'{step}. Para conferir a árvore e o último backup, peça: “Rode o diagnóstico e me explique o que precisa de atenção.”', f'     (o agente executa: npm run doctor -- --arvore trees/{first})', '',
      f'   Para ampliar a pesquisa, coloque documentos em trees/{first}/inbox/ (ou arraste-os na página “Enviar documentos” do site)',
      '   e peça: “Catalogue os documentos novos.”', '']
  lines += ['Este harness é feito para ser usado por um agente de IA: descreva o que quer e o agente executa os comandos.',
    f'Guia completo: {GUIDE}', 'Para rever estes passos, pergunte ao agente “Quais são os próximos passos?” (npm run next-steps).', '']
  return '\n'.join(lines)


if __name__ == '__main__':
  print(next_steps())
  sys.exit(0)
