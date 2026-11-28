"""English directory names and resolution of preserved historical path references."""
import re

DIRECTORIES = {
  'arvores': 'trees', 'dados': 'data', 'fontes': 'sources', 'source': 'inbox',
  '.historico': '.history', '.acervo': '.archive', '.avaliacoes': '.evaluations',
  'avaliacoes': 'evaluations', 'antes': 'before', 'depois': 'after',
  'geracoes': 'generations', 'dossies': 'dossiers', 'recortes': 'excerpts',
  'preanalise': 'preanalysis', 'processamento': 'processing', 'consultas': 'queries',
  'registro-civil': 'civil-registry', 'sessao-online': 'online-session',
}
# Incoming files wait in inbox/ until catalogued into sources/<id>/.
INBOX = 'inbox'
PREFIXES = {'revisao-': 'review-', 'atualizacoes-': 'updates-'}


def directory_name(name):
  if name in DIRECTORIES:
    return DIRECTORIES[name]
  for old, new in PREFIXES.items():
    if name.startswith(old):
      return new + name[len(old):]
  if name.startswith('Família '):
    return name[len('Família '):] + ' Family'
  if name.startswith('Caso '):
    return name[len('Caso '):] + ' Case'
  return name


def translated_path(name):
  """Translate directories only; the filename and genealogy field names stay intact."""
  parts = str(name).split('/')
  return '/'.join([*(directory_name(p) for p in parts[:-1]), parts[-1]])


def historical_path(root, name):
  """Locate a preserved manifest reference without rewriting the original evidence."""
  original = root / name
  translated = root / translated_path(name)
  return translated if translated.exists() else original


# Records of what already happened keep the paths they had at the time; reads resolve them through historical_path.
HISTORICAL_KEYS = frozenset({'buscas', 'caminho_entrada', 'nome_entrada', 'procedencia', 'decisoes', 'historico_revisoes'})


def translate_references(value, skip=frozenset()):
  if isinstance(value, list):
    return [translate_references(child, skip) for child in value]
  if isinstance(value, dict):
    return {key: child if key in skip else translate_references(child, skip) for key, child in value.items()}
  if isinstance(value, str):
    if re.match(r'^https?://', value, re.I):
      return value
    # Paths embedded in notes are updated only when a directory is followed by '/'.
    pattern = r'(?<![\w.-])(' + '|'.join(re.escape(k) for k in sorted(DIRECTORIES, key=len, reverse=True)) + r')(?=/)'
    def convert(text):
      text = re.sub(r"(?<![\w.-])(?:Família|Caso) [^/\n]+(?=/)", lambda match: directory_name(match[0]), text)
      text = re.sub(pattern, lambda match: DIRECTORIES[match[0]], text)
      for old, new in PREFIXES.items():
        text = re.sub(r'(?<=/)' + re.escape(old) + r'(?=\d{4}-\d{2}-\d{2}/)', new, text)
      return text
    return ''.join(part if re.match(r'^https?://', part, re.I) else convert(part)
      for part in re.split(r'(https?://[^\s<>`]+)', value, flags=re.I))
  return value
