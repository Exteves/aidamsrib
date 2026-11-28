import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from pesquisa import validate_destinations


class DestinationTests(unittest.TestCase):
  def test_destinations_allow_known_routes_and_physical_archive_without_url(self):
    base = {'plataforma': 'Arquivo', 'caminho': 'Índice > processo 2113', 'objetivo': 'Identificar o processo integral', 'canal': 'instituicao'}
    validate_destinations([base, {**base, 'url': 'https://example.org/catalogo#processo'}, {**base, 'canal': 'local', 'url': '/#fontes'}])
    validate_destinations([])

  def test_invalid_destinations_are_rejected_before_applying_plan(self):
    base = {'plataforma': 'Portal', 'caminho': 'Catálogo', 'objetivo': 'Buscar o livro', 'canal': 'online'}
    for value in [None, {}, [None], [{**base, 'caminho': ''}], [{**base, 'canal': 'automatico'}]]:
      with self.subTest(value=value), self.assertRaises(ValueError):
        validate_destinations(value)
    for url in ['javascript:alert(1)', '//example.org', 'http://example.org', 'https://user:password@example.org', '/\\example.org', '/\nexample.org', 'https://']:
      with self.subTest(url=url), self.assertRaises(ValueError):
        validate_destinations([{**base, 'url': url}])


if __name__ == '__main__':
  unittest.main()
