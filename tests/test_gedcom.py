from pathlib import Path
import re
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import exemplo
import gedcom


def structure(text):
  lines = text.splitlines()
  previous, defined, used = -1, set(), set()
  for line in lines:
    match = re.match(r'^(\d+) (@[^@]+@ )?(\w+)( .*)?$', line)
    assert match, line
    level = int(match[1])
    assert level <= previous + 1 and len(line) <= 255, line
    previous = level
    if match[2]:
      defined.add(match[2].strip())
    used.update(re.findall(r' (@[A-Z][^@ ]+@)$', line))
  return lines, used - defined


class GedcomTests(unittest.TestCase):
  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    self.addCleanup(self.tmp.cleanup)
    self.root = Path(self.tmp.name) / 'arvore'
    exemplo.write(self.root)

  def test_export_is_well_formed_and_keeps_evidence(self):
    text, summary = gedcom.export(self.root)
    lines, missing = structure(text)
    self.assertEqual(missing, set())
    self.assertEqual((lines[0], lines[-1]), ('0 HEAD', '0 TRLR'))
    self.assertEqual(summary['pessoas'], 14)
    self.assertIn('1 NAME Paulo /Moreira/', lines)
    self.assertIn('2 DATE 14 MAR 1962', lines)
    self.assertIn('2 DATE ABT 1920', lines)
    self.assertIn('2 NOTE Evidência: relato', lines)
    self.assertIn('3 PAGE certidão, livro A-12, fl. 88, termo 4.417', lines)
    family = text[text.index('@F0001@ FAM'):]
    self.assertIn('1 HUSB @Ip002@\n1 WIFE @Ip003@', family)

  def test_minimum_evidence_omits_reported_facts(self):
    text, summary = gedcom.export(self.root, 'documentado')
    self.assertNotIn('2 DATE 1990', text)
    self.assertNotIn('Filiação: evidência relato', text)
    self.assertNotIn('1 BIRT\n2 PLAC Juiz de Fora, MG, Brasil\n2 NOTE Evidência: relato', text)
    self.assertIn('r001', summary['relacoes_omitidas'])
    self.assertEqual(structure(text)[1], set())

  def test_dates(self):
    self.assertEqual(gedcom.gedcom_date('1956-06-02'), '2 JUN 1956')
    self.assertEqual(gedcom.gedcom_date('1956-06'), 'JUN 1956')
    self.assertEqual(gedcom.gedcom_date('c. 1920'), 'ABT 1920')
    self.assertEqual(gedcom.gedcom_date('entre 1890 (?) e 1900'), '(entre 1890 [?] e 1900)')
    self.assertIsNone(gedcom.gedcom_date(None))


if __name__ == '__main__':
  unittest.main()
