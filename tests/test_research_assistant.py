from datetime import date
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import acervo
import archive_query
import document_reader
import genealogia as g
import research_center
import research_hub
import workbench

ROOT = Path(__file__).resolve().parents[1]


class AssistantTests(unittest.TestCase):
  def setUp(self):
    folder = tempfile.TemporaryDirectory()
    self.addCleanup(folder.cleanup)
    self.root = Path(folder.name) / 'familia-exemplo'
    shutil.copytree(ROOT / 'examples/familia-exemplo', self.root)
    self.data = g.read_tree(self.root)

  def save(self, row):
    before = workbench.read(self.root, workbench.DESK)
    plan = workbench.execute(self.root, row)
    self.assertEqual(before, workbench.read(self.root, workbench.DESK))
    self.assertTrue(workbench.execute(self.root, row, True, plan['simulacao'])['gravado'])
    return research_center.run(self.root)

  def test_catalog_objectives_and_cost(self):
    archive = dict(tipo='acervo', id='registro', instituicao='Arquivo', lugar='Município fictício', inicio=1888, fim=1897,
      registro='casamento', indice='parcial', acesso='pago', modalidade='local', referencia='livro 2', cobertura='faltam folhas',
      verificado='2025-01-01', url='https://example.org/acervo')
    for invalid in [dict(fim=1700), dict(url='https://example.org/?token=1'), dict(url='javascript:alert(1)'), dict(verificado='3000-01-01')]:
      with self.assertRaises(ValueError): workbench.execute(self.root, {**archive, **invalid})
    self.save(archive)
    obj = dict(tipo='objetivo', id='plano', tarefas=['t001'], acervos=['registro'], documento='Entrada', custo=0)
    result = self.save(obj)
    self.assertEqual(result['fila'][0]['motivos']['custo estimado'], 3)
    self.assertEqual(result['fila'][0]['documentos'][0]['acervos'], ['registro'])
    for invalid in [dict(tarefas=['t999']), dict(acervos=['outra']), dict(custo=-1), dict(custo=True)]:
      with self.assertRaises(ValueError): workbench.execute(self.root, {**obj, **invalid, 'base': result['objetivos'][0]['base']})

  def test_full_queue_counts_only_actionable_questions(self):
    tasks = self.data['tarefas']
    tasks.extend(dict(tasks[0], id='ex-' + str(i)) for i in range(110))
    tasks[3]['estado'] = 'bloqueada'
    tasks[4]['estado'] = 'concluida'
    obj = dict(id='abc', tarefas=[t['id'] for t in tasks[:5]], documento='Assento', custo=200)
    plan = research_hub.planning(self.data, {'ex-1': [{'estado': 'enviado'}]}, [], date.today(), {'objetivos': {'abc': obj}})
    self.assertEqual((len(plan['fila']), len(plan['espera'])), (108, 2))
    self.assertTrue(all(r['espera'] for r in plan['espera']))
    self.assertEqual(plan['fila'][0]['documentos'][0]['perguntas'], ['ex-0', 't001'])
    self.assertEqual(plan['recomendacao']['documento']['perguntas'], ['ex-0', 't001'])
    self.assertEqual(plan['fila'][0]['motivos']['perguntas em comum'], 6)

  def test_review_plan_counts_marginal_coverage(self):
    reviews = [{'id': i, 'fontes': sources} for i, sources in enumerate([['a'], ['a', 'b'], ['b', 'c']])]
    plan = research_hub.review_plan(reviews, [{'id': k, 'ext': '.pdf' if k != 'c' else '.md'} for k in 'abc'])
    self.assertEqual([(r['fonte'], r['total'], r['integrais']) for r in plan], [('a', 2, 1), ('b', 3, 2)])

  def test_indexed_lead_and_stale_review(self):
    acervo.prepare(self.root, True)
    result = workbench.execute(self.root, {'tipo': 'pistas', 'busca': 'avós'})
    self.assertGreater(result['trechos'], 0)
    lead = result['pistas'][0]
    self.assertIn('f002', lead['fontes'])
    plan = dict(tipo='pista', id=lead['id'], assinatura=lead['assinatura'], estado='investigar', motivo='Comparar com o casamento')
    before = g.snapshots(self.root)
    self.save(plan)
    self.assertEqual(g.snapshots(self.root), before)
    self.assertNotIn(lead['id'], [r['id'] for r in workbench.execute(self.root, {'tipo': 'pistas'})['pistas']])
    (self.root / self.data['fontes'][1]['caminho']).write_text('modificado')
    self.assertIsNone(workbench.execute(self.root, {'tipo': 'pistas'})['trechos'])

  def test_evidence_changes_reopen_triage(self):
    path = self.root / 'data/mencoes.json'
    mention = dict(id='m1', nome_original='Ana Teste', trecho='Ana Teste', fonte='f002', fontes=['f002'], localizador={'folha': '4'})
    path.write_bytes(g.encode([mention]))
    lead = workbench.execute(self.root, {'tipo': 'pistas'})['pistas'][0]
    self.save(dict(tipo='pista', id=lead['id'], assinatura=lead['assinatura'], estado='descartada', motivo='Homônima'))
    path.write_bytes(g.encode([dict(mention, trecho='Ana Teste, declarante')]))
    self.assertTrue(workbench.execute(self.root, {'tipo': 'pistas'})['pistas'][0]['reaberta'])

  def test_reader_text_and_image_coordinates(self):
    plan = dict(tipo='leitura', pagina=1, fonte='f002')
    result = workbench.execute(self.root, plan)
    self.assertTrue(any('filiação' in line['campos'] for line in result['linhas']))
    for bad in [dict(pagina=2), dict(fonte='../f002'), dict(pagina=True)]:
      with self.assertRaises(ValueError): workbench.execute(self.root, {**plan, **bad})
    fake = b'header\n5\t1\t1\t1\t1\t1\t20\t4\t16\t8\t95\tMae\n5\t1\t1\t1\t1\t2\t40\t3\t20\t10\t86\tAna\n'
    self.assertEqual(list(document_reader.lines(fake)), [('Mae Ana', [20, 3, 60, 13])])
    self.assertFalse((self.root / workbench.DESK).exists())

  def test_image_if_ocr_unavailable(self):
    from PIL import Image
    Image.new('RGB', (100, 50), 'white').save(self.root / 'page.png')
    self.data['fontes'][1]['caminho'] = 'page.png'
    with patch('document_reader.command', side_effect=ValueError('OCR ausente')):
      result = document_reader.inspect(self.root, self.data, dict(fonte='f002', pagina=1))
    self.assertEqual(result['aviso'], 'OCR ausente')
    self.assertTrue(result['imagem'])

  def test_matrix_keeps_missing_edges_and_excludes_duplicates(self):
    def match(key, neighbors, branch=None, dup=None):
      return dict(id=key, compartilhadas=neighbors, ramo=branch, duplicada_de=dup)
    kit = dict(id='k', pessoa='p001', duplicado_de=None, pistas=[match('a', ['b'], 'materno'), match('b', ['c']),
      match('c', [], 'paterno'), match('d', ['a'], dup='c')])
    result = research_hub.clusters([kit, dict(kit, duplicado_de='k')], [dict(id='r', teste='k', pista='b')], self.data)
    self.assertEqual(len(result), 1)
    a, b, c = result[0]['pistas']
    self.assertEqual((a['vizinhas'], c['vizinhas'], b['familias']), (['b'], ['b'], ['r']))
    self.assertEqual(b['sinais'], ['materno', 'paterno'])

  def test_project_revision_and_proof_packet(self):
    session = dict(tipo='projeto', id='estudo', titulo='Origem', objetivo='Onde nasceu?', resumo='Primeira leitura',
      pessoas=['p002'], fontes=['f002'], tarefas=['t001'], proxima='Conferir o registro')
    p = self.save(session)['projetos'][0]
    with self.assertRaises(ValueError): self.save(dict(session, base=p['base'], conclusao='Conclusão sem limites'))
    self.save(dict(session, base=p['base'], resumo='Segunda leitura'))
    with self.assertRaises(ValueError): workbench.execute(self.root, dict(session, base=p['base']))
    packet = workbench.execute(self.root, dict(tipo='dossie', id='estudo'))
    self.assertEqual(len(packet['projeto']['sessoes']), 2)
    self.assertTrue(packet['afirmacoes'])
    self.assertEqual(packet['perguntas'][0]['id'], 't001')
    with self.assertRaises(ValueError): workbench.execute(self.root, dict(tipo='dossie', id='outro'))

  def test_query_precision_scope_and_coverage(self):
    def ask(q): return archive_query.query(self.root, self.data, {'pergunta': q})
    self.data['pessoas'][0]['nascimento'] = {'local': None, 'data': None}
    result = ask('Quem nasceu em Minas Gerais antes de 1970?')
    self.assertIn('p002', [r['pessoa'] for r in result['resultados']])
    self.assertNotIn('p002', [r['pessoa'] for r in ask('Quem nasceu em MG antes de 1962?')['resultados']])
    self.assertIn('parcial', ask('Moreira')['nota'])
    self.assertTrue(ask('Divergências com o FamilySearch')['total'])
    self.assertTrue(ask('Meus avós sem certidão de nascimento')['total'])
    self.assertTrue(ask('Origens biológicas de Lívia')['total'])
    event = dict(tipo='casamento', fontes=['f003'], participantes=[dict(papel='testemunha', pessoa='p001')])
    self.data['eventos'] = [dict(event, id='a'), dict(event, id='b')]
    self.assertEqual(ask('Quem foi testemunha em mais de um casamento?')['total'], 1)
