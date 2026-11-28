import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import exemplo
import genealogia as g
import migracoes


class DataFormatTests(unittest.TestCase):
  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    self.addCleanup(self.tmp.cleanup)
    self.root = Path(self.tmp.name) / 'arvore'
    exemplo.write(self.root)

  def set_format(self, value):
    path = self.root / 'data/arvore.json'
    tree = g.load(path)
    if value is None:
      tree.pop('formato_dados', None)
    else:
      tree['formato_dados'] = value
    path.write_bytes(g.encode(tree))

  def test_current_tree_has_nothing_pending(self):
    self.assertEqual(migracoes.status(self.root), {'formato_registrado': migracoes.FORMAT, 'formato_atual': migracoes.FORMAT, 'pendentes': [], 'registro_pendente': False})

  def test_unversioned_tree_only_records_the_format(self):
    self.set_format(None)
    self.assertTrue(migracoes.status(self.root)['registro_pendente'])
    report = migracoes.migrate(self.root, write=True)
    self.assertIn('revisao_formato', report)
    self.assertEqual(g.load(self.root / 'data/arvore.json')['formato_dados'], migracoes.FORMAT)
    self.assertFalse(migracoes.status(self.root)['registro_pendente'])

  def test_legacy_layout_and_storage_are_migrated_in_order(self):
    self.set_format(None)
    people = self.root / 'data/pessoas.json'
    people.write_text(json.dumps(g.load(people)))  # Non-canonical JSON: storage step must rewrite it.
    shutil.move(self.root / 'data', self.root / 'dados')
    state = migracoes.status(self.root)
    self.assertEqual(state['pendentes'][0], 'diretorios')
    self.assertEqual(migracoes.migrate(self.root)['acao'], 'simulacao')
    self.assertTrue((self.root / 'dados').is_dir())
    report = migracoes.migrate(self.root, write=True)
    self.assertEqual([step['id'] for step in report['etapas']], ['diretorios', 'armazenamento'])
    self.assertEqual(report['pendentes'], [])
    self.assertEqual(people.read_bytes(), g.encode(g.load(people)))
    g.validate(g.read_tree(self.root), self.root)

  def test_newer_format_is_refused(self):
    self.set_format(migracoes.FORMAT + 1)
    with self.assertRaisesRegex(ValueError, 'mais novo'):
      migracoes.status(self.root)


if __name__ == '__main__':
  unittest.main()
