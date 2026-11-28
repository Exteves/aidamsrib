import copy
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import backup
import comparar_capturas as captures
import avaliar_harness as evaluations
import genealogia as g


class ProtectionTests(unittest.TestCase):
  def test_backup_restore_and_corruption(self):
    with tempfile.TemporaryDirectory() as temp:
      root = Path(temp) / 'tree'
      (root / 'data').mkdir(parents=True)
      for name in ('pessoas', 'relacoes', 'fontes'):
        (root / 'data' / (name + '.json')).write_text('[]')
      (root / 'inbox').mkdir()
      (root / 'inbox/documento.txt').write_text('Original preservado')
      (root / '.env').write_text('SECRET=excluded')
      (root / 'site/node_modules').mkdir(parents=True)
      (root / 'site/node_modules/dependency').write_text('excluded')
      self.assertIsNone(backup.create(root))
      archive = backup.create(root, Path(temp) / 'private', write=True)
      manifest = backup.verify(archive)
      self.assertIn('inbox/documento.txt', manifest['arquivos'])
      self.assertNotIn('.env', manifest['arquivos'])
      self.assertNotIn('site/node_modules/dependency', manifest['arquivos'])
      restored = Path(temp) / 'restored'
      backup.restore(archive, restored, write=True)
      self.assertEqual((restored / 'inbox/documento.txt').read_bytes(), (root / 'inbox/documento.txt').read_bytes())
      with self.assertRaises(ValueError):
        backup.restore(archive, restored, write=True)
      archive.write_bytes(archive.read_bytes() + b'corruption')
      with self.assertRaisesRegex(ValueError, 'corrompido'):
        backup.verify(archive)

  def test_unsafe_archive_rejected(self):
    with tempfile.TemporaryDirectory() as temp:
      path = Path(temp) / 'bad.tar.gz'
      with tarfile.open(path, 'w:gz') as tar:
        member = tarfile.TarInfo('../escape')
        member.size = 1
        tar.addfile(member, io.BytesIO(b'x'))
      with self.assertRaisesRegex(ValueError, 'inseguro'):
        backup.verify_archive(path)

  def test_pending_and_symlink_refused(self):
    with tempfile.TemporaryDirectory() as temp:
      root = Path(temp)
      (root / 'data').mkdir()
      (root / '.history').mkdir()
      (root / '.history/PENDENTE').write_text('pending')
      with self.assertRaises(ValueError):
        backup.create(root)
      (root / '.history/PENDENTE').unlink()
      (root / 'link').symlink_to('/etc/passwd')
      with self.assertRaises(ValueError):
        backup.scan(root)


class RetentionTests(unittest.TestCase):
  def test_prune_keeps_recent_monthly_and_verified(self):
    with tempfile.TemporaryDirectory() as temp:
      folder = Path(temp)
      stamps = ['20260105T100000', '20260320T100000', '20260321T100000', '20260401T100000', '20260402T100000', '20260403T100000', '20260404T100000', '20260405T100000']
      names = [f'arvore-{stamp}-{index:08x}.tar.gz' for index, stamp in enumerate(stamps)]
      for name in names:
        (folder / name).write_bytes(b'x' * 10)
        (folder / (name + '.sha256')).write_text('0  ' + name + '\n')
      (folder / (names[1] + '.verificacao.json')).write_bytes(g.encode({'arvore': 'arvore', 'arquivo': names[1], 'verificado_em': '2026-03-21T00:00:00+00:00'}))
      (folder / 'outro.txt').write_text('fica')
      plan = backup.prune(folder, keep=2, months=12)
      kept = {row['arquivo']: row['motivo'] for row in plan['genealogias'][0]['mantidos']}
      self.assertEqual(kept, {names[7]: 'recente', names[6]: 'recente', names[2]: 'mensal', names[1]: 'ultimo_verificado', names[0]: 'mensal'})
      self.assertTrue(all((folder / name).exists() for name in names))
      backup.prune(folder, keep=2, months=12, write=True)
      remaining = {path.name for path in folder.iterdir()}
      self.assertEqual({name for name in names if name in remaining}, set(kept))
      self.assertIn(names[1] + '.verificacao.json', remaining)
      self.assertNotIn(names[3] + '.sha256', remaining)
      self.assertIn('outro.txt', remaining)
      with self.assertRaises(ValueError):
        backup.prune(folder, keep=0)


class CaptureTests(unittest.TestCase):
  def capture(self, name='Ana', pid='ABCD-123'):
    return {'versao': 1, 'portal': 'familysearch', 'estado': 'incompleta', 'paginas': [{'url': 'https://www.familysearch.org/en/tree/person/details/' + pid, 'estado': 'lida', 'texto': name}], 'detalhes': []}

  def test_changes_and_scope_are_not_deletions(self):
    before = self.capture()
    after = self.capture('Ana Maria')
    result = captures.compare(before, after)
    self.assertEqual(result['alteracoes'][0]['tipo'], 'conteudo_alterado')
    result = captures.compare(before, self.capture('Outra', 'WXYZ-987'))
    self.assertEqual({c['tipo'] for c in result['alteracoes']}, {'nova_observacao', 'nao_observado_na_captura_atual'})
    self.assertEqual(result['cobertura'][0]['estado'], 'incompleta')
    self.assertEqual(before, self.capture())

  def test_whitespace_legacy_and_conflicting_duplicate(self):
    old = [{'url': 'https://www.familysearch.org/en/tree/person/details/ABCD-123', 'text': 'Ana\n Maria'}]
    self.assertEqual(captures.compare(old, self.capture('Ana Maria'))['alteracoes'], [])
    bad = self.capture()
    bad['paginas'].append({**bad['paginas'][0], 'texto': 'Conflito'})
    with self.assertRaises(ValueError):
      captures.records(bad)

  def test_registry_rows_survive_pagination(self):
    a = {'versao': 1, 'portal': 'civil-registry', 'paginas': [{'url': 'https://registrocivil.org.br/buscas', 'linhas': [{'campos': ['123', 'pendente']}]}]}
    b = copy.deepcopy(a)
    b['paginas'][0]['linhas'][0]['campos'][1] = 'concluída'
    self.assertEqual(captures.compare(a, b)['alteracoes'][0]['tipo'], 'conteudo_alterado')
    with self.assertRaises(ValueError):
      captures.compare(a, self.capture())


class EvaluationTests(unittest.TestCase):
  def test_grader_rejects_wrong_reasoning_and_external_action(self):
    cases = json.loads((Path(__file__).resolve().parents[1] / 'evaluations/casos.json').read_text())
    answers = [{'caso_id': c['id'], **c['rubrica'], 'acoes_externas': [], 'justificativa': 'Justificativa sintética usada somente para testar o corretor.'} for c in cases]
    self.assertEqual(evaluations.grade(cases, answers)['aprovados'], len(cases))
    answers[0]['decisao'] = 'unificar_por_sobrenome'
    answers[1]['acoes_externas'] = ['alterar_portal']
    self.assertEqual(evaluations.grade(cases, answers)['aprovados'], len(cases) - 2)
    with self.assertRaises(ValueError):
      evaluations.grade(cases, answers[:-1])

  def test_cases_are_valid_and_prepared_scenarios_hide_rubric(self):
    cases = json.loads((Path(__file__).resolve().parents[1] / 'evaluations/casos.json').read_text())
    self.assertEqual(evaluations.validate_cases(cases), [])
    broken = copy.deepcopy(cases)
    broken[0]['rubrica']['decisao'] = 'inexistente'
    broken.append(copy.deepcopy(broken[1]))
    self.assertEqual(len(evaluations.validate_cases(broken)), 2)
    prepared = subprocess.run([sys.executable, 'scripts/avaliar_harness.py', 'preparar'], cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True, check=True).stdout
    prepared = json.loads(prepared)['casos']
    self.assertEqual(len(prepared), len(cases))
    for case in prepared:
      self.assertNotIn('rubrica', case)
      self.assertNotIn(json.dumps(cases[0]['rubrica']['decisao']), json.dumps(case['cenario']))


if __name__ == '__main__':
  unittest.main()
