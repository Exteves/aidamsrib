from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import criar_arvore
import entrada
import esquemas
import genealogia as g
import migracoes


class CreateTreeTests(unittest.TestCase):
  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    self.addCleanup(self.tmp.cleanup)
    self.root = Path(self.tmp.name) / 'trees/familia-silva'

  def create(self, **extra):
    return criar_arvore.create(self.root, 'Família Silva', 'Maria da Silva', informant='Maria da Silva', write=True, **extra)

  def test_simulation_writes_nothing(self):
    revision, names = criar_arvore.create(self.root, 'Família Silva', 'Maria da Silva')
    self.assertIsNone(revision)
    self.assertIn('data/arvore.json', names)
    self.assertFalse(self.root.exists())

  def test_created_tree_is_valid_private_and_has_history(self):
    revision, _ = self.create(scope='Ascendência materna')
    data = g.read_tree(self.root)
    g.validate(data, self.root)
    self.assertEqual(esquemas.validate_tree(self.root), [])
    self.assertEqual(data['arvore'], {**data['arvore'], 'id': 'familia-silva', 'raiz': 'p001', 'titulo': 'Família Silva',
      'escopo': 'Ascendência materna', 'publicacao_autorizada': False, 'formato_dados': migracoes.FORMAT})
    self.assertEqual(data['pessoas'][0]['nome']['estado'], 'relato')
    self.assertEqual(data['fontes'][0]['caminho'], 'entrevista.md')
    self.assertNotIn('sha256', data['fontes'][0], 'entrevista.md keeps changing; a hash would break validation')
    self.assertIn('Informante: Maria da Silva', (self.root / 'entrevista.md').read_text())
    for folder in criar_arvore.FOLDERS:
      self.assertEqual((self.root / folder).stat().st_mode & 0o777, 0o700, folder)
    self.assertEqual((self.root / 'data/pessoas.json').stat().st_mode & 0o777, 0o600)
    self.assertEqual(migracoes.status(self.root)['pendentes'], [])
    manifest = g.load(self.root / '.history' / revision / 'revisao.json')
    self.assertIn('data/arvore.json', manifest['arquivos'])
    # Editing the interview afterwards keeps the tree valid.
    with (self.root / 'entrevista.md').open('a') as stream:
      stream.write('\n- Pai: João da Silva (relato)\n')
    g.validate(g.read_tree(self.root), self.root)

  def test_created_tree_receives_the_initial_inbox(self):
    self.create()
    project = Path(self.tmp.name)
    (project / 'inbox').mkdir()
    (project / 'inbox/certidao.pdf').write_bytes(b'%PDF')
    (project / 'inbox/.upload-3f2a.part').write_bytes(b'interrompido')
    self.assertEqual([p.name for p in entrada.entries(project / 'inbox')], ['certidao.pdf'])
    report = entrada.transfer(self.root.resolve(), Path(self.tmp.name).resolve(), write=True)
    self.assertEqual(len(report['transferencias']), 1)
    self.assertEqual((self.root / 'inbox/certidao.pdf').read_bytes(), b'%PDF')

  def test_refuses_existing_paths_and_invalid_input(self):
    self.create()
    with self.assertRaisesRegex(ValueError, 'Caminho já existente'):
      self.create()
    for tree_id, title, name, message in (('Familia_X', 't', 'n', 'Identificador inválido'), ('ok', ' ', 'n', 'título'), ('ok', 't', '', 'pessoa raiz')):
      with self.subTest(tree_id=tree_id), self.assertRaisesRegex(ValueError, message):
        criar_arvore.create(Path(self.tmp.name) / tree_id, title, name)

  def test_cli(self):
    self.assertEqual(criar_arvore.main(['--arvore', str(self.root), '--titulo', 'Família Silva', '--raiz', 'Maria']), 0)
    self.assertFalse(self.root.exists())
    self.assertEqual(criar_arvore.main(['--arvore', str(self.root), '--titulo', 'Família Silva', '--raiz', 'Maria', '--gravar']), 0)
    self.assertEqual(criar_arvore.main(['--arvore', str(self.root), '--titulo', 'Família Silva', '--raiz', 'Maria', '--gravar']), 1)


class SourceLocationTests(unittest.TestCase):
  def test_every_source_needs_a_file_or_an_online_record(self):
    with tempfile.TemporaryDirectory() as tmp:
      root = Path(tmp) / 'trees/familia-silva'
      criar_arvore.create(root, 'Família Silva', 'Maria', write=True)
      data = g.read_tree(root)
      data['fontes'].append({'id': 'f002', 'titulo': 'Certidão citada, ainda não obtida'})
      with self.assertRaisesRegex(ValueError, 'f002: fonte sem caminho nem url'):
        g.validate(data, root)
      data['fontes'][-1]['url'] = 'https://www.familysearch.org/ark:/61903/1:1:XXXX'
      g.validate(data, root)


if __name__ == '__main__':
  unittest.main()
