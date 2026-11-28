import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import documentos
import entrada
import genealogia as g
import onboarding


class InitialInboxTests(unittest.TestCase):
  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    self.addCleanup(self.tmp.cleanup)
    self.root = Path(self.tmp.name)
    inbox = self.root / 'inbox'
    (inbox / 'Família Silva').mkdir(parents=True)
    (inbox / '.gitkeep').write_text('')
    (inbox / 'LEIA-ME.md').write_text('instruções')
    (inbox / 'certidao.pdf').write_bytes(b'%PDF-1.4 sintetico')
    (inbox / 'certidao.pdf:Zone.Identifier').write_text('[ZoneTransfer]\nZoneId=3\n')
    (inbox / 'Família Silva/foto.png').write_bytes(b'\x89PNG\r\n\x1a\nimagem')
    (inbox / 'Família Silva/copia.png').write_bytes(b'\x89PNG\r\n\x1a\nimagem')
    (inbox / 'Família Silva/arvore.ged').write_bytes(b'0 HEAD\n1 SOUR teste\n0 TRLR\n')
    (inbox / 'anotacoes.docx').write_bytes(b'PK\x03\x04docx')
    (inbox / 'desconhecido.xyz').write_bytes(b'??')

  def tree(self, slug='familia-silva'):
    tree = self.root / 'trees' / slug
    (tree / 'data').mkdir(parents=True)
    (tree / 'inbox').mkdir()
    (tree / 'entrevista.md').write_text('Relato sintético.\n')
    data = {'pessoas': [{'id': 'p001', 'nome': {'valor': 'Pessoa sintética', 'estado': 'relato', 'fontes': [{'id': 'f001'}]}}], 'relacoes': [],
      'fontes': [{'id': 'f001', 'caminho': 'entrevista.md'}]}
    g.migrate(data, [])
    for name, content in g.outputs(data).items():
      (tree / name).write_bytes(content)
    (tree / 'data/arvore.json').write_text(json.dumps({'id': slug, 'titulo': 'Família Silva', 'raiz': 'p001', 'publicacao_autorizada': False}))
    return tree

  def snapshot(self):
    return {p.relative_to(self.root).as_posix(): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}

  def test_inventory_is_read_only_and_reports_types_and_duplicates(self):
    before = self.snapshot()
    report = entrada.inventory(self.root)
    self.assertEqual(self.snapshot(), before)
    names = {row['entrada']: row for row in report['arquivos']}
    self.assertEqual(report['total'], 6)
    self.assertNotIn('inbox/LEIA-ME.md', names)
    self.assertFalse(any('Zone.Identifier' in name for name in names))
    self.assertEqual(names['inbox/certidao.pdf']['tipo'], 'documento_pdf')
    self.assertEqual(names['inbox/Família Silva/arvore.ged']['tipo'], 'arquivo_gedcom')
    self.assertEqual(names['inbox/anotacoes.docx']['tipo'], 'documento_docx')
    self.assertEqual(names['inbox/desconhecido.xyz']['tipo'], 'nao_reconhecido')
    self.assertEqual(report['duplicados'], ['inbox/Família Silva/copia.png', 'inbox/Família Silva/foto.png'])

  def test_transfer_simulates_then_moves_verified_bytes_and_keeps_collisions(self):
    with self.assertRaisesRegex(ValueError, 'genealogia existente'):
      entrada.transfer(self.root / 'trees/inexistente', self.root)
    tree = self.tree()
    (tree / 'inbox/anotacoes.docx').write_bytes(b'outro conteudo')
    before = self.snapshot()
    preview = entrada.transfer(tree, self.root)
    self.assertEqual(self.snapshot(), before)
    self.assertEqual(preview['acao'], 'simulacao')
    self.assertEqual([m['motivo'] for m in preview['mantidos_na_raiz']], ['já existe um arquivo com esse caminho na genealogia; mantido na raiz'])
    original = (self.root / 'inbox/Família Silva/foto.png').read_bytes()
    done = entrada.transfer(tree, self.root, write=True)
    self.assertEqual(len(done['transferencias']), 5)
    self.assertEqual((tree / 'inbox/Família Silva/foto.png').read_bytes(), original)
    self.assertEqual((tree / 'inbox/anotacoes.docx').read_bytes(), b'outro conteudo')
    self.assertEqual((self.root / 'inbox/anotacoes.docx').read_bytes(), b'PK\x03\x04docx')
    self.assertFalse((self.root / 'inbox/Família Silva').exists())
    self.assertTrue((self.root / 'inbox/LEIA-ME.md').exists())
    self.assertEqual((tree / 'inbox/certidao.pdf').stat().st_mode & 0o777, 0o600)
    receipt = json.loads((tree / done['recibo']).read_text())
    self.assertEqual({m['sha256'] for m in receipt['transferencias']}, {m['sha256'] for m in done['transferencias']})
    imported = documentos.import_documents(tree, write=True)
    self.assertEqual(sorted(e['estado'] for e in imported if e['entrada'] != 'inbox/anotacoes.docx'),
      ['catalogado', 'catalogado', 'catalogado', 'duplicata_preservada', 'pendente_identificacao'])

  def test_onboarding_points_to_documents_when_inbox_has_files(self):
    text = onboarding.next_steps(self.root)
    self.assertIn(onboarding.DOCUMENTS_PROMPT, text)
    self.assertIn('6 arquivo(s) em inbox/', text)
    self.assertIn('https://www.familysearch.org', text)
    self.assertNotIn(onboarding.FIRST_PROMPT, text)
    for path in (self.root / 'inbox').rglob('*'):
      if path.is_file() and path.name not in ('.gitkeep', 'LEIA-ME.md'):
        path.unlink()
    text = onboarding.next_steps(self.root)
    self.assertIn(onboarding.DOCUMENTS_PROMPT, text)
    self.assertIn(onboarding.FIRST_PROMPT, text)


if __name__ == '__main__':
  unittest.main()
