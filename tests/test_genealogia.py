import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import history  # noqa: E402
SPEC = importlib.util.spec_from_file_location('genealogia', Path(__file__).parents[1] / 'scripts/genealogia.py')
g = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(g)


class GenealogiaTests(unittest.TestCase):
  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    self.addCleanup(self.tmp.cleanup)
    self.root = Path(self.tmp.name)
    (self.root / 'data').mkdir()
    (self.root / 'entrevista.md').write_text('Relato sintético para testes.\n')
    self.data = {'pessoas': [self.person('p001'), self.person('p002')],
      'relacoes': [{'id': 'r001', 'tipo': 'filiacao', 'progenitor': 'p002', 'filho': 'p001', 'fontes': [{'id': 'f001'}]}],
      'fontes': [{'id': 'f001', 'caminho': 'entrevista.md'}]}
    g.migrate(self.data, [{'id': 'g001', 'pessoa': 'p001', 'campo': 'nome', 'estado': 'pendente', 'decisao': 'Investigar homônimo.', 'fontes': [{'id': 'f001'}]}])
    for name, content in g.outputs(self.data).items():
      (self.root / name).write_bytes(content)

  def person(self, pid):
    return {'id': pid, 'nome': {'valor': 'Pessoa de teste ' + pid, 'estado': 'relato', 'fontes': [{'id': 'f001'}]}}

  def command(self, *args):
    return subprocess.run([sys.executable, str(Path(g.__file__)), '--arvore', str(self.root), *args], capture_output=True, text=True)

  def test_coverage_plan_is_sourced_transactional_and_stale_safe(self):
    coverage = {'descricao': 'Consulta sintética, sem acesso online', 'fontes': [{'id': 'f001'}]}
    plan = {'motivo': 'Atualizar cobertura da consulta', 'alteracoes': [], 'cobertura': {'antes': self.data['conciliacao']['cobertura'], 'depois': coverage}}
    updated = g.apply_plan(self.data, plan)
    g.validate(updated, self.root)
    self.assertEqual(updated['conciliacao']['cobertura'], coverage)
    self.assertNotEqual(self.data['conciliacao']['cobertura'], coverage)
    with self.assertRaisesRegex(ValueError, 'desatualizado'):
      g.apply_plan(updated, plan)
    file = self.root / 'data/plano-cobertura.json'
    file.write_bytes(g.encode(plan))
    original = (self.root / 'data/conciliacao.json').read_bytes()
    self.assertEqual(self.command('aplicar', '--plano', str(file)).returncode, 0)
    self.assertEqual((self.root / 'data/conciliacao.json').read_bytes(), original)
    applied = self.command('aplicar', '--plano', str(file), '--gravar')
    self.assertEqual(applied.returncode, 0, applied.stderr)
    revision = applied.stdout.split('Revisão: ')[-1].strip()
    self.assertEqual(self.command('desfazer', '--revisao', revision, '--gravar').returncode, 0)
    self.assertEqual((self.root / 'data/conciliacao.json').read_bytes(), original)
    invalid = copy.deepcopy(plan)
    invalid['cobertura']['depois']['fontes'] = [{'id': 'f999'}]
    with self.assertRaisesRegex(ValueError, 'Fonte inexistente'):
      g.validate(g.apply_plan(self.data, invalid), self.root)

  def test_refs_cycles_and_shared_ancestor(self):
    g.validate(self.data, self.root)
    bad = copy.deepcopy(self.data)
    bad['relacoes'].append({'id': 'r002', 'tipo': 'filiacao', 'progenitor': 'p001', 'filho': 'p002'})
    with self.assertRaisesRegex(ValueError, 'Ciclo'):
      g.validate(bad, self.root)
    bad = copy.deepcopy(self.data)
    bad['pessoas'][0]['nome']['fontes'] = [{'id': 'f999'}]
    with self.assertRaisesRegex(ValueError, 'Fonte inexistente'):
      g.validate(bad, self.root)

  def test_plan_dry_run_apply_undo_and_stale_plan(self):
    before = self.data['pessoas'][0]
    after = copy.deepcopy(before)
    after['nome']['valor'] = 'Nome retificado'
    plan = {'motivo': 'Retificação sustentada por relato', 'alteracoes': [{'colecao': 'pessoas', 'id': 'p001', 'antes': before, 'depois': after}]}
    file = self.root / 'data/plano.json'
    file.write_bytes(g.encode(plan))
    original = (self.root / 'data/pessoas.json').read_bytes()
    self.assertEqual(self.command('aplicar', '--plano', str(file)).returncode, 0)
    self.assertEqual((self.root / 'data/pessoas.json').read_bytes(), original)
    result = self.command('aplicar', '--plano', str(file), '--gravar')
    self.assertEqual(result.returncode, 0, result.stderr)
    self.assertEqual(self.command('aplicar', '--plano', str(file), '--gravar').returncode, 1)
    revision = result.stdout.split('Revisão: ')[-1].strip()
    self.assertEqual(self.command('desfazer', '--revisao', revision, '--gravar').returncode, 0)
    self.assertEqual((self.root / 'data/pessoas.json').read_bytes(), original)

  def test_history_objects_dedupe_compress_and_chain_revisions(self):
    original = (self.root / 'data/pessoas.json').read_bytes()
    changed = g.encode([self.person('p001'), self.person('p002'), self.person('p003')])
    first = g.commit(self.root, {'data/pessoas.json': changed}, 'acrescentar', g.snapshots(self.root))
    second = g.commit(self.root, {'data/pessoas.json': original}, 'voltar', g.snapshots(self.root))
    history = self.root / '.history'
    objects = sorted(history.glob('objects/*/*.z'))
    self.assertEqual(len(objects), 2)
    self.assertFalse((history / first / 'before').exists() or (history / first / 'after').exists())
    one, two = (g.load(history / name / 'revisao.json') for name in (first, second))
    self.assertEqual(one['armazenamento'], g.HISTORY_STORAGE)
    self.assertIsNone(one['anterior'])
    self.assertEqual(two['anterior'], {'revisao': first, 'sha256': g.digest((history / first / 'revisao.json').read_bytes())})
    self.assertEqual((history / 'HEAD').read_text(), second)
    self.assertEqual(g.load_object(history, one['arquivos']['data/pessoas.json']['depois']), changed)
    self.assertEqual(self.command('desfazer', '--revisao', second, '--gravar').returncode, 0)
    self.assertEqual((self.root / 'data/pessoas.json').read_bytes(), changed)
    objects[0].write_bytes(objects[0].read_bytes()[:-3])
    with self.assertRaises(ValueError):
      [g.load_object(history, p.name[:-2]) for p in objects]

  def legacy_revision(self, name, files):
    tx = self.root / '.history' / name
    manifest = {'motivo': 'antiga', 'estado': 'concluida', 'arquivos': {}}
    for path, (before, after) in files.items():
      manifest['arquivos'][path] = {'antes': g.digest(before) if before is not None else None, 'depois': g.digest(after) if after is not None else None}
      for side, content in (('before', before), ('after', after)):
        if content is not None:
          (tx / side / path).parent.mkdir(parents=True, exist_ok=True)
          (tx / side / path).write_bytes(content)
    (tx / 'revisao.json').write_bytes(g.encode(manifest))
    return tx

  def test_legacy_history_migration_is_verified_idempotent_and_undoable(self):
    sys.path.insert(0, str(Path(g.__file__).parent))
    import migrate_history
    original = (self.root / 'data/pessoas.json').read_bytes()
    changed = g.encode([self.person('p001')])
    self.legacy_revision('20261001T100000-aaaaaaaa', {'data/pessoas.json': (original, changed), 'sources/f001/original.pdf': (None, b'%PDF sintetico')})
    self.legacy_revision('20261002T100000-bbbbbbbb', {'data/pessoas.json': (changed, original)})
    preview = migrate_history.migrate(self.root)
    self.assertEqual((preview['revisoes'], preview['arquivos_legados'], preview['objetos_novos'], preview['problemas']), (2, 5, 3, []))
    self.assertTrue((self.root / '.history/20261001T100000-aaaaaaaa/before').exists())
    done = migrate_history.migrate(self.root, True)
    history = self.root / '.history'
    self.assertEqual(len(list(history.glob('objects/*/*.z'))), 3)
    self.assertFalse(any((history / n / side).exists() for n in ('20261001T100000-aaaaaaaa', '20261002T100000-bbbbbbbb') for side in ('before', 'after')))
    second = g.load(history / '20261002T100000-bbbbbbbb/revisao.json')
    self.assertEqual(second['criado_em'], '2026-10-02T10:00:00+00:00')
    self.assertEqual(second['anterior']['revisao'], '20261001T100000-aaaaaaaa')
    self.assertTrue((self.root / done['recibo']).is_file())
    self.assertEqual(migrate_history.migrate(self.root)['ja_migradas'], 2)
    (self.root / 'data/pessoas.json').write_bytes(original)
    self.assertEqual(self.command('desfazer', '--revisao', '20261002T100000-bbbbbbbb', '--gravar').returncode, 0)
    self.assertEqual((self.root / 'data/pessoas.json').read_bytes(), changed)
    following = g.commit(self.root, {'data/pessoas.json': original}, 'nova', g.snapshots(self.root))
    self.assertIsNotNone(g.load(history / following / 'revisao.json')['anterior'])

  def test_legacy_history_migration_refuses_tampered_snapshot(self):
    sys.path.insert(0, str(Path(g.__file__).parent))
    import migrate_history
    tx = self.legacy_revision('20261001T100000-cccccccc', {'data/pessoas.json': (b'[]\n', b'[1]\n')})
    (tx / 'before/data/pessoas.json').write_bytes(b'adulterado')
    self.assertTrue(migrate_history.migrate(self.root)['problemas'])
    with self.assertRaisesRegex(ValueError, 'recusada'):
      migrate_history.migrate(self.root, True)
    self.assertTrue((tx / 'before/data/pessoas.json').exists())

  def test_captures_are_stored_once_and_hydrated_on_read(self):
    capture = {'arquivo': 'entrevista.md', 'sha256': 'a' * 64, 'portal': 'familysearch', 'cobertura': {'descricao': 'Consulta sintética ' * 20}}
    observations = [{'id': f'o{i}', 'captura': copy.deepcopy(capture), 'campo': 'nome', 'valor_original': str(i)} for i in range(3)]
    files = g.outputs({**self.data, 'observacoes': observations})
    stored = json.loads(files['data/observacoes.json'])
    captures = json.loads(files['data/capturas.json'])
    self.assertEqual(len(captures), 1)
    self.assertEqual({o['captura'] for o in stored}, {captures[0]['id']})
    for name, content in files.items():
      (self.root / name).write_bytes(content)
    self.assertEqual(g.read_tree(self.root)['observacoes'], observations)
    self.assertEqual(g.outputs(g.read_tree(self.root)), files)
    (self.root / 'data/observacoes.json').write_bytes(g.encode(observations))
    (self.root / 'data/capturas.json').unlink()
    self.assertEqual(g.read_tree(self.root)['observacoes'], observations)
    (self.root / 'data/observacoes.json').write_bytes(g.encode([{**observations[0], 'captura': 'cap-inexistente'}]))
    with self.assertRaisesRegex(ValueError, 'Captura inexistente'):
      g.read_tree(self.root)

  def test_undo_wont_erase_later_change(self):
    before = g.snapshots(self.root)
    files = {'data/pessoas.json': g.encode([self.person('p003')])}
    revision = g.commit(self.root, files, 'fixture', before)
    (self.root / 'data/pessoas.json').write_text('[]\n')
    self.assertEqual(self.command('desfazer', '--revisao', revision, '--gravar').returncode, 1)
    self.assertEqual((self.root / 'data/pessoas.json').read_text(), '[]\n')

  def test_report_uses_current_resolution_not_historical_notes(self):
    conflict = self.data['conciliacao']['divergencias'][0]
    conflict['situacao'].update(identidade='confirmada_por_relato', sincronizacao='pendente')
    conflict['decisao'] = 'Identidade confirmada; corrigir filiação externa.'
    files = g.report_files(self.data['conciliacao'])
    self.assertIn('Identidade confirmada', files['data/conciliacao-atual.md'].decode())
    (self.root / 'data/divergencias.json').write_text('[]\n')
    self.assertEqual(self.command('validar').returncode, 1)

  def test_transaction_failure_restores_originals(self):
    original = g.snapshots(self.root)
    real = g.atomic
    failed = False
    def failure(path, content):
      nonlocal failed
      if path == self.root / 'data/conciliacao.json' and not failed:
        failed = True
        raise OSError('falha simulada')
      return real(path, content)
    files = {'data/pessoas.json': b'[]\n', 'data/conciliacao.json': b'{}\n'}
    with patch.object(history, 'atomic', side_effect=failure):
      with self.assertRaises(OSError):
        g.commit(self.root, files, 'falha simulada', original)
    for name in files:
      self.assertEqual((self.root / name).read_bytes(), original[name])
    self.assertFalse((self.root / '.history/PENDENTE').exists())

  def test_confirmed_external_id_unique_and_paths_confined(self):
    matches = self.data['conciliacao']['correspondencias']
    for m in matches:
      m.update(ids_familysearch=['ABCD-123'], identidade='confirmada_por_relato', fontes=[{'id': 'f001'}])
    with self.assertRaisesRegex(ValueError, 'duas pessoas'):
      g.validate(self.data, self.root)
    with self.assertRaisesRegex(ValueError, 'fora da árvore'):
      g.safe_path(self.root, '../segredo')

  def test_interrupted_transaction_recovers_whole_revision(self):
    original = g.snapshots(self.root)
    real = g.atomic
    def interrupted(path, content):
      if path == self.root / 'data/conciliacao.json':
        raise KeyboardInterrupt()
      return real(path, content)
    with patch.object(history, 'atomic', side_effect=interrupted):
      with self.assertRaises(KeyboardInterrupt):
        g.commit(self.root, {'data/pessoas.json': b'[]\n', 'data/conciliacao.json': b'{}\n'}, 'interrupção', original)
    self.assertEqual(self.command('validar').returncode, 1)
    self.assertEqual(self.command('recuperar').returncode, 0)
    for name in ['data/pessoas.json', 'data/conciliacao.json']:
      self.assertEqual((self.root / name).read_bytes(), original[name])
    self.assertEqual(self.command('validar').returncode, 0)

  def test_optimistic_file_check_and_chronology(self):
    expected = g.snapshots(self.root)
    (self.root / 'data/pessoas.json').write_text('[]\n')
    with self.assertRaisesRegex(ValueError, 'concorrente'):
      g.commit(self.root, {'data/pessoas.json': b'{}\n'}, 'concorrência', expected)
    self.assertEqual((self.root / 'data/pessoas.json').read_text(), '[]\n')
    bad = copy.deepcopy(self.data)
    bad['pessoas'][0]['nascimento'] = {'data': {'valor': '1950-01-01'}}
    bad['pessoas'][0]['eventos'] = [{'tipo': 'obito', 'data': '1792-12-01'}]
    with self.assertRaisesRegex(ValueError, 'óbito anterior'):
      g.validate(bad, self.root)

  def test_idempotent_init_and_report(self):
    self.assertEqual(self.command('iniciar', '--gravar').returncode, 1)
    self.assertEqual(self.command('relatorio', '--gravar').returncode, 0)
    self.assertEqual(self.command('validar').returncode, 0)


if __name__ == '__main__':
  unittest.main()
