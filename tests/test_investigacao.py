import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import acervo
import documentos
import genealogia as g
import investigacao as inv
import planejamento
import pesquisa
import storage


class InvestigationTests(unittest.TestCase):
  def setUp(self):
    self.temp = tempfile.TemporaryDirectory()
    self.addCleanup(self.temp.cleanup)
    self.root = Path(self.temp.name)
    (self.root / 'data').mkdir()
    self.data = {'pessoas': [
      {'id': 'p001', 'nome': {'valor': 'Clara Almeida', 'estado': 'relato', 'fontes': [{'id': 'f001'}]}, 'nascimento': {'data': {'valor': '1920', 'estado': 'relato', 'fontes': [{'id': 'f001'}]}, 'local': {'valor': 'Barra, Bahia', 'estado': 'relato', 'fontes': [{'id': 'f001'}]}}},
      {'id': 'p002', 'nome': {'valor': 'Joaquim Almeida', 'estado': 'relato', 'fontes': [{'id': 'f001'}]}}
    ], 'relacoes': [{'id': 'r001', 'tipo': 'filiacao', 'progenitor': 'p002', 'filho': 'p001', 'estado': 'relato', 'natureza': 'registral', 'fontes': [{'id': 'f001'}]}],
      'fontes': [], 'tarefas': [], 'afirmacoes': []}
    self.source('f001', 'sources/f001/original.txt', 'Clara nasceu em 1920 segundo a entrevista.\n')
    self.source('f002', 'sources/f002/original.txt', 'Joaquim Almeida, testemunha de casamento; identidade desconhecida.\n')
    g.migrate(self.data, [])
    self.write()
    (self.root / 'data/arvore.json').write_bytes(g.encode({'id': 'teste', 'raiz': 'p001', 'titulo': 'Árvore de teste', 'publicacao_autorizada': False}))

  def source(self, sid, name, content):
    path = self.root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    self.data['fontes'].append({'id': sid, 'titulo': sid, 'caminho': name, 'sha256': g.digest(path.read_bytes())})

  def write(self):
    for name, body in g.outputs(self.data).items():
      (self.root / name).write_bytes(body)

  def capture(self, sid='f003', year='1890'):
    capture = {'versao': 1, 'portal': 'familysearch', 'consultado_em': '2026-10-20T14:00:00Z',
      'estado': 'incompleta', 'escopo': {'ids': ['AAAA-123']}, 'erros': ['Família não conferida'],
      'paginas': [{'url': 'https://www.familysearch.org/en/tree/person/details/AAAA-123', 'estado': 'lida',
        'texto': 'Name\nJoaquim Álmeida\nBirth\n' + year + '\nBarra, Bahia, Brasil\nFamily Members\n'}], 'detalhes': []}
    self.source(sid, 'sources/' + sid + '/coleta.json', json.dumps(capture, ensure_ascii=False))
    return capture

  def task(self, tid, people, priority='media'):
    return {'id': tid, 'pessoas': people, 'fontes': ['f001'], 'pergunta': 'Identificar pais', 'estado': 'aberta', 'prioridade': priority,
      'acervo': 'Livro de casamentos', 'periodo': '1880–1900', 'proximo_passo': 'Delimitar o livro e conferir a filiação.', 'buscas': [], 'planejamento': planejamento.empty_plan()}

  def mention(self):
    return {'id': 'm001', 'versao': 1, 'nome_original': 'Joaquim Almeida', 'fonte': 'f002', 'fontes': ['f002'],
      'localizador': {'descricao': 'linha 1'}, 'trecho': 'Joaquim Almeida, testemunha de casamento', 'variantes': [], 'associados': [], 'candidatos': []}

  def test_seed_keeps_uncertainty_does_not_merge_places_or_add_genealogy(self):
    self.data['pessoas'][1]['nascimento'] = copy.deepcopy(self.data['pessoas'][0]['nascimento'])
    self.data['pessoas'][1]['nascimento']['data']['valor'] = 'cerca de 1890'
    result = inv.seed(self.data)
    g.validate(result, self.root)
    self.assertEqual(result['pessoas'], self.data['pessoas'])
    self.assertEqual(result['relacoes'], self.data['relacoes'])
    self.assertEqual(len(result['lugares']), 2)
    self.assertNotEqual(result['eventos'][0]['lugar'], result['eventos'][1]['lugar'])
    self.assertEqual(result['eventos'][0]['data']['fim'], '1920-12-31')
    self.assertIsNone(result['eventos'][1]['data']['inicio'])
    self.assertEqual(result['eventos'][0]['componentes_originais']['data']['estado'], 'relato')
    self.assertEqual(inv.seed(result), result)
    self.assertIsNone(inv.interval({'valor': '1890-01-01', 'precisao': 'aproximada'})['inicio'])

  def test_capture_extraction_is_literal_idempotent_and_never_identifies_people(self):
    self.capture()
    original = copy.deepcopy(self.data)
    result = inv.observations_from_capture(self.data, self.root, 'f003')
    g.validate(result, self.root)
    self.assertEqual(result['pessoas'], original['pessoas'])
    self.assertEqual(result['relacoes'], original['relacoes'])
    self.assertEqual(result['mencoes'][0]['nome_original'], 'Joaquim Álmeida')
    self.assertEqual(result['mencoes'][0]['candidatos'], [])
    observed = next(o for o in result['observacoes'] if o['campo'] == 'nascimento.data')
    self.assertEqual(observed['valor_normalizado']['valor'], '1890')
    self.assertEqual(observed['valor_original'], '1890')
    name = next(o for o in result['observacoes'] if o['campo'] == 'nome')
    self.assertEqual(name['valor_original'], 'Joaquim Álmeida')
    self.assertEqual(observed['captura']['cobertura']['estado'], 'incompleta')
    self.assertEqual(observed['decisoes'], [])
    self.assertEqual(inv.observations_from_capture(result, self.root, 'f003'), result)

  def test_new_capture_appends_conflicting_observation_without_replacing_prior(self):
    self.capture()
    self.data = inv.observations_from_capture(self.data, self.root, 'f003')
    previous = copy.deepcopy(self.data['observacoes'])
    self.capture('f004', '1892')
    result = inv.observations_from_capture(self.data, self.root, 'f004')
    g.validate(result, self.root)
    self.assertEqual(result['observacoes'][:len(previous)], previous)
    self.assertEqual({o['valor_normalizado']['valor'] for o in result['observacoes'] if o['campo'] == 'nascimento.data'}, {'1890', '1892'})
    self.assertEqual(result['pessoas'], self.data['pessoas'])

  def test_observation_changes_require_append_only_decisions_with_sources(self):
    self.capture()
    self.data = inv.observations_from_capture(self.data, self.root, 'f003')
    before = self.data['observacoes'][0]
    after = {**before, 'valor_normalizado': 'outro nome'}
    plan = {'motivo': 'Retificar leitura', 'alteracoes': [{'colecao': 'observacoes', 'id': before['id'], 'antes': before, 'depois': after}]}
    with self.assertRaisesRegex(ValueError, 'imutável'):
      g.apply_plan(self.data, plan)
    decision = {'estado': 'conflitante', 'data': '2026-10-30', 'motivo': 'Filiação diverge do documento', 'fontes': ['f001']}
    plan['alteracoes'][0]['depois'] = {**before, 'decisoes': [decision]}
    result = g.apply_plan(self.data, plan)
    g.validate(result, self.root)
    altered = result['observacoes'][0]
    removal = {'motivo': 'Apagar decisão', 'alteracoes': [{'colecao': 'observacoes', 'id': altered['id'], 'antes': altered, 'depois': before}]}
    with self.assertRaisesRegex(ValueError, 'imutáveis'):
      g.apply_plan(result, removal)

  def test_candidate_identity_needs_explicit_validation_and_does_not_add_relations(self):
    mention = self.mention()
    mention['candidatos'] = [{'pessoa': 'p002', 'estado': 'candidata', 'favor': ['Nome semelhante'], 'contra': ['Filiação não examinada']}]
    self.data['mencoes'] = [mention]
    g.validate(self.data, self.root)
    original_relations = copy.deepcopy(self.data['relacoes'])
    mention['candidatos'][0].update(estado='confirmada', justificativa='Identidade verificada', fontes=['f001'])
    with self.assertRaisesRegex(ValueError, 'validação do usuário'):
      g.validate(self.data, self.root)
    mention['candidatos'][0]['validacao_usuario'] = 'f001'
    g.validate(self.data, self.root)
    self.assertEqual(self.data['relacoes'], original_relations)

  def test_source_copy_groups_are_explicit_and_dependency_cycles_rejected(self):
    self.data['dependencias'] = [{'id': 'd001', 'versao': 1, 'fonte': 'f002', 'derivada_de': ['f001'], 'motivo': 'Reprodução declarada do mesmo documento', 'fontes': ['f002']}]
    g.validate(self.data, self.root)
    self.assertEqual(inv.evidence_groups(self.data)['grupos'], [['f001', 'f002']])
    self.data['dependencias'].append({'id': 'd002', 'versao': 1, 'fonte': 'f001', 'derivada_de': ['f002'], 'motivo': 'Ciclo', 'fontes': ['f001']})
    with self.assertRaisesRegex(ValueError, 'Ciclo de dependência'):
      g.validate(self.data, self.root)

  def test_person_change_refreshes_materialized_events_in_same_revision_and_undo(self):
    self.data = inv.seed(self.data)
    self.write()
    before = copy.deepcopy(self.data['pessoas'][0])
    after = copy.deepcopy(before)
    after['nascimento']['data']['valor'] = '1921'
    plan = {'motivo': 'Corrigir ano pelo relato', 'alteracoes': [{'colecao': 'pessoas', 'id': 'p001', 'antes': before, 'depois': after}]}
    result = g.apply_plan(self.data, plan)
    g.validate(result, self.root)
    self.assertEqual(result['eventos'][0]['data']['inicio'], '1921-01-01')
    snapshots = g.snapshots(self.root)
    revision = g.commit(self.root, g.outputs(result), plan['motivo'], snapshots)
    undone = subprocess.run([sys.executable, str(Path(g.__file__)), '--arvore', str(self.root), 'desfazer', '--revisao', revision, '--gravar'], capture_output=True, text=True)
    self.assertEqual(undone.returncode, 0, undone.stderr)
    self.assertEqual(g.read_tree(self.root)['eventos'], self.data['eventos'])

  def test_question_finds_unlinked_mentions_and_social_event_without_filiation(self):
    self.data = inv.seed(self.data)
    self.data['mencoes'] = [self.mention()]
    eid = {'id': 'e-social', 'versao': 1, 'tipo': 'casamento', 'data': inv.interval('1890'), 'lugar': self.data['lugares'][0]['id'],
      'participantes': [{'pessoa': 'p001', 'papel': 'noiva'}, {'mencao': 'm001', 'papel': 'testemunha'}], 'estado': 'hipotese', 'fontes': ['f002']}
    self.data['eventos'].append(eid)
    self.write()
    acervo.prepare(self.root, True)
    result = acervo.dossier(self.root, question='Joaquim Almeida', budget=20000)
    self.assertIsNone(result['pessoa'])
    self.assertEqual(result['mencoes'][0]['id'], 'm001')
    self.assertTrue(result['trechos'])
    natural = acervo.dossier(self.root, question='Quais foram os pais de Joaquim Almeida?', budget=20000)
    self.assertTrue(any(m['id'] == 'm001' for m in natural['mencoes']))
    self.assertEqual(natural['mencoes'][0]['candidatos'], [])
    filtered = acervo.search(self.root, 'casamento', collection='eventos', place=eid['lugar'], start='1889-01-01', end='1891-12-31')
    self.assertEqual([r['id'] for r in filtered['resultados']], ['e-social'])
    self.assertEqual(acervo.search(self.root, 'casamento', collection='eventos', start='1900-01-01')['resultados'], [])
    territorial = acervo.dossier(self.root, place=eid['lugar'], start='1889-01-01', end='1891-12-31', budget=20000)
    self.assertEqual([e['id'] for e in territorial['cronologia']], ['e-social'])
    period = acervo.dossier(self.root, start='1889-01-01', end='1891-12-31', budget=20000)
    self.assertEqual([e['id'] for e in period['cronologia']], ['e-social'])
    self.assertEqual(g.read_tree(self.root)['relacoes'], self.data['relacoes'])
    db, _ = acervo.open_index(self.root)
    try:
      self.assertEqual(db.execute('SELECT papel FROM participacoes WHERE mencao=?', ('m001',)).fetchone()[0], 'testemunha')
    finally:
      db.close()

  def test_conflicting_source_without_person_name_is_retrieved(self):
    self.data['conciliacao']['divergencias'] = [{'id': 'c001', 'pessoa': 'p001', 'campo': 'nascimento', 'atual': '1920', 'importado': '1921', 'decisao': 'Manter conflito aberto', 'fontes': [{'id': 'f002'}],
      'situacao': {'identidade': 'nao_avaliada', 'evidencia': 'hipotese', 'pesquisa': 'aberta', 'sincronizacao': 'pendente'}}]
    self.write()
    acervo.prepare(self.root, True)
    result = acervo.dossier(self.root, 'p001', budget=20000)
    self.assertTrue(any(t['fonte'] == 'f002' for t in result['trechos']))
    self.assertEqual(result['conciliacao']['divergencias'][0]['id'], 'c001')

  def test_independent_events_enter_claim_review_without_confusing_collection_ids(self):
    self.data = inv.seed(self.data)
    self.data['relacoes'][0]['estado'] = 'documentado'
    self.data['eventos'].append({'id': 'r001', 'versao': 1, 'tipo': 'testemunho', 'data': inv.interval('1890'), 'lugar': None,
      'participantes': [{'pessoa': 'p001', 'papel': 'testemunha'}], 'estado': 'documentado', 'fontes': ['f002']})
    self.data = pesquisa.seed(self.data)
    g.validate(self.data, self.root)
    event_claim = next(c for c in self.data['afirmacoes'] if c['alvo']['colecao'] == 'eventos')
    self.assertEqual(event_claim['estado'], 'pendente')
    self.assertTrue(any(p['alvo']['colecao'] == 'eventos' for p in pesquisa.audit(self.data)['pendencias_documentais']))
    self.write()
    acervo.prepare(self.root, True)
    claims = acervo.search(self.root, 'Joaquim', person='p002', collection='afirmacoes')['resultados']
    self.assertEqual(len(claims), 1)
    self.assertNotEqual(claims[0]['id'], event_claim['id'])

  def test_context_caps_repeated_records_without_erasing_every_evidence_kind(self):
    self.data = inv.seed(self.data)
    for i in range(40):
      mention = {**self.mention(), 'id': 'm' + str(i), 'candidatos': [{'pessoa': 'p001', 'estado': 'candidata', 'favor': ['Associação a examinar'], 'contra': ['Identidade desconhecida']}]}
      self.data.setdefault('mencoes', []).append(mention)
      self.data['eventos'].append({'id': 'e' + str(i), 'versao': 1, 'tipo': 'casamento', 'data': inv.interval('1890'), 'lugar': None,
        'participantes': [{'pessoa': 'p001', 'papel': 'noiva'}, {'mencao': mention['id'], 'papel': 'testemunha'}], 'estado': 'hipotese', 'fontes': ['f002']})
    self.write()
    acervo.prepare(self.root, True)
    result = acervo.dossier(self.root, 'p001', budget=35000)
    self.assertTrue(result['cronologia'])
    self.assertTrue(result['mencoes'])
    self.assertTrue(result['trechos'])
    self.assertGreater(result['omitidos_por_limite']['mencoes'], 0)
    self.assertLessEqual(len(g.encode(result).decode()), 35000)

  def test_queue_prioritizes_accepted_ancestors_and_waits_for_same_portal(self):
    self.data['pessoas'].append({'id': 'p003', 'nome': {'valor': 'Outro ramo', 'estado': 'hipotese', 'fontes': [{'id': 'f001'}]}})
    self.data['relacoes'].append({'id': 'r002', 'tipo': 'filiacao', 'progenitor': 'p003', 'filho': 'p001', 'estado': 'hipotese', 'fontes': [{'id': 'f001'}]})
    direct = self.task('direta', ['p002'], 'baixa')
    collateral = self.task('colateral', ['p003'], 'alta')
    blocked = self.task('esperar', ['p002'], 'alta')
    blocked['planejamento']['acesso'] = 'indisponivel'
    self.data['tarefas'] = [collateral, blocked, direct]
    queue = planejamento.queue(self.data, 'p001')
    self.assertEqual([t['id'] for t in queue['fila']], ['direta', 'colateral'])
    self.assertEqual(queue['aguardando'][0]['id'], 'esperar')
    self.assertEqual(queue['fila'][0]['linha_direta'][0]['caminho'][0]['natureza'], 'registral')
    self.assertTrue(queue['fila'][0]['lacunas_planejamento'])
    self.assertEqual(self.data['tarefas'][1]['estado'], 'aberta')

  def test_planning_requires_real_coverage_and_ending_criteria_and_keeps_negatives(self):
    task = self.task('t001', ['p001'])
    task['planejamento']['estado'] = 'delimitado'
    self.data['tarefas'] = [task]
    with self.assertRaisesRegex(ValueError, 'Planejamento/objetivo'):
      g.validate(self.data, self.root)
    task['planejamento'] = planejamento.empty_plan()
    task['planejamento']['cobertura_acervo']['estado'] = 'verificada'
    with self.assertRaisesRegex(ValueError, 'Descrição da cobertura'):
      g.validate(self.data, self.root)
    task['planejamento'] = planejamento.empty_plan()
    search = {'id': 'b001', 'data': '2026-10-20', 'acervo': 'Livro 1', 'periodo': '1890', 'consulta': 'Joaquim Almeida', 'cobertura': 'Folhas 1–10', 'resultado': 'Não localizado nesse intervalo', 'proximo_passo': 'Folhas 11–20', 'fontes': ['f002']}
    task['buscas'] = [search]
    other = self.task('t002', ['p002'])
    other['buscas'] = [{**search, 'id': 'b002', 'cobertura': 'Folhas 11–20'}]
    self.data['tarefas'].append(other)
    g.validate(self.data, self.root)
    queue = planejamento.queue(self.data, 'p001')
    self.assertEqual(queue['fila'][0]['consultas_repetidas'][0]['ocorrencias'][0]['cobertura'], 'Folhas 11–20')
    self.write()
    acervo.prepare(self.root, True)
    dossier = acervo.dossier(self.root, 'p001', budget=20000)
    self.assertEqual(dossier['buscas_anteriores'][0]['resultado'], search['resultado'])

  def test_storage_preserves_cited_files_dry_run_bytes_history_and_idempotence(self):
    self.source('f003', 'data/relato-citado.md', 'Relato que deve permanecer no caminho catalogado.')
    self.write()
    artifact = b'{"motivo": "Plano historico sintetico"}\n'
    (self.root / 'data/plano-antigo.json').write_bytes(artifact)
    simulated = storage.organize(self.root)
    self.assertFalse((self.root / 'research').exists())
    self.assertEqual(simulated['movimentos'][0]['antes'], 'data/plano-antigo.json')
    result = storage.organize(self.root, True)
    target = self.root / 'research/plans/plano-antigo.json'
    self.assertEqual(target.read_bytes(), artifact)
    self.assertTrue((self.root / 'data/relato-citado.md').exists())
    self.assertEqual(storage.locate(self.root, 'data/plano-antigo.json')['caminho'], 'research/plans/plano-antigo.json')
    self.assertEqual(target.stat().st_mode & 0o777, 0o600)
    self.assertEqual(storage.organize(self.root, True)['movimentos'], [])
    undo = subprocess.run([sys.executable, str(Path(g.__file__)), '--arvore', str(self.root), 'desfazer', '--revisao', result['revisao'], '--gravar'], capture_output=True, text=True)
    self.assertEqual(undo.returncode, 0, undo.stderr)
    self.assertEqual((self.root / 'data/plano-antigo.json').read_bytes(), artifact)
    self.assertFalse(target.exists())

  def test_portal_cataloging_extracts_observations_in_same_revision(self):
    capture = self.capture()
    # Register as a new source, rather than relying on the fixture's uncataloged entry.
    capture_file = self.root / 'sources/f003/coleta.json'
    self.data['fontes'] = self.data['fontes'][:2]
    self.write()
    people_before = (self.root / 'data/pessoas.json').read_bytes()
    # Input filename differs from the destination chosen by the cataloger.
    entry = self.root / 'entrada.json'
    entry.write_bytes(g.encode(capture))
    capture_file.unlink()
    documentos.register_collection(self.root, entry, write=False)
    self.assertFalse((self.root / 'data/observacoes.json').exists())
    source = documentos.register_collection(self.root, entry, write=True)
    result = g.read_tree(self.root)
    g.validate(result, self.root)
    self.assertTrue(result['observacoes'])
    self.assertEqual(result['observacoes'][0]['fonte'], source['id'])
    self.assertEqual((self.root / 'data/pessoas.json').read_bytes(), people_before)

  def test_uninterpretable_capture_is_preserved_with_explicit_extraction_pending(self):
    capture = {'versao': 1, 'portal': 'civil-registry', 'consultado_em': '2026-10-30T12:00:00Z',
      'estado': 'incompleta', 'erros': ['Tabela com estrutura desconhecida'], 'paginas': [{'estado': 'lida', 'url': 'https://www.registrocivil.org.br/pedidos', 'linhas': [{'campos': []}]}], 'detalhes': []}
    entry = self.root / 'entrada.json'
    original = g.encode(capture)
    entry.write_bytes(original)
    self.write()
    result = documentos.register_collection(self.root, entry, write=True)
    self.assertEqual((self.root / result['caminho']).read_bytes(), original)
    self.assertEqual(result['extracao_observacoes']['estado'], 'pendente')
    data = g.read_tree(self.root)
    self.assertEqual(data.get('observacoes', []), [])
    g.validate(data, self.root)


if __name__ == '__main__':
  unittest.main()
