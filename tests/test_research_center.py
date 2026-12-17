from datetime import date, timedelta
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import dna
import genealogia as g
import research_center as center
from research_profiles import profiles

ROOT = Path(__file__).resolve().parents[1]
NOW = date(2026, 6, 1)


class CenterTests(unittest.TestCase):
  def setUp(self):
    temp = tempfile.TemporaryDirectory()
    self.addCleanup(temp.cleanup)
    self.root = Path(temp.name) / 'familia-exemplo'
    shutil.copytree(ROOT / 'examples/familia-exemplo', self.root)

  def setup_kits(self):
    kit = {'id': 'd01', 'laboratorio': 'Genera', 'ramo': 'materno', 'pessoa': 'p001'}
    matches = [{'id': ref, 'portal': 'Genera', 'data': '2026-01-01', 'nome': 'Segredo', 'email': 'secret@example.org'} for ref in ('m01', 'm02', 'm03')]
    dna.update(self.root, [{**kit, 'pistas': matches, 'gedmatch': 'secret-id'}, {**kit, 'id': 'd02'}], True)

  def test_private_metrics_and_groups(self):
    self.setup_kits()
    plan = {'medidas': [{'teste': 'd01', 'pista': 'm02', 'data': '2026-03-01', 'cm': 120, 'segmento': 22,
      'ramo': 'materno', 'compartilhadas': ['m01']}, {'teste': 'd01', 'pista': 'm01', 'data': '2026-03-01',
      'cm': 80, 'compartilhadas': ['m03']}], 'duplicados': {'d02': 'd01'}}
    draft = center.run(self.root, plan, today=NOW)
    self.assertFalse((self.root / center.STATE).exists())
    self.assertNotIn('secret', json.dumps(draft))
    self.assertNotIn('Segredo', json.dumps(draft))
    self.assertEqual(draft['testes'][1]['duplicado_de'], 'd01')
    matches = draft['testes'][0]['pistas']
    self.assertEqual(matches[0]['id'], 'm02')
    self.assertEqual({m['grupo'] for m in matches}, {'m01'})
    center.run(self.root, plan, write=True)
    self.assertEqual(center.run(self.root)['testes'], draft['testes'])
    for field in [{'segmento': 145}, {'compartilhadas': ['m04']}, {'cm': -1}, {'ramo': 'certo'}, {'nome': 'x'}]:
      with self.assertRaises(ValueError):
        center.run(self.root, {'medidas': [{**plan['medidas'][0], **field}]}, write=True)
    self.assertEqual(center.run(self.root)['testes'], draft['testes'])

  def test_schedule_baseline_and_finish(self):
    original = g.snapshots(self.root)
    center.run(self.root, {'intervalo': 7}, write=True, today=NOW)
    inbox = self.root / 'inbox'
    inbox.mkdir(exist_ok=True)
    (inbox / 'private.txt').write_text('exemplo')
    later = NOW + timedelta(days=7)
    status = center.run(self.root, today=later)['revisao']
    self.assertTrue(status['vencida'])
    self.assertEqual(status['mudancas'], {'entrada': 1})
    center.run(self.root, finish=True, today=later)
    self.assertEqual(center.run(self.root, today=later)['revisao'], status)
    center.run(self.root, finish=True, write=True, today=later)
    self.assertEqual(center.run(self.root, today=later)['revisao']['mudancas'], {})
    self.assertEqual(original, g.snapshots(self.root))
    self.assertIsNone(center.run(self.root, {'intervalo': 0})['revisao']['proxima'])

  def test_contact_wait_and_reply(self):
    waiting = {'tarefa': 't001', 'estado': 'aguardando', 'data': '2026-02-01'}
    report = center.run(self.root, {'contatos': [waiting]}, write=True)
    self.assertFalse(report['fila'])
    self.assertEqual(report['espera'][0]['id'], 't001')
    reply = {**waiting, 'estado': 'respondido', 'data': '2026-02-02'}
    report = center.run(self.root, {'contatos': [reply]}, write=True)
    self.assertEqual(report['contatos'][0]['historico'], [waiting, reply])
    self.assertTrue(report['fila'])
    with self.assertRaises(ValueError):
      center.run(self.root, {'contatos': [{**reply, 'estado': 'incorporado'}]})

  def test_historical_context_and_evidence(self):
    data = g.read_tree(self.root)
    people, places = profiles(data, [{'pessoa': 'p001', 'fonte': 'f001', 'localizador': 'p. 3', 'texto': 'Contexto fictício'}])
    root = people[0]
    self.assertEqual(root['geracao'], 0)
    self.assertEqual(root['cobertura']['Identidade'], 'relato')
    self.assertEqual(root['cobertura']['FamilySearch'], 'lacuna')
    self.assertEqual(root['fatos'][-1]['estado'], 'contexto')
    self.assertTrue(all(f['fontes'] for p in people for f in p['fatos']))
    self.assertTrue(any('Habilitação matrimonial' in s for p in people for s in p['documentos']))
    self.assertTrue(places[0]['ocorrencias'])

  def test_reject_symbolic_link(self):
    folder = self.root / 'research'
    folder.mkdir(exist_ok=True)
    (folder / 'center.json').symlink_to(self.root / 'data/arvore.json')
    with self.assertRaises(ValueError): center.run(self.root, {'intervalo': 1}, write=True)

  def test_read_only_previous_review(self):
    path = self.root / 'research/dna'
    path.mkdir(parents=True, exist_ok=True)
    (path / 'match-review-2026-01-01.md').write_text('| m01 | private | 81,4 cM |')
    self.assertEqual(center.legacy_metrics(self.root, {'d01': {}}), {'m01': 81.4})
    self.assertFalse(center.legacy_metrics(self.root, {'d01': {}, 'd02': {}}))
