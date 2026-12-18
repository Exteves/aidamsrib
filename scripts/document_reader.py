"""Local line suggestions. Pixel coordinates refer only to the displayed rendering."""
import base64
from io import BytesIO
import re
import subprocess

import genealogia as g
from investigacao import normalized

FIELDS = {'filiação': r'\b(filh[oa]s?|pais?|mae|progenitor|avos?)\b', 'participantes': r'\b(padrinho|madrinha|testemunhas?|declarante)\b',
  'lugar': r'\b(natural|residente|municipio|distrito|paroquia|rua|comarca|cidade)\b',
  'data': r'\b(?:1\d{3}|20\d\d|\d{1,2}[/.-]\d{1,2})\b', 'nome': r'\b(nome|contraente|nubente|registrad[oa])\b'}


def command(args, content=None):
  try:
    return subprocess.run(args, input=content, capture_output=True, check=True, timeout=30).stdout
  except (OSError, subprocess.SubprocessError):
    raise ValueError('Confira a página, o Poppler e o Tesseract em português.') from None


def lines(tsv):
  blocks = {}
  for row in tsv.decode('utf8', 'replace').splitlines()[1:]:
    cells = row.split('\t', 11)
    if len(cells) != 12 or cells[0] != '5' or not cells[11].strip(): continue
    x, y, w, h = map(int, cells[6:10])
    blocks.setdefault(tuple(cells[1:5]), []).append((x, y, x + w, y + h, cells[11]))
  for words in blocks.values():
    yield ' '.join(w[4] for w in words), [op(w[i] for w in words) for i, op in enumerate((min, min, max, max))]


def render(path, page):
  try:
    from PIL import Image, ImageOps
  except ImportError:
    raise ValueError('Prepare o ambiente de análise com Pillow para ler imagens.') from None
  pdf = path.suffix.lower() == '.pdf'
  content = BytesIO(command(['pdftoppm', '-f', str(page), '-l', str(page), '-scale-to', '2100', '-singlefile', '-png', str(path)])) if pdf else path
  try:
    with Image.open(content, formats=['PNG', 'JPEG', 'WEBP', 'TIFF']) as img:
      if not pdf: img.seek(page - 1)
      g.require(img.width * img.height <= 40000000, 'Imagem grande demais. Use um recorte revisado.')
      img.thumbnail((2100, 2100))
      view = ImageOps.exif_transpose(img).convert('RGB')
      out = BytesIO()
      view.save(out, format='JPEG', quality=91)
      return out.getvalue(), view.size
  except (OSError, EOFError, Image.DecompressionBombError):
    raise ValueError('Imagem ou página indisponível para leitura.') from None


def inspect(root, data, row):
  source = next((s for s in data['fontes'] if s['id'] == row['fonte']), None)
  page = row['pagina']
  g.require(source and source.get('caminho') and type(page) is int and 0 < page <= 100000, 'Confira a fonte e a página.')
  path = g.safe_path(root, source['caminho'])
  g.require(path == root / source['caminho'] and path.is_file() and path.stat().st_size <= 150000000, 'Original ausente ou acima de 150 MB.')
  ext = path.suffix.lower()
  result = {'tipo': source.get('tipo'), 'pagina': page, 'linhas': [], 'aviso': ''}
  if ext in ('.txt', '.md', '.ged'):
    g.require(path.stat().st_size <= 4000000, 'Texto acima de 4 MB.')
    pages = path.read_text(errors='replace').split('\f')
    g.require(page <= len(pages), 'Página de texto inexistente.')
    entries = [(line, None) for line in pages[page - 1].splitlines() if line.strip()]
    result['metodo'] = 'Texto existente'
  else:
    g.require(ext in ('.pdf', '.png', '.jpeg', '.jpg', '.tif', '.tiff', '.webp'), 'Formato sem leitor local.')
    image, size = render(path, page)
    result.update(imagem=base64.b64encode(image).decode(), tamanho=size, metodo='OCR local · Tesseract LSTM')
    try:
      entries = list(lines(command(['tesseract', 'stdin', 'stdout', '-l', 'por', '--oem', '1', 'tsv'], image)))
    except ValueError as error:
      entries = []
      result['aviso'] = str(error)
  if len(entries) > 400 or any(len(s) > 1000 for s, _ in entries):
    result['aviso'] = 'Prévia limitada a 400 linhas de até 1.000 caracteres.'
  header = normalized(' '.join(line[:150] for line, _ in entries[:5]))
  result['sugestao'] = next((kind for kind in ('nascimento', 'casamento', 'batismo', 'óbito', 'sepultamento', 'habilitação')
    if normalized(kind) in header), None)
  names = [(normalized(p['nome']['valor']), p['id']) for p in data['pessoas']]
  for literal, box in entries[:400]:
    value = normalized(literal[:1000])
    fields = [name for name, pattern in FIELDS.items() if re.search(pattern, value)]
    found = [pid for name, pid in names if ' ' in name and name in value]
    if found and 'nome' not in fields: fields.append('nome')
    result['linhas'].append({'texto': literal[:1000], 'caixa': box, 'campos': fields, 'pessoas': found})
  return result
