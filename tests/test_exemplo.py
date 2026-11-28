from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import exemplo
import genealogia as g


class ExampleTreeTests(unittest.TestCase):
  def test_committed_example_matches_generator_and_validates(self):
    with tempfile.TemporaryDirectory() as temp:
      names = exemplo.write(Path(temp))
      for name in names:
        self.assertEqual((Path(temp) / name).read_bytes(), (exemplo.EXAMPLE / name).read_bytes(), name)
    committed = {p.relative_to(exemplo.EXAMPLE).as_posix() for p in exemplo.EXAMPLE.rglob('*') if p.is_file()}
    self.assertEqual(committed, set(names))
    data = g.read_tree(exemplo.EXAMPLE)
    g.validate(data, exemplo.EXAMPLE)
    self.assertTrue(all(exemplo.NOTICE in p['observacoes'] or p['id'] == 'p009' for p in data['pessoas']))

  def test_install_refuses_real_tree(self):
    with tempfile.TemporaryDirectory() as temp:
      root = Path(temp)
      original = exemplo.ROOT, exemplo.EXAMPLE
      try:
        exemplo.ROOT = root
        exemplo.EXAMPLE = root / 'examples/familia-exemplo'
        exemplo.write(exemplo.EXAMPLE)
        target = root / 'trees/familia-exemplo'
        target.parent.mkdir()
        exemplo.install(target)
        self.assertTrue((target / 'data/arvore.json').is_file())
        with self.assertRaises(ValueError):
          exemplo.install(target)
        exemplo.install(target, force=True)
        (target / 'data/arvore.json').write_bytes(g.encode({'id': 'familia-exemplo', 'observacao': 'árvore real'}))
        with self.assertRaises(ValueError):
          exemplo.install(target, force=True)
        with self.assertRaises(ValueError):
          exemplo.install(root / 'outro')
      finally:
        exemplo.ROOT, exemplo.EXAMPLE = original


if __name__ == '__main__':
  unittest.main()
