import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import onboarding


class OnboardingTests(unittest.TestCase):
  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    self.addCleanup(self.tmp.cleanup)
    self.root = Path(self.tmp.name)

  def test_fresh_clone_guides_site_install_and_first_tree(self):
    text = onboarding.next_steps(self.root)
    self.assertIn('npm run site:install', text)
    self.assertIn(onboarding.FIRST_PROMPT, text)
    self.assertIn(str(self.root), text)
    self.assertIn('npm run exemplo -- instalar', text)
    self.assertIn(onboarding.GUIDE, text)
    self.assertIn('https://www.familysearch.org', text)
    self.assertIn('https://www.registrocivil.org.br', text)
    self.assertLess(text.index('familysearch.org'), text.index(onboarding.FIRST_PROMPT))
    self.assertLess(text.index('site:install'), text.index(onboarding.FIRST_PROMPT))

  def test_existing_trees_are_listed_without_first_tree_prompt(self):
    (self.root / 'site/node_modules').mkdir(parents=True)
    for slug, meta in (('beta', {'titulo': 'Família Beta'}), ('alfa', None)):
      folder = self.root / 'trees' / slug / 'data'
      folder.mkdir(parents=True)
      (folder / 'arvore.json').write_text(json.dumps(meta) if meta else '{inválido')
    text = onboarding.next_steps(self.root)
    self.assertNotIn('site:install', text)
    self.assertNotIn(onboarding.FIRST_PROMPT, text)
    self.assertNotIn('familysearch.org', text)
    self.assertIn('trees/beta — Família Beta', text)
    self.assertIn('trees/alfa — (arvore.json ilegível)', text)
    self.assertIn('npm run doctor -- --arvore trees/alfa', text)

  def test_example_tree_does_not_count_as_first_genealogy(self):
    folder = self.root / 'trees/familia-exemplo/data'
    folder.mkdir(parents=True)
    (folder / 'arvore.json').write_text('{"titulo": "Família Exemplo"}')
    text = onboarding.next_steps(self.root)
    self.assertIn(onboarding.FIRST_PROMPT, text)
    self.assertIn('trees/familia-exemplo/', text)
    self.assertNotIn('Genealogias encontradas', text)


if __name__ == '__main__':
  unittest.main()
