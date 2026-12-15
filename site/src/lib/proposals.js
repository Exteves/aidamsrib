// Proposals the agent prepares in research/proposals/ for the user to approve on the site,
// and the hypotheses that still have no proposal.
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { formatDate } from './model.js';

export function loadProposals(treeFolder) {
  const folder = resolve(treeFolder, 'research/proposals');
  if (!existsSync(folder)) return [];
  return readdirSync(folder).filter((name) => /^[a-z0-9]+(?:-[a-z0-9]+)*\.json$/.test(name)).sort().map((name) => {
    try { return JSON.parse(readFileSync(resolve(folder, name), 'utf8')); }
    catch { return { id: name.replace(/\.json$/, ''), estado: 'invalida', titulo: name, resumo: 'Arquivo de proposta ilegível; peça ao agente para refazê-lo.', alteracoes: [], evidencias: [] }; }
  });
}

const fieldLabels = {
  nome: 'Nome', 'nascimento.data': 'Nascimento — data', 'nascimento.local': 'Nascimento — local', ocupacao: 'Ocupação', sexo: 'Sexo',
  resumo_vida: 'Resumo da vida', estado_vital: 'Estado vital', naturalidade: 'Naturalidade',
  'caracteristicas_fisicas.cor_cabelo': 'Cor do cabelo', 'caracteristicas_fisicas.tipo_cabelo': 'Tipo de cabelo', 'caracteristicas_fisicas.cor_olhos': 'Cor dos olhos',
  'caracteristicas_fisicas.cor_pele': 'Cor da pele', 'caracteristicas_fisicas.pelos_faciais': 'Barba e bigode', 'caracteristicas_fisicas.estatura': 'Estatura',
  'caracteristicas_fisicas.sinais_particulares': 'Sinais particulares',
};
const eventLabels = { obito: 'Óbito', sepultamento: 'Sepultamento', residencia_habitual: 'Residência habitual', nascimento: 'Nascimento', batismo: 'Batismo', casamento: 'Casamento', ocupacao: 'Ocupação', registro_nascimento: 'Registro de nascimento', registro_obito: 'Registro de óbito' };
export const eventLabel = (type) => eventLabels[type] ?? String(type).replaceAll('_', ' ');
const collections = { pessoas: 'Pessoa', relacoes: 'Parentesco', divergencias: 'Divergência', correspondencias: 'Correspondência', tarefas: 'Tarefa', fontes: 'Fonte' };
const relationLabels = { filiacao: 'Filiação', casamento: 'Casamento', uniao_familiar: 'União', uniao: 'União' };

export function fieldLabel(change) {
  if (!change.campo) return collections[change.colecao] ?? change.colecao;
  const selector = change.campo.match(/^eventos\[tipo=([^\]]+)\]$/);
  if (selector) return `Evento — ${eventLabel(selector[1])}`;
  return fieldLabels[change.campo] ?? change.campo.replaceAll('_', ' ').replaceAll('.', ' — ');
}

const isDate = (text) => /^\d{4}(?:-\d{2}){0,2}$/.test(text);
const show = (value) => (typeof value === 'string' && isDate(value) ? formatDate(value) : String(value));

// A short, readable account of a stored value: the value itself, its note, its evidence state and sources.
export function describe(value, names = new Map()) {
  const who = (id) => names.get(id) ?? id;
  if (value === null || value === undefined) return { text: 'Sem registro', estado: null, fontes: [] };
  if (typeof value !== 'object') return { text: show(value), estado: null, fontes: [] };
  const fontes = (Array.isArray(value.fontes) ? value.fontes : []).map((f) => (typeof f === 'string' ? { id: f } : f)).filter((f) => f?.id);
  const parts = [];
  if ('valor' in value) parts.push(value.valor === null ? 'Sem valor' : show(value.valor));
  else if (value.tipo && value.progenitor) parts.push(`${relationLabels[value.tipo] ?? value.tipo}${value.papel ? ` (${value.papel})` : ''}: ${who(value.progenitor)} → ${who(value.filho)}`);
  else if (Array.isArray(value.pessoas) && value.tipo) parts.push(`${relationLabels[value.tipo] ?? value.tipo}: ${value.pessoas.map(who).join(' e ')}`);
  else if (value.tipo) {
    const when = value.data ? show(value.data) : value.data_referencia ? `ref. ${show(value.data_referencia)}` : 'data desconhecida';
    parts.push([when, value.estabelecimento, value.local].filter(Boolean).join(', '));
  } else if (value.decisao) parts.push(value.decisao);
  else if (value.pergunta) parts.push(`${value.pergunta}${value.estado ? ` (${value.estado})` : ''}`);
  else if (value.titulo) parts.push(value.titulo);
  const estado = typeof value.estado === 'string' && !value.pergunta && !value.decisao ? value.estado : null;
  // The note travels apart from the value, so the page can set it as a smaller line under it.
  return { text: parts.filter(Boolean).join(', ') || 'Registro atualizado', ...(value.observacao && { nota: value.observacao }), estado, fontes };
}

// Claims recorded as hypotheses, by person, leaving out those a pending proposal already covers.
export function openHypotheses({ pessoas, relacoes }, proposals = []) {
  const covered = new Set(proposals.filter((p) => p.estado === 'pendente').flatMap((p) => (p.alteracoes ?? []).map((c) => `${c.colecao}/${c.id}/${c.campo ?? ''}`)));
  const name = new Map(pessoas.map((p) => [p.id, p.nome?.valor ?? p.id]));
  const items = [];
  const add = (pessoa, colecao, id, campo, rotulo, value) => {
    if (value?.estado !== 'hipotese' || covered.has(`${colecao}/${id}/${campo ?? ''}`)) return;
    items.push({ pessoa, rotulo, ...describe(value, name) });
  };
  for (const person of pessoas) {
    for (const campo of Object.keys(fieldLabels)) {
      const value = campo.split('.').reduce((node, key) => node?.[key], person);
      add(person.id, 'pessoas', person.id, campo, fieldLabels[campo], value);
    }
    for (const event of person.eventos ?? []) add(person.id, 'pessoas', person.id, `eventos[tipo=${event.tipo}]`, `Evento — ${eventLabel(event.tipo)}`, event);
  }
  for (const relation of relacoes) {
    const people = relation.progenitor ? [relation.filho, relation.progenitor] : relation.pessoas ?? [];
    const label = relation.progenitor
      ? `${relation.papel === 'mae' ? 'Mãe' : relation.papel === 'pai' ? 'Pai' : 'Progenitor'}: ${name.get(relation.progenitor) ?? relation.progenitor}`
      : `${relationLabels[relation.tipo] ?? relation.tipo} com ${people.filter((p) => p !== people[0]).map((p) => name.get(p) ?? p).join(', ')}`;
    if (people[0]) add(people[0], 'relacoes', relation.id, null, label, relation);
  }
  const groups = new Map();
  for (const item of items) {
    if (!groups.has(item.pessoa)) groups.set(item.pessoa, { pessoa: item.pessoa, nome: name.get(item.pessoa) ?? item.pessoa, itens: [] });
    groups.get(item.pessoa).itens.push(item);
  }
  return [...groups.values()].sort((a, b) => b.itens.length - a.itens.length || a.nome.localeCompare(b.nome, 'pt-BR'));
}
