from pathlib import Path
import sys
import unittest
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from artifact import branch_ids, render, whatsapp


class ArtifactTests(unittest.TestCase):
  def test_ramo_reune_filiacoes_alternativas_sem_incluir_pessoas_apenas_por_uniao(self):
    data = {
      'pessoas': [{'id': f'p{i:03}'} for i in range(1, 7)],
      'relacoes': [
        {'tipo': 'filiacao', 'filho': 'p002', 'progenitor': 'p004', 'estado': 'documentado'},
        {'tipo': 'filiacao', 'filho': 'p001', 'progenitor': 'p002', 'estado': 'documentado'},
        {'tipo': 'filiacao', 'filho': 'p001', 'progenitor': 'p003', 'estado': 'hipotese'},
        {'tipo': 'filiacao', 'filho': 'p003', 'progenitor': 'p004', 'estado': 'relato'},
        {'tipo': 'casamento', 'pessoas': ['p002', 'p005']},
        {'tipo': 'filiacao', 'filho': 'p006', 'progenitor': 'p001', 'estado': 'documentado'},
      ],
    }
    self.assertEqual(branch_ids(data, 'p001'), ['p001', 'p002', 'p003', 'p004'])
    self.assertEqual(branch_ids(data, 'p001', 2), ['p001', 'p002', 'p003'])
    self.assertEqual(branch_ids(data, 'p003', 1), ['p003'])
    with self.assertRaisesRegex(ValueError, 'Pessoa inexistente'):
      branch_ids(data, 'p007')
    with self.assertRaisesRegex(ValueError, 'inteiro positivo'):
      branch_ids(data, 'p001', 0)

  def test_recorte_preserva_fontes_e_oculta_pessoas_e_dados_fora_do_escopo(self):
    data = {
      'pessoas': [
        {'id': 'p001', 'nome': {'valor': '<script>alert(1)</script>'}},
        {'id': 'p002', 'nome': {'valor': 'Pai do exemplo'}},
        {'id': 'p003', 'nome': {'valor': 'Pessoa privada'}},
      ],
      'relacoes': [
        {'tipo': 'filiacao', 'papel': 'pai', 'progenitor': 'p002', 'filho': 'p001',
         'estado': 'documentado', 'fontes': [{'id': 'f001', 'pagina_pdf': 2}]},
        {'tipo': 'filiacao', 'papel': 'mae', 'progenitor': 'p003', 'filho': 'p001',
         'estado': 'relato', 'fontes': ['f002']},
      ],
      'fontes': [
        {'id': 'f001', 'titulo': 'Certidão de exemplo', 'caminho': 'sources/original.pdf'},
        {'id': 'f002', 'titulo': 'Fonte privada'},
      ],
    }
    result, people, sources = render(data, ['p001', 'p002'], 'Exemplo')
    self.assertEqual((people, sources), (2, 1))
    self.assertIn('href="#p002" data-parent', result)
    self.assertIn('Fonte f001 (página 2)', result)
    self.assertIn('Certidão de exemplo', result)
    self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;', result)
    for excluded in ['<script>alert(1)</script>', 'Pessoa privada', 'Fonte privada', 'sources/original.pdf']:
      self.assertNotIn(excluded, result)

  def test_whatsapp_codifica_texto_e_recusa_previa_local(self):
    hosted = 'https://example.com/artefato?view=tree&lang=pt#p001'
    message, chat = whatsapp(hosted, '+5511999999999')
    parsed = urlsplit(chat)
    self.assertEqual((parsed.netloc, parsed.path), ('wa.me', '/5511999999999'))
    self.assertEqual(parse_qs(parsed.query)['text'], [message])
    self.assertTrue(message.endswith(hosted))
    for bad in ['http://127.0.0.1:4321/', 'https://127.0.0.1/', 'https://localhost/', 'file:///tmp/index.html']:
      with self.subTest(bad=bad), self.assertRaises(ValueError):
        whatsapp(bad)
