from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import guarda_privacidade as guard


class PrivacyGuardTests(unittest.TestCase):
  def test_blocks_private_data_and_secrets(self):
    for name in ('trees/x/data/pessoas.json', 'inbox/certidao.pdf', '.backups/a.tar.gz', 'examples/x/.history/HEAD', '.env.local', 'config/cookies.json', 'chave.pem'):
      self.assertIsNotNone(guard.problem(name), name)

  def test_allows_harness_files_and_the_fictional_example(self):
    for name in ('inbox/.gitkeep', 'inbox/LEIA-ME.md', 'scripts/genealogia.py', 'examples/familia-exemplo/data/pessoas.json', 'docs/getting-started.md'):
      self.assertIsNone(guard.problem(name), name)

  def test_repository_is_clean(self):
    self.assertEqual([name for name in guard.files(all_files=True) if guard.problem(name)], [])


if __name__ == '__main__':
  unittest.main()
