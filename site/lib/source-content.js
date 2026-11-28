import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { dirname, join, extname } from 'node:path';
import { resolveDocument } from '../plugins/local-documents.js';
export function sourceContent(tree, source) {
  const blocks = [];
  const warnings = [];
  const read = (path) => {
    const file = resolveDocument(tree.root, { caminho: path });
    if (!file) throw new Error('Arquivo indisponível');
    return readFileSync(file, 'utf8');
  };
  for (const claim of tree.afirmacoes ?? []) for (const c of claim.citacoes ?? []) {
    if (c.fonte !== source.id || !c.transcricao?.trim()) continue;
    const label = [c.pagina_pdf && `Página ${c.pagina_pdf}`, c.localizador].filter(Boolean).join(' · ');
    const state = c.revisao_visual?.estado === 'conferida' ? 'Transcrição com conferência visual registrada' : 'Transcrição · conferência visual pendente';
    if (!blocks.some((b) => b.text === c.transcricao && b.label === label && b.state === state)) blocks.push({ text: c.transcricao, label, state });
  }
  if (['.txt', '.md'].includes(extname(source.caminho ?? '').toLowerCase())) {
    try { blocks.push({ text: read(source.caminho), label: 'Conteúdo do arquivo textual', state: 'Texto da fonte catalogada · não equivale à transcrição de um original histórico' }); }
    catch { warnings.push('Arquivo textual indisponível.'); }
  }
  const manifestPath = source.processamento_documental?.manifesto;
  if (manifestPath) {
    try {
      const manifest = JSON.parse(read(manifestPath));
      if (manifest.fonte !== source.id) throw new Error('Manifesto de outra fonte');
      warnings.push(`Extração: ${(manifest.paginas_processadas ?? []).length} de ${manifest.total_paginas ?? '?'} páginas processadas. A cobertura não implica transcrição integral.`);
      for (const page of manifest.paginas_processadas ?? []) {
        const path = join(dirname(manifestPath), `pagina-${String(page.pagina_pdf).padStart(4, '0')}.txt`);
        try {
          if (!manifest.arquivos?.some((a) => a.caminho === path)) throw new Error('Texto não consta no manifesto');
          const text = read(path);
          blocks.push({ text: text.trim() ? text : 'Nenhum texto extraído nesta página.', label: `Página ${page.pagina_pdf}`, state: `${page.metodo === 'ocr' ? 'OCR' : 'Texto extraído'} · revisão visual pendente` });
        } catch { warnings.push(`Texto da página ${page.pagina_pdf} indisponível.`); }
      }
    } catch { warnings.push('Manifesto de processamento indisponível ou inválido.'); }
  }
  const audioPath = source.processamento_audio?.manifesto;
  if (audioPath) {
    try {
      const manifest = JSON.parse(read(audioPath));
      if (manifest.fonte !== source.id) throw new Error('Manifesto de outra fonte');
      if (manifest.estado === 'falhou') {
        warnings.push('Transcrição de áudio falhou. Consulte o processamento antes de tentar novamente.');
      } else {
        const original = resolveDocument(tree.root, source);
        if (!original || createHash('sha256').update(readFileSync(original)).digest('hex') !== manifest.original_sha256) throw new Error('Original alterado');
        const text = read(manifest.transcricao);
        const artifact = manifest.arquivos?.find((a) => a.caminho === manifest.transcricao);
        if (!artifact || createHash('sha256').update(text).digest('hex') !== artifact.sha256) throw new Error('Transcrição alterada');
        warnings.push('Áudio processado automaticamente; nomes e tempos precisam de conferência ao ouvir o original. Não há identificação de falantes.');
        blocks.push({ text: text.trim() || 'Nenhuma fala transcrita; isso não comprova ausência de fala no áudio.', label: 'Transcrição de áudio com tempos em segundos', state: 'Transcrição automática · revisão auditiva pendente' });
      }
    } catch { warnings.push('Transcrição de áudio indisponível ou com integridade inválida.'); }
  }
  return { blocks, warnings };
}
