import json
import shutil
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import acervo as a
import backup
import genealogia as g


class AcervoTests(unittest.TestCase):
  def setUp(self):
    self.temp = tempfile.TemporaryDirectory()
    self.addCleanup(self.temp.cleanup)
    self.root = Path(self.temp.name)
    (self.root / 'data').mkdir()
    (self.root / 'inbox').mkdir()
    originals = {
      'sources/f001/original.md': '# Relato\n\nBenedita Ambrosina é filha de Maria Clementina segundo relato, identidade ainda incerta.\n',
      'sources/f002/original.png': 'imagem sem texto extraído',
      'sources/f003/coleta.json': json.dumps({'texto': 'Noiva Benedita Ambrosina e noivo Teodoro; transcrição automática.', 'token': 'segredo-nao-indexar', 'original_obtido_localmente': False}),
      'sources/f004/original.py': 'segredo-script-nao-indexar'
    }
    self.data = {'pessoas': [
      {'id': 'p001', 'nome': {'valor': 'Pessoa Exemplo', 'estado': 'documentado', 'fontes': [{'id': 'f001'}]}},
      {'id': 'p002', 'nome': {'valor': 'José Quaresma', 'estado': 'hipotese', 'fontes': [{'id': 'f001'}]}}
    ], 'relacoes': [{'id': 'r001', 'tipo': 'uniao', 'pessoas': ['p001', 'p002'], 'estado': 'hipotese', 'fontes': [{'id': 'f001'}]}], 'fontes': []}
    for sid, (name, body) in zip(['f001', 'f002', 'f003', 'f004'], originals.items()):
      path = self.root / name
      path.parent.mkdir(parents=True)
      path.write_text(body)
      self.data['fontes'].append({'id': sid, 'titulo': sid, 'caminho': name, 'sha256': g.digest(path.read_bytes()), 'estado_analise': 'analisado'})
    g.migrate(self.data, [])
    self.data['tarefas'] = [{'id': 't001', 'pessoas': ['p001'], 'fontes': ['f001', 'f003'], 'pergunta': 'Identificar a noiva', 'estado': 'aberta', 'prioridade': 'alta', 'acervo': 'Livro de casamentos', 'periodo': '1866', 'proximo_passo': 'Conferir identidade antes de criar parentesco.', 'buscas': []}]
    self.data['afirmacoes'] = []
    self.write_data()
    (self.root / 'data/hipoteses.json').write_bytes(g.encode([{'id': 'h001', 'estado': 'hipotese', 'pessoas': ['p001'], 'descricao': 'Teodoro é noivo, não pai; múltiplos casamentos não comprovados.', 'fontes': [{'id': 'f003'}]}]))
    self.pages = patch.object(a, 'pdf_pages', return_value=None)
    self.pages.start()
    self.addCleanup(self.pages.stop)

  def write_data(self):
    for name, content in g.outputs(self.data).items():
      (self.root / name).write_bytes(content)

  def chunks(self):
    db, _ = a.open_index(self.root)
    try:
      return [a.load_record(db, 'trechos', rid) for (rid,) in db.execute("SELECT id FROM documentos WHERE colecao='trechos' ORDER BY rid")]
    finally:
      db.close()

  def test_dry_run_then_private_rebuild_preserves_canonical_and_is_idempotent(self):
    before = {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
    self.assertEqual(a.status(self.root)['estado'], 'ausente')
    self.assertEqual(a.prepare(self.root)['acao'], 'simulacao')
    self.assertFalse((self.root / '.archive').exists())
    result = a.prepare(self.root, True)
    for path, content in before.items():
      self.assertEqual(path.read_bytes(), content)
    pointer = (self.root / '.archive/atual.json').read_bytes()
    self.assertEqual(a.status(self.root)['estado'], 'atual')
    self.assertIn('nenhuma', a.prepare(self.root, True)['acao'])
    self.assertEqual((self.root / '.archive/atual.json').read_bytes(), pointer)
    self.assertEqual((self.root / result['geracao'] / 'indice.sqlite').stat().st_mode & 0o777, 0o600)
    files, _ = backup.scan(self.root)
    self.assertFalse(any(name.startswith('.archive/') for name in files))

  def test_chunk_text_is_stored_once_and_rehydrated_with_hash_check(self):
    result = a.prepare(self.root, True)
    self.assertEqual(sorted(p.name for p in (self.root / result['geracao']).iterdir()), ['indice.sqlite', 'manifesto.json'])
    chunk = self.chunks()[0]
    self.assertEqual(g.digest(chunk['texto'].encode()), chunk['sha256_texto'])
    db, _ = a.open_index(self.root)
    try:
      payload = db.execute("SELECT payload FROM documentos WHERE colecao='trechos' AND id=?", (chunk['id'],)).fetchone()[0]
      self.assertIsNone(json.loads(payload)['texto'])
    finally:
      db.close()
    self.assertEqual(a.read_chunk(self.root, chunk['id'])['trechos'][0]['texto'], chunk['texto'])

  def test_prune_keeps_current_and_newest_previous_generations(self):
    names = []
    for i in range(4):
      self.data['pessoas'][0]['nome']['valor'] = f'Benedita {i}'
      self.write_data()
      names.append(Path(a.prepare(self.root, True, keep=20)['geracao']).name)
    generations = self.root / '.archive/generations'
    (generations / 'anotacao-manual').mkdir()
    preview = a.prune(self.root, 1)
    self.assertEqual(preview['acao'], 'simulacao')
    self.assertEqual(preview['atual'], names[-1])
    self.assertEqual([e['geracao'] for e in preview['mantidas']], [names[-2]])
    self.assertEqual(sorted(e['geracao'] for e in preview['a_remover']), sorted(names[:2]))
    self.assertIn('anotacao-manual', preview['ignoradas'])
    self.assertEqual(len(list(generations.iterdir())), 5)
    done = a.prune(self.root, 1, True)
    self.assertGreater(done['bytes_liberados'], 0)
    self.assertEqual(sorted(p.name for p in generations.iterdir()), sorted([names[-1], names[-2], 'anotacao-manual']))
    self.assertEqual(a.status(self.root)['estado'], 'atual')
    self.data['pessoas'][0]['nome']['valor'] = 'Benedita final'
    self.write_data()
    rebuilt = a.prepare(self.root, True, keep=0)
    self.assertEqual(rebuilt['limpeza']['mantidas'], [])
    self.assertEqual(sorted(p.name for p in generations.iterdir()), sorted([Path(rebuilt['geracao']).name, 'anotacao-manual']))
    with self.assertRaises(ValueError):
      a.prune(self.root, 21)

  def test_text_search_filters_accent_safe_queries_and_coverage(self):
    a.prepare(self.root, True)
    result = a.search(self.root, 'jose', person='p002', collection='pessoas')
    self.assertEqual(result['resultados'][0]['id'], 'p002')
    result = a.search(self.root, 'Benedita Ambrosina', person='p001', collection='trechos')
    self.assertTrue(result['resultados'])
    self.assertTrue(all(r['revisao_visual']['estado'] == 'pendente' for r in result['resultados']))
    self.assertEqual(a.search(self.root, 'inexistente')['resultados'], [])
    self.assertTrue(a.search(self.root, 'Benedita', limit=1)['mais_resultados'])
    _, manifest = a.generation(self.root)
    coverage = next(c for c in manifest['cobertura'] if c['fonte'] == 'f002')
    self.assertEqual(coverage['trechos_extraidos'], 0)
    self.assertTrue(coverage['avisos'])
    self.assertTrue(result['limites'])
    chunk = next(c for c in self.chunks() if c['fonte'] == 'f003')
    self.assertFalse(chunk['localizador']['original_documental_obtido'])
    self.assertEqual(a.search(self.root, '" OR DROP TABLE busca')['resultados'], [])
    with self.assertRaises(ValueError):
      a.search(self.root, 'Benedita', person='p999')

  def test_plans_source_inbox_scripts_and_nontext_capture_fields_stay_out(self):
    (self.root / 'data/plano-antigo.json').write_text('segredo-plano-nao-indexar')
    (self.root / 'inbox/novo.txt').write_text('segredo-entrada-nao-indexar')
    (self.root / '.history/antiga').mkdir(parents=True)
    (self.root / '.history/antiga/nota.txt').write_text('segredo-historico-nao-indexar')
    a.prepare(self.root, True)
    self.assertEqual(a.search(self.root, 'segredo')['resultados'], [])
    self.assertIn('conteúdo documental', ' '.join(a.LIMITS).lower())

  def test_stale_index_refuses_queries_and_rebuild_keeps_chunk_ids(self):
    a.prepare(self.root, True)
    ids = {c['id'] for c in self.chunks()}
    self.data['pessoas'][0]['nome']['valor'] = 'Benedita Ambrosina'
    self.write_data()
    self.assertEqual(a.status(self.root)['estado'], 'desatualizado')
    with self.assertRaisesRegex(ValueError, 'desatualizado'):
      a.search(self.root, 'Benedita')
    a.prepare(self.root, True)
    self.assertEqual(ids, {c['id'] for c in self.chunks()})
    (self.root / 'sources/f001/texto-extraido.txt').write_text('Novo derivado textual')
    self.assertEqual(a.status(self.root)['estado'], 'desatualizado')

  def test_bad_source_hash_and_symlinks_are_not_silently_accepted(self):
    (self.root / 'sources/f001/original.md').write_text('substituição não catalogada')
    with self.assertRaisesRegex(ValueError, 'hash divergente'):
      a.prepare(self.root, True)
    path = self.root / 'data/hipoteses.json'
    content = path.read_bytes()
    path.unlink()
    target = self.root / 'outside.json'
    target.write_bytes(content)
    path.symlink_to(target)
    with self.assertRaises(ValueError):
      a.safe(self.root, 'data/hipoteses.json')

  def test_partial_manifest_pages_prefer_declared_text_without_promoting_review(self):
    source = self.data['fontes'][0]
    base = 'sources/f001/processing/teste'
    path = self.root / base
    path.mkdir(parents=True)
    text_name = base + '/pagina-0002.txt'
    (self.root / text_name).write_text('Benedita na segunda página; leitura OCR pendente.')
    manifest = {'original_sha256': source['sha256'], 'estado': 'processado_nao_revisado', 'total_paginas': 3,
      'paginas_processadas': [{'pagina_pdf': 2, 'metodo': 'ocr'}], 'arquivos': [{'caminho': text_name, 'sha256': g.digest((self.root / text_name).read_bytes())}]}
    (path / 'manifesto.json').write_bytes(g.encode(manifest))
    source['processamento_documental'] = {'manifesto': base + '/manifesto.json'}
    self.write_data()
    result = a.prepare(self.root, True)
    row = next(c for c in result['cobertura'] if c['fonte'] == 'f001')
    self.assertEqual(row['paginas_com_texto'], [2])
    self.assertEqual(row['paginas_nao_mapeadas'], [1, 3])
    chunk = next(c for c in self.chunks() if c['fonte'] == 'f001')
    self.assertEqual(chunk['localizador']['pagina_pdf'], 2)
    self.assertEqual(chunk['revisao_visual']['estado'], 'pendente')
    (self.root / text_name).write_text('OCR modificado')
    with self.assertRaisesRegex(ValueError, 'Derivado alterado'):
      a.prepare(self.root)

  def test_page_breaks_and_segments_do_not_invent_page_numbers(self):
    legacy = self.root / 'sources/f001/texto-extraido.txt'
    legacy.write_text(('Linha muito longa de tabela.\n' * 220) + '\fSegunda página: Maria Clementina.\f')
    with patch.object(a, 'pdf_pages', return_value=2):
      # Non-PDF original has no verified physical page map.
      a.prepare(self.root, True)
    chunks = [c for c in self.chunks() if c['fonte'] == 'f001']
    self.assertGreater(len(chunks), 2)
    self.assertTrue(all(c['localizador']['pagina_pdf'] is None for c in chunks))
    self.assertTrue(all(len(c['texto']) <= a.CHUNK_SIZE for c in chunks))
    self.assertEqual(chunks[0]['proximo'], chunks[1]['id'])
    self.assertTrue(all('sha256_texto' in c for c in chunks))
    self.assertEqual(a.read_chunk(self.root, chunks[0]['id'], True)['trechos'][1]['id'], chunks[1]['id'])
    with self.assertRaises(ValueError):
      a.read_chunk(self.root, 'inexistente')

  def test_structured_transcription_retains_its_actual_review_state(self):
    self.data['afirmacoes'] = [{'id': 'a001', 'alvo': {'colecao': 'pessoas', 'id': 'p001', 'campo': '/nome'},
      'valor_sha256': g.digest(g.encode(self.data['pessoas'][0]['nome'])), 'evidencia': 'documentado', 'estado': 'pendente',
      'citacoes': [{'fonte': 'f001', 'pagina_pdf': 1, 'localizador': 'assento de teste', 'transcricao': 'Benedita Ambrosina', 'recortes': [], 'revisao_visual': {'estado': 'pendente'}}, {'fonte': 'f001', 'pagina_pdf': 2, 'localizador': 'ainda sem transcrição', 'transcricao': None, 'recortes': [], 'revisao_visual': {'estado': 'pendente'}}]}]
    self.write_data()
    a.prepare(self.root, True)
    transcript = next(c for c in self.chunks() if c['metodo'] == 'transcricao_estruturada')
    self.assertEqual(transcript['afirmacao'], 'a001')
    self.assertEqual(transcript['revisao_visual']['estado'], 'pendente')

  def test_corruption_is_detected_and_failed_rebuild_preserves_old_pointer(self):
    a.prepare(self.root, True)
    pointer = (self.root / '.archive/atual.json').read_bytes()
    prefix, _ = a.generation(self.root)
    with (self.root / prefix / 'indice.sqlite').open('ab') as stream:
      stream.write(b'corrompido')
    self.assertEqual(a.status(self.root)['estado'], 'corrompido_ou_entrada_invalida')
    with self.assertRaises(ValueError):
      a.search(self.root, 'Benedita')
    with patch.object(a, 'create_index', side_effect=ValueError('interrupção simulada')):
      with self.assertRaises(ValueError):
        a.prepare(self.root, True)
    self.assertEqual((self.root / '.archive/atual.json').read_bytes(), pointer)
    a.prepare(self.root, True)
    self.assertEqual(a.status(self.root)['estado'], 'atual')

  def test_dossier_keeps_current_hypothesis_scope_and_budget_and_private_exports(self):
    a.prepare(self.root, True)
    result = a.dossier(self.root, 'p001', 'Benedita', budget=12000)
    self.assertIn('não pai', result['hipoteses'][0]['descricao'])
    self.assertEqual(result['relacoes'][0]['estado'], 'hipotese')
    self.assertLessEqual(len(g.encode(result).decode()), 12000)
    self.assertTrue(result['trechos'])
    self.assertIn('não representa nova consulta', result['conciliacao']['limite'])
    simulated = a.save_dossier(self.root, 'benedita.md', result)
    self.assertFalse(Path(simulated['saida']).exists())
    saved = a.save_dossier(self.root, 'benedita.md', result, True)
    self.assertEqual(Path(saved['saida']).stat().st_mode & 0o777, 0o600)
    self.assertIn('Dossiê de investigação', Path(saved['saida']).read_text())
    with self.assertRaises(ValueError):
      a.save_dossier(self.root, 'benedita.md', result, True)
    with self.assertRaises(ValueError):
      a.save_dossier(self.root, '../data/pessoas.json', result, True)
    with self.assertRaises(ValueError):
      a.dossier(self.root, 'p999')

  def test_concurrent_canonical_edit_does_not_publish_inconsistent_snapshot(self):
    read_tree = g.read_tree
    def change(root):
      result = read_tree(root)
      self.data['pessoas'][0]['nome']['valor'] = 'Nome atualizado'
      self.write_data()
      return result
    with patch.object(g, 'read_tree', side_effect=change):
      with self.assertRaisesRegex(ValueError, 'Registros mudaram'):
        a.prepare(self.root, True)
    self.assertFalse((self.root / '.archive/atual.json').exists())

  def test_context_budget_preserves_evidence_and_next_action_before_verbose_catalog(self):
    self.data['fontes'][0]['procedencia'] = 'Procedência histórica muito extensa. ' * 1000
    self.write_data()
    a.prepare(self.root, True)
    result = a.dossier(self.root, 'p001', budget=12000)
    self.assertTrue(result['trechos'])
    self.assertTrue(result['tarefas'])
    self.assertTrue(result['omitidos_por_orcamento'].get('fontes'))
    self.assertLessEqual(len(g.encode(result).decode()), 12000)

  @unittest.skipUnless(shutil.which('pdftotext') and shutil.which('pdfinfo'), 'Poppler indisponível')
  def test_real_pdf_text_extraction_maps_physical_page_and_preserves_bytes(self):
    from test_documentos import pdf_fixture
    self.pages.stop()
    source = self.data['fontes'][0]
    original = pdf_fixture()
    source['caminho'] = 'sources/f001/original.pdf'
    source['sha256'] = g.digest(original)
    (self.root / source['caminho']).write_bytes(original)
    self.write_data()
    a.prepare(self.root, True)
    result = a.search(self.root, 'Documento sintetico', collection='trechos')
    self.assertEqual(result['resultados'][0]['localizador']['pagina_pdf'], 1)
    self.assertEqual(result['resultados'][0]['metodo'], 'pdftotext_sem_ocr')
    self.assertEqual((self.root / source['caminho']).read_bytes(), original)


if __name__ == '__main__':
  unittest.main()
