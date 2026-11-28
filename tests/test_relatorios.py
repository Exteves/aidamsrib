import copy
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import genealogia as g
import investigacao as inv
import pesquisa
import relatorios as r


class ReportTests(unittest.TestCase):
  def setUp(self):
    self.temp = tempfile.TemporaryDirectory()
    self.addCleanup(self.temp.cleanup)
    self.root = Path(self.temp.name) / 'alpha'
    (self.root / 'data').mkdir(parents=True)
    (self.root / 'sources').mkdir()
    self.sources = []
    for sid in ('f001', 'f002', 'f003'):
      path = self.root / 'sources' / (sid + '.txt')
      path.write_text('Fonte sintética ' + sid)
      self.sources.append({'id': sid, 'titulo': 'Fonte ' + sid, 'caminho': 'sources/' + path.name, 'sha256': g.digest(path.read_bytes())})
    self.data = {'pessoas': [self.person('p001', '1920', 'Barra, Bahia, Brasil'), self.person('p002', '1880', 'Barra, Bahia, Brasil'), self.person('p003', '1882', 'São Paulo, SP'), self.person('p004', '1850', 'São José')],
      'relacoes': [self.relation('r001', 'p002', 'p001', 'pai'), self.relation('r002', 'p003', 'p001', 'mae'), self.relation('r003', 'p004', 'p002', 'pai'), self.relation('r004', 'p004', 'p003', 'pai')], 'fontes': self.sources, 'tarefas': [], 'afirmacoes': []}
    self.metadata = {'id': 'alpha', 'raiz': 'p001', 'titulo': 'Árvore sintética', 'publicacao_autorizada': False}
    g.migrate(self.data, [])
    self.write()

  def person(self, pid, year, place):
    return {'id': pid, 'nome': {'valor': 'Pessoa ' + pid, 'estado': 'relato', 'fontes': [{'id': 'f001'}]},
      'nascimento': {'data': {'valor': year, 'estado': 'documentado', 'fontes': [{'id': 'f002'}]},
        'local': {'valor': place, 'estado': 'relato', 'fontes': [{'id': 'f001'}]}}}

  def relation(self, rid, parent, child, role):
    return {'id': rid, 'tipo': 'filiacao', 'progenitor': parent, 'filho': child, 'papel': role, 'estado': 'relato', 'natureza': 'registral', 'fontes': [{'id': 'f001'}]}

  def write(self):
    for name, value in g.outputs(self.data).items():
      (self.root / name).write_bytes(value)
    (self.root / 'data/arvore.json').write_bytes(g.encode(self.metadata))

  def report(self):
    return r.analyze(self.data, self.metadata)

  def test_shared_ancestor_counted_once_and_hypothetical_branch_excluded(self):
    self.data['pessoas'].append(self.person('p005', '1800', 'Local não resolvido'))
    candidate = self.relation('r005', 'p005', 'p004', 'pai')
    candidate['estado'] = 'hipotese'
    self.data['relacoes'].append(candidate)
    result = self.report()
    self.assertEqual(result['escopos']['ascendentes']['total_pessoas'], 4)
    self.assertEqual(result['escopos']['todos']['total_pessoas'], 5)
    rows = result['escopos']['ascendentes']['lacunas']['pessoas']
    self.assertEqual(sum(row['pessoa'] == 'p004' for row in rows), 1)
    self.assertEqual(next(row for row in rows if row['pessoa'] == 'p004')['geracao'], 2)
    self.assertTrue(any('Hipótese' in gap for row in rows for gap in row['lacunas']))

  def test_adoptive_nature_and_documentary_review_remain_separate(self):
    self.data['relacoes'][0]['natureza'] = 'adotiva'
    self.data = pesquisa.seed(self.data)
    result = self.report()['escopos']['ascendentes']
    root = next(row for row in result['lacunas']['pessoas'] if row['pessoa'] == 'p001')
    self.assertIn('adotiva', root['naturezas_filiacao'])
    self.assertEqual(result['evidencias']['documentadas_revisadas'], 0)
    self.assertGreater(result['evidencias']['documentadas_pendentes'], 0)
    self.assertTrue(all(row['revisao'] != 'revisada' for row in result['evidencias']['afirmacoes']))

  def test_old_and_approximate_dates_do_not_become_exact_instants(self):
    self.data['pessoas'][3]['nascimento']['data']['valor'] = '1650'
    self.data['pessoas'][1]['nascimento']['data'] = {'valor': '1880-01-01', 'precisao': 'aproximada', 'estado': 'relato', 'fontes': [{'id': 'f001'}]}
    events = self.report()['escopos']['todos']['cronologia']['eventos']
    old = next(e for e in events if 'p004' in e['pessoas'])
    uncertain = next(e for e in events if 'p002' in e['pessoas'])
    self.assertEqual(old['data']['inicio'], '1650-01-01')
    self.assertEqual(old['data']['fim'], '1650-12-31')
    self.assertEqual(old['data']['literal'], '1650')
    self.assertIsNone(uncertain['data']['inicio'])
    self.assertEqual(uncertain['decada'], 'Sem período delimitado')

  def test_source_dependencies_and_capture_fields_do_not_inflate_assertions(self):
    self.data['pessoas'][0]['nascimento']['data']['fontes'] = [{'id': 'f001'}, {'id': 'f002'}]
    self.data['dependencias'] = [{'id': 'd001', 'versao': 1, 'fonte': 'f002', 'derivada_de': ['f001'], 'motivo': 'Reprodução', 'fontes': ['f003']}]
    baseline = self.report()['escopos']['todos']['evidencias']
    self.data['observacoes'] = [{'id': 'o' + str(i), 'fonte': 'f001'} for i in range(100)]
    result = self.report()['escopos']['todos']['evidencias']
    self.assertEqual(result['total_afirmacoes'], baseline['total_afirmacoes'])
    self.assertEqual(result['observacoes_nas_fontes_citadas'], 100)
    fact = next(f for f in result['afirmacoes'] if f['registro'] == 'p001' and f['campo'] == '/nascimento/data')
    self.assertEqual(fact['grupos_fontes'], 1)
    self.assertEqual(len(fact['fontes']), 2)

  def test_geography_literal_groups_are_not_resolved_places_or_inferred_country(self):
    report = self.report()['escopos']['todos']['geografia']
    barra = next(row for row in report['locais_citados'] if row['local'] == 'Barra, Bahia, Brasil')
    self.assertEqual(barra['eventos'], 2)
    self.assertEqual(barra['referencias_nao_resolvidas'], 2)
    country = {row['pais_citado']: row['quantidade'] for row in report['por_pais_citado']}
    self.assertEqual(country['Brasil'], 2)
    self.assertEqual(country['País não identificado'], 2)
    self.assertEqual(report['eventos_com_local'], 4)

  def test_event_with_multiple_participants_counted_once(self):
    self.data['eventos'] = [{'id': 'e001', 'versao': 1, 'tipo': 'casamento', 'data': inv.interval('1910'), 'lugar': 'l001',
      'participantes': [{'pessoa': 'p002', 'papel': 'noivo'}, {'pessoa': 'p003', 'papel': 'noiva'}], 'estado': 'relato', 'fontes': ['f001']}]
    self.data['lugares'] = [{'id': 'l001', 'versao': 1, 'nome_original': 'Barra, Bahia, Brasil', 'identidade': 'nao_resolvida', 'fontes': ['f001']}]
    result = self.report()['escopos']['todos']['geografia']
    self.assertEqual(result['eventos_com_local'], 5)
    self.assertEqual(next(row for row in result['locais_citados'] if row['local'] == 'Barra, Bahia, Brasil')['eventos'], 3)

  def test_local_sequence_is_a_candidate_and_input_remains_unchanged(self):
    self.data['pessoas'][0]['eventos'] = [{'tipo': 'residencia', 'data': '1950', 'local': 'São Paulo, SP, Brasil', 'estado': 'relato', 'fontes': [{'id': 'f001'}]}]
    before = copy.deepcopy(self.data)
    result = self.report()['escopos']['todos']['geografia']
    sequence = next(s for s in result['sequencias'] if s['pessoa'] == 'p001')
    self.assertEqual(sequence['antes']['local'], 'Barra, Bahia, Brasil')
    self.assertEqual(sequence['depois']['data']['literal'], '1950')
    self.assertIn('não migrações comprovadas', result['limite'])
    self.assertEqual(self.data, before)

  def test_resolved_conflict_does_not_count_as_open(self):
    self.data['conciliacao']['divergencias'] = [{'id': 'c001', 'pessoa': 'p001', 'campo': 'nascimento.data', 'atual': '1920', 'importado': '1921', 'decisao': 'Manter documento', 'fontes': [{'id': 'f002'}],
      'situacao': {'pesquisa': 'concluida', 'sincronizacao': 'conciliada'}}]
    result = self.report()['escopos']['todos']['cronologia']
    self.assertEqual(result['divergencias_abertas'], 0)
    self.assertEqual(len(result['divergencias']), 1)

  def test_export_is_private_idempotent_and_does_not_modify_canonical(self):
    before = {p: p.read_bytes() for p in (self.root / 'data').iterdir()}
    result = r.generate(self.root)
    self.assertFalse((self.root / '.archive').exists())
    written = r.generate(self.root, True)
    again = r.generate(self.root, True)
    self.assertEqual(again, written)
    self.assertEqual(result['procedencia'], written['procedencia'])
    for path, content in before.items():
      self.assertEqual(path.read_bytes(), content)
    target = self.root / '.archive/reports' / (written['procedencia']['assinatura'] + '.json')
    self.assertEqual(target.stat().st_mode & 0o777, 0o600)
    self.data['pessoas'][0]['nome']['valor'] = 'Outro nome sintético'
    self.write()
    self.assertNotEqual(r.generate(self.root)['procedencia'], written['procedencia'])

  def test_corrupt_export_and_tree_mismatch_are_rejected(self):
    result = r.generate(self.root, True)
    path = self.root / '.archive/reports' / (result['procedencia']['assinatura'] + '.json')
    value = g.load(path)
    value['escopos']['todos']['total_pessoas'] = 1000
    path.write_bytes(g.encode(value))
    with self.assertRaisesRegex(ValueError, 'alterado'):
      r.generate(self.root, True)
    self.metadata['id'] = 'beta'
    self.write()
    with self.assertRaisesRegex(ValueError, 'Metadados'):
      r.generate(self.root)


if __name__ == '__main__':
  unittest.main()
