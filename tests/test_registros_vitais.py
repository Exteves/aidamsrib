import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import registros_vitais as r


class VitalInventoryTests(unittest.TestCase):
  def setUp(self):
    self.data = {'pessoas': [{'id': f'p{i:03}', 'nome': {'valor': f'Pessoa {i}'}} for i in range(1, 5)], 'relacoes': [], 'fontes': [], 'tarefas': []}

  def source(self, sid, kind, people, nature='registro_civil', integrity='completo', candidates=None):
    item = {'id': 'v1', 'tipo': kind, 'pessoas': people, 'candidatos': candidates or [], 'natureza': nature,
      'integridade': integrity, 'titular_literal': 'Titular sintético', 'localizador': 'Termo 1', 'pagina_pdf': 1, 'limites': 'A classificação não comprova parentesco.'}
    source = {'id': sid, 'titulo': sid, 'registros_vitais': {'versao': 1, 'itens': [item]}}
    self.data['fontes'].append(source)
    return source

  def report(self, selected=None):
    return r.inventory(self.data, selected or {p['id'] for p in self.data['pessoas']}, {'p001': [], 'p002': [{}]})

  def test_birth_of_child_does_not_give_parent_own_record_or_turn_fact_into_possession(self):
    self.source('f001', 'nascimento', ['p001'])
    self.data['pessoas'][1]['nascimento'] = {'data': {'valor': '1800', 'estado': 'documentado', 'fontes': [{'id': 'f001'}]}}
    report = self.report()
    parent = next(p for p in report['pessoas'] if p['pessoa'] == 'p002')
    self.assertEqual(parent['documentos']['nascimento']['estado'], 'nao_localizado')
    self.assertEqual(parent['fontes_mencionam'], ['f001'])
    self.assertEqual(report['com_registro'], 1)

  def test_shared_marriage_and_duplicate_copies_do_not_inflate_people_counts(self):
    self.source('f001', 'casamento', ['p001', 'p002'], integrity='parcial')
    duplicate = copy.deepcopy(self.data['fontes'][0]); duplicate['id'] = 'f002'; self.data['fontes'].append(duplicate)
    before = copy.deepcopy(self.data)
    report = self.report()
    self.assertEqual(report['por_tipo']['casamento']['parcial'], 2)
    self.assertEqual(report['com_registro'], 2)
    self.assertEqual(self.data, before)

  def test_declaration_candidate_and_annotation_stay_separate_from_civil_records(self):
    self.source('f001', 'obito', ['p001'], nature='declaracao_obito')
    self.source('f002', 'obito', [], candidates=['p002'])
    self.source('f003', 'casamento', ['p003'], nature='averbacao', integrity='referencia')
    self.source('f004', 'nascimento', [])  # Documento de titular ainda sem pessoa local.
    report = self.report()
    rows = {p['pessoa']: p for p in report['pessoas']}
    self.assertEqual(rows['p001']['documentos']['obito']['estado'], 'substituto')
    self.assertEqual(rows['p002']['documentos']['obito']['estado'], 'identidade_pendente')
    self.assertEqual(rows['p003']['documentos']['casamento']['estado'], 'referencia')
    self.assertEqual(report['com_registro'], 0)

  def test_scope_and_only_active_targeted_tasks_preserve_next_steps(self):
    self.data['tarefas'] = [{'id': 't1', 'estado': 'aberta', 'pergunta': 'Conferir original', 'pessoas': ['p002'], 'fontes': [], 'prioridade': 'alta', 'proximo_passo': 'Abrir imagem 10', 'destinos': [], 'documentos_alvo': [{'tipo': 'nascimento', 'pessoas': ['p002']}]},
      {'id': 't2', 'estado': 'concluida', 'documentos_alvo': [{'tipo': 'nascimento', 'pessoas': ['p002']}]}]
    report = self.report({'p002'})
    self.assertEqual(len(report['pessoas']), 1)
    self.assertEqual([t['id'] for t in report['proximos_documentos']], ['t1'])
    self.assertEqual(report['pessoas'][0]['tarefas'][0]['id'], 't1')
    self.assertEqual(report['proximos_documentos'][0]['proximo_passo'], 'Abrir imagem 10')

  def test_invalid_identity_and_false_complete_reference_are_rejected(self):
    source = self.source('f001', 'nascimento', ['p999'])
    with self.assertRaisesRegex(ValueError, 'inexistente'): self.report()
    item = source['registros_vitais']['itens'][0]
    item['pessoas'] = ['p001']; item['candidatos'] = ['p001']
    with self.assertRaisesRegex(ValueError, 'também'): self.report()
    item['candidatos'] = []; item['integridade'] = 'referencia'
    with self.assertRaisesRegex(ValueError, 'reprodução'): self.report()

  def test_reported_possession_is_not_local_file_or_confirmed_birth(self):
    self.source('f001', 'nascimento', ['p001'], nature='relato_posse', integrity='referencia')
    report = self.report()
    self.assertEqual(report['posse_informada'], 1)
    self.assertEqual(report['com_registro'], 0)
    self.assertEqual(report['pessoas'][0]['documentos']['nascimento']['estado'], 'arquivo_pendente')
    self.source('f002', 'nascimento', ['p001'])
    report = self.report()
    self.assertEqual(report['posse_informada'], 0)
    self.assertEqual(report['com_registro'], 1)


if __name__ == '__main__':
  unittest.main()
