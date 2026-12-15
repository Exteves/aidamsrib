from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import preparar_ambiente  # noqa: E402


class DockerSetupTests(unittest.TestCase):
  def setUp(self):
    self.dockerfile = (ROOT / 'docker/Dockerfile').read_text()
    self.compose = (ROOT / 'compose.yaml').read_text()

  def test_image_has_the_same_document_tools_as_the_host_setup(self):
    for package in [*preparar_ambiente.TOOLS, *preparar_ambiente.LANGUAGES.values(), 'python3-venv']:
      self.assertRegex(self.dockerfile, rf'\b{re.escape(package)}\b', package)

  def test_family_data_never_enters_the_image(self):
    # The build context is docker/ only, and nothing from the repository is copied.
    self.assertIn('context: ./docker', self.compose)
    self.assertEqual(sorted(p.name for p in (ROOT / 'docker').iterdir()), ['Dockerfile', 'entrypoint.sh'])
    self.assertEqual(re.findall(r'^COPY (\S+)', self.dockerfile, re.M), ['entrypoint.sh'])
    self.assertIn('- .:/workspace', self.compose)

  def test_site_is_reachable_only_from_this_computer(self):
    ports = re.findall(r'^\s*-\s*"([^"]+)"', self.compose.split('ports:')[1].split('\n\n')[0], re.M)
    self.assertEqual(ports, ['127.0.0.1:4321:4321'])
    self.assertIn('AIDAMS_CONTAINER=1', self.dockerfile)
    self.assertIn('USER node', self.dockerfile)

  def test_entrypoint_keeps_private_folders_owner_only(self):
    entrypoint = (ROOT / 'docker/entrypoint.sh').read_text()
    self.assertIn('chmod 700', entrypoint)
    self.assertIn('npm --prefix site ci', entrypoint)
    self.assertIn('scripts/python_env.py --setup', entrypoint)


if __name__ == '__main__':
  unittest.main()
