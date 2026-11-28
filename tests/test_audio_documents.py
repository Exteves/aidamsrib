import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import wave

sys.path.insert(0, str(Path(__file__).parents[1] / 'scripts'))
import documentos as d
import audio_documents as a
import genealogia as g


class AudioTests(unittest.TestCase):
  def setUp(self):
    self.temp = tempfile.TemporaryDirectory()
    self.addCleanup(self.temp.cleanup)
    self.root = Path(self.temp.name)
    (self.root / 'data').mkdir()
    (self.root / 'inbox').mkdir()
    data = {'pessoas': [], 'relacoes': [], 'fontes': []}
    g.migrate(data, [])
    for name, content in g.outputs(data).items():
      (self.root / name).write_bytes(content)
    self.quiet = contextlib.redirect_stdout(io.StringIO())
    self.quiet.__enter__()
    self.addCleanup(self.quiet.__exit__, None, None, None)
    self.input = self.root / 'inbox/test.wav'
    with wave.open(str(self.input), 'wb') as stream:
      stream.setnchannels(1)
      stream.setsampwidth(2)
      stream.setframerate(16000)
      stream.writeframes(b'\0\0' * 16000)
    self.content = self.input.read_bytes()
    d.import_documents(self.root, True)
    self.source = g.load(self.root / 'data/fontes.json')[0]

  def test_dry_run_never_loads_model_or_changes_data(self):
    before = g.snapshots(self.root)
    with patch.object(a, 'transcribe', side_effect=AssertionError('motor não deve rodar')):
      a.process_audio(self.root, self.source['id'])
    self.assertEqual(before, g.snapshots(self.root))

  def test_preserves_original_timestamps_and_idempotency(self):
    output = ([{'inicio': 0.2, 'fim': 0.8, 'texto': 'Nome incerto'}], {'duracao_segundos': 1})
    with patch.object(a, 'transcribe', return_value=output) as engine:
      result = a.process_audio(self.root, self.source['id'], write=True)
      a.process_audio(self.root, self.source['id'], write=True)
      self.assertEqual(engine.call_count, 1)
      self.assertEqual(result['revisao_auditiva'], 'pendente')
      self.assertIn('[0.200–0.800 s]', (self.root / result['transcricao']).read_text())
      self.assertEqual((self.root / self.source['caminho']).read_bytes(), self.content)
      self.assertEqual(g.load(self.root / 'data/pessoas.json'), [])
      (self.root / result['transcricao']).write_text('corrompido')
      a.process_audio(self.root, self.source['id'], write=True)
      self.assertEqual(engine.call_count, 2)

  def test_failure_is_recorded_and_retry_works(self):
    with patch.object(a, 'transcribe', side_effect=RuntimeError('modelo ausente')):
      with self.assertRaisesRegex(ValueError, 'Transcrição falhou'):
        a.process_audio(self.root, self.source['id'], write=True)
    source = g.load(self.root / 'data/fontes.json')[0]
    manifest = g.load(self.root / source['processamento_audio']['manifesto'])
    self.assertEqual(manifest['estado'], 'falhou')
    self.assertEqual(manifest['arquivos'], [])
    with patch.object(a, 'transcribe', return_value=([], {'duracao_segundos': 1})):
      result = a.process_audio(self.root, self.source['id'], write=True)
      self.assertEqual(result['segmentos'], 0)

  def test_original_mutation_aborts_cataloguing(self):
    def mutate(*args):
      (self.root / self.source['caminho']).write_bytes(b'changed')
      return [], {}
    before = (self.root / 'data/fontes.json').read_bytes()
    with patch.object(a, 'transcribe', side_effect=mutate):
      with self.assertRaisesRegex(ValueError, 'Original mudou'):
        a.process_audio(self.root, self.source['id'], write=True)
    self.assertEqual((self.root / 'data/fontes.json').read_bytes(), before)

  def test_wrong_extension_not_imported_as_audio(self):
    self.assertIsNone(d.file_type(Path('fake.wav'), b'not audio'))
    self.assertEqual(d.file_type(Path('sound.m4a'), b'\0\0\0 ftypM4A '), 'audio_documental')

  def test_acervo_indexes_timed_segments_and_checks_hashes(self):
    import acervo
    with patch.object(a, 'transcribe', return_value=([{'inicio': 0.1, 'fim': 0.9, 'texto': 'Maria'}], {})):
      result = a.process_audio(self.root, self.source['id'], write=True)
    data, files, signature = acervo.snapshot(self.root)
    self.assertIn(result['segmentos_arquivo'], files)
    chunks, coverage = acervo.corpus(self.root, data, files)
    self.assertEqual(chunks[0]['localizador']['inicio_segundos'], 0.1)
    self.assertEqual(chunks[0]['natureza'], 'transcricao_audio_nao_revisada')
    (self.root / result['segmentos_arquivo']).write_text('{}')
    with self.assertRaisesRegex(ValueError, 'Derivado alterado'):
      acervo.snapshot(self.root)


if __name__ == '__main__':
  unittest.main()
