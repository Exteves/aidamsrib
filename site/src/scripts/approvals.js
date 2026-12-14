// Sends each approval or refusal to the local proposals endpoint, then reloads the page so it shows
// the recorded decision. Without the local server (a static copy), decisions stay disabled.
const section = typeof document === 'undefined' ? null : document.querySelector('[data-approvals-tree]');
if (section) init(section);

export const outcomeText = (body, action) => (action === 'aprovar'
  ? `Aprovada e gravada${body.revisao ? ` (revisão ${body.revisao})` : ''}. Atualizando…`
  : 'Recusada; os dados não mudaram. Atualizando…');

async function init(root) {
  const endpoint = `/api/proposals/${root.dataset.approvalsTree}`;
  const forms = [...root.querySelectorAll('[data-decision]')];
  let live;
  try {
    const response = await fetch(endpoint, { headers: { 'X-Aidams-Approval': '1' } });
    if (!response.ok || !(response.headers.get('Content-Type') ?? '').includes('json')) throw new Error('indisponível');
    live = new Map((await response.json()).propostas.map((row) => [row.id, row]));
  } catch {
    if (forms.length) document.getElementById('approvals-unavailable').hidden = false;
    return;
  }
  for (const form of forms) {
    const status = form.querySelector('[role=status]');
    const buttons = [...form.querySelectorAll('button')];
    const row = live.get(form.dataset.decision);
    if (row?.situacao?.startsWith('desatualizada')) {
      status.textContent = 'Os dados mudaram desde que esta proposta foi preparada. Peça ao agente para refazê-la; ainda é possível recusá-la.';
      status.dataset.tone = 'erro';
      buttons.find((b) => b.value === 'recusar').disabled = false;
      continue;
    }
    for (const button of buttons) button.disabled = false;
    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      const action = event.submitter?.value;
      if (action !== 'aprovar' && action !== 'recusar') return;
      for (const button of buttons) button.disabled = true;
      status.dataset.tone = '';
      status.textContent = action === 'aprovar' ? 'Validando e gravando…' : 'Registrando a recusa…';
      try {
        const response = await fetch(`${endpoint}/${form.dataset.decision}`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', 'X-Aidams-Approval': '1' },
          body: JSON.stringify({ acao: action, comentario: form.elements.comentario.value }),
        });
        const body = await response.json().catch(() => ({}));
        if (!response.ok) throw new Error(body.erro ?? `erro ${response.status}`);
        status.textContent = outcomeText(body, action);
        form.closest('.proposal').dataset.state = 'done';
        setTimeout(() => location.reload(), 900);
      } catch (error) {
        status.textContent = `Não foi registrado: ${error.message}`;
        status.dataset.tone = 'erro';
        for (const button of buttons) button.disabled = false;
      }
    });
  }
}
