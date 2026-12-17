import contextlib
import copy
import io
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import alertas
import backup
import doctor
import documentos as d
import genealogia as g
import lotes_documentais as batches
import revisar


def pdf_pages(count=3):
  kids = ' '.join(f'{4 + i * 2} 0 R' for i in range(count))
  objects = [b'<< /Type /Catalog /Pages 2 0 R >>', f'<< /Type /Pages /Kids [{kids}] /Count {count} >>'.encode(), b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
  for i in range(count):
    pageid = 4 + i * 2
    objects.append(f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 600 300] /Resources << /Font << /F1 3 0 R >> >> /Contents {pageid + 1} 0 R >>'.encode())
    text = f'BT /F1 18 Tf 30 180 Td (Documento sintetico de teste genealogico pagina {i+1}.) Tj ET'.encode()
    objects.append(b'<< /Length ' + str(len(text)).encode() + b' >>\nstream\n' + text + b'\nendstream')
  out, offsets = b'%PDF-1.4\n', [0]
  for i, obj in enumerate(objects, 1):
    offsets.append(len(out))
    out += str(i).encode() + b' 0 obj\n' + obj + b'\nendobj\n'
  start = len(out)
  out += f'xref\n0 {len(objects)+1}\n0000000000 65535 f \n'.encode()
  out += b''.join(f'{n:010d} 00000 n \n'.encode() for n in offsets[1:])
  return out + f'trailer\n<< /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n'.encode()


def person(pid, birth, name='Pessoa Fictícia', place='Lugar, Brasil'):
  return {'id': pid, 'nome': {'valor': name, 'estado': 'relato', 'fontes': [{'id': 'f1'}]},
    'nascimento': {'data': {'valor': birth, 'fontes': [{'id': 'f1'}]}, 'local': {'valor': place, 'fontes': [{'id': 'f1'}]}}}


class AlertTests(unittest.TestCase):
  def test_partial_dates_and_parental_age_without_automatic_merges(self):
    data = {'pessoas': [person('p1', '1900', 'Primeira Pessoa'), person('p2', '1909', 'Segunda Pessoa')],
      'relacoes': [{'id': 'r1', 'tipo': 'filiacao', 'progenitor': 'p1', 'filho': 'p2', 'fontes': [{'id': 'f1'}]}]}
    before = copy.deepcopy(data)
    result = alertas.analyze(data)
    self.assertEqual([a['tipo'] for a in result['alertas']], ['idade_parental_incomum'])
    self.assertEqual(result['alertas'][0]['fontes'], ['f1'])
    self.assertEqual(data, before)
    data['relacoes'][0]['natureza'] = 'adotiva'
    self.assertEqual(alertas.analyze(data)['alertas'], [])

  def test_duplicates_require_context_and_surname_never_suffices(self):
    data = {'pessoas': [person('p1', '1900-01-01'), person('p2', '1900')], 'relacoes': []}
    self.assertEqual(alertas.analyze(data)['alertas'][0]['tipo'], 'possivel_duplicata')
    data['pessoas'][1]['nome']['valor'] = 'Outra Fictícia'
    self.assertEqual(alertas.analyze(data)['alertas'], [])
    data['pessoas'][1]['nome']['valor'] = 'Pessoa Fictícia'
    data['pessoas'][1]['nascimento']['local']['valor'] = 'Outro lugar'
    self.assertEqual(alertas.analyze(data)['alertas'], [])

  def test_late_registration_and_chronology_keep_event_dates(self):
    p = person('p1', '1900-01-01')
    p['eventos'] = [{'tipo': 'registro_nascimento', 'data': '1910-01-01', 'fontes': [{'id': 'f1'}]}, {'tipo': 'batismo', 'data': '1899', 'fontes': [{'id': 'f1'}]}]
    result = alertas.analyze({'pessoas': [p], 'relacoes': []})
    self.assertEqual({a['tipo'] for a in result['alertas']}, {'registro_tardio', 'batismo_antes_nascimento'})
    self.assertEqual(p['nascimento']['data']['valor'], '1900-01-01')
    self.assertIsNone(alertas.interval('cerca de 1900'))
    self.assertEqual(alertas.interval('1900')[1].isoformat(), '1900-12-31')


class TreeTests(unittest.TestCase):
  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    self.addCleanup(self.tmp.cleanup)
    self.root = Path(self.tmp.name) / 'tree'
    (self.root / 'data').mkdir(parents=True)
    (self.root / 'inbox').mkdir()
    self.data = {'pessoas': [], 'relacoes': [], 'fontes': []}
    g.migrate(self.data, [])
    self.save(self.data)
    self.quiet = contextlib.redirect_stdout(io.StringIO())
    self.quiet.__enter__()
    self.addCleanup(self.quiet.__exit__, None, None, None)

  def save(self, data):
    for name, content in g.outputs(data).items():
      (self.root / name).write_bytes(content)

  def pdf(self, pages=3):
    (self.root / 'inbox/doc.pdf').write_bytes(pdf_pages(pages))
    d.import_documents(self.root, write=True)
    return g.read_tree(self.root)['fontes'][0]


@unittest.skipUnless(shutil.which('pdfinfo'), 'Poppler ausente')
class ReviewTests(TreeTests):
  def fixture(self):
    import pesquisa
    source = self.pdf(1)
    data = g.read_tree(self.root)
    data['pessoas'] = [person('p1', '1900')]
    data['pessoas'][0]['nome'] = {'valor': 'Pessoa Fictícia', 'estado': 'documentado', 'fontes': [{'id': source['id']}]}
    data['pessoas'][0]['nascimento'] = {}
    data = pesquisa.seed(data)
    self.save(data)
    (self.root / 'sources/crop.png').write_bytes(b'Image fixture: not a real documentary review')
    crop = {'id': 'c1', 'fonte': source['id'], 'pagina_pdf': 1, 'estado': 'revisado', 'descricao': 'Trecho de teste', 'localizador': 'Linha 1',
      'caminho': 'sources/crop.png', 'sha256_recorte': g.digest((self.root / 'sources/crop.png').read_bytes()), 'sha256_original': g.digest((self.root / source['caminho']).read_bytes()), 'relacoes': [],
      'regiao_pixels': [0, 0, 10, 10], 'dimensoes_origem': {'largura': 20, 'altura': 20}}
    (self.root / 'data/recortes.json').write_bytes(g.encode([crop]))
    return data['afirmacoes'][0]['id']

  def test_workbench_links_a_reviewed_excerpt_after_visual_confirmation(self):
    import workbench
    aid = self.fixture()
    (self.root / 'data/arvore.json').write_bytes(g.encode({'id': 'tree', 'raiz': 'p1', 'titulo': 'Árvore de teste', 'publicacao_autorizada': False}))
    form = workbench.form_for(self.root, aid)
    self.assertEqual(form['recortes'][0]['id'], 'c1')
    citation = dict(form['citacoes'][0], conferido=True, responsavel='Revisor fictício', conhecimento='direto',
      localizador='Linha 1', transcricao='Pessoa Fictícia', pagina_pdf=1)
    row = {'tipo': 'revisao', 'id': aid, 'base': form['base'], 'concluir': True, 'citacoes': [citation]}
    with self.assertRaisesRegex(ValueError, 'recorte'): workbench.execute(self.root, row)
    citation['recortes'] = ['c1']
    preview = workbench.execute(self.root, row)
    workbench.execute(self.root, row, True, preview['simulacao'])
    data = g.read_tree(self.root)
    self.assertEqual(data['afirmacoes'][0]['estado'], 'revisada')
    self.assertFalse(workbench.review_list(data))
    self.assertEqual(g.load(self.root / workbench.DESK)['qualidade'][aid][0]['conhecimento'], 'direto')

  def test_draft_never_confirms_and_plan_does_not_apply(self):
    aid = self.fixture()
    original = (self.root / 'data/afirmacoes.json').read_bytes()
    form = revisar.prepare(self.root, aid)
    self.assertFalse(form['concluir'])
    self.assertFalse(form['citacoes'][0]['conferido_visualmente'])
    self.assertEqual(form['citacoes'][0]['recortes'], [])
    proposal = revisar.plan(self.root, form)
    self.assertEqual(proposal['alteracoes'][0]['depois']['estado'], 'em_revisao')
    self.assertEqual((self.root / 'data/afirmacoes.json').read_bytes(), original)
    form['citacoes'][0]['pagina_pdf'] = 99
    with self.assertRaisesRegex(ValueError, 'fora do PDF'):
      revisar.plan(self.root, form)
    form['citacoes'][0]['pagina_pdf'] = None
    form['concluir'] = True
    with self.assertRaisesRegex(ValueError, 'pendente'):
      revisar.plan(self.root, form)

  def test_explicit_visual_confirmation_and_stale_form(self):
    aid = self.fixture()
    form = revisar.prepare(self.root, aid)
    form['concluir'] = True
    form['citacoes'][0].update({'pagina_pdf': 1, 'localizador': 'Linha 1', 'transcricao': 'Pessoa Fictícia', 'recortes': ['c1'], 'conferido_visualmente': True, 'responsavel': 'Revisor sintético', 'data': '2026-10-20', 'metodo': 'Conferência fictícia exclusivamente para teste do código'})
    plan = revisar.plan(self.root, form)
    self.assertEqual(plan['alteracoes'][0]['depois']['estado'], 'revisada')
    crops = g.load(self.root / 'data/recortes.json')
    crops[0]['descricao'] = 'Metadados modificados'
    (self.root / 'data/recortes.json').write_bytes(g.encode(crops))
    with self.assertRaisesRegex(ValueError, 'desatualizada'):
      revisar.plan(self.root, form)

  def test_wizard_asks_sequentially_and_requires_explicit_confirmation(self):
    aid = self.fixture()
    answers = iter(['1', 'Linha 1', 'c1', 'Pessoa Fictícia', '', 'sim', 'Revisor', 'Conferência fictícia de teste', 'sim'])
    prompts = []
    def read(prompt):
      prompts.append(prompt)
      return next(answers)
    plan = revisar.guide(self.root, aid, read=read, emit=lambda _: None)
    self.assertEqual(plan['alteracoes'][0]['depois']['estado'], 'revisada')
    self.assertIn('visualmente', prompts[5])
    form = revisar.prepare(self.root, aid)
    path = self.root / 'data/ficha.json'
    revisar.private_json(self.root, path, form)
    self.assertEqual(path.stat().st_mode & 0o777, 0o600)
    with self.assertRaises(FileExistsError):
      revisar.private_json(self.root, path, form)
    with self.assertRaises(ValueError):
      revisar.private_json(self.root, self.root / 'outside.json', form)


@unittest.skipUnless(all(shutil.which(tool) for tool in ('pdfinfo', 'pdftoppm', 'pdftotext')), 'Poppler ausente')
class BatchTests(TreeTests):
  def test_limit_resume_and_integrity_reprocess_only_corrupt_page(self):
    source = self.pdf()
    first = batches.process_batch(self.root, [source['id']], write=True, limit=1)
    self.assertEqual(first['fontes'][0]['processadas'], [1])
    self.assertEqual(first['fontes'][0]['pendentes'], [2, 3])
    again = batches.process_batch(self.root, [source['id']], write=True)
    self.assertEqual(again['fontes'][0]['reaproveitadas'], [1])
    self.assertEqual(again['fontes'][0]['processadas'], [2, 3])
    ledger = g.load(self.root / batches.STATE)
    page = next(iter(ledger['trabalhos'].values()))['paginas']['2']
    image = next(a for a in page['arquivos'] if a['caminho'].endswith('.png'))
    (self.root / image['caminho']).write_bytes(b'corrupted')
    result = batches.process_batch(self.root, [source['id']], write=True)
    self.assertEqual(result['fontes'][0]['processadas'], [2])
    self.assertEqual(result['fontes'][0]['reaproveitadas'], [1, 3])

  def test_interrupt_after_artifact_commit_recovers_without_reprocessing(self):
    source = self.pdf(2)
    original_checkpoint = batches.checkpoint
    count = 0
    def interrupt(root, ledger, before):
      nonlocal count
      count += 1
      if count == 2:
        raise KeyboardInterrupt()
      return original_checkpoint(root, ledger, before)
    with patch.object(batches, 'checkpoint', side_effect=interrupt):
      with self.assertRaises(KeyboardInterrupt):
        batches.process_batch(self.root, [source['id']], write=True)
    result = batches.process_batch(self.root, [source['id']], write=True)
    self.assertEqual(result['fontes'][0]['reaproveitadas'], [1])
    self.assertEqual(result['fontes'][0]['processadas'], [2])

  def test_document_failure_does_not_stop_other_sources_and_dry_run_is_read_only(self):
    self.pdf(1)
    (self.root / 'inbox/bad.pdf').write_bytes(b'%PDF-1.4\nbroken')
    d.import_documents(self.root, True)
    before = g.snapshots(self.root)
    simulation = batches.process_batch(self.root)
    self.assertFalse((self.root / batches.STATE).exists())
    self.assertEqual(g.snapshots(self.root), before)
    self.assertTrue(any(s['falhas'] for s in simulation['fontes']))
    result = batches.process_batch(self.root, write=True)
    self.assertTrue(any(s['processadas'] for s in result['fontes']))
    self.assertTrue(any(s['falhas'] for s in result['fontes']))
    self.assertEqual(g.load(self.root / batches.STATE)['versao'], 1)

  def test_existing_single_pdf_result_reused_and_repeated_batch_is_idempotent(self):
    source = self.pdf(1)
    d.process_pdf(self.root, source['id'], write=True)
    result = batches.process_batch(self.root, write=True)
    self.assertEqual(result['tentativas'], 0)
    self.assertEqual(result['fontes'][0]['reaproveitadas'], [1])
    revisions = len(list((self.root / '.history').glob('*/revisao.json')))
    batches.process_batch(self.root, write=True)
    self.assertEqual(len(list((self.root / '.history').glob('*/revisao.json'))), revisions)


class DoctorTests(TreeTests):
  def test_read_only_and_interrupted_revision_has_actionable_command(self):
    before = {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
    report = doctor.diagnose(self.root, Path(self.tmp.name) / 'backups', check_tools=False)
    self.assertEqual(before, {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob('*') if p.is_file()})
    self.assertTrue(any(f['codigo'] == 'backup' and f['nivel'] == 'aviso' for f in report['verificacoes']))
    (self.root / '.history').mkdir()
    (self.root / '.history/PENDENTE').write_text('interrupted')
    report = doctor.diagnose(self.root, check_tools=False)
    finding = next(f for f in report['verificacoes'] if f['codigo'] == 'revisao_interrompida')
    self.assertIn('recuperar', finding['comando'])
    self.assertTrue((self.root / '.history/PENDENTE').exists())

  def test_backup_tracks_private_workbench_changes(self):
    directory = Path(self.tmp.name) / 'backups'
    notes = self.root / 'research/workbench.json'
    notes.parent.mkdir(exist_ok=True)
    notes.write_text('{}')
    backup.verify(backup.create(self.root, directory, write=True), registrar=True)
    def stale():
      return any(f['codigo'] == 'backup_desatualizado' for f in doctor.diagnose(self.root, directory, check_tools=False)['verificacoes'])
    self.assertFalse(stale())
    notes.write_text('{"livros":{}}')
    self.assertTrue(stale())

  def test_backup_receipt_verified_then_stale_and_corrupt(self):
    directory = Path(self.tmp.name) / 'backups'
    archive = backup.create(self.root, directory, write=True)
    backup.verify(archive, registrar=True)
    receipt = archive.with_name(archive.name + '.verificacao.json')
    self.assertEqual(receipt.stat().st_mode & 0o777, 0o600)
    report = doctor.diagnose(self.root, directory, check_tools=False)
    self.assertEqual(next(f for f in report['verificacoes'] if f['codigo'] == 'backup')['nivel'], 'ok')
    (self.root / 'data/extra.json').write_text('{}')
    self.assertTrue(any(f['codigo'] == 'backup_desatualizado' for f in doctor.diagnose(self.root, directory, check_tools=False)['verificacoes']))
    archive.write_bytes(archive.read_bytes() + b'corruption')
    self.assertTrue(any(f['codigo'] == 'backup' and f['nivel'] == 'erro' for f in doctor.diagnose(self.root, directory, check_tools=False)['verificacoes']))

  def test_missing_source_and_broken_projection_are_reported(self):
    source = self.pdf(1)
    (self.root / 'data/conciliacao-atual.md').write_text('Projeção incorreta')
    report = doctor.diagnose(self.root, check_tools=False)
    self.assertTrue(any(f['codigo'] == 'projecao' and f['nivel'] == 'erro' for f in report['verificacoes']))
    (self.root / source['caminho']).unlink()
    report = doctor.diagnose(self.root, check_tools=False)
    self.assertTrue(any(f['codigo'] == 'dados' and f['nivel'] == 'erro' for f in report['verificacoes']))


  def test_missing_tools_have_setup_command(self):
    with patch.object(doctor.shutil, 'which', return_value=None):
      report = doctor.diagnose(self.root)
    self.assertTrue(any(f['codigo'] == 'ferramenta_pdfinfo' and f['comando'] == 'npm run setup' for f in report['verificacoes']))


if __name__ == '__main__':
  unittest.main()
