// Sends dropped or chosen files, one at a time, to the local inbox endpoint and lists what is there.
const section = typeof document === 'undefined' ? null : document.querySelector('[data-inbox-target]');
if (section) init(section);

export function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  const units = ['KB', 'MB', 'GB'];
  let value = bytes / 1024;
  let unit = 0;
  while (value >= 1024 && unit < units.length - 1) { value /= 1024; unit += 1; }
  return `${value.toLocaleString('pt-BR', { maximumFractionDigits: value < 10 ? 1 : 0 })} ${units[unit]}`;
}

// Hidden files (.DS_Store, ._foo) and system leftovers are never family documents.
export const hidden = (path) => path.split('/').some((part) => part.startsWith('.')) || /(^|\/)(Thumbs\.db|desktop\.ini)$/i.test(path);

function init(root) {
  const endpoint = `/api/inbox/${root.dataset.inboxTarget}`;
  const $ = (id) => root.querySelector(`#${id}`);
  const drop = $('inbox-drop');
  const status = $('inbox-status');
  const progress = $('inbox-progress');
  const inputs = [$('inbox-files'), $('inbox-folder')];
  let busy = false;

  const row = (path, detail) => {
    const item = document.createElement('li');
    const name = document.createElement('span');
    name.className = 'inbox-name';
    name.textContent = path;
    const state = document.createElement('span');
    state.className = 'inbox-state';
    state.textContent = detail;
    item.append(name, state);
    return item;
  };

  async function refresh() {
    const response = await fetch(endpoint, { headers: { 'X-Aidams-Upload': '1' } });
    if (!response.ok || !(response.headers.get('Content-Type') ?? '').includes('json')) throw new Error('indisponível');
    const { arquivos } = await response.json();
    const total = arquivos.reduce((sum, file) => sum + file.bytes, 0);
    $('inbox-summary').textContent = arquivos.length ? `${arquivos.length} ${arquivos.length === 1 ? 'arquivo' : 'arquivos'}, ${formatBytes(total)}.` : 'Nenhum arquivo ainda.';
    $('inbox-current').replaceChildren(...arquivos.map((file) => row(file.caminho, formatBytes(file.bytes))));
  }

  function unavailable() {
    $('inbox-unavailable').hidden = false;
    $('inbox-summary').textContent = 'Conteúdo indisponível nesta cópia do site.';
    drop.classList.add('is-disabled');
    for (const input of inputs) input.disabled = true;
  }

  function send(file, path, item) {
    return new Promise((resolve) => {
      const state = item.querySelector('.inbox-state');
      const request = new XMLHttpRequest();
      request.open('PUT', endpoint);
      request.setRequestHeader('Content-Type', 'application/octet-stream');
      request.setRequestHeader('X-Aidams-Upload', '1');
      request.setRequestHeader('X-Aidams-Path', encodeURIComponent(path));
      request.upload.onprogress = (event) => { if (event.lengthComputable) state.textContent = `Enviando… ${Math.floor((event.loaded / event.total) * 100)}%`; };
      request.onload = () => {
        let body = {};
        try { body = JSON.parse(request.responseText); } catch { /* not JSON */ }
        const outcome = body.estado === 'enviado' ? ['Enviado', 'ok'] : body.estado === 'duplicado' ? ['Já estava na caixa de entrada', 'ok']
          : [body.erro ?? `Falhou (erro ${request.status})`, 'erro'];
        state.textContent = outcome[0];
        item.dataset.state = outcome[1];
        resolve(outcome[1] === 'ok');
      };
      request.onerror = () => { state.textContent = 'Falhou: o site local não respondeu.'; item.dataset.state = 'erro'; resolve(false); };
      request.send(file);
    });
  }

  async function upload(entries) {
    if (busy || !entries.length) return;
    busy = true;
    for (const input of inputs) input.disabled = true;
    const queue = entries.filter(({ path }) => !hidden(path));
    const skipped = entries.length - queue.length;
    const items = queue.map(({ file, path }) => row(path, `Na fila · ${formatBytes(file.size)}`));
    progress.replaceChildren(...items);
    let sent = 0;
    for (const [index, { file, path }] of queue.entries()) {
      status.textContent = `Enviando ${index + 1} de ${queue.length}…`;
      if (await send(file, path, items[index])) sent += 1;
    }
    const failed = queue.length - sent;
    status.textContent = `${sent} de ${queue.length} ${queue.length === 1 ? 'arquivo recebido' : 'arquivos recebidos'}${failed ? `; ${failed} com problema (veja abaixo)` : ''}${skipped ? `; ${skipped} ${skipped === 1 ? 'arquivo oculto ignorado' : 'arquivos ocultos ignorados'}` : ''}.`;
    $('inbox-next').hidden = sent === 0;
    busy = false;
    for (const input of inputs) { input.disabled = false; input.value = ''; }
    refresh().catch(unavailable);
  }

  async function walk(entry, prefix, out) {
    if (entry.isFile) {
      out.push({ file: await new Promise((resolve, reject) => entry.file(resolve, reject)), path: prefix + entry.name });
    } else if (entry.isDirectory) {
      const reader = entry.createReader();
      for (let batch; (batch = await new Promise((resolve, reject) => reader.readEntries(resolve, reject))).length;) {
        for (const child of batch) await walk(child, `${prefix}${entry.name}/`, out);
      }
    }
  }

  async function dropped(transfer) {
    const entries = [...transfer.items].map((item) => item.webkitGetAsEntry?.()).filter(Boolean);
    if (!entries.length) return [...transfer.files].map((file) => ({ file, path: file.name }));
    const out = [];
    for (const entry of entries) await walk(entry, '', out);
    return out;
  }

  for (const input of inputs) input.addEventListener('change', () => upload([...input.files].map((file) => ({ file, path: file.webkitRelativePath || file.name }))));
  drop.addEventListener('dragover', (event) => { event.preventDefault(); if (!busy) drop.classList.add('is-over'); });
  drop.addEventListener('dragleave', () => drop.classList.remove('is-over'));
  drop.addEventListener('drop', async (event) => {
    event.preventDefault();
    drop.classList.remove('is-over');
    if (busy || drop.classList.contains('is-disabled')) return;
    try { await upload(await dropped(event.dataTransfer)); }
    catch { status.textContent = 'Não foi possível ler os arquivos arrastados. Tente pelo botão “Escolher arquivos”.'; }
  });
  // A file dropped outside the area would make the browser open it and leave the page.
  window.addEventListener('dragover', (event) => event.preventDefault());
  window.addEventListener('drop', (event) => event.preventDefault());
  refresh().catch(unavailable);
}
