#!/usr/bin/env python3
"""Diagnóstico local, sem instalações, reparos, rede ou alterações na genealogia."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import shlex
import shutil
import subprocess
import sys

import alertas
import backup
import genealogia as g
import lotes_documentais as batches
import pesquisa

ROOT = Path(__file__).resolve().parents[1]


def diagnose(root, backup_dir=None, check_tools=True):
  findings = []
  def add(code, level, description, command=None):
    findings.append({'codigo': code, 'nivel': level, 'descricao': description, 'comando': command})
  prefix = 'python3 scripts/genealogia.py --arvore ' + shlex.quote(str(root))
  if check_tools:
    for tool in ('pdfinfo', 'pdftotext', 'pdftoppm', 'tesseract', 'ocrmypdf', 'node', 'npm'):
      executable = shutil.which(tool)
      if not executable:
        add('ferramenta_' + tool, 'erro', tool + ' ausente', 'npm run setup' if tool not in ('node', 'npm') else 'Instalar Node.js/npm no ambiente')
        continue
      try:
        flag = '-v' if tool in ('pdfinfo', 'pdftotext', 'pdftoppm') else '--version'
        process = subprocess.run([executable, flag], capture_output=True, timeout=15, text=True)
        g.require(process.returncode == 0, 'Executável retornou erro')
        version = (process.stdout or process.stderr).strip().splitlines()
        add('ferramenta_' + tool, 'ok', version[0] if version else tool + ' executado')
      except (ValueError, OSError, subprocess.SubprocessError) as exc:
        add('ferramenta_' + tool, 'erro', str(exc), 'npm run setup:check')
    if shutil.which('tesseract'):
      try:
        process = subprocess.run(['tesseract', '--list-langs'], capture_output=True, text=True, timeout=15)
        missing = {'por', 'osd'} - set(process.stdout.splitlines())
        g.require(process.returncode == 0 and not missing, 'Idiomas ausentes ou não verificáveis: ' + ', '.join(sorted(missing)))
        add('idiomas_ocr', 'ok', 'por e osd disponíveis')
      except (ValueError, OSError, subprocess.SubprocessError) as exc:
        add('idiomas_ocr', 'erro', str(exc), 'npm run setup')
  if (root / '.history/PENDENTE').exists():
    add('revisao_interrompida', 'erro', 'Há diário PENDENTE; confira se o processo terminou antes de recuperar.', prefix + ' recuperar')
  exposed = [name for name in ('.', 'data', 'sources', 'inbox', 'research', '.history', '.archive') if (root / name).is_dir() and not (root / name).is_symlink() and (root / name).stat().st_mode & 0o077]
  add('permissoes', 'aviso' if exposed else 'ok', ('Pastas acessíveis a outros usuários: ' + ', '.join(exposed)) if exposed else 'Pastas da genealogia restritas ao dono',
    'chmod -R go-rwx ' + shlex.quote(str(root)) if exposed else None)
  if (root / '.history/LOCK').exists():
    add('bloqueio', 'aviso', 'LOCK presente. Pode haver revisão ativa; inspecione processo e histórico antes de remover qualquer bloqueio.')
  data = None
  try:
    data = g.read_tree(root)
    g.validate(data, root)
    add('dados', 'ok', f'{len(data["pessoas"])} pessoas e {len(data["relacoes"])} relações; referências e fontes locais válidas')
    if 'conciliacao' not in data:
      add('conciliacao', 'aviso', 'Estado de conciliação não inicializado', prefix + ' iniciar')
    if 'conciliacao' in data:
      for name, content in g.report_files(data['conciliacao']).items():
        if not (root / name).is_file() or (root / name).read_bytes() != content:
          add('projecao', 'erro', 'Projeção desatualizada: ' + name, prefix + ' relatorio --gravar')
  except (ValueError, KeyError, TypeError, OSError, AttributeError, IndexError) as exc:
    add('dados', 'erro', str(exc), prefix + ' validar')
  if data is not None and not all(isinstance(data.get(name), list) and all(isinstance(r, dict) and isinstance(r.get('id'), str) for r in data[name]) for name in g.FILES):
    data = None
  if data is not None:
    try:
      pending = pesquisa.audit(data)['pendencias_documentais']
      add('revisao_documental', 'aviso' if pending else 'ok', f'{len(pending)} afirmações documentadas com revisão pendente/desatualizada',
        'npm run revisar -- --arvore ' + shlex.quote(str(root)) + ' listar' if pending else None)
      warnings = alertas.analyze(data)['alertas']
      add('alertas_genealogicos', 'aviso' if warnings else 'ok', f'{len(warnings)} alertas heurísticos; não são erros comprovados', 'npm run alertas -- --arvore ' + shlex.quote(str(root)) if warnings else None)
    except (ValueError, KeyError, TypeError, OSError, AttributeError, IndexError) as exc:
      add('auditoria', 'erro', 'Não foi possível auditar: ' + str(exc), prefix + ' validar')
    try:
      crops_path = root / 'data/recortes.json'
      crops = g.index(g.load(crops_path), 'recortes') if crops_path.exists() else {}
      sources = {s['id']: s for s in data['fontes']}
      relations = {r['id']: r for r in data['relacoes']}
      for crop in crops.values():
        g.require(crop.get('fonte') in sources, crop['id'] + ': fonte inexistente')
        for field, sha in [('caminho', 'sha256_recorte'), ('imagem_origem', 'sha256_imagem_origem')]:
          if crop.get(field):
            path = g.safe_path(root, crop[field])
            g.require(path.is_file() and backup.sha_file(path) == crop.get(sha), crop['id'] + ': arquivo/hash divergente em ' + field)
        if crop.get('estado') == 'revisado':
          source = sources[crop['fonte']]
          original = g.safe_path(root, source['caminho'])
          g.require(backup.sha_file(original) == crop.get('sha256_original'), crop['id'] + ': original mudou')
          page = crop.get('pagina_pdf')
          if source['caminho'].lower().endswith('.pdf'):
            g.require(type(page) is int and page >= 1, crop['id'] + ': página inválida')
          region, dimensions = crop.get('regiao_pixels'), crop.get('dimensoes_origem', {})
          g.require(isinstance(region, list) and len(region) == 4 and all(type(n) is int for n in region), crop['id'] + ': região inválida')
          x, y, w, h = region
          g.require(x >= 0 and y >= 0 and w > 0 and h > 0 and x + w <= dimensions.get('largura', 0) and y + h <= dimensions.get('altura', 0), crop['id'] + ': recorte fora dos limites catalogados')
          for rid in crop.get('relacoes', []):
            g.require(rid in relations and crop['fonte'] in {ref if isinstance(ref, str) else ref['id'] for ref in relations[rid].get('fontes', [])}, crop['id'] + ': relação/fonte incompatível')
      add('recortes', 'ok', f'{len(crops)} recortes catalogados verificados por metadados e hashes; não equivale a conferência visual')
    except (ValueError, KeyError, TypeError, OSError, AttributeError, IndexError) as exc:
      add('recortes', 'erro', str(exc), 'Conferir data/recortes.json e os originais; não substituir hashes sem investigar')
    for source in data['fontes']:
      processing = source.get('processamento_documental', {})
      if not isinstance(processing, dict):
        add('pdf_' + source['id'], 'erro', 'Metadados de processamento inválidos')
        continue
      if not processing.get('manifesto'):
        continue
      try:
        manifest = g.load(g.safe_path(root, processing['manifesto']))
        if source.get('caminho'):
          original = g.safe_path(root, source['caminho'])
          g.require(backup.sha_file(original) == manifest.get('original_sha256'), 'Original não corresponde ao manifesto')
        for item in manifest.get('arquivos', []):
          artifact = g.safe_path(root, item['caminho'])
          g.require(artifact.is_file() and backup.sha_file(artifact) == item['sha256'], 'Derivado ausente ou alterado')
        add('pdf_' + source['id'], 'aviso' if manifest.get('estado') == 'falhou' else 'ok', source['id'] + ': ' + str(manifest.get('estado')), 'npm run documentos -- --arvore ' + shlex.quote(str(root)) + ' lote --fontes ' + source['id'] + ' --gravar' if manifest.get('estado') == 'falhou' else None)
      except (ValueError, KeyError, TypeError, OSError, AttributeError, IndexError) as exc:
        add('pdf_' + source['id'], 'erro', str(exc), 'Reprocessar a fonte pelo comando documentos lote após conferir o original')
  batch_file = root / batches.STATE
  if batch_file.is_file():
    try:
      ledger = g.load(batch_file)
      g.require(ledger.get('versao') == 1 and isinstance(ledger.get('trabalhos'), dict), 'Índice de lotes inválido')
      pending_count, failed_count, complete_count = 0, 0, 0
      source_map = {s['id']: s for s in data['fontes']} if data else {}
      for job in ledger['trabalhos'].values():
        source = source_map.get(job.get('fonte'))
        g.require(source is not None, 'Lote referencia fonte inexistente')
        if job.get('estado') == 'falhou' and not job.get('paginas'):
          failed_count += 1
        config = {key: job.get(key) for key in ('original_sha256', 'manuscrito', 'dpi', 'idioma', 'versao_pipeline')}
        for number, entry in job.get('paginas', {}).items():
          if entry.get('estado') == 'processada_nao_revisada':
            path = g.safe_path(root, entry['manifesto'])
            g.require(path.is_file() and backup.sha_file(path) == entry.get('sha256_manifesto'), 'Manifesto do lote alterado: ' + entry['manifesto'])
            g.require(batches.valid_manifest(root, entry['manifesto'], config, int(number)) is not None, 'Derivados da página ' + number + ' não conferem')
            complete_count += 1
          elif entry.get('estado') == 'falhou':
            failed_count += 1
          else:
            pending_count += 1
      add('lotes', 'aviso' if pending_count or failed_count else 'ok', f'{complete_count} páginas íntegras; {pending_count} pendentes; {failed_count} falhas',
        'npm run documentos -- --arvore ' + shlex.quote(str(root)) + ' lote --gravar' if pending_count or failed_count else None)
    except (ValueError, OSError, KeyError, TypeError) as exc:
      add('lotes', 'erro', str(exc), 'Conferir os originais e repetir documentos lote para reprocessar derivados inválidos')
  incoming = root / 'inbox'
  if (root / 'source').is_dir():
    add('entrada_antiga', 'aviso', 'Pasta source/ no layout anterior; a caixa de entrada agora se chama inbox/', 'python3 scripts/migrate_directories.py --arvore ' + shlex.quote(str(root)) + ' --gravar')
  try:
    import migracoes
    fmt = migracoes.status(root)
    command = 'npm run migrar -- --arvore ' + shlex.quote(str(root)) + ' --gravar'
    if fmt['pendentes']:
      add('formato_dados', 'aviso', 'Migrações pendentes: ' + ', '.join(fmt['pendentes']) + f' (formato atual {fmt["formato_atual"]})', command)
    elif fmt['registro_pendente']:
      add('formato_dados', 'aviso', f'Dados já no formato {fmt["formato_atual"]}, mas sem formato_dados em arvore.json', command)
    else:
      add('formato_dados', 'ok', f'Formato dos dados: {fmt["formato_atual"]}')
  except (ValueError, OSError, KeyError) as exc:
    add('formato_dados', 'erro', str(exc))
  if (root / '.archive').exists():
    import acervo
    index_state = acervo.status(root)
    add('indice_acervo', 'ok' if index_state['estado'] == 'atual' else 'aviso', 'Índice de consulta: ' + index_state['estado'],
      None if index_state['estado'] == 'atual' else 'npm run acervo -- --arvore ' + shlex.quote(str(root)) + ' preparar --gravar')
  if incoming.is_symlink():
    add('entrada_simbolica', 'erro', 'inbox/ é um link simbólico; conferir sua localização antes de importar')
  count = sum(1 for p in incoming.rglob('*') if p.is_file() and p.name != '.gitkeep' and not g.partial_upload(p.name)) if incoming.is_dir() and not incoming.is_symlink() else 0
  add('entrada', 'aviso' if count else 'ok', f'{count} arquivos na caixa de entrada inbox/', 'npm run documentos -- --arvore ' + shlex.quote(str(root)) + ' importar' if count else None)
  backup_dir = backup_dir or ROOT / '.backups'
  if backup_dir.is_dir() and backup_dir.stat().st_mode & 0o077:
    add('permissoes_backup', 'aviso', 'Pasta de backups acessível a outros usuários: ' + str(backup_dir), 'chmod -R go-rwx ' + shlex.quote(str(backup_dir)))
  copies = backup.archives(backup_dir).get(root.name, [])
  if len(copies) > backup.KEEP_RECENT + backup.KEEP_MONTHS:
    size = sum(item['arquivo'].stat().st_size for item in copies)
    add('backups_acumulados', 'aviso', f'{len(copies)} backups desta genealogia ocupam {size / 1024 ** 3:.1f} GB', 'npm run backup -- limpar')
  receipts = []
  for path in backup_dir.glob('*.verificacao.json') if backup_dir.is_dir() else []:
    try:
      receipt = g.load(path)
      if receipt.get('arvore') == root.name:
        receipts.append(receipt)
    except (ValueError, OSError, TypeError):
      add('recibo_backup', 'aviso', 'Recibo ilegível: ' + path.name)
  if not receipts:
    add('backup', 'aviso', 'Nenhum teste de restauração registrado neste diretório', 'npm run backup -- verificar --arquivo <backup.tar.gz>')
  else:
    try:
      receipt = max(receipts, key=lambda r: datetime.fromisoformat(r['verificado_em']))
      g.require(Path(receipt['arquivo']).name == receipt['arquivo'], 'Caminho inválido no recibo')
      archive = backup_dir / receipt['arquivo']
      g.require(archive.is_file() and backup.sha_file(archive) == receipt['sha256_backup'], 'Backup verificado ausente ou alterado')
      add('backup', 'ok', 'Última restauração registrada: ' + receipt['verificado_em'] + ' — ' + receipt['arquivo'])
      changed = [name for name, sha in receipt.get('dados_sha256', {}).items() if not g.safe_path(root, name).is_file() or backup.sha_file(g.safe_path(root, name)) != sha]
      current_names = {p.relative_to(root).as_posix() for p in (root / 'data').rglob('*') if p.is_file()}
      current_names.update(name for name in ('research/center.json', 'research/workbench.json') if (root / name).is_file())
      changed.extend(sorted(current_names - set(receipt.get('dados_sha256', {}))))
      if changed:
        add('backup_desatualizado', 'aviso', f'{len(set(changed))} arquivos de dados diferem do backup verificado', 'npm run backup -- criar --arvore ' + shlex.quote(str(root)) + ' --gravar')
    except (ValueError, OSError, KeyError, TypeError) as exc:
      add('backup', 'erro', str(exc), 'npm run backup -- verificar --arquivo <backup.tar.gz>')
  return {'arvore': str(root), 'verificado_em': datetime.now(timezone.utc).isoformat(), 'verificacoes': findings,
    'limites': ['Somente leitura; não repara nem instala ferramentas.', 'Links locais conferidos; URLs externas e sessões autenticadas não são consultadas.', 'Backup atual é comparado pelos arquivos de dados; documentos novos exigem nova cópia mesmo sem mudança desses dados.']}


def main():
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument('--arvore', type=Path)
  parser.add_argument('--backups', type=Path)
  parser.add_argument('--json', action='store_true')
  args = parser.parse_args()
  roots = [args.arvore.resolve()] if args.arvore else sorted(p.parent for p in (ROOT / 'trees').glob('*/data') if p.is_dir())
  if not roots:
    print('Nenhuma genealogia encontrada. Informe --arvore.', file=sys.stderr)
    return 1
  reports = [diagnose(root, args.backups) for root in roots]
  if args.json:
    print(g.encode(reports).decode(), end='')
  else:
    for report in reports:
      print('\nÁrvore:', report['arvore'])
      for finding in report['verificacoes']:
        print(f'[{finding["nivel"].upper()}] {finding["codigo"]}: {finding["descricao"]}')
        if finding['comando']:
          print('  Próximo passo:', finding['comando'])
  return int(any(f['nivel'] == 'erro' for r in reports for f in r['verificacoes']))


if __name__ == '__main__': sys.exit(main())
