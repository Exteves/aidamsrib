import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location('preparar_ambiente', Path(__file__).parents[1] / 'scripts/preparar_ambiente.py')
m = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m)


class AmbienteTests(unittest.TestCase):
  def test_languages_are_checked_even_when_commands_exist(self):
    with patch.object(m.shutil, 'which', side_effect=lambda name: '/usr/bin/' + name), patch.object(m.subprocess, 'run', return_value=SimpleNamespace(returncode=0, stdout='List of available languages (1):\neng\n')):
      _, _, missing = m.inventory()
    self.assertEqual(missing, ['tesseract-ocr-por', 'tesseract-ocr-osd'])

  def test_dry_run_does_not_install(self):
    with patch.object(m, 'inventory', return_value=({}, set(), ['poppler-utils'])), patch.object(m, 'supported_system', return_value=True), patch.object(m.os, 'geteuid', return_value=1000), patch.object(m.shutil, 'which', return_value='/usr/bin/sudo'), patch.object(m.subprocess, 'run') as run:
      self.assertEqual(m.main(['--dry-run']), 0)
      run.assert_not_called()

  def test_ready_environment_does_not_use_apt(self):
    with patch.object(m, 'inventory', return_value=({}, {'por', 'osd'}, [])), patch.object(m, 'verify', return_value=True), patch.object(m.subprocess, 'run') as run:
      self.assertEqual(m.main([]), 0)
      run.assert_not_called()

  def test_failed_update_stops_before_install_and_success_claim(self):
    with patch.object(m, 'inventory', return_value=({}, set(), ['poppler-utils'])), patch.object(m, 'supported_system', return_value=True), patch.object(m.os, 'geteuid', return_value=0), patch.object(m.subprocess, 'run', return_value=SimpleNamespace(returncode=100)) as run, patch.object(m, 'verify') as verify:
      self.assertEqual(m.main([]), 1)
      self.assertEqual(run.call_count, 1)
      verify.assert_not_called()

  def test_success_checks_result_and_uses_only_missing_packages(self):
    with patch.object(m, 'inventory', return_value=({}, set(), ['tesseract-ocr-por'])), patch.object(m, 'supported_system', return_value=True), patch.object(m.os, 'geteuid', return_value=0), patch.object(m.subprocess, 'run', return_value=SimpleNamespace(returncode=0)) as run, patch.object(m, 'verify', return_value=True) as verify:
      self.assertEqual(m.main([]), 0)
      self.assertEqual(run.call_args_list[1].args[0], ['apt-get', 'install', '-y', 'tesseract-ocr-por'])
      verify.assert_called_once()

  def test_unsupported_system_refuses_install(self):
    with patch.object(m, 'inventory', return_value=({}, set(), ['poppler-utils'])), patch.object(m, 'supported_system', return_value=False), patch.object(m.subprocess, 'run') as run:
      self.assertEqual(m.main([]), 1)
      run.assert_not_called()


if __name__ == '__main__':
  unittest.main()
