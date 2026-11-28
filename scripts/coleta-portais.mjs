// Executado com um objeto Page do Playwright fornecido pelo navegador conectado.
// Não lê credenciais, cookies, storage nem APIs internas. A única ação além de
// navegação é expandir a visualização da família e trocar páginas/períodos existentes.
export async function coletarPortal(page, config) {
  const timeout = config.timeoutMs ?? 20000;
  const limit = config.maxPaginas ?? 30;
  if (!Number.isInteger(limit) || limit < 1 || limit > 100 || !Number.isInteger(timeout) || timeout < 100 || timeout > 60000) throw new Error('Limites de coleta inválidos');
  const result = { versao: 1, portal: config.portal, consultado_em: new Date().toISOString(), estado: 'completa_no_escopo', escopo: {}, paginas: [], detalhes: [], erros: [], limites: ['Cobertura restrita ao escopo solicitado; não comprova ausência em outras coleções ou períodos.'] };
  const host = config.portal === 'familysearch' ? 'www.familysearch.org' : config.portal === 'civil-registry' ? 'www.registrocivil.org.br' : null;
  if (!host) throw new Error('Portal não suportado');
  const cleanUrl = value => { const u = new URL(value); return u.origin + u.pathname; };
  const expired = value => /ident\.familysearch\.org|\/identity\/login|\/login(?:\/|$)|\/signin(?:\/|$)/i.test(value);
  async function snapshot() {
    const current = page.url();
    if (expired(current)) throw new Error('sessao_expirada');
    if (new URL(current).hostname !== host) throw new Error('redirecionamento_fora_do_portal');
    return page.evaluate(({ portal }) => {
      const main = document.querySelector('main') ?? document.body;
      const text = main.innerText.split('Institucional')[0];
      const links = [...main.querySelectorAll('a[href]')].map(a => ({ texto: a.innerText, url: a.href })).filter(a => {
        try { return new URL(a.url).hostname === location.hostname && /\/tree\/person\/|\/detalhes-do-pedido\/|\/search\//.test(new URL(a.url).pathname); } catch { return false; }
      }).map(a => ({...a, url: new URL(a.url).origin + new URL(a.url).pathname}));
      const rows = [...main.querySelectorAll('tbody tr')].map(row => ({ campos: [...row.querySelectorAll('td')].map(c => c.innerText.trim()), url: row.querySelector('a[href]') ? new URL(row.querySelector('a[href]').href).origin + new URL(row.querySelector('a[href]').href).pathname : null }));
      const next = [...document.querySelectorAll('[aria-label]')].find(e => /Goto next page|Next page|Próxima página/i.test(e.getAttribute('aria-label')));
      const pagination = [...document.querySelectorAll('[aria-label]')].some(e => /Goto page \d+|Goto last page|Pagination/i.test(e.getAttribute('aria-label')));
      const visiblePages = [...document.querySelectorAll('[aria-label]')].map(e => /^Goto page (\d+)$/.exec(e.getAttribute('aria-label'))?.[1]).filter(Boolean).map(Number);
      const selected = document.querySelector('[aria-checked=true][role=menuitemradio], .page-item.active');
      const years = portal === 'civil-registry' ? [...document.querySelectorAll('.multiselect')][0]?.querySelectorAll('.multiselect__option') : [];
      return { titulo: document.title, texto: text, links, linhas: rows, proxima: !!next && next.getAttribute('aria-disabled') !== 'true' && !next.hasAttribute('disabled') && !next.closest('[aria-hidden=true],.disabled'), paginacao: pagination, ultima_pagina_visivel: visiblePages.length ? Math.max(...visiblePages) : null, pagina_selecionada: selected?.textContent.trim() ?? null, periodos: [...(years ?? [])].map(e => e.textContent.trim()).filter(t => /^20\d{2}$/.test(t)), periodo_atual: document.querySelector('.multiselect__single')?.textContent.trim() ?? null };
    }, { portal: config.portal });
  }
  async function read(url, kind) {
    const destination = new URL(url);
    if (destination.hostname !== host || destination.protocol !== 'https:') throw new Error('URL fora do portal');
    const allowed = config.portal === 'familysearch' ? /^\/en\/tree\/person\/details\/[A-Z0-9]{4}-[A-Z0-9]{3}$/ : /^\/(mysearchs|meus-pedidos(?:\/arquivados)?|detalhes-do-pedido\/\d+|search\/[a-f0-9-]+)$/;
    if (!allowed.test(destination.pathname)) throw new Error('Rota não permitida para coleta');
    await page.goto(url, { timeout });
    let expanded = null;
    let stage = 'dados_iniciais';
    try {
      if (config.portal === 'civil-registry') await page.waitForLoadState('networkidle', { timeout });
      if (kind === 'perfil') {
        await page.waitForFunction(() => {
          const t = document.querySelector('main')?.innerText ?? '';
          return /ident\.familysearch\.org|\/login(?:\/|$)/.test(location.href) || (/Name •|Nome •/.test(t) && /Sex •|Sexo •/.test(t));
        }, null, { timeout, polling: 250 });
        if (expired(page.url())) throw new Error('sessao_expirada');
        stage = 'expandir_familia';
        // Family lists can load only when they enter the viewport.
        await page.locator('main').getByRole('heading', { name: /Family Members|Membros da família/ }).evaluate(e => e.scrollIntoView({ block: 'center' }), null, { timeout });
        const allMembers = page.locator('main').getByRole('switch', { name: /Show all family members|Mostrar todos os membros/i });
        if (await allMembers.getAttribute('aria-checked', { timeout }) === 'false') {
          await allMembers.evaluate(e => e.click(), null, { timeout });
          expanded = allMembers;
        }
      }
      stage = 'conteudo_completo';
      await page.waitForFunction(({ kind }) => {
        if (/ident\.familysearch\.org|\/login(?:\/|$)|\/signin(?:\/|$)/i.test(location.href)) return true;
        if ([...document.querySelectorAll('input[type=password]')].some(e => e.getClientRects().length)) return true;
        const t = (document.querySelector('main') ?? document.body).innerText;
        if (kind === 'perfil') {
          if (!/Name •|Nome •/.test(t) || !/Sex •|Sexo •/.test(t) || !/Parents and Siblings|Pais e irmãos/.test(t)) return false;
          // A count whose children are still placeholders isn't a loaded family.
          for (const group of t.split(/Children \(/).slice(1)) {
            const n = Number(group.split(')')[0]);
            const chunk = group.split(/ADD CHILD|ADICIONAR FILHO/)[0];
            if (n > new Set(chunk.match(/\b[A-Z0-9]{4}-[A-Z0-9]{3}\b/g) ?? []).size) return false;
          }
          return true;
        }
        if (kind === 'buscas') return t.includes('Nº da busca') && ([...document.querySelectorAll('tbody tr')].some(row => /^\d+$/.test(row.querySelector('td')?.innerText.trim() ?? '')) || /Nenhuma busca|Não há buscas/.test(t));
        if (kind === 'pedidos') return /Item nº|Não há pedidos|Nenhum pedido/.test(t);
        if (kind === 'detalhe-pedido') return /Nº item/.test(t);
        if (kind === 'detalhe-busca') return /Filtros Utilizados/.test(t);
        return false;
      }, { kind }, { timeout, polling: 250 });
      if (expired(page.url()) || await page.locator('input[type=password]:visible').count()) throw new Error('sessao_expirada');
      return { url: cleanUrl(page.url()), estado: 'lida', ...await snapshot() };
    } catch (error) {
      if (expired(page.url()) || /sessao_expirada/.test(String(error))) throw new Error('sessao_expirada');
      throw new Error('pagina_incompleta_ou_timeout: ' + cleanUrl(url) + ' etapa=' + stage);
    } finally {
      if (expanded) {
        try { if (await expanded.getAttribute('aria-checked', { timeout: 2000 }) === 'true') await expanded.evaluate(e => e.click(), null, { timeout: 2000 }); } catch { /* page closed or redirected; no profile mutation */ }
      }
    }
  }
  function fail(error, url) {
    const message = String(error);
    result.estado = message.includes('sessao_expirada') ? 'sessao_expirada' : 'incompleta';
    result.erros.push({ url: cleanUrl(url), motivo: message.slice(0, 600) });
  }
  async function listing(url, kind, period = null, initial = null) {
    let current = initial ?? await read(url, kind);
    const seen = new Set();
    for (let i = 0; i < limit; i++) {
      const fingerprint = JSON.stringify([current.linhas, current.links, current.pagina_selecionada]);
      if (seen.has(fingerprint)) { fail(new Error('paginacao_repetida'), url); return; }
      seen.add(fingerprint);
      result.paginas.push({ ...current, periodo: period, sequencia: i + 1 });
      if (!current.proxima) {
        if (current.ultima_pagina_visivel && Number(current.pagina_selecionada) < current.ultima_pagina_visivel) fail(new Error('controle_de_proxima_pagina_ausente'), url);
        // A single-page listing or explicit empty state is valid. Unknown pagination isn't.
        if (!current.paginacao && !/Não há pedidos solicitados|Nenhuma busca|Não há buscas/.test(current.texto) && (current.linhas.length >= 10 || current.links.length >= 5)) fail(new Error('fim_da_paginacao_nao_identificado'), url);
        return;
      }
      if (i + 1 === limit) { fail(new Error('limite_de_paginas_atingido'), url); return; }
      const before = current;
      // Selector is restricted to the already observed navigation label.
      await page.locator('[aria-label="Goto next page"], [aria-label="Next page"], [aria-label="Próxima página"]').first().evaluate(e => e.click(), null, { timeout });
      await page.waitForFunction(({ before }) => {
        const node = document.querySelector('[aria-checked=true][role=menuitemradio], .page-item.active');
        const text = (document.querySelector('main') ?? document.body).innerText;
        return /\/login(?:\/|$)/i.test(location.href) || (node?.textContent.trim() !== before.pagina_selecionada && text !== before.texto);
      }, { before: { pagina_selecionada: before.pagina_selecionada, texto: before.texto } }, { timeout, polling: 250 });
      // Wait for the record IDs themselves to change, not only the page marker.
      await page.waitForFunction(({ ids }) => {
        const rows = [...document.querySelectorAll('tbody tr')].map(row => row.querySelector('td')?.innerText.trim()).filter(id => /^\d+$/.test(id));
        const links = [...document.querySelectorAll('a[href]')].filter(a => a.href.includes('/detalhes-do-pedido/')).map(a => new URL(a.href).pathname);
        const current = rows.length ? rows : links;
        // An empty table while fetching the next page is not a new result page.
        return current.length > 0 && JSON.stringify(current) !== JSON.stringify(ids);
      }, { ids: before.linhas.length ? before.linhas.map(r => r.campos[0]) : before.links.map(a => new URL(a.url).pathname) }, { timeout, polling: 250 });
      current = { url: cleanUrl(page.url()), estado: 'lida', ...await snapshot() };
    }
  }
  if (config.portal === 'familysearch') {
    if (!Array.isArray(config.ids) || !config.ids.length || config.ids.length > 100 || config.ids.some(id => !/^[A-Z0-9]{4}-[A-Z0-9]{3}$/.test(id))) throw new Error('Informe de 1 a 100 IDs FamilySearch válidos');
    result.escopo = { perfis_solicitados: [...new Set(config.ids)], anexos: 'não examinados por este coletor' };
    for (const id of result.escopo.perfis_solicitados) {
      const url = `https://${host}/en/tree/person/details/${id}`;
      try { result.paginas.push(await read(url, 'perfil')); } catch (error) { fail(error, url); if (result.estado === 'sessao_expirada') break; }
    }
  } else {
    const sections = config.secoes ?? ['buscas', 'pedidos', 'arquivados'];
    if (!Array.isArray(sections) || !sections.length || sections.some(s => !['buscas', 'pedidos', 'arquivados'].includes(s))) throw new Error('Seção não suportada');
    const paths = { buscas: 'mysearchs', pedidos: 'meus-pedidos', arquivados: 'meus-pedidos/arquivados' };
    result.escopo = { secoes: sections, periodos_solicitados: config.periodos ?? 'período atualmente selecionado no portal', detalhes: config.detalhes === true };
    for (const section of sections) {
      const url = `https://${host}/${paths[section]}`;
      try {
        const first = await read(url, section === 'buscas' ? 'buscas' : 'pedidos');
        if (section !== 'arquivados' || !config.periodos) await listing(url, section, first.periodo_atual, first);
        else {
          const years = config.periodos === 'todos' ? first.periodos : config.periodos;
          if (!Array.isArray(years) || !years.length || years.length > 30 || years.some(y => !/^20\d{2}$/.test(String(y)))) throw new Error('Períodos ausentes ou inválidos');
          result.escopo.periodos_disponiveis = first.periodos;
          for (const year of years.map(String)) {
            const start = await read(url, 'pedidos');
            if (start.periodo_atual !== year) {
              if (!first.periodos.includes(year)) throw new Error('Período não disponível: ' + year);
              await page.locator('.multiselect').first().evaluate(e => e.click(), null, { timeout });
              await page.locator('.multiselect__option').filter({ hasText: new RegExp('^' + year + '$') }).evaluate(e => e.click(), null, { timeout });
              await page.waitForFunction(({ y, previous }) => {
                const t = document.body.innerText.split('Institucional')[0];
                const links = [...document.querySelectorAll('a[href]')].filter(a => a.href.includes('/detalhes-do-pedido/')).map(a => new URL(a.href).pathname);
                return document.querySelector('.multiselect__single')?.textContent.trim() === y && (/Não há pedidos|Nenhum pedido/.test(t) || JSON.stringify(links) !== JSON.stringify(previous));
              }, { y: year, previous: start.links.map(a => new URL(a.url).pathname) }, { timeout, polling: 250 });
              // Keep a selected period with its content; allow empty results to settle.
              await page.waitForLoadState('networkidle', { timeout });
              await page.waitForFunction(() => /Item nº|Não há pedidos|Nenhum pedido/.test(document.body.innerText), null, { timeout, polling: 250 });
            }
            await listing(url, 'pedidos', year, { url: cleanUrl(page.url()), estado: 'lida', ...await snapshot() });
          }
        }
      } catch (error) { fail(error, url); if (result.estado === 'sessao_expirada') break; }
    }
    if (config.detalhes === true && result.estado !== 'sessao_expirada') {
      const urls = [...new Set(result.paginas.flatMap(p => p.links).map(a => a.url))];
      const max = config.maxDetalhes ?? 100;
      if (!Number.isInteger(max) || max < 1 || max > 200) throw new Error('Limite de detalhes inválido');
      if (urls.length > max) fail(new Error('limite_de_detalhes_atingido'), `https://${host}/mysearchs`);
      for (const url of urls.slice(0, max)) {
        try { result.detalhes.push(await read(url, url.includes('/search/') ? 'detalhe-busca' : 'detalhe-pedido')); } catch (error) { fail(error, url); if (result.estado === 'sessao_expirada') break; }
      }
      result.escopo.itens_sem_link_de_detalhe = result.paginas.flatMap(p => p.linhas).filter(r => !r.url).length;
    }
  }
  result.cobertura = { paginas_lidas: result.paginas.length, detalhes_lidos: result.detalhes.length, fim: new Date().toISOString() };
  return result;
}
