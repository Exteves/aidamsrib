"""Extrai somente campos reconhecíveis; nunca infere parentesco ou ausência."""
import re
import unicodedata
from datetime import date

PID = r'\b[A-Z0-9]{4}-[A-Z0-9]{3}\b'
LABELS = {'nome': ('Name', 'Nome'), 'sexo': ('Sex', 'Sexo'), 'nascimento': ('Birth', 'Nascimento'),
  'batismo': ('Christening', 'Batismo'), 'obito': ('Death', 'Óbito', 'Falecimento'), 'sepultamento': ('Burial', 'Sepultamento')}
MONTHS = [('january', 'janeiro'), ('february', 'fevereiro'), ('march', 'março'), ('april', 'abril'), ('may', 'maio'), ('june', 'junho'), ('july', 'julho'), ('august', 'agosto'), ('september', 'setembro'), ('october', 'outubro'), ('november', 'novembro'), ('december', 'dezembro')]


def clean(value):
  return ' '.join(unicodedata.normalize('NFC', str(value)).casefold().split())


def date_value(value):
  text = clean(value)
  if re.fullmatch(r'\d{4}', text):
    return {'valor': text, 'precisao': 'ano'}
  match = re.fullmatch(r'(\d{4})-(\d{2})-(\d{2})', text)
  if match:
    try:
      date.fromisoformat(text)
      return {'valor': text, 'precisao': 'dia'}
    except ValueError:
      return {'literal': text}
  for month, names in enumerate(MONTHS, 1):
    alternatives = '|'.join(names)
    match = re.fullmatch(rf'(\d{{1,2}}) (?:de )?(?:{alternatives}) (?:de )?(\d{{4}})', text)
    american = re.fullmatch(rf'(?:{alternatives}) (\d{{1,2}}),? (\d{{4}})', text)
    match = match or american
    if match:
      day, year = map(int, match.groups())
      try:
        return {'valor': date(year, month, day).isoformat(), 'precisao': 'dia'}
      except ValueError:
        break
  # Qualifiers, intervals and illegible readings remain literal, preserving precision.
  return {'literal': text}


def field_blocks(text, warnings=None):
  warnings = warnings if warnings is not None else []
  lines = [line.strip() for line in text.splitlines() if line.strip()]
  headers = {}
  for position, line in enumerate(lines):
    for field, labels in LABELS.items():
      if any(re.fullmatch(re.escape(label) + r'(?:\s*•.*)?', line, re.I) for label in labels):
        headers[position] = field
  fields = {}
  for position, field in headers.items():
    end = min([i for i in headers if i > position] or [len(lines)])
    values = []
    for line in lines[position + 1:end]:
      if re.match(r'Last Changed:|Última alteração:|Reason:|Motivo:|Other Information|Outras informações|Family Members|Membros da família|Detail View', line, re.I):
        break
      if clean(line) in ('add', 'adicionar'):
        break
      values.append(line)
    if not values:
      continue  # An unfilled section is not evidence of absence.
    if field in ('nome', 'sexo'):
      fields[field] = clean(values[0])
      if field == 'sexo':
        fields[field] = {'male': 'masculino', 'female': 'feminino'}.get(fields[field], fields[field])
    else:
      if field == 'obito' and clean(values[0]) in ('living', 'vivo', 'viva', 'deceased', 'falecido', 'falecida'):
        fields['estado_vital'] = 'vivo' if clean(values[0]) in ('living', 'vivo', 'viva') else 'falecido'
        if len(values) == 1:
          continue
        values = values[1:]
      elif field == 'obito':
        fields['estado_vital'] = 'falecido'
      # Require a recognizable date or an explicit status; avoid treating UI labels as dates.
      if not re.search(r'\d{4}', values[0]):
        warnings.append(field + ': conteúdo não interpretado como data')
        continue
      fields[field + '.data'] = date_value(values[0])
      if len(values) > 1:
        fields[field + '.local'] = re.sub(r'\s*,\s*', ', ', clean(values[1]))
  return fields


def family_fields(text, person_id):
  fields, warnings = {}, []
  sections = [('conjuges', r'Spouses and Children|Cônjuges e filhos', r'Parents and Siblings|Pais e irmãos|Other Relationships|Outros relacionamentos'),
    ('pais', r'Parents and Siblings|Pais e irmãos', r'Other Relationships|Outros relacionamentos|Brief Life History|Breve história de vida')]
  children = set()
  for relation, start, end in sections:
    match = re.search(rf'(?:^|\n)\s*(?:{start})\s*\n(.*?)(?=\n\s*(?:{end})\s*(?:\n|$)|\Z)', text, re.S | re.I)
    if not match:
      warnings.append(relation + ': seção não reconhecida')
      continue
    section = match[1]
    groups = re.split(r'(?:ADD CHILD|ADICIONAR FILHO|ADICIONAR CRIANÇA)(?! WITH)', section, flags=re.I)
    adults, complete, found = set(), True, False
    for group in groups:
      child_group = re.search(r'(?:Children|Filhos|Filhas)\s*\((\d+)\)', group, re.I)
      if not child_group:
        # Unknown group structures are not safe to interpret as a complete set.
        if re.search(PID, group):
          complete = False
        continue
      found = True
      before, after = group[:child_group.start()], group[child_group.end():]
      adult_ids = set(re.findall(PID, before)) - {person_id}
      child_ids = set(re.findall(PID, after))
      adults.update(adult_ids)
      if len(child_ids) != int(child_group[1]):
        complete = False
      if relation == 'conjuges':
        children.update(child_ids)
    if found and complete:
      fields[relation] = sorted(adults)
      if relation == 'conjuges':
        fields['filhos'] = sorted(children)
    else:
      warnings.append(relation + ': composição incompleta ou estrutura não reconhecida')
  return fields, warnings


def profile(page):
  text = page.get('texto', page.get('text', ''))
  pid = re.search(PID, page.get('url', ''))
  warnings = []
  fields = field_blocks(text, warnings)
  family, family_warnings = family_fields(text, pid[0] if pid else None)
  warnings.extend(family_warnings)
  fields.update(family)
  if not fields:
    warnings.append('Nenhum campo genealógico reconhecido; comparar texto bruto')
  result = {'campos': fields, 'limites': warnings, 'metodo': 'familysearch-texto-v1'}
  if not fields:
    result['texto_bruto'] = ' '.join(unicodedata.normalize('NFC', text).split())
  return result


def differences(old, new):
  result = []
  for field in sorted(old.keys() | new.keys()):
    if field not in old:
      kind = 'campo_agora_observado'
    elif field not in new:
      kind = 'campo_nao_observado_agora'
    elif old[field] != new[field]:
      kind = 'valor_alterado'
    else:
      continue
    result.append({'campo': field, 'tipo': kind, 'antes': old.get(field), 'depois': new.get(field)})
  return result
