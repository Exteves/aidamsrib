import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import genealogia as g  # noqa: E402
SPEC = importlib.util.spec_from_file_location('propostas', Path(__file__).parents[1] / 'scripts/propostas.py')
pr = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pr)

SOURCE = [{'id': 'f002', 'localizador': 'Certidão sintética, folha 1'}]


class PropostasTests(unittest.TestCase):
  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    self.addCleanup(self.tmp.cleanup)
    self.root = Path(self.tmp.name)
    (self.root / 'data').mkdir()
    (self.root / 'entrevista.md').write_text('Relato sintético.\n')
    (self.root / 'certidao.txt').write_text('Certidão sintética.\n')
    hypothesis = {'valor': '1900', 'estado': 'hipotese', 'fontes': [{'id': 'f001'}]}
    self.data = {
      'pessoas': [
        {'id': 'p001', 'nome': {'valor': 'Pessoa sintética', 'estado': 'relato', 'fontes': [{'id': 'f001'}]},
         'nascimento': {'data': hypothesis}, 'eventos': [{'tipo': 'obito', 'data': None, 'estado': 'hipotese', 'fontes': [{'id': 'f001'}]}]},
        {'id': 'p002', 'nome': {'valor': 'Mãe sintética', 'estado': 'hipotese', 'fontes': [{'id': 'f001'}]}},
      ],
      'relacoes': [{'id': 'r001', 'tipo': 'filiacao', 'progenitor': 'p002', 'filho': 'p001', 'papel': 'mae', 'estado': 'hipotese', 'fontes': [{'id': 'f001'}]}],
      'fontes': [{'id': 'f001', 'caminho': 'entrevista.md'}, {'id': 'f002', 'caminho': 'certidao.txt'}],
    }
    g.migrate(self.data, [])
    for name, content in g.outputs(self.data).items():
      (self.root / name).write_bytes(content)

  def write(self, pid, changes, **extra):
    proposal = {'id': pid, 'estado': 'pendente', 'titulo': 'Nascimento sintético', 'resumo': 'A certidão sintética confirma o ano.',
      'evidencias': [{'fonte': 'f002', 'localizador': 'folha 1'}], 'argumentos': {'a_favor': ['Data legível'], 'contra': []}, 'alteracoes': changes, **extra}
    folder = self.root / pr.FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f'{pid}.json').write_text(json.dumps(proposal, ensure_ascii=False))
    return proposal

  def birth(self, valor='1900'):
    return {'colecao': 'pessoas', 'id': 'p001', 'campo': 'nascimento.data',
      'antes': {'valor': '1900', 'estado': 'hipotese', 'fontes': [{'id': 'f001'}]},
      'depois': {'valor': valor, 'estado': 'documentado', 'fontes': SOURCE}}

  def people(self):
    return {p['id']: p for p in g.read_tree(self.root)['pessoas']}

  def cli(self, *args):
    return subprocess.run([sys.executable, str(Path(pr.__file__)), '--arvore', str(self.root), *args], capture_output=True, text=True)

  def test_approval_simulates_first_then_records_revision_and_decision(self):
    self.write('nascimento', [self.birth()])
    simulation = self.cli('aprovar', '--id', 'nascimento')
    self.assertEqual(simulation.returncode, 0, simulation.stderr)
    self.assertIn('Simulação', simulation.stdout)
    self.assertEqual(self.people()['p001']['nascimento']['data']['estado'], 'hipotese')
    done = self.cli('aprovar', '--id', 'nascimento', '--comentario', 'Conferi a imagem.', '--gravar')
    self.assertEqual(done.returncode, 0, done.stderr)
    self.assertEqual(self.people()['p001']['nascimento']['data'], {'valor': '1900', 'estado': 'documentado', 'fontes': SOURCE})
    saved = json.loads((self.root / pr.FOLDER / 'nascimento.json').read_text())
    self.assertEqual(saved['estado'], 'aprovada')
    self.assertEqual(saved['decisao']['comentario'], 'Conferi a imagem.')
    self.assertTrue((self.root / '.history' / saved['decisao']['revisao']).is_dir())
    self.assertNotEqual(self.cli('aprovar', '--id', 'nascimento', '--gravar').returncode, 0)

  def test_independent_proposals_on_the_same_person_do_not_go_stale(self):
    self.write('nascimento', [self.birth()])
    death = {'tipo': 'obito', 'data': '1970', 'estado': 'documentado', 'fontes': SOURCE}
    burial = {'tipo': 'sepultamento', 'local': 'Cemitério sintético', 'estado': 'documentado', 'fontes': SOURCE}
    self.write('obito', [
      {'colecao': 'pessoas', 'id': 'p001', 'campo': 'eventos[tipo=obito]', 'antes': self.data['pessoas'][0]['eventos'][0], 'depois': death},
      {'colecao': 'pessoas', 'id': 'p001', 'campo': 'eventos[tipo=sepultamento]', 'antes': None, 'depois': burial},
    ])
    for pid in ('obito', 'nascimento'):
      result = self.cli('aprovar', '--id', pid, '--gravar')
      self.assertEqual(result.returncode, 0, result.stderr)
    person = self.people()['p001']
    self.assertEqual(person['nascimento']['data']['estado'], 'documentado')
    self.assertEqual(person['eventos'], [death, burial])

  def test_field_changed_since_preparation_blocks_approval(self):
    self.write('nascimento', [self.birth()])
    stale = self.write('outro', [self.birth('1901')])
    self.assertEqual(self.cli('aprovar', '--id', 'nascimento', '--gravar').returncode, 0)
    listing = json.loads(self.cli('listar', '--json').stdout)
    self.assertEqual({row['id']: row['situacao'].split(':')[0] for row in listing}, {'nascimento': 'aprovada', 'outro': 'desatualizada'})
    result = self.cli('aprovar', '--id', 'outro', '--gravar')
    self.assertNotEqual(result.returncode, 0)
    self.assertIn('desatualizada', result.stderr)
    self.assertEqual(json.loads((self.root / pr.FOLDER / 'outro.json').read_text())['estado'], stale['estado'])

  def test_refusal_keeps_data_and_records_reason(self):
    self.write('nascimento', [self.birth()])
    before = (self.root / 'data/pessoas.json').read_bytes()
    self.assertEqual(self.cli('recusar', '--id', 'nascimento', '--comentario', 'Não é a mesma pessoa.', '--gravar').returncode, 0)
    self.assertEqual((self.root / 'data/pessoas.json').read_bytes(), before)
    saved = json.loads((self.root / pr.FOLDER / 'nascimento.json').read_text())
    self.assertEqual((saved['estado'], saved['decisao']['comentario']), ('recusada', 'Não é a mesma pessoa.'))

  def test_whole_record_change_and_invalid_proposals(self):
    relation = copy.deepcopy(self.data['relacoes'][0])
    relation.update(estado='documentado', fontes=SOURCE)
    self.write('mae', [{'colecao': 'relacoes', 'id': 'r001', 'antes': self.data['relacoes'][0], 'depois': relation}])
    self.assertEqual(self.cli('aprovar', '--id', 'mae', '--gravar').returncode, 0)
    self.assertEqual(g.read_tree(self.root)['relacoes'][0]['estado'], 'documentado')
    self.write('sem-fonte', [self.birth()], evidencias=[{'fonte': 'f999'}])
    self.assertIn('evidência sem fonte catalogada', self.cli('validar').stderr)
    (self.root / pr.FOLDER / 'sem-fonte.json').unlink()
    self.write('sem-registro', [{'colecao': 'pessoas', 'id': 'p404', 'campo': 'nome', 'antes': None, 'depois': {'valor': 'X', 'estado': 'relato', 'fontes': SOURCE}}])
    self.assertIn('Registro inexistente', self.cli('aprovar', '--id', 'sem-registro').stderr)
    self.assertNotEqual(self.cli('aprovar', '--id', '../fora').returncode, 0)
    self.assertEqual(self.cli('validar').returncode, 0)

  def test_paths_create_parents_and_reject_ambiguous_selectors(self):
    record = {'id': 'p1', 'eventos': [{'tipo': 'obito'}, {'tipo': 'obito'}]}
    pr.write_field(record, 'caracteristicas_fisicas.cor_pele', {'valor': 'parda'})
    self.assertEqual(pr.read_field(record, 'caracteristicas_fisicas.cor_pele'), {'valor': 'parda'})
    with self.assertRaises(ValueError):
      pr.read_field(record, 'eventos[tipo=obito]')
    with self.assertRaises(ValueError):
      pr.parse_path('nome..valor')


if __name__ == '__main__':
  unittest.main()
