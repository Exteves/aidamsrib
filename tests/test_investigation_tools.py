import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from family_reply import review
from investigation_tools import import_metrics, intersections, simulate, tools_view
from private_vault import vault
from research_center import run
import genealogia as g


class InvestigationTests(unittest.TestCase):
  def setUp(self):
    tmp = tempfile.TemporaryDirectory()
    self.addCleanup(tmp.cleanup)
    self.root = Path(tmp.name) / 'familia-exemplo'
    shutil.copytree(Path(__file__).resolve().parents[1] / 'examples/familia-exemplo', self.root)
    (self.root / 'inbox').mkdir(exist_ok=True)

  def test_kin_and_candidates_do_not_merge(self):
    data = g.read_tree(self.root)
    data['pessoas'].append({**data['pessoas'][0], 'id': 'p099'})
    view = tools_view(data, {}, [])
    self.assertIn('p004', view['colaterais'][0]['irmaos'])
    self.assertIn(['p001', 'p099'], [p['par'] for p in view['pares']])
    self.assertEqual(len([x for x in view['alternativas'] if x.get('outra') == 'p099']), 2)
    self.assertEqual(len(data['pessoas']), 15)

  def test_alternatives_require_sources(self):
    row = {'pergunta': 'Quem?', 'candidato': 'A', 'pessoa': 'p001', 'favor': ['f001'], 'contra': [], 'teste': 'Conferir batismo'}
    result = run(self.root, {'alternativas': [row]})['alternativas'][0]
    self.assertTrue(result['chave'].startswith('caso-'))
    self.assertEqual({k: v for k, v in result.items() if k != 'chave'}, row)
    self.assertNotIn('chave', row)
    self.assertFalse((self.root / 'research/center.json').exists())
    with self.assertRaises(ValueError): run(self.root, {'alternativas': [{**row, 'contra': ['f999']}]})

  def test_intersections_and_duplicated_kits(self):
    state = {'linhagens': [{'teste': kit, 'pista': 'm01', 'caminho': ['a1'], 'fontes': ['f001']} for kit in ('d01', 'd02')]}
    tests = [{'id': kit, 'duplicado_de': None, 'pistas': [{'id': 'm01', 'duplicada_de': None, 'cm': 80}]} for kit in ('d01', 'd02')]
    self.assertEqual(intersections(state, tests)[0]['ancestral'], 'a1')
    tests[1]['duplicado_de'] = 'd01'
    self.assertEqual(intersections(state, tests), [])
    simulate(tests, [{'minimo': 80, 'maximo': 90}, {'minimo': 50, 'maximo': 80}])
    self.assertEqual(len(tests[0]['pistas'][0]['graus']), 2)

  def test_normalized_csv_only(self):
    folder = self.root / 'research/dna'
    folder.mkdir(exist_ok=True, parents=True)
    path = folder / 'matches.csv'
    path.write_text('teste;pista;data;cm;segmento;compartilhadas\nd01;m01;2026-01-01;80,2;12;m02,m03\n')
    self.assertEqual(import_metrics(self.root, 'research/dna/matches.csv')['medidas'][0]['cm'], 80.2)
    path.write_text('rsid,genotype\n')
    with self.assertRaises(ValueError): import_metrics(self.root, 'research/dna/matches.csv')

  def test_attachment_review_and_traversal(self):
    ref = str(uuid4())
    path = self.root / 'inbox/reply.json'
    record = {'referencia': ref, 'pergunta': 'Ano?', 'resposta': '1900', 'autorizacao': True,
      'anexos': [{'nome': '../demo.pdf', 'dados': 'data:application/pdf;base64,YQ=='}]}
    path.write_text(json.dumps(record))
    with self.assertRaises(ValueError): review(self.root, 'inbox/reply.json', True)
    record['anexos'][0]['nome'] = 'demo.pdf'
    path.write_text(json.dumps(record))
    self.assertEqual(review(self.root, 'inbox/reply.json')['extraidos'], 0)
    review(self.root, 'inbox/reply.json', True)
    self.assertEqual((path.parent / ('reply-' + ref) / 'demo.pdf').read_bytes(), b'a')
    with self.assertRaises(ValueError): review(self.root, 'inbox/reply.json', True)

  @unittest.skipUnless(shutil.which('gpg'), 'GnuPG ausente')
  def test_vault_dry_run_and_scope(self):
    (self.root / 'inbox/test.pdf').write_bytes(b'test')
    self.assertFalse(vault(self.root, 'inbox/test.pdf').exists())
    with self.assertRaises(ValueError): vault(self.root, 'data/pessoas.json')
