import contextlib
import io
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parents[1] / 'scripts'))
import documentos as d
import genealogia as g


def pdf_fixture():
  text = b'BT /F1 18 Tf 30 180 Td (Documento sintetico de teste genealogico. Ana nasceu em 1920.) Tj ET'
  objects = [b'<< /Type /Catalog /Pages 2 0 R >>', b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>', b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 600 300] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>', b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>', b'<< /Length ' + str(len(text)).encode() + b' >>\nstream\n' + text + b'\nendstream']
  output = b'%PDF-1.4\n'; offsets = [0]
  for i, obj in enumerate(objects, 1):
    offsets.append(len(output)); output += str(i).encode() + b' 0 obj\n' + obj + b'\nendobj\n'
  start = len(output)
  output += b'xref\n0 6\n0000000000 65535 f \n' + b''.join(f'{n:010d} 00000 n \n'.encode() for n in offsets[1:])
  return output + f'trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n'.encode()


class PrivatePythonTests(unittest.TestCase):
  def test_audio_reexecutes_under_the_private_environment(self):
    with tempfile.TemporaryDirectory() as tmp:
      env = Path(tmp) / '.venv'
      (env / 'bin').mkdir(parents=True)
      (env / 'bin/python').write_text('')
      argv = ['--arvore', tmp, 'audio', '--fonte', 'f001']
      with patch.object(d.python_env, 'ENV', env), patch.object(d.python_env, 'PYTHON', env / 'bin/python'):
        with patch.object(d.sys, 'prefix', '/usr'), patch.object(d.os, 'execv', side_effect=SystemExit(0)) as execv:
          self.assertTrue(d.needs_private_python())
          with self.assertRaises(SystemExit):
            d.main(argv)
        self.assertEqual(execv.call_args.args[1], [str(env / 'bin/python'), str(Path(d.__file__).resolve()), *argv])
        with patch.object(d.sys, 'prefix', str(env)):
          self.assertFalse(d.needs_private_python())


class DocumentTests(unittest.TestCase):
  def setUp(self):
    self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
    self.root = Path(self.temp.name)
    (self.root / 'data').mkdir(); (self.root / 'inbox').mkdir()
    self.data = {'pessoas': [], 'relacoes': [], 'fontes': []}
    g.migrate(self.data, [])
    for name, content in g.outputs(self.data).items(): (self.root / name).write_bytes(content)
    self.quiet = contextlib.redirect_stdout(io.StringIO()); self.quiet.__enter__(); self.addCleanup(self.quiet.__exit__, None, None, None)

  def import_pdf(self):
    content = pdf_fixture(); (self.root / 'inbox/certidao.pdf').write_bytes(content)
    d.import_documents(self.root, True)
    return g.load(self.root / 'data/fontes.json')[0], content

  def test_import_dry_run_duplicates_unknown_files_and_undo(self):
    content = pdf_fixture()
    for name in ['a.pdf', 'b.pdf']: (self.root / 'inbox' / name).write_bytes(content)
    (self.root / 'inbox/desconhecido.bin').write_bytes(b'unknown')
    before = (self.root / 'data/fontes.json').read_bytes()
    d.import_documents(self.root)
    self.assertEqual((self.root / 'data/fontes.json').read_bytes(), before)
    d.import_documents(self.root, True)
    sources = g.load(self.root / 'data/fontes.json')
    self.assertEqual(len(sources), 1)
    self.assertEqual((self.root / sources[0]['caminho']).read_bytes(), content)
    self.assertFalse((self.root / 'inbox/a.pdf').exists())
    self.assertTrue((self.root / 'inbox/b.pdf').exists())
    self.assertTrue((self.root / 'inbox/desconhecido.bin').exists())
    revisions = list((self.root / '.history').glob('*/revisao.json'))
    # Repeated imports are idempotent, including duplicate-input ledger entries.
    d.import_documents(self.root, True)
    self.assertEqual(len(list((self.root / '.history').glob('*/revisao.json'))), len(revisions))
    result = subprocess.run([sys.executable, g.__file__, '--arvore', str(self.root), 'desfazer', '--revisao', revisions[0].parent.name, '--gravar'], capture_output=True)
    self.assertEqual(result.returncode, 0, result.stderr)
    self.assertEqual((self.root / 'inbox/a.pdf').read_bytes(), content)
    self.assertFalse((self.root / sources[0]['caminho']).exists())

  def test_same_filename_different_content_has_distinct_id(self):
    self.import_pdf()
    (self.root / 'inbox/certidao.pdf').write_bytes(pdf_fixture() + b'\n% outro original')
    d.import_documents(self.root, True)
    self.assertEqual(len(g.load(self.root / 'data/fontes.json')), 2)

  def test_symlink_and_invalid_signature_are_not_imported(self):
    outside = self.root / 'outside.pdf'; outside.write_bytes(pdf_fixture())
    (self.root / 'inbox/link.pdf').symlink_to(outside)
    (self.root / 'inbox/falso.pdf').write_bytes(b'not PDF')
    entries = d.import_documents(self.root, True)
    self.assertEqual(len(g.load(self.root / 'data/fontes.json')), 0)
    self.assertEqual(len(entries), 2)

  @unittest.skipUnless(shutil.which('pdftotext') and shutil.which('pdftoppm'), 'Poppler não instalado')
  def test_real_text_pdf_processing_preserves_original_and_is_idempotent(self):
    source, content = self.import_pdf()
    d.process_pdf(self.root, source['id'])
    self.assertNotIn('processamento_documental', g.load(self.root / 'data/fontes.json')[0])
    manifest = d.process_pdf(self.root, source['id'], write=True)
    self.assertEqual(manifest['estado'], 'processado_nao_revisado')
    self.assertEqual(manifest['paginas_processadas'][0]['metodo'], 'texto_existente')
    self.assertEqual((self.root / source['caminho']).read_bytes(), content)
    for item in manifest['arquivos']: self.assertEqual(g.digest((self.root / item['caminho']).read_bytes()), item['sha256'])
    n = len(list((self.root / '.history').glob('*/revisao.json')))
    d.process_pdf(self.root, source['id'], write=True)
    self.assertEqual(len(list((self.root / '.history').glob('*/revisao.json'))), n)

  @unittest.skipUnless(shutil.which('pdftotext'), 'Poppler não instalado')
  def test_render_failure_is_recorded_without_claiming_success(self):
    source, content = self.import_pdf(); real = d.run_tool
    def fail(command, *args, **kwargs):
      if command[0] == 'pdftoppm': raise ValueError('falha de renderização simulada')
      return real(command, *args, **kwargs)
    with patch.object(d, 'run_tool', side_effect=fail):
      with self.assertRaisesRegex(ValueError, 'Processamento falhou'): d.process_pdf(self.root, source['id'], write=True)
    stored = g.load(self.root / 'data/fontes.json')[0]
    self.assertEqual(stored['processamento_documental']['estado'], 'falhou')
    self.assertEqual((self.root / source['caminho']).read_bytes(), content)

  @unittest.skipUnless(shutil.which('ocrmypdf') and shutil.which('pdftoppm'), 'Ferramentas OCR não instaladas')
  def test_real_scanned_pdf_uses_ocr_and_keeps_original(self):
    try:
      from PIL import Image
    except ImportError:
      self.skipTest('Pillow indisponível para fixture digitalizada')
    text_file = self.root / 'fixture.pdf'; text_file.write_bytes(pdf_fixture())
    d.run_tool(['pdftoppm', '-singlefile', '-r', '150', '-png', str(text_file), str(self.root / 'scan')])
    target = self.root / 'inbox/digitalizado.pdf'
    with Image.open(self.root / 'scan.png') as image:
      image.convert('RGB').save(target, 'PDF', resolution=150)
    original = target.read_bytes()
    d.import_documents(self.root, True)
    source = g.load(self.root / 'data/fontes.json')[0]
    manifest = d.process_pdf(self.root, source['id'], write=True)
    self.assertEqual(manifest['paginas_processadas'][0]['metodo'], 'ocr')
    self.assertGreater(manifest['paginas_processadas'][0]['caracteres_texto'], 20)
    self.assertEqual(manifest['revisao_visual'], 'pendente')
    self.assertEqual((self.root / source['caminho']).read_bytes(), original)

  @unittest.skipUnless(shutil.which('ocrmypdf') and shutil.which('pdftoppm'), 'Ferramentas OCR não instaladas')
  def test_photographed_image_is_ocrd_without_touching_the_original(self):
    try:
      from PIL import Image
    except ImportError:
      self.skipTest('Pillow indisponível para fixture fotografada')
    text_file = self.root / 'fixture.pdf'; text_file.write_bytes(pdf_fixture())
    d.run_tool(['pdftoppm', '-singlefile', '-r', '150', '-png', str(text_file), str(self.root / 'scan')])
    with Image.open(self.root / 'scan.png') as image:
      image.convert('RGB').save(self.root / 'inbox/foto certidao.jpg', 'JPEG', quality=90)
    (self.root / 'inbox/manuscrito.png').write_bytes((self.root / 'scan.png').read_bytes())
    d.import_documents(self.root, True)
    photo, manuscript = sorted(g.load(self.root / 'data/fontes.json'), key=lambda s: s['caminho'].endswith('.png'))
    original = (self.root / photo['caminho']).read_bytes()
    self.assertIsNotNone(d.process_pdf(self.root, photo['id']))
    self.assertFalse((self.root / f'sources/{photo["id"]}/processing').exists(), 'simulation writes nothing')
    manifest = d.process_pdf(self.root, photo['id'], write=True)
    self.assertEqual((manifest['formato_original'], manifest['total_paginas']), ('imagem', 1))
    page = manifest['paginas_processadas'][0]
    self.assertEqual((page['metodo'], page['estado']), ('ocr', 'pendente_revisao_visual'))
    folder = self.root / manifest['arquivos'][0]['caminho'].rsplit('/', 1)[0]
    # pdftotext -layout keeps page positions, so OCR spacing varies between Tesseract versions.
    self.assertIn('Ana nasceu em 1920', ' '.join((folder / 'pagina-0001.txt').read_text().split()))
    self.assertEqual((folder / 'pagina-0001.original.txt').read_text(), '')
    self.assertTrue((folder / 'pagina-0001.png').is_file())
    self.assertEqual((self.root / photo['caminho']).read_bytes(), original)
    handwritten = d.process_pdf(self.root, manuscript['id'], manuscript=True, write=True)
    self.assertEqual(handwritten['paginas_processadas'][0]['metodo'], 'analise_visual_necessaria')
    self.assertNotIn('tesseract', handwritten['ferramentas'])
    g.validate(g.read_tree(self.root), self.root)

  @unittest.skipUnless(shutil.which('pdfinfo'), 'Poppler não instalado')
  def test_unreadable_pdf_records_failure_and_keeps_bytes(self):
    content = b'%PDF-1.4\nconteudo corrompido'
    (self.root / 'inbox/corrompido.pdf').write_bytes(content)
    d.import_documents(self.root, True)
    source = g.load(self.root / 'data/fontes.json')[0]
    with self.assertRaises(ValueError): d.process_pdf(self.root, source['id'], write=True)
    updated = g.load(self.root / 'data/fontes.json')[0]['processamento_documental']
    self.assertEqual(updated['estado'], 'falhou')
    self.assertEqual(g.load(self.root / updated['manifesto'])['etapa'], 'pdfinfo')
    self.assertEqual((self.root / source['caminho']).read_bytes(), content)

  def test_page_limits_and_collection_validation(self):
    self.assertEqual(d.selected_pages('1,3-4', 5), [1, 3, 4])
    for value in ['0', '1-99', '../2', '4-1']:
      with self.assertRaises(ValueError): d.selected_pages(value, 100)
    capture = {'versao': 1, 'portal': 'familysearch', 'consultado_em': '2026-10-19T00:00:00Z', 'estado': 'incompleta', 'paginas': [], 'detalhes': [], 'erros': [{'url': 'https://www.familysearch.org/en/tree/person/details/ABCD-123', 'motivo': 'timeout'}]}
    file = self.root / 'data/coleta.json'; file.write_bytes(g.encode(capture))
    d.register_collection(self.root, file, True)
    self.assertEqual(g.load(self.root / 'data/fontes.json')[0]['estado_coleta'], 'incompleta')
    capture['estado'] = 'completa_no_escopo'; file.write_bytes(g.encode(capture))
    with self.assertRaisesRegex(ValueError, 'com erros'): d.register_collection(self.root, file, True)


if __name__ == '__main__': unittest.main()
