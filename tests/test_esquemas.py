import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import esquemas
import exemplo
import genealogia as g


class SchemaValidatorTests(unittest.TestCase):
  def test_subset_of_json_schema(self):
    schema = {'$defs': {'id': {'type': 'string', 'minLength': 1, 'pattern': '^p\\d+$'}},
      'type': 'object', 'required': ['id', 'estado'], 'properties': {'id': {'$ref': '#/$defs/id'}, 'estado': {'enum': ['a', 'b']},
        'n': {'type': ['integer', 'null'], 'minimum': 1}, 'ref': {'anyOf': [{'type': 'string'}, {'type': 'object', 'required': ['id']}]},
        'lista': {'type': 'array', 'items': {'type': 'boolean'}}}}
    ok = {'id': 'p1', 'estado': 'a', 'n': None, 'ref': {'id': 'f1'}, 'lista': [True], 'extra': 1}
    self.assertEqual(esquemas.check(ok, schema, schema, '', []), [])
    bad = {'id': 'x', 'n': 0, 'ref': 3, 'lista': [1]}
    errors = esquemas.check(bad, schema, schema, '', [])
    for fragment in ('/estado: campo obrigatório', '/id: formato inválido', '/n: menor que 1', '/ref: não corresponde', '/lista/0: esperado boolean'):
      self.assertTrue(any(fragment in error for error in errors), (fragment, errors))
    self.assertEqual(esquemas.check(True, {'type': 'integer'}, {}, '', []), ['/: esperado integer'])

  def test_every_schema_is_well_formed_and_documented(self):
    names = esquemas.available()
    self.assertGreaterEqual(len(names), 10)
    for name in names:
      schema = esquemas.schema_for(name)
      self.assertTrue(schema['title'] and schema['description'].startswith(f'data/{name}.json'), name)
      for ref in {part.split('"')[0] for part in json.dumps(schema).split('"$ref": "#/$defs/')[1:]}:
        self.assertIn(ref, schema.get('$defs', {}), (name, ref))

  def test_example_tree_matches_every_schema(self):
    self.assertEqual(esquemas.validate_tree(exemplo.EXAMPLE), [])


class CrossFileValidationTests(unittest.TestCase):
  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    self.addCleanup(self.tmp.cleanup)
    self.root = Path(self.tmp.name) / 'trees/familia-exemplo'
    exemplo.write(self.root)
    self.data = g.read_tree(self.root)

  def rejects(self, data, message):
    with self.assertRaisesRegex(ValueError, message):
      g.validate(data, self.root)

  def test_hypotheses_crops_and_tree_metadata_are_checked(self):
    data = copy.deepcopy(self.data)
    data['hipoteses'][0]['pessoas'].append('p999')
    self.rejects(data, 'h001: pessoas inexistentes')
    data = copy.deepcopy(self.data)
    data['hipoteses'][0]['estado'] = 'talvez'
    self.rejects(data, 'hipoteses.json não confere')
    data = copy.deepcopy(self.data)
    data['recortes'] = [{'id': 'c001', 'fonte': 'f002', 'pagina_pdf': 1, 'relacoes': ['r999'], 'descricao': 'Filiação', 'estado': 'revisado'}]
    self.rejects(data, 'c001: relações ou pessoas inexistentes')
    data['recortes'][0].update(relacoes=['r005'], fonte='f999')
    self.rejects(data, 'c001: fonte inexistente')
    data = copy.deepcopy(self.data)
    data['arvore']['raiz'] = 'p999'
    self.rejects(data, 'raiz inexistente')
    data = copy.deepcopy(self.data)
    data['arvore']['id'] = 'outra-familia'
    self.rejects(data, 'difere da pasta')
    data = copy.deepcopy(self.data)
    del data['arvore']['publicacao_autorizada']
    self.rejects(data, 'publicacao_autorizada: campo obrigatório')

  def test_tool_ledgers_are_checked_against_schema_and_sources(self):
    ledger = self.root / 'data/documentos.json'
    ledger.write_bytes(g.encode({'versao': 1, 'entradas': [{'entrada': 'inbox/a.pdf', 'sha256': 'a' * 64, 'estado': 'catalogado', 'fonte': 'f999'}]}))
    self.rejects(self.data, 'documentos.json: fonte inexistente')
    ledger.write_bytes(g.encode({'versao': 1, 'entradas': [{'entrada': 'inbox/a.pdf', 'sha256': 'curto', 'estado': 'catalogado'}]}))
    self.rejects(self.data, 'documentos.json não confere')
    ledger.unlink()
    (self.root / 'data/registro-civil.json').write_bytes(g.encode({'buscas': [], 'pedidos': [{'id': '1', 'tipo': 'Nascimento', 'status': 'Emitida', 'pessoa': 'p999'}]}))
    self.rejects(self.data, 'cita pessoa inexistente')


class PlanTests(unittest.TestCase):
  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    self.addCleanup(self.tmp.cleanup)
    self.root = Path(self.tmp.name) / 'arvore'
    exemplo.write(self.root)

  def test_hypothesis_and_tree_metadata_change_through_plans_with_history(self):
    data = g.read_tree(self.root)
    expected = g.snapshots(self.root)
    hypothesis = data['hipoteses'][0]
    after = {**hypothesis, 'estado': 'descartada', 'descricao': hypothesis['descricao'] + ' Descartada no exemplo.'}
    tree = {**data['arvore'], 'titulo': 'Família Exemplo revisada'}
    plan = {'motivo': 'Revisar hipótese e título', 'alteracoes': [{'colecao': 'hipoteses', 'id': 'h001', 'antes': hypothesis, 'depois': after}],
      'arvore': {'antes': data['arvore'], 'depois': tree}}
    result = g.apply_plan(data, plan)
    g.validate(result, self.root)
    revision = g.commit(self.root, g.outputs(result), plan['motivo'], expected)
    self.assertEqual(g.load(self.root / 'data/hipoteses.json')[0]['estado'], 'descartada')
    self.assertEqual(g.load(self.root / 'data/arvore.json')['titulo'], 'Família Exemplo revisada')
    manifest = g.load(self.root / '.history' / revision / 'revisao.json')
    self.assertIn('data/arvore.json', manifest['arquivos'])
    self.assertIn('data/hipoteses.json', manifest['arquivos'])

  def test_tree_metadata_plan_is_stale_safe_and_keeps_the_id(self):
    data = g.read_tree(self.root)
    with self.assertRaisesRegex(ValueError, 'desatualizado: arvore'):
      g.apply_plan(data, {'motivo': 'x', 'alteracoes': [], 'arvore': {'antes': {}, 'depois': data['arvore']}})
    with self.assertRaisesRegex(ValueError, 'id da genealogia'):
      g.apply_plan(data, {'motivo': 'x', 'alteracoes': [], 'arvore': {'antes': data['arvore'], 'depois': {**data['arvore'], 'id': 'outra'}}})


if __name__ == '__main__':
  unittest.main()
