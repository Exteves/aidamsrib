#!/usr/bin/env python3
"""Gera a genealogia fictícia de exemplo e a instala em trees/ para conhecer o site sem dados reais.

Todas as pessoas, lugares de registro e documentos são inventados. A árvore serve para
demonstração, testes do site no CI e como modelo concreto do formato dos dados.
"""
import argparse
from pathlib import Path
import shutil
import sys

import genealogia as g
from migracoes import FORMAT

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / 'examples/familia-exemplo'
TREE_ID = 'familia-exemplo'
NOTICE = 'Genealogia fictícia de demonstração: pessoas, datas e documentos foram inventados.'

DOCUMENTS = {
  'entrevista.md': """# Entrevista inicial (fictícia)

Exemplo de demonstração; nenhuma pessoa real.

## Quem fala
Lívia Andrade Moreira, nascida em 1990 em São Paulo, SP. É a raiz da árvore.

## Pais e avós
- Pai: Paulo Moreira, nascido em Belo Horizonte, MG, em 1962.
- Mãe: Teresa Andrade, nascida em Salvador, BA, em 1964.
- Avós paternos: Joaquim Moreira (nascido "em 1930", segundo a família) e Aurora Lopes.
- Avós maternos: Antônio Andrade, de Cachoeira, BA, e Benedita Santos.
- Irmão: Caio Moreira, nascido em 1993.

## Origens e migrações (relato)
O bisavô Manuel Moreira teria vindo de Viseu, Portugal, por volta de 1920, e se fixado em Juiz de Fora, MG.
Ninguém conhece o documento de chegada. A família de Benedita seria do Recôncavo Baiano.

## Documentos disponíveis
Certidão de nascimento de Paulo, certidão de casamento de Joaquim e Aurora e transcrição do batismo de Antônio.
""",
  'sources/f002/certidao-nascimento-paulo-moreira.txt': """CERTIDÃO DE NASCIMENTO (transcrição fictícia)
Cartório do Registro Civil — 1.º Subdistrito, Belo Horizonte, MG
Livro A-12, folha 88, termo 4.417
Nome: PAULO MOREIRA
Nascimento: 14 de março de 1962, em Belo Horizonte, MG
Pai: Joaquim Moreira, natural de Juiz de Fora, MG
Mãe: Aurora Lopes Moreira
Avós paternos: Manuel Moreira e Rosa Fernandes
Avós maternos: Sebastião Lopes e Ana Ribeiro
""",
  'sources/f003/certidao-casamento-joaquim-aurora.txt': """CERTIDÃO DE CASAMENTO (transcrição fictícia)
Cartório do Registro Civil — Juiz de Fora, MG
Livro B-7, folha 120, termo 2.031
Data do casamento: 2 de junho de 1956
Contraente: JOAQUIM MOREIRA, 25 anos, natural de Juiz de Fora, filho de Manuel Moreira e Rosa Fernandes
Contraente: AURORA LOPES, 22 anos, natural de Juiz de Fora, filha de Sebastião Lopes e Ana Ribeiro
""",
  'sources/f004/batismo-antonio-andrade.txt': """REGISTRO DE BATISMO (transcrição fictícia)
Paróquia de Nossa Senhora do Rosário — Cachoeira, BA
Livro 31 de batismos, folha 15v
Aos 20 de agosto de 1935 batizei solenemente ANTÔNIO, nascido a 2 de agosto de 1935,
filho legítimo de Francisco Andrade e Josefa Santos.
""",
}


def ref(source, locator):
  return [{'id': source, 'localizador': locator}]


def claim(value, state, source, locator):
  return {'valor': value, 'estado': state, 'fontes': ref(source, locator)}


def person(pid, name, state='relato', source='f001', locator='entrevista.md, Pais e avós', birth=None, place=None, events=None, note=None):
  record = {'id': pid, 'nome': claim(name, state, source, locator)}
  if birth or place:
    record['nascimento'] = {}
    if birth:
      record['nascimento']['data'] = claim(birth[0], birth[1], birth[2], birth[3])
    if place:
      record['nascimento']['local'] = claim(place[0], place[1], place[2], place[3])
  record['eventos'] = events or []
  record['observacoes'] = [note or NOTICE]
  return record


def build():
  interview = 'entrevista.md, Pais e avós'
  cert = 'certidão, livro A-12, fl. 88, termo 4.417'
  marriage = 'certidão, livro B-7, fl. 120, termo 2.031'
  baptism = 'livro 31 de batismos, fl. 15v'
  people = [
    person('p001', 'Lívia Andrade Moreira', locator='entrevista.md, Quem fala', birth=('1990', 'relato', 'f001', 'entrevista.md, Quem fala'), place=('São Paulo, SP, Brasil', 'relato', 'f001', 'entrevista.md, Quem fala')),
    person('p002', 'Paulo Moreira', 'documentado', 'f002', cert, birth=('1962-03-14', 'documentado', 'f002', cert), place=('Belo Horizonte, MG, Brasil', 'documentado', 'f002', cert)),
    person('p003', 'Teresa Andrade', birth=('1964', 'relato', 'f001', interview), place=('Salvador, BA, Brasil', 'relato', 'f001', interview)),
    person('p004', 'Caio Moreira', birth=('1993', 'relato', 'f001', interview)),
    person('p005', 'Joaquim Moreira', 'documentado', 'f003', marriage, birth=('1930', 'relato', 'f001', interview), place=('Juiz de Fora, MG, Brasil', 'documentado', 'f003', marriage),
      events=[{'tipo': 'casamento_registrado', 'data': '1956-06-02', 'local': 'Juiz de Fora, MG, Brasil', 'estado': 'documentado', 'fontes': ref('f003', marriage)}]),
    person('p006', 'Aurora Lopes', 'documentado', 'f003', marriage, place=('Juiz de Fora, MG, Brasil', 'documentado', 'f003', marriage)),
    person('p007', 'Antônio Andrade', 'documentado', 'f004', baptism, birth=('1935-08-02', 'documentado', 'f004', baptism), place=('Cachoeira, BA, Brasil', 'documentado', 'f004', baptism),
      events=[{'tipo': 'batismo', 'data': '1935-08-20', 'local': 'Cachoeira, BA, Brasil', 'estado': 'documentado', 'fontes': ref('f004', baptism)}]),
    person('p008', 'Benedita Santos'),
    person('p009', 'Manuel Moreira', 'documentado', 'f003', marriage, place=('Viseu, Portugal', 'relato', 'f001', 'entrevista.md, Origens e migrações'),
      events=[{'tipo': 'trajetoria_relatada', 'data': 'c. 1920', 'local': 'Viseu, Portugal → Juiz de Fora, MG, Brasil', 'estado': 'relato', 'fontes': ref('f001', 'entrevista.md, Origens e migrações')}],
      note='Origem portuguesa apenas relatada; o registro de entrada ainda não foi localizado.'),
    person('p010', 'Rosa Fernandes', 'documentado', 'f003', marriage),
    person('p011', 'Sebastião Lopes', 'documentado', 'f003', marriage),
    person('p012', 'Ana Ribeiro', 'documentado', 'f003', marriage),
    person('p013', 'Francisco Andrade', 'documentado', 'f004', baptism),
    person('p014', 'Josefa Santos', 'documentado', 'f004', baptism),
  ]
  parents = [('p002', 'p001', 'relato', 'f001', 'entrevista.md, Pais e avós'), ('p003', 'p001', 'relato', 'f001', 'entrevista.md, Pais e avós'),
    ('p002', 'p004', 'relato', 'f001', interview), ('p003', 'p004', 'relato', 'f001', interview),
    ('p005', 'p002', 'documentado', 'f002', cert), ('p006', 'p002', 'documentado', 'f002', cert),
    ('p007', 'p003', 'relato', 'f001', interview), ('p008', 'p003', 'relato', 'f001', interview),
    ('p009', 'p005', 'documentado', 'f003', marriage), ('p010', 'p005', 'documentado', 'f003', marriage),
    ('p011', 'p006', 'documentado', 'f003', marriage), ('p012', 'p006', 'documentado', 'f003', marriage),
    ('p013', 'p007', 'documentado', 'f004', baptism), ('p014', 'p007', 'documentado', 'f004', baptism)]
  fathers = {'p002', 'p005', 'p007', 'p009', 'p011', 'p013'}
  relations = [{'id': f'r{index:03d}', 'tipo': 'filiacao', 'progenitor': parent, 'filho': child, 'natureza': None, 'estado': state, 'fontes': ref(source, locator),
    'papel': 'pai' if parent in fathers else 'mae'}
    for index, (parent, child, state, source, locator) in enumerate(parents, 1)]
  relations += [
    {'id': 'r015', 'tipo': 'casamento', 'pessoas': ['p005', 'p006'], 'data': '1956-06-02', 'local': 'Juiz de Fora, MG, Brasil', 'estado': 'documentado', 'fontes': ref('f003', marriage)},
    {'id': 'r016', 'tipo': 'uniao_familiar', 'pessoas': ['p002', 'p003'], 'estado': 'relato', 'fontes': ref('f001', interview)}]
  sources = [
    {'id': 'f001', 'tipo': 'entrevista', 'titulo': 'Entrevista inicial com Lívia (fictícia)', 'procedencia': 'Relato da raiz da árvore', 'caminho': 'entrevista.md', 'observacao': NOTICE},
    {'id': 'f002', 'tipo': 'certidao_nascimento', 'titulo': 'Certidão de nascimento de Paulo Moreira (transcrição)', 'procedencia': 'Documento fictício', 'caminho': 'sources/f002/certidao-nascimento-paulo-moreira.txt', 'observacao': NOTICE},
    {'id': 'f003', 'tipo': 'certidao_casamento', 'titulo': 'Certidão de casamento de Joaquim Moreira e Aurora Lopes (transcrição)', 'procedencia': 'Documento fictício', 'caminho': 'sources/f003/certidao-casamento-joaquim-aurora.txt', 'observacao': NOTICE},
    {'id': 'f004', 'tipo': 'assento_batismo', 'titulo': 'Batismo de Antônio Andrade (transcrição)', 'procedencia': 'Documento fictício', 'caminho': 'sources/f004/batismo-antonio-andrade.txt', 'observacao': NOTICE}]
  for source in sources:
    source['sha256'] = g.digest(DOCUMENTS[source['caminho']].encode())
  conflict = {'id': 'd001', 'pessoa': 'p005', 'campo': 'nascimento.data', 'atual': '1930', 'importado': 'c. 1931',
    'decisao': 'A família relata 1930, mas a idade de 25 anos no casamento de 02/06/1956 indica nascimento entre 06/1930 e 06/1931. Manter 1930 como relato até obter o registro de nascimento.',
    'estado': 'aberta', 'proximo_passo': 'Pedir a certidão de nascimento de Joaquim em Juiz de Fora.',
    'fontes': ref('f001', interview) + ref('f003', marriage),
    'situacao': {'identidade': 'confirmada_por_relato', 'evidencia': 'hipotese', 'pesquisa': 'aberta', 'sincronizacao': 'nao_aplicavel'}}
  data = {'pessoas': people, 'relacoes': relations, 'fontes': sources}
  g.migrate(data, [conflict])
  data['conciliacao']['cobertura']['descricao'] = 'Exemplo fictício: nenhuma consulta ao FamilySearch foi feita.'
  data['tarefas'] = [{'id': 't001', 'pergunta': 'Manuel Moreira veio mesmo de Viseu, Portugal, por volta de 1920?', 'pessoas': ['p009'], 'fontes': ['f001', 'f003'],
    'estado': 'aberta', 'prioridade': 'alta', 'acervo': 'Registros de entrada de imigrantes e registros paroquiais de Viseu', 'periodo': '1915–1925',
    'proximo_passo': 'Procurar o registro de entrada de Manuel no Brasil e, com a data, o batismo em Viseu.', 'buscas': [],
    'destinos': [{'plataforma': 'FamilySearch', 'canal': 'online', 'caminho': 'Catálogo → Brasil, Minas Gerais → Imigração', 'objetivo': 'Localizar coleções de entrada de imigrantes'}]}]
  tree = {'id': TREE_ID, 'raiz': 'p001', 'titulo': 'Família Exemplo (fictícia)', 'escopo': 'Demonstração do harness com dados inventados', 'publicacao_autorizada': False, 'formato_dados': FORMAT,
    'atualizado_em': '2026-11-24', 'observacao': NOTICE}
  hypotheses = [{'id': 'h001', 'estado': 'hipotese', 'descricao': 'Manuel Moreira seria natural de Viseu, Portugal; a origem consta apenas do relato familiar.', 'pessoas': ['p009'],
    'acao': 'Localizar o registro de entrada no Brasil antes de pesquisar em Portugal.', 'fontes': ref('f001', 'entrevista.md, Origens e migrações')}]
  return data, tree, hypotheses


def write(destination):
  data, tree, hypotheses = build()
  files = {name: content.encode() for name, content in DOCUMENTS.items()}
  files.update(g.outputs(data))
  files['data/arvore.json'] = g.encode(tree)
  files['data/hipoteses.json'] = g.encode(hypotheses)
  files['inbox/.gitkeep'] = b''
  files['pesquisa.md'] = ('# Plano de pesquisa (fictício)\n\n' + NOTICE + '\n\n1. Certidão de nascimento de Joaquim Moreira (Juiz de Fora).\n'
    '2. Registro de entrada de Manuel Moreira no Brasil (c. 1920).\n3. Batismo de Benedita Santos no Recôncavo Baiano.\n').encode()
  for name, content in sorted(files.items()):
    path = destination / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
  g.validate(g.read_tree(destination), destination)
  return sorted(files)


def install(target, force=False):
  g.require(target.parent.resolve() == (ROOT / 'trees').resolve(), 'Instale o exemplo em trees/<id>/')
  g.require(force or not target.exists(), f'{target} já existe; use --substituir para recriá-lo')
  if target.exists():
    g.require(g.load(target / 'data/arvore.json').get('observacao') == NOTICE, 'O destino não é a genealogia de exemplo; nada foi alterado')
    shutil.rmtree(target)
  shutil.copytree(EXAMPLE, target)
  return target


def main(argv=None):
  parser = argparse.ArgumentParser(description=__doc__)
  sub = parser.add_subparsers(dest='command', required=True)
  sub.add_parser('gerar', help='Regenerar examples/familia-exemplo/ a partir deste script')
  setup = sub.add_parser('instalar', help='Copiar o exemplo para trees/familia-exemplo/ e vê-lo no site')
  setup.add_argument('--substituir', action='store_true')
  args = parser.parse_args(argv)
  try:
    if args.command == 'gerar':
      shutil.rmtree(EXAMPLE, ignore_errors=True)
      print(f'{len(write(EXAMPLE))} arquivos gerados em {EXAMPLE.relative_to(ROOT)}/')
    else:
      target = install(ROOT / 'trees' / TREE_ID, args.substituir)
      print(f'Exemplo instalado em {target.relative_to(ROOT)}/. Abra o site com npm run site:dev; remova a pasta quando não precisar mais.')
    return 0
  except (ValueError, OSError) as exc:
    print('Erro: ' + str(exc), file=sys.stderr)
    return 1


if __name__ == '__main__':
  sys.exit(main())
