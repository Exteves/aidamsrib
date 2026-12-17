// The offline form contains only the explicitly selected question and an opaque reference.
function download(body, filename, type) {
  const url = URL.createObjectURL(new Blob([body], { type }));
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
}

async function answer(event, save) {
  event.preventDefault();
  const form = event.target;
  const files = Array.from(form.elements.files.files);
  if (files.reduce((sum, file) => sum + file.size, 0) > 12000000) {
    alert('Os anexos juntos precisam ter até 12 MB.');
    return;
  }
  const attachments = await Promise.all(files.map((file) => new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve({ nome: file.name, dados: reader.result });
    reader.onerror = reject;
    reader.readAsDataURL(file);
  })));
  const reply = { referencia: form.dataset.ref, pergunta: document.querySelector('h1').textContent,
    resposta: form.elements.reply.value, autorizacao: form.elements.permission.checked, anexos: attachments };
  save(JSON.stringify(reply), 'family-reply.json', 'application/json');
}

export function questionnaire(question, ref) {
  if (!/^[a-zA-Z0-9-]+$/.test(ref)) throw new Error('Referência inválida');
  const title = question.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
  return `<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; form-action 'none'">
<title>Memória de família</title><style>body{font:18px/1.5 system-ui;color:#173f35;background:#faf7ee;margin:8vh auto;padding:1rem;max-width:36rem}h1{font:2rem Georgia;overflow-wrap:anywhere}textarea{width:100%;font:inherit}label,button,input{display:block;margin:1rem 0}input[type=checkbox]{display:inline}button{font:inherit;background:#173f35;color:white;padding:.6rem 1rem}</style>
<p>AIdam’s Rib · Memória de família</p><h1>${title}</h1><form data-ref="${ref}">
<label>O que você lembra? Indique quem lhe contou e o que gostaria de corrigir.<textarea name="reply" required maxlength="10000" rows="7"></textarea></label>
<label>Fotos, documentos ou gravações autorizadas (até 12 MB)<input type="file" multiple name="files" accept=".jpg,.jpeg,.png,.webp,.pdf,.mp3,.wav,.m4a,.ogg,.flac,.webm"></label>
<label><input type="checkbox" name="permission" required> Autorizo a análise privada deste material e tenho permissão para fornecê-lo.</label>
<button>Salvar resposta</button></form><p>Envie o arquivo salvo ao familiar que perguntou por um canal privado. Nada é enviado automaticamente.</p>
<script>document.querySelector('form').addEventListener('submit',event=>(${answer.toString()})(event,${download.toString()}))</script></html>`;
}

export function familyForm(out, el) {
  const input = el('textarea');
  input.required = true;
  input.rows = 3;
  input.maxLength = 500;
  const confirm = el('input');
  confirm.type = 'checkbox';
  confirm.required = true;
  const form = el('form', el('label', 'Pergunta que o familiar receberá', input),
    el('label', confirm, ' Revisei a pergunta e tenho autorização para compartilhá-la.'),
    el('button', 'Baixar formulário para o familiar'));
  form.addEventListener('submit', (e) => {
    e.preventDefault();
    if (input.value.trim()) download(questionnaire(input.value, crypto.randomUUID()), 'family-question.html', 'text/html');
  });
  out.append(el('p', 'O formulário funciona offline e contém apenas sua pergunta. Envie o arquivo em privado. Deposite a resposta recebida em Enviar documentos para o agente conferir.'), form);
}
