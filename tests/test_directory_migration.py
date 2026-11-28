"""Directory migration preserves original evidence and historical snapshots."""
import io
import tarfile
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import genealogia as g
import backup
from directory_layout import translated_path, translate_references
from migrate_directories import migrate


class DirectoryMigrationTests(unittest.TestCase):
  def test_old_source_inbox_becomes_inbox_and_references_follow(self):
    import doctor
    import documentos
    with tempfile.TemporaryDirectory() as temp:
      root = Path(temp)
      (root / 'data').mkdir()
      audio = root / 'source/Família Exemplo/voz.m4a'
      audio.parent.mkdir(parents=True)
      audio.write_bytes(b'\x00\x00\x00\x18ftypM4A audio')
      (root / 'entrevista.md').write_text('Relato.\n')
      data = {'pessoas': [{'id': 'p001', 'nome': {'valor': 'Pessoa fictícia', 'estado': 'relato', 'fontes': [{'id': 'f001'}]}}], 'relacoes': [],
        'fontes': [{'id': 'f001', 'caminho': 'entrevista.md'}, {'id': 'f002', 'caminho': 'source/Família Exemplo/voz.m4a', 'caminho_entrada': 'source/Família Exemplo/voz.m4a'}]}
      g.migrate(data, [])
      for name, content in g.outputs(data).items():
        (root / name).write_bytes(content)
      self.assertEqual(g.safe_path(root, 'source/Família Exemplo/voz.m4a'), audio.resolve())
      with self.assertRaisesRegex(ValueError, 'Pasta antiga source/'):
        documentos.import_documents(root)
      report = doctor.diagnose(root, Path(temp) / 'backups', check_tools=False)
      self.assertTrue(any(f['codigo'] == 'entrada_antiga' for f in report['verificacoes']))
      migrate(root, write=True)
      self.assertFalse((root / 'source').exists())
      moved = root / 'inbox/Exemplo Family/voz.m4a'
      self.assertTrue(moved.is_file())
      source = next(s for s in g.read_tree(root)['fontes'] if s['id'] == 'f002')
      self.assertEqual(source['caminho'], 'inbox/Exemplo Family/voz.m4a')
      self.assertEqual(source['caminho_entrada'], 'source/Família Exemplo/voz.m4a')
      self.assertEqual(g.safe_path(root, source['caminho_entrada']), moved.resolve())
      self.assertEqual(translated_path('source/a.pdf'), 'inbox/a.pdf')
      self.assertEqual(translated_path('sources/f001/a.pdf'), 'sources/f001/a.pdf')
      self.assertEqual(translate_references('sources/f001 e source/x.pdf'), 'sources/f001 e inbox/x.pdf')

  def fixture(self, root):
    (root / 'dados').mkdir()
    original = root / 'fontes/f001/recortes/original.json'
    original.parent.mkdir(parents=True)
    content = b'{"caminho":"fontes/registro-original.pdf","texto":"Relato original"}'
    original.write_bytes(content)
    data = {'pessoas': [{'id': 'p001', 'nome': {'valor': 'Pessoa fictícia', 'estado': 'relato', 'fontes': []}}], 'relacoes': [], 'fontes': [{'id': 'f001', 'caminho': 'fontes/f001/recortes/original.json', 'sha256': g.digest(content), 'url': 'https://example.org/fontes/arquivo'}]}
    for name, value in data.items():
      (root / 'dados' / (name + '.json')).write_bytes(g.encode(value))
    snapshot = root / '.historico/old/antes/dados/pessoas.json'
    snapshot.parent.mkdir(parents=True)
    snapshot.write_bytes(g.encode(data['pessoas']))
    (root / 'source/Família Exemplo').mkdir(parents=True)
    return content, snapshot.read_bytes()

  def test_dry_run_preservation_history_and_idempotence(self):
    with tempfile.TemporaryDirectory() as directory:
      root = Path(directory)
      content, snapshot = self.fixture(root)
      before = {str(p.relative_to(root)): p.read_bytes() for p in root.rglob('*') if p.is_file()}
      self.assertEqual(migrate(root)['acao'], 'simulacao')
      self.assertEqual(before, {str(p.relative_to(root)): p.read_bytes() for p in root.rglob('*') if p.is_file()})
      result = migrate(root, True)
      self.assertEqual(result['acao'], 'migrada')
      self.assertEqual((root / 'sources/f001/excerpts/original.json').read_bytes(), content)
      self.assertEqual((root / '.history/old/before/data/pessoas.json').read_bytes(), snapshot)
      self.assertTrue((root / 'inbox/Exemplo Family').is_dir())
      data = g.read_tree(root)
      self.assertEqual(data['fontes'][0]['caminho'], 'sources/f001/excerpts/original.json')
      self.assertEqual(data['fontes'][0]['url'], 'https://example.org/fontes/arquivo')
      g.validate(data, root)
      self.assertEqual(g.safe_path(root, 'fontes/f001/recortes/original.json'), (root / 'sources/f001/excerpts/original.json').resolve())
      self.assertEqual(migrate(root, True)['acao'], 'nenhuma')

  def test_conflicts_and_failed_validation_do_not_move_evidence(self):
    with tempfile.TemporaryDirectory() as directory:
      root = Path(directory)
      self.fixture(root)
      (root / 'data').mkdir()
      with self.assertRaisesRegex(ValueError, 'Destino já existe'):
        migrate(root, True)
      (root / 'data').rmdir()
      people = root / 'dados/pessoas.json'
      people.write_bytes(g.encode([{'id': 'p001', 'nome': {}}]))
      with self.assertRaises(ValueError):
        migrate(root, True)
      self.assertTrue((root / 'fontes/f001/recortes/original.json').exists())
      self.assertTrue((root / 'dados').is_dir())
      self.assertFalse((root / 'sources').exists())

  def test_translation_changes_directories_only(self):
    self.assertEqual(translated_path('fontes/fontes.json'), 'sources/fontes.json')
    self.assertEqual(translate_references('Ver fontes/f001/a.pdf e https://example.org/fontes/a.pdf'), 'Ver sources/f001/a.pdf e https://example.org/fontes/a.pdf')
    value = {'fontes': [{'caminho': 'fontes/f001/recortes/recortes.json'}], 'nome': 'Família da Silva'}
    self.assertEqual(translate_references(value), {'fontes': [{'caminho': 'sources/f001/excerpts/recortes.json'}], 'nome': 'Família da Silva'})

  def test_legacy_backup_restores_to_english_without_changing_original_bytes(self):
    with tempfile.TemporaryDirectory() as directory:
      base = Path(directory)
      root = base / 'tree'
      root.mkdir()
      content, snapshot = self.fixture(root)
      files, folders = backup.scan(root)
      archive = base / 'legacy.tar.gz'
      manifest = {'versao': 1, 'arvore': 'tree', 'arquivos': files, 'diretorios': folders}
      with tarfile.open(archive, 'w:gz') as tar:
        for name in files:
          tar.add(root / name, arcname='arvore/' + name, recursive=False)
        raw = g.encode(manifest)
        info = tarfile.TarInfo('manifesto.json')
        info.size = len(raw)
        tar.addfile(info, io.BytesIO(raw))
      checksum = backup.sha_file(archive)
      archive.with_name(archive.name + '.sha256').write_text(checksum + '  ' + archive.name)
      backup.verify(archive)
      restored = base / 'restored'
      backup.restore(archive, restored, True)
      self.assertEqual((restored / 'sources/f001/excerpts/original.json').read_bytes(), content)
      self.assertEqual((restored / '.history/old/before/data/pessoas.json').read_bytes(), snapshot)
      self.assertFalse((restored / 'dados').exists())
      self.assertEqual(backup.sha_file(archive), checksum)


if __name__ == '__main__':
  unittest.main()
