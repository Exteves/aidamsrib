from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import criar_arvore
import dna
import genealogia as g


class DnaTests(unittest.TestCase):
  def setUp(self):
    temp = tempfile.TemporaryDirectory()
    self.addCleanup(temp.cleanup)
    self.root = Path(temp.name) / 'demo'
    criar_arvore.create(self.root, 'Exemplo', 'Sol', write=True)
    self.kit = {'id': 'd01', 'pessoa': 'p001', 'ramo': 'materno', 'laboratorio': 'Genera'}
    self.match = {'id': 'm01', 'nome': 'Lua', 'email': 'lua@example.org', 'portal': 'Genera', 'data': '2026-04-01'}

  def test_private_contacts_create_tasks_once(self):
    plan = [{**self.kit, 'pistas': [self.match, {**self.match, 'id': 'm02', 'portal': 'GEDmatch', 'nome': 'Outra', 'email': 'outra@example.org'}]},
      {**self.kit, 'id': 'd02', 'ramo': 'paterno'}]
    dna.update(self.root, plan)
    self.assertFalse((self.root / dna.REGISTER).exists())
    dna.update(self.root, plan, True)
    head = (self.root / '.history/HEAD').read_bytes()
    dna.update(self.root, plan, True)
    self.assertEqual(head, (self.root / '.history/HEAD').read_bytes())
    self.assertEqual(len(g.load(self.root / dna.REGISTER)), 2)
    data = g.read_tree(self.root)
    self.assertEqual(len(data['tarefas']), 2)
    self.assertNotIn(b'example.org', g.encode(data))
    self.assertNotIn(b'Lua', g.encode(data))
    self.assertEqual(len(data['pessoas']), 1)
    g.validate(data, self.root)

  def test_csv_and_external_kit_are_bound_to_one_test(self):
    path = self.root / 'research/dna/demo.csv'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('synthetic,fixture\n')
    kit = {**self.kit, 'csv': 'research/dna/demo.csv', 'gedmatch': 'EXAMPLE'}
    dna.update(self.root, [kit], True)
    for update in [{'csv': kit['csv']}, {'gedmatch': 'example'}, {'pessoa': 'missing'}, {'csv': '../other.csv'}]:
      with self.assertRaises(ValueError):
        dna.update(self.root, [{**self.kit, 'id': 'd02', **update}], True)
    path.write_text('changed')
    with self.assertRaises(ValueError):
      dna.update(self.root, [kit], True)
    self.assertEqual(len(g.load(self.root / dna.REGISTER)), 1)
