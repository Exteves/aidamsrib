from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import artifact
import genealogia as g
import timeline_map as t

EXAMPLE = Path(__file__).resolve().parents[1] / 'examples/familia-exemplo'


def person(pid, name, date=None, place=None, state='documentado'):
  record = {'id': pid, 'nome': {'valor': name, 'estado': 'relato', 'fontes': [{'id': 'f001'}]}, 'eventos': []}
  if date or place:
    record['nascimento'] = {
      **({'data': {'valor': date, 'estado': state, 'fontes': [{'id': 'f001'}]}} if date else {}),
      **({'local': {'valor': place, 'estado': state, 'fontes': [{'id': 'f001'}]}} if place else {}),
    }
  return record


class ResolveTests(unittest.TestCase):
  def test_municipio_citado_antes_da_uf_recebe_a_sede_do_ibge(self):
    place = t.resolve('Fazenda Bôa Esperança, Xique-Xique, BA, Brasil')[0]
    self.assertEqual((place['precisao'], place['nome'], place['ibge']), ('municipio', 'Xique-Xique', 2933604))
    self.assertIn('Sede atual do município de Xique-Xique (BA)', place['nota'])
    # The jurisdiction written in the record wins over a current municipality with the same name as the district.
    self.assertEqual(t.resolve('Wanderley, Cotegipe, Bahia, Brasil')[0]['nome'], 'Cotegipe')
    self.assertEqual(t.resolve('sao paulo, sp, brazil')[0]['chave'], 'm:3550308')

  def test_nome_historico_nao_vira_municipio_atual_pela_grafia(self):
    for literal in ('Barra do Rio Grande, Bahia, Brasil', 'Villa de Sant’Anna do Catú, Bahia, Brasil', 'Região de Irecê, Bahia, Brasil'):
      place = t.resolve(literal)[0]
      self.assertEqual((place['precisao'], place['chave']), ('estado', 'e:BA'), literal)
      self.assertIn('sem posição exata', place['nota'].replace('não tem posição exata', 'sem posição exata'))
    self.assertIn('Mais de um município', t.resolve('Ribeirão Preto / Sorocaba, SP, Brasil')[0]['nota'])

  def test_pais_explicito_e_obrigatorio(self):
    self.assertEqual(t.resolve('Viseu, Portugal')[0]['precisao'], 'pais')
    self.assertEqual(t.resolve('Wanderley, Brasil')[0]['chave'], 'p:BR')
    self.assertNotIn('chave', t.resolve('Cotegipe, BA')[0])  # A UF alone does not imply Brazil.
    self.assertEqual(t.resolve(None), [])

  def test_trajetoria_relatada_resolve_cada_lugar_em_ordem(self):
    parts = t.resolve('Viseu, Portugal → Juiz de Fora, MG, Brasil')
    self.assertEqual([p['texto'] for p in parts], ['Viseu, Portugal', 'Juiz de Fora, MG, Brasil'])
    self.assertEqual([p['precisao'] for p in parts], ['pais', 'municipio'])


class BuildTests(unittest.TestCase):
  def setUp(self):
    self.data = {
      'pessoas': [
        person('p001', 'Ana <b>Teste</b>', '1932-05-01', 'Cotegipe, BA, Brasil'),
        person('p002', 'Bento Teste', '1951', 'São Paulo, SP, Brasil'),
        person('p003', 'Pessoa sem data', None, 'Barra, BA, Brasil'),
        person('p004', 'Pessoa fora do recorte', '1940', 'Cuiabá, MT, Brasil'),
      ],
      'relacoes': [], 'fontes': [{'id': 'f001', 'titulo': 'Entrevista'}],
      'conciliacao': {'cobertura': {}, 'correspondencias': [], 'divergencias': []},
    }

  def test_decadas_continuas_recorte_e_eventos_sem_decada(self):
    model = t.build(self.data, {'p001', 'p002', 'p003'})
    self.assertEqual(model['decadas'], [1930, 1940, 1950])
    fragment, summary, cited = t.render(model, 'Teste')
    self.assertEqual((summary['decadas'], summary['lugares_no_mapa'], summary['eventos_datados'], summary['sem_decada']), (3, 2, 2, 1))
    self.assertNotIn('Cuiabá', fragment)
    self.assertNotIn('<b>Teste</b>', fragment)
    self.assertIn('Ana &lt;b&gt;Teste&lt;/b&gt;', fragment)
    self.assertIn('Nenhum evento datado nesta década.', fragment)
    self.assertIn('Eventos sem década delimitada', fragment)
    self.assertEqual(cited, ['f001'])
    self.assertEqual(fragment.count('data-decade-panel='), 3)
    self.assertIn('data-play', fragment)

  def test_trajeto_liga_eventos_seguintes_da_mesma_pessoa(self):
    self.data['pessoas'][0]['eventos'] = [{'tipo': 'casamento_registrado', 'data': {'valor': '1955-02-01', 'estado': 'documentado', 'fontes': [{'id': 'f001'}]},
      'local': {'valor': 'São Paulo, SP, Brasil', 'estado': 'documentado', 'fontes': [{'id': 'f001'}]}, 'estado': 'documentado', 'fontes': [{'id': 'f001'}]}]
    model = t.build(self.data, {'p001'})
    self.assertEqual([(trip['pessoa'], trip['decada'], trip['de']['nome'], trip['para']['nome']) for trip in model['trajetos']],
      [('p001', 1950, 'Cotegipe', 'São Paulo')])
    self.assertIn('class="trail"', t.render(model, 'Teste')[0])

  def test_seta_e_retrato_mostram_quem_vai_de_onde_para_onde(self):
    self.data['pessoas'][0]['eventos'] = [{'tipo': 'casamento_registrado', 'data': {'valor': '1955-02-01', 'estado': 'documentado', 'fontes': [{'id': 'f001'}]},
      'local': {'valor': 'Barra do Rio Grande, Bahia, Brasil', 'estado': 'documentado', 'fontes': [{'id': 'f001'}]}, 'estado': 'documentado', 'fontes': [{'id': 'f001'}]}]
    model = t.build(self.data, {'p001', 'p002'})
    portrait = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="66 46 164 164" aria-hidden="true"><rect width="300" height="300"/></svg>'
    fragment = t.render(model, 'Teste', portraits={'p001': portrait})[0]
    self.assertIn('<symbol id="retrato-p001" viewBox="66 46 164 164"><rect width="300" height="300"/></symbol>', fragment)
    self.assertIn('href="#retrato-p001"', fragment)
    self.assertNotIn('id="retrato-p002"', fragment)
    self.assertIn('class="avatar-initials" y="4.5">BT</text>', fragment)  # No portrait: the initials stand in.
    self.assertIn('class="arrowhead"', fragment)
    self.assertIn('class="traveler" data-trail="trajeto-1950-0"', fragment)
    self.assertIn('Mudanças de lugar entre registros', fragment)
    self.assertIn('Cotegipe, BA<svg class="move-arrow"', fragment)
    self.assertIn('Bahia (estado)</span>', fragment)
    self.assertIn('class="avatar is-arriving" data-person="p001"', fragment)

  def test_pessoa_permanece_no_ultimo_lugar_ate_o_obito(self):
    self.data['pessoas'][0]['eventos'] = [{'tipo': 'obito', 'data': {'valor': '1975-03-02', 'estado': 'documentado', 'fontes': [{'id': 'f001'}]},
      'local': {'valor': 'São Paulo, SP, Brasil', 'estado': 'documentado', 'fontes': [{'id': 'f001'}]}, 'estado': 'documentado', 'fontes': [{'id': 'f001'}]}]
    model = t.build(self.data, {'p001', 'p002'})
    presence = t.presence_by_decade(model['eventos'], model['decadas'])
    self.assertEqual(presence[1930]['p001'][1], 'nascimento')
    self.assertEqual((presence[1950]['p001'][0]['nome'], presence[1950]['p001'][1]), ('Cotegipe', 'presumida'))
    self.assertEqual((presence[1970]['p001'][0]['nome'], presence[1970]['p001'][1]), ('São Paulo', 'obito'))
    self.assertNotIn('p002', presence[1940])  # Nobody appears before their first positioned record.
    self.assertEqual(presence[1960]['p002'][1], 'presumida')
    fragment = t.render(model, 'Teste')[0]
    self.assertIn('class="avatar is-arriving is-dying" data-person="p001"', fragment)
    self.assertIn('class="avatar-cross"', fragment)
    self.assertIn('<tspan x="0">Ana</tspan>', fragment)
    self.assertIn('data-hold="', fragment)

  def test_registro_so_com_a_uf_nao_tira_a_pessoa_do_municipio(self):
    city, state = t.resolve('Cotegipe, BA, Brasil')[0], t.resolve('Bahia, Brasil')[0]
    self.assertTrue(t.within(state, city))
    self.assertFalse(t.within(t.resolve('Barra do Rio Grande, Bahia, Brasil')[0], city))  # Another, unresolved locality.
    events = [{'inicio_decada': 1900, 'pessoas': ['p9'], 'tipo': 'nascimento', 'data': {'inicio': '1901-01-01'}, 'lugares': [city]},
      {'inicio_decada': 1950, 'pessoas': ['p9'], 'tipo': 'obito', 'data': {'inicio': '1950-01-01'}, 'lugares': [state]}]
    self.assertEqual(t.presence_by_decade(events, [1900, 1950])[1950]['p9'][0]['nome'], 'Cotegipe')

  def test_sem_obito_a_pessoa_sai_sem_cruz(self):
    events = [{'inicio_decada': 1900, 'pessoas': ['p9'], 'tipo': 'nascimento', 'data': {'inicio': '1901-01-01'},
      'lugares': [t.resolve('Cotegipe, BA, Brasil')[0]]}]
    presence = t.presence_by_decade(events, list(range(1900, 2010, 10)))
    self.assertEqual(presence[1990]['p9'][1], 'presumida')
    self.assertEqual(presence[2000]['p9'][1], 'saindo')
    self.assertNotIn(2010, presence)

  def test_retratos_saem_do_gerador_das_cartas(self):
    data = g.read_tree(EXAMPLE.resolve())
    ids = {p['id'] for p in data['pessoas'][:2]}
    portraits = t.portraits(data, ids)
    self.assertEqual(set(portraits), ids)
    for svg in portraits.values():
      self.assertTrue(t.symbol('x', svg).startswith('<symbol id="retrato-x" viewBox="66 46 164 164">'))
    self.assertEqual(t.portraits(data, set()), {})


class ExportTests(unittest.TestCase):
  def test_artefato_da_linha_do_tempo_funciona_sem_rede(self):
    root = EXAMPLE.resolve()
    data = g.read_tree(root)
    g.validate(data, root)
    html, summary, sources = artifact.render_timeline(data, [p['id'] for p in data['pessoas']], 'Linha do tempo <teste>')
    self.assertEqual(re.findall(r'(?:src|href)="(?:https?:)?//', html), [])
    self.assertIn('Linha do tempo &lt;teste&gt;', html)
    self.assertIn('@font-face', html)
    self.assertIn("document.querySelectorAll('[data-timeline]')", html)
    self.assertIn('id="fonte-', html)
    self.assertGreater(summary['lugares_no_mapa'], 0)
    self.assertGreater(sources, 0)
    with self.assertRaisesRegex(ValueError, 'Pessoas inexistentes'):
      artifact.render_timeline(data, ['p999'], 'x')

  def test_cli_simula_sem_gravar(self):
    output = EXAMPLE / 'research'
    before = sorted(output.rglob('*')) if output.exists() else []
    self.assertEqual(artifact.main(['linha-do-tempo', '--arvore', str(EXAMPLE), '--toda-arvore']), 0)
    self.assertEqual(sorted(output.rglob('*')) if output.exists() else [], before)


if __name__ == '__main__':
  unittest.main()
