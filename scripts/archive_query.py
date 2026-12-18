"""Portuguese query patterns over one tree. Never send the question to a service."""
from collections import defaultdict
import re
import sqlite3

import genealogia as g
from investigacao import normalized, interval, source_ids
from planejamento import ancestry
from registros_vitais import inventory
from research_evidence import literal
from workbench import text


def query(root, data, row):
  q = normalized(text(row, 'pergunta')).strip(' ?!.')
  g.require(1 <= len(q) <= 250 and re.search(r'\w', q), 'Informe uma pergunta de até 250 caracteres.')
  names = {p['id']: p['nome']['valor'] for p in data['pessoas']}
  result = []
  note = 'Somente registros locais. Confira as fontes e a cobertura de cada registro.'
  def add(title, detail, record, pid=None, task=None):
    result.append({'titulo': title, 'detalhe': detail, 'pessoa': pid, 'tarefa': task, 'fontes': sorted(source_ids(record))})
  if 'diverg' in q or 'conflit' in q:
    note = 'Divergências registradas na conciliação local com o FamilySearch, inclusive resolvidas.'
    for d in data.get('conciliacao', {}).get('divergencias', []):
      add(names[d['pessoa']], ' · '.join(filter(None, [d['campo'], literal(d.get('importado')), literal(d.get('decisao')), literal(d.get('situacao'))])), d, d['pessoa'])
  elif 'testemunh' in q:
    events = defaultdict(dict)
    for e in data.get('eventos', []):
      if 'casamento' in q and 'casamento' not in normalized(e['tipo']): continue
      for part in e['participantes']:
        if 'testemunh' in normalized(part['papel']) and 'pessoa' in part:
          events[part['pessoa']][e['id']] = e
    note = 'Eventos distintos com papel explícito de testemunha e pessoa identificada. Menções não identificadas ficam de fora.'
    for pid, records in events.items():
      if len(records) >= (2 if re.search('mais de um|varios|dois|repetid', q) else 1):
        add(names[pid], ' · '.join(e['tipo'] + ' ' + literal(e.get('data', {}).get('literal')) for e in records.values()), list(records.values()), pid)
  elif 'sem ' in q and re.search('certidao|registro|nascimento|casamento|obito', q):
    paths = ancestry(data, data['arvore']['raiz'])
    gen = next((n for term, n in [('trisavo', 4), ('tataravo', 5), ('bisavo', 3), ('avo', 2), ('pais', 1)] if term in q), None)
    kind = next((k for k in ('casamento', 'obito') if k in q), 'nascimento')
    note = 'Sem registro próprio completo de ' + kind + ' no inventário. A ausência local não prova inexistência.'
    for p in inventory(data, set(paths), paths)['pessoas']:
      cell = p['documentos'][kind]
      if cell['estado'] != 'disponivel' and (gen is None or gen == p['geracao']):
        add(p['nome'], cell['rotulo'] + ' · geração ' + str(p['geracao']), cell['registros'] + cell['candidatos'], p['pessoa'])
  elif re.search(r'\b(nasceu|nasceram|nascid[oa]s?)\b', q):
    from timeline_map import gazetteer
    place = re.search(r'\bem (.+?)(?= antes| depois| entre|$)', q)
    where = place[1] if place else ''
    states = gazetteer()[1]
    bound = re.search(r'(antes|depois) (?:de )?(\d{4})', q)
    span = re.search(r'entre (\d{4}) e (\d{4})', q)
    note = 'Nascimento registrado na árvore. Filtros de ano excluem datas imprecisas ou desconhecidas.'
    for p in data['pessoas']:
      birth = p.get('nascimento') or {}
      loc = (birth.get('local') or {}).get('valor') or ''
      date = birth.get('data') or {}
      year = interval(date)['inicio']
      if where in states:
        if where not in [normalized(v) for v in loc.split(',')] and not any(states.get(normalized(v)) == states[where] for v in loc.split(',')): continue
      elif where.isdigit() and len(where) == 4:
        if not year or year[:4] != where: continue
      elif where and where not in normalized(loc): continue
      if bound and (not year or not (year[:4] < bound[2] if bound[1] == 'antes' else year[:4] > bound[2])): continue
      if span and (not year or not span[1] <= year[:4] <= span[2]): continue
      if loc or date.get('valor'):
        add(names[p['id']], ' · '.join(f"{c['valor']} ({c['estado']})" for c in (date, (birth.get('local') or {})) if c.get('valor')), birth, p['id'])
  elif 'biologic' in q:
    target = re.split(r'\b(?:do|da|de)\s+', q)[-1] if re.search(r'\b(do|da|de) ', q) else ''
    note = 'Natureza declarada das filiações e hipóteses locais. Vínculos sem natureza explícita não identificam origem biológica.'
    for pid, name in names.items():
      if target and target not in normalized(name): continue
      for r in data['relacoes']:
        if r.get('filho') == pid:
          add(name, ' · '.join([names[r['progenitor']], r.get('natureza') or 'natureza não especificada', r['estado']]), r, pid)
      for h in data.get('hipoteses', []):
        if pid in h.get('pessoas', []): add(name, h['estado'] + ' · ' + h['descricao'], h, pid)
      for t in data.get('tarefas', []):
        if pid in t['pessoas']: add(name, t['pergunta'], t, pid, t['id'])
  else:
    import acervo
    words = re.findall(r'\w+', q)
    terms = [w for w in words if w not in 'o os a as de do da dos das que quais qual quem e em nos na no por documentos fontes mencionam menciona sobre familia essa esta sabemos'.split()]
    if not terms and 'familia' in q:
      pid = row.get('pessoa')
      terms = normalized(names[pid]).split() if pid in names else []
    g.require(terms, 'Inclua o nome da pessoa ou da família que deseja localizar.')
    def matches(value):
      return all(w in normalized(value) for w in terms)
    for p in data['pessoas']:
      if matches(p['nome']['valor']): add(names[p['id']], 'Referências da pessoa', p, p['id'])
    for s in data['fontes']:
      if matches(s.get('titulo', '')): add(s['titulo'], 'Título da fonte', {'fonte': s['id']})
    for m in data.get('mencoes', []):
      if matches(' '.join([m['nome_original'], *m.get('variantes', []), m['trecho']])):
        add(m['nome_original'], m['trecho'][:500] + ' · ' + literal(m['localizador']), m)
    for t in data.get('tarefas', []):
      if matches(t['pergunta']): add(t['pergunta'], t['estado'], t, task=t['id'])
    try:
      found = acervo.search(root, ' '.join(terms), collection='trechos', limit=30)
      note = f"Trechos indexados em {found['cobertura']['fontes_com_trechos']} de {len(data['fontes'])} fontes. Confira o original."
      if found['mais_resultados']: note += ' Mostrando até 30 trechos.'
      for hit in found['resultados']:
        add(literal(hit.get('localizador')) or 'Trecho', hit['resumo'] + ' · ' + literal(hit.get('metodo')), hit)
        result[-1]['pagina'] = (hit.get('localizador') or {}).get('pagina_pdf')
    except (ValueError, OSError, sqlite3.Error):
      note = 'Busca parcial em registros estruturados. Índice de trechos indisponível ou desatualizado. Peça ao agente para verificá-lo.'
  for hit in result[:100]:
    hit['citacoes'] = [{'id': a['id'], 'campo': a['alvo']['campo'], 'fonte': c['fonte'], 'pagina': c.get('pagina_pdf')}
      for a in data.get('afirmacoes', []) if a['alvo']['id'] == hit['pessoa']
      for c in a['citacoes'] if c['fonte'] in hit['fontes']][:12]
  return {'nota': note, 'total': len(result), 'resultados': result[:100]}
