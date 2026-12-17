from datetime import date
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import genealogia as g
import research_center as center
import workbench as desk


ROOT = Path(__file__).resolve().parents[1]
BOOK = {'tipo': 'livro', 'id': 'batismos', 'titulo': 'Livro fictício', 'alvo': 'Família de teste', 'total': 90,
  'inicio': 1, 'fim': 40, 'estado': 'legivel', 'nota': 'Folhas digitalizadas 1 a 40.'}


class WorkbenchTests(unittest.TestCase):
  def setUp(self):
    temp = tempfile.TemporaryDirectory()
    self.addCleanup(temp.cleanup)
    self.root = Path(temp.name) / 'familia-exemplo'
    shutil.copytree(ROOT / 'examples/familia-exemplo', self.root)

  def save(self, row):
    before = g.snapshots(self.root)
    preview = desk.execute(self.root, row)
    self.assertEqual(before, g.snapshots(self.root))
    self.assertFalse(preview['gravado'])
    result = desk.execute(self.root, row, True, preview['simulacao'])
    self.assertTrue(result['gravado'])
    return center.run(self.root)

  def test_book_gaps_and_reread(self):
    self.save(BOOK)
    unreadable = dict(BOOK, inicio=12, fim=12, estado='ilegivel')
    self.save(unreadable)
    book = self.save(dict(BOOK, inicio=50, fim=90))['livros'][0]
    self.assertEqual((book['proxima'], book['ilegiveis'], book['lacunas']), (41, [12], [[41, 49]]))
    self.assertEqual(self.save(dict(unreadable, estado='legivel'))['livros'][0]['ilegiveis'], [])
    for bad in [dict(BOOK, fim=91), dict(BOOK, alvo='Outro alvo')]:
      with self.assertRaises(ValueError): desk.execute(self.root, bad)

  def test_stale_confirmation_and_pending_journal(self):
    preview = desk.execute(self.root, BOOK)
    self.assertFalse((self.root / desk.DESK).exists())
    self.save(dict(BOOK, inicio=2))
    with self.assertRaisesRegex(ValueError, 'base mudou'):
      desk.execute(self.root, BOOK, True, preview['simulacao'])
    marker = self.root / '.history/PENDENTE'
    marker.write_text('teste')
    with self.assertRaisesRegex(ValueError, 'interrompida'): desk.execute(self.root, BOOK, True)
    self.assertEqual(marker.read_text(), 'teste')

  def test_private_families_and_evidence(self):
    before = g.snapshots(self.root)
    person = {'id': 'a', 'nomes': ['Nome anterior'], 'locais': ['São Paulo'], 'fontes': ['f001'], 'localizador': 'Item 1'}
    family = {'id': 'ramo-a', 'consentimento': True, 'pessoas': [person]}
    def plan(**changes): return {'tipo': 'familia', 'familia': {**family, **changes}}
    for bad in [plan(consentimento=False), plan(pessoas=[dict(person, pais=['a'])]), plan(pessoas=[dict(person, fontes=['f999'])]),
        plan(pessoas=[dict(person, pais=['x'])]), plan(pessoas=[person, person])]:
      with self.assertRaises(ValueError): desk.execute(self.root, bad)
    first = self.save(plan())['familias'][0]
    with self.assertRaises(ValueError): desk.execute(self.root, plan())
    self.save({**plan(pessoas=[dict(person, pais=['b']), dict(person, id='b')]), 'base': first['base']})
    report = self.save(plan(id='ramo-b', pessoas=[dict(person, locais=['Sao Paulo'])]))
    self.assertEqual(report['coincidencias'][0]['locais'], ['sao paulo'])
    self.assertEqual(report['coincidencias'][0]['fontes'], ['f001'])
    self.assertEqual(before, g.snapshots(self.root))

  def test_decision_history_and_reopening(self):
    entry = {'pessoa': 'p001', 'pergunta': 'Origem?', 'candidato': 'Lugar A', 'teste': 'Conferir assento', 'favor': ['f001'], 'contra': []}
    report = center.run(self.root, {'alternativas': [entry]}, write=True)
    key = report['alternativas'][0]['chave']
    self.assertEqual(g.load(self.root / center.STATE)['alternativas'], [entry])
    row = {'tipo': 'decisao', 'chave': key, 'estado': 'descartada', 'motivo': 'Divergência de lugar.'}
    saved = self.save(row)
    self.assertFalse(saved['alternativas'][0]['reaberta'])
    self.assertFalse(self.save(BOOK)['alternativas'][0]['reaberta'])
    self.assertEqual(len(saved['historico']), 2)
    sources = self.root / 'data/fontes.json'
    data = g.load(sources)
    data[0]['titulo'] = 'Outra descrição da fonte'
    sources.write_bytes(g.encode(data))
    reopened = center.run(self.root)['alternativas'][0]
    self.assertTrue(reopened['reaberta'])
    self.assertEqual(reopened['decisao']['motivo'], row['motivo'])
    self.assertEqual(len(self.save(row)['decisoes'][key]), 2)

  def test_contact_deadline_and_reply(self):
    row = {'tipo': 'pedido', 'tarefa': 't001', 'protocolo': 'EX-1', 'centavos': 4520, 'estado': 'aguardando', 'rever_em': date.today().isoformat()}
    with self.assertRaises(ValueError): desk.execute(self.root, dict(row, centavos=-2))
    with self.assertRaises(ValueError): desk.execute(self.root, dict(row, rever_em='1900-01-01'))
    self.assertEqual(self.save(row)['espera'][0]['id'], 't001')
    reply = self.save(dict(row, estado='respondido', rever_em=None, fonte='f002'))
    self.assertEqual(reply['fila'][0]['id'], 't001')
    self.assertEqual(reply['contatos'][0]['historico'][-1]['fonte'], 'f002')
    self.assertEqual(len(reply['pedidos']['t001']), 2)
    g.validate(g.read_tree(self.root), self.root)

  def test_partial_review_and_quality_never_confirm_a_transcript(self):
    report = center.run(self.root)
    claim = report['revisoes'][0]
    form = desk.form_for(self.root, claim['id'])
    citation = dict(form['citacoes'][0], conferido=False, conhecimento='indireto', informante='Declarante', transcricao='Texto fictício')
    row = {'tipo': 'revisao', 'id': claim['id'], 'base': form['base'], 'concluir': False, 'citacoes': [citation]}
    with self.assertRaises(ValueError): desk.execute(self.root, dict(row, concluir=True))
    saved = self.save(row)
    self.assertEqual(saved['qualidade'][claim['id']][0]['informante'], 'Declarante')
    self.assertEqual(len(saved['revisoes']), len(report['revisoes']))
    self.assertEqual(saved['alvos'][claim['id']], claim['alvo'])
    with self.assertRaisesRegex(ValueError, 'Reabra'): desk.execute(self.root, row)
    self.assertEqual(desk.form_for(self.root, claim['id'])['citacoes'][0]['transcricao'], 'Texto fictício')

  def test_map_requires_source_and_bounded_jurisdiction(self):
    row = {'tipo': 'territorio', 'fonte': 'f002', 'local': 'Vila fictícia', 'referencia': 'São Paulo, SP, Brasil',
      'inicio': 1800, 'fim': 1890, 'localizador': 'Folha 10', 'paroquia': 'Matriz'}
    for bad in [dict(row, fonte='f999'), dict(row, fim=1700), dict(row, referencia='Brasil')]:
      with self.assertRaises(ValueError): desk.execute(self.root, bad)
    saved = self.save(row)
    self.assertEqual(saved['territorios'][0]['ponto']['ibge'], 3550308)
    self.assertTrue(saved['ramos'])
    self.assertTrue(saved['lugares'][0]['ocorrencias'][0]['estado'])

  def test_overview_detects_a_stale_site_and_invalid_source_link(self):
    row = {'tipo': 'manutencao', 'site': desk.site_digest(self.root)}
    self.assertEqual(desk.execute(self.root, row)['verificacoes']['dados_do_site'], 'ok')
    sources = g.load(self.root / 'data/fontes.json')
    sources[0]['caminho'] = 'sources/missing.txt'
    (self.root / 'data/fontes.json').write_bytes(g.encode(sources))
    result = desk.execute(self.root, row)
    self.assertEqual(result['verificacoes']['dados_do_site'], 'aviso')
    self.assertEqual(result['links_locais_invalidos'], ['f001'])
    self.assertTrue(result['incompleto'])

  def test_maintenance_reads_only(self):
    inbox = self.root / 'inbox'
    inbox.mkdir(exist_ok=True)
    for name in ('a.txt', 'b.txt'): (inbox / name).write_text('Mesmo conteúdo')
    result = desk.maintenance(self.root, ROOT)
    self.assertEqual(result['entrada']['duplicado'], 1)
    self.assertTrue(result['revisao_pendente'])
    self.assertEqual(result['diferencas'], [])
    self.assertFalse((self.root / desk.DESK).exists())
    self.assertTrue((inbox / 'b.txt').is_file())
