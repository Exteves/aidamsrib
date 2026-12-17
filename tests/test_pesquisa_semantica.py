import copy
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import genealogia as g
import pesquisa as research
import comparar_capturas as captures
import semantica_capturas as semantic


class SemanticTests(unittest.TestCase):
  def capture(self, birth='1 de março de 1900', name='Pessoa Fictícia', parents=('AAAA-111', 'BBBB-222'), children=('DDDD-444',), changed='Yesterday'):
    text = f'''Vitals
Name • 0 Sources
{name}
Last Changed: {changed}
Contributor
Sex • 0 Sources
Male
Last Changed: {changed}
Birth • 2 Sources
{birth}
Lugar, Brasil
Last Changed: {changed}
Christening
ADD
Death • 0 Sources
Deceased
Burial
ADD
Other Information
Family Members
Spouses and Children
Pessoa Fictícia
CCCC-333
Cônjuge
EEEE-555
No Marriage Events
Children ({len(children)})
{chr(10).join(children)}
ADD CHILD
ADD SPOUSE
Parents and Siblings
{chr(10).join(parents)}
No Marriage Events
Children (2)
CCCC-333
FFFF-666
ADD CHILD
ADD PARENT
Other Relationships
ADD OTHER RELATIONSHIP'''
    return {'versao': 1, 'portal': 'familysearch', 'estado': 'completa_no_escopo', 'paginas': [{'url': 'https://www.familysearch.org/en/tree/person/details/CCCC-333', 'texto': text, 'estado': 'lida'}]}

  def test_dates_language_precision_and_ui_noise(self):
    a = self.capture()
    b = self.capture(birth='March 1, 1900', name='PESSOA FICTÍCIA', changed='Today')
    b['paginas'][0]['texto'] = b['paginas'][0]['texto'].replace('0 Sources', '12 Sources')
    self.assertEqual(captures.compare(a, b)['alteracoes'], [])
    self.assertNotEqual(semantic.date_value('1900'), semantic.date_value('1 March 1900'))
    self.assertNotEqual(semantic.date_value('about 1900'), semantic.date_value('1900'))
    self.assertIn('literal', semantic.date_value('31 February 1900'))

  def test_changes_have_specific_fields_and_parents_exclude_siblings(self):
    a = self.capture()
    parsed = semantic.profile(a['paginas'][0])['campos']
    self.assertEqual(parsed['pais'], ['AAAA-111', 'BBBB-222'])
    self.assertEqual(parsed['filhos'], ['DDDD-444'])
    self.assertEqual(parsed['conjuges'], ['EEEE-555'])
    b = self.capture(birth='2 March 1900', parents=('AAAA-111', 'GGGG-777'))
    changes = captures.compare(a, b)['alteracoes']
    self.assertEqual({f['campo'] for f in changes[0]['campos']}, {'nascimento.data', 'pais'})
    self.assertEqual(changes[0]['tipo'], 'campos_genealogicos_alterados')
    self.assertEqual(captures.compare(a, self.capture(parents=('BBBB-222', 'AAAA-111')))['alteracoes'], [])

  def test_incomplete_children_not_treated_as_removed(self):
    a, b = self.capture(), self.capture()
    b['paginas'][0]['texto'] = b['paginas'][0]['texto'].replace('DDDD-444', 'Loading...')
    result = captures.compare(a, b)
    changes = result['alteracoes'][0]['campos']
    self.assertTrue(all(c['tipo'] == 'campo_nao_observado_agora' for c in changes))
    self.assertTrue(result['extracao']['depois'])

  def test_multiple_unions_share_child_ids_without_duplicates(self):
    a = self.capture()
    a['paginas'][0]['texto'] = a['paginas'][0]['texto'].replace('ADD SPOUSE', 'Outra união\nCCCC-333\nGGGG-777\nChildren (1)\nHHHH-888\nADD CHILD\nADD SPOUSE')
    fields = semantic.profile(a['paginas'][0])['campos']
    self.assertEqual(fields['conjuges'], ['EEEE-555', 'GGGG-777'])
    self.assertEqual(fields['filhos'], ['DDDD-444', 'HHHH-888'])


class ResearchTests(unittest.TestCase):
  def setUp(self):
    self.temp = tempfile.TemporaryDirectory()
    self.addCleanup(self.temp.cleanup)
    self.root = Path(self.temp.name)
    (self.root / 'data').mkdir()
    (self.root / 'sources').mkdir()
    (self.root / 'sources/original.pdf').write_bytes(b'Original ficticio para testar hashes, sem processamento PDF')
    self.data = {'pessoas': [{'id': 'p1', 'nome': {'valor': 'Pessoa Fictícia', 'estado': 'documentado', 'fontes': [{'id': 'f1', 'localizador': 'Página 1'}]}}], 'relacoes': [],
      'fontes': [{'id': 'f1', 'caminho': 'sources/original.pdf'}]}
    g.migrate(self.data, [{'id': 'd1', 'pessoa': 'p1', 'campo': 'nome', 'estado': 'pendente', 'decisao': 'Investigar grafia', 'fontes': [{'id': 'f1'}]}])
    for name, content in g.outputs(self.data).items():
      (self.root / name).write_bytes(content)

  def seeded(self):
    return research.seed(self.data)

  def reviewed(self):
    data = self.seeded()
    claim = data['afirmacoes'][0]
    claim['estado'] = 'revisada'
    citation = claim['citacoes'][0]
    citation.update({'pagina_pdf': 1, 'transcricao': 'Pessoa Fictícia', 'recortes': ['c1'], 'revisao_visual': {'estado': 'conferida', 'data': '2026-10-20', 'responsavel': 'Revisor de teste', 'metodo': 'Inspeção visual de teste', 'sha256_original': g.digest((self.root / 'sources/original.pdf').read_bytes())}})
    (self.root / 'sources/recorte.png').write_bytes(b'fake image test bytes')
    (self.root / 'data/recortes.json').write_bytes(g.encode([{'id': 'c1', 'fonte': 'f1', 'pagina_pdf': 1, 'estado': 'revisado', 'sha256_original': citation['revisao_visual']['sha256_original'], 'caminho': 'sources/recorte.png', 'sha256_recorte': g.digest(b'fake image test bytes')}]))
    return data

  def test_seed_idempotent_no_automatic_visual_confirmation(self):
    data = self.seeded()
    self.assertEqual(len(data['tarefas']), 1)
    self.assertEqual(len(data['afirmacoes']), 1)
    self.assertEqual(research.seed(data), data)
    self.assertEqual(data['afirmacoes'][0]['citacoes'][0]['revisao_visual']['estado'], 'pendente')
    self.assertEqual(data['pessoas'], self.data['pessoas'])
    self.assertEqual(len(research.audit(data)['pendencias_documentais']), 1)
    g.validate(data, self.root)

  def test_review_requires_transcription_crop_source_hash_and_current_claim(self):
    data = self.reviewed()
    g.validate(data, self.root)
    self.assertEqual(research.audit(data)['pendencias_documentais'], [])
    for change in ('transcricao', 'recortes'):
      bad = copy.deepcopy(data)
      bad['afirmacoes'][0]['citacoes'][0][change] = '' if change == 'transcricao' else []
      with self.assertRaises(ValueError):
        g.validate(bad, self.root)
    data['pessoas'][0]['nome']['valor'] = 'Nome retificado'
    with self.assertRaisesRegex(ValueError, 'desatualizada'):
      g.validate(data, self.root)
    self.assertEqual(research.audit(data)['pendencias_documentais'][0]['motivo'], 'afirmacao_alterada')

  def test_modified_original_and_crop_are_rejected(self):
    data = self.reviewed()
    (self.root / 'sources/recorte.png').write_bytes(b'changed')
    with self.assertRaisesRegex(ValueError, 'Recorte alterado'):
      g.validate(data, self.root)
    (self.root / 'sources/recorte.png').write_bytes(b'fake image test bytes')
    (self.root / 'sources/original.pdf').write_bytes(b'changed')
    with self.assertRaisesRegex(ValueError, 'Original mudou'):
      g.validate(data, self.root)

  def test_coverage_includes_people_without_tasks_and_preserves_shared_scope(self):
    people = [{'id': pid, 'nome': {'valor': pid}} for pid in ('p1', 'p2', 'p3')]
    task = {'id': 't1', 'estado': 'concluida', 'pergunta': 'Quem se casou?', 'pessoas': ['p1', 'p2'],
      'buscas': [{'id': 'b1', 'consulta': 'Somente p1'}]}
    data = {'pessoas': people, 'tarefas': [task]}
    self.assertEqual(research.coverage(data)['sem_buscas_registradas'], ['p3'])
    rows = research.coverage(data, 'p2')['pessoas']
    self.assertEqual(len(rows), 1)
    self.assertEqual(rows[0]['buscas'][0]['pessoas_da_tarefa'], ['p1', 'p2'])
    self.assertEqual(rows[0]['buscas'][0]['consulta'], 'Somente p1')
    self.assertEqual(research.coverage({'pessoas': people})['sem_buscas_registradas'], ['p1', 'p2', 'p3'])
    with self.assertRaisesRegex(ValueError, 'Pessoa inexistente'):
      research.coverage(data, 'missing')

  def test_task_search_history_is_append_only_and_scoped(self):
    data = self.seeded()
    task = data['tarefas'][0]
    search = {'id': 'b1', 'data': '2026-10-20', 'acervo': 'Acervo fictício', 'periodo': '1900-1901', 'consulta': 'Nome pesquisado', 'cobertura': 'Livro 1, páginas 1-4', 'resultado': 'Sem resultado neste escopo', 'proximo_passo': 'Consultar livro 2', 'fontes': ['f1']}
    task['buscas'].append(search)
    g.validate(data, self.root)
    after = copy.deepcopy(task)
    after['buscas'] = []
    plan = {'motivo': 'Alterar tarefa', 'alteracoes': [{'colecao': 'tarefas', 'id': task['id'], 'antes': task, 'depois': after}]}
    with self.assertRaisesRegex(ValueError, 'imutáveis'):
      g.apply_plan(data, plan)
    after['buscas'] = [search, {**search, 'id': 'b2'}]
    g.validate(g.apply_plan(data, plan), self.root)
    bad = copy.deepcopy(data)
    bad['tarefas'][0]['pessoas'] = ['missing']
    with self.assertRaises(ValueError):
      g.validate(bad, self.root)

  def test_cli_initialization_undo_and_no_duplicate_revision(self):
    script = Path(g.__file__).with_name('pesquisa.py')
    def run(*args):
      return subprocess.run([sys.executable, str(script), '--arvore', str(self.root), *args], text=True, capture_output=True)
    before = (self.root / 'data/pessoas.json').read_bytes()
    self.assertEqual(run('iniciar').returncode, 0)
    self.assertFalse((self.root / 'data/tarefas.json').exists())
    applied = run('iniciar', '--gravar')
    self.assertEqual(applied.returncode, 0, applied.stderr)
    revision = applied.stdout.splitlines()[0].split(': ')[1]
    again = run('iniciar', '--gravar')
    self.assertIn('Nenhuma alteração', again.stdout)
    self.assertEqual((self.root / 'data/pessoas.json').read_bytes(), before)
    result = subprocess.run([sys.executable, str(Path(g.__file__)), '--arvore', str(self.root), 'desfazer', '--revisao', revision, '--gravar'], capture_output=True, text=True)
    self.assertEqual(result.returncode, 0, result.stderr)
    self.assertFalse((self.root / 'data/tarefas.json').exists())

  def test_untracked_claim_and_pending_review_are_audited(self):
    self.assertEqual(research.audit(self.data)['pendencias_documentais'][0]['motivo'], 'sem_revisao_por_afirmacao')
    bad = self.seeded()
    bad['afirmacoes'][0]['estado'] = 'revisada'
    with self.assertRaises(ValueError):
      g.validate(bad, self.root)


if __name__ == '__main__':
  unittest.main()
