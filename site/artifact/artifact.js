const tree = document.getElementById('arvore');
const diagram = document.getElementById('diagram');
const viewport = diagram.parentElement;
const depth = document.getElementById('depth');
const reset = document.getElementById('reset-tree');
const focusPerson = document.getElementById('focus-person');
const selectedProfile = document.getElementById('selected-profile');
const profiles = [...document.querySelectorAll('.profile')];
const profileById = new Map(profiles.map(profile => [profile.id, profile]));
const personById = new Map(profiles.map(profile => [profile.id, {
  id: profile.id,
  name: profile.querySelector('h3').textContent,
  birth: profile.dataset.birth,
  parents: [...profile.querySelectorAll('[data-parent]')].map(link => ({
    id: link.hash.slice(1),
    evidence: link.dataset.evidence,
    role: link.dataset.role,
  })).sort((a, b) => a.role.localeCompare(b.role)),
}]));

const startingId = profiles[0].id;
const generations = ['Pessoa central', 'Pais', 'Avós', 'Bisavós', 'Trisavós'];
const maxOccurrences = 120;
let center = startingId;
let selected = startingId;
let nodes = [];
let connectors;

function makeNode(tag, className, label) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (label) element.textContent = label;
  return element;
}

function layoutAncestors(rootId, limit) {
  const occurrences = [];
  let rows = 0;
  let capped = false;
  function visit(personId, column, path, evidence) {
    const node = { person: personById.get(personId), column, evidence, parents: [] };
    occurrences.push(node);
    if (column + 1 < limit) {
      const ancestors = new Set([...path, personId]);
      for (const parent of node.person.parents) {
        if (ancestors.has(parent.id)) continue;
        if (occurrences.length >= maxOccurrences) {
          capped = true;
          break;
        }
        node.parents.push(visit(parent.id, column + 1, ancestors, parent.evidence));
      }
    }
    node.row = node.parents.length
      ? (node.parents[0].row + node.parents.at(-1).row) / 2
      : rows++;
    return node;
  }

  visit(rootId, 0, [], null);
  return { occurrences, rows, capped };
}

function drawLine(fragment, fromX, fromY, toX, toY, evidence) {
  const length = Math.hypot(toX - fromX, toY - fromY);
  if (length < 1) return;
  const wire = makeNode('span', 'wire');
  wire.style.left = fromX + 'px';
  wire.style.top = fromY + 'px';
  wire.style.width = length + 'px';
  wire.style.transform = 'rotate(' + Math.atan2(toY - fromY, toX - fromX) + 'rad)';
  if (evidence) wire.dataset.evidence = evidence;
  fragment.append(wire);
}

function drawWires() {
  if (!connectors) return;
  const origin = diagram.getBoundingClientRect();
  const bounds = new Map(nodes.map(node => [node, node.element.getBoundingClientRect()]));
  const fragment = document.createDocumentFragment();
  for (const node of nodes) {
    if (!node.parents.length) continue;
    const from = bounds.get(node);
    const x = from.right - origin.left;
    const y = from.top + from.height / 2 - origin.top;
    const split = (x + bounds.get(node.parents[0]).left - origin.left) / 2;
    const evidence = node.parents.length === 1 ? node.parents[0].evidence : null;
    drawLine(fragment, x, y, split, y, evidence);
    for (const parent of node.parents) {
      const to = bounds.get(parent);
      const parentX = to.left - origin.left;
      const parentY = to.top + to.height / 2 - origin.top;
      drawLine(fragment, split, y, split, parentY, parent.evidence);
      drawLine(fragment, split, parentY, parentX, parentY, parent.evidence);
    }
  }
  connectors.replaceChildren(fragment);
  document.querySelector('.scroll-hint').hidden = viewport.scrollWidth <= viewport.clientWidth &&
    viewport.scrollHeight <= viewport.clientHeight;
}

function updateSelection() {
  for (const node of nodes) {
    if (node.person.id === selected) node.element.setAttribute('aria-current', 'true');
    else node.element.removeAttribute('aria-current');
  }
  reset.hidden = center === startingId;
  focusPerson.disabled = selected === center;
  selectedProfile.href = '#' + selected;
}

function drawTree() {
  const layout = layoutAncestors(center, Number(depth.value));
  nodes = layout.occurrences;
  const count = 1 + Math.max(...nodes.map(node => node.column));
  diagram.style.setProperty('--columns', count);
  diagram.style.minHeight = (5.8 + Math.max(0, layout.rows - 1) * 6.2 + 3.2) + 'rem';
  const columns = generations.slice(0, count).map(label => {
    const column = makeNode('div', 'chart-column');
    column.append(makeNode('span', 'generation', label));
    return column;
  });
  for (const node of nodes) {
    const { person, column, row } = node;
    const link = makeNode('a', 'chart-node');
    link.href = '#' + person.id;
    link.dataset.chartPerson = person.id;
    link.title = person.name;
    link.style.setProperty('--row', (5.8 + row * 6.2) + 'rem');
    if (!column) link.dataset.root = '';
    link.append(makeNode('span', 'name', person.name));
    if (person.birth) link.append(makeNode('span', 'birth', person.birth));
    columns[column].append(link);
    node.element = link;
  }

  connectors = makeNode('div', 'connectors');
  connectors.setAttribute('aria-hidden', 'true');
  diagram.replaceChildren(connectors, ...columns);
  document.getElementById('tree-status').textContent = layout.capped
    ? 'Diagrama limitado a 120 posições. Abra o perfil de uma pessoa para explorar seu ramo.'
    : count === 1 ? 'Nenhum ascendente incluído para esta pessoa.' : '';
  updateSelection();
  drawWires();
}

function showProfile(id) {
  if (!profileById.has(id)) return;
  selected = id;
  for (const profile of profiles) profile.hidden = profile.id !== id;
  updateSelection();
}

function selectPerson(id, scroll) {
  history.pushState(null, '', '#' + id);
  showProfile(id);
  if (scroll) {
    const heading = profileById.get(id).querySelector('h3');
    heading.focus({ preventScroll: true });
    heading.scrollIntoView({ block: 'nearest' });
  }
}

function recenter(id) {
  center = id;
  selectPerson(id, false);
  drawTree();
  viewport.scrollTo(0, 0);
  tree.scrollIntoView({ block: 'start' });
  nodes[0].element.focus({ preventScroll: true });
}

document.addEventListener('click', event => {
  if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  const link = event.target.closest('a[href^="#"]');
  const id = link?.hash.slice(1);
  if (!profileById.has(id)) return;
  event.preventDefault();
  selectPerson(id, !link.hasAttribute('data-chart-person'));
});

const people = [...document.querySelectorAll('.people-list li')];
const query = document.getElementById('find-person');
const peopleStatus = document.getElementById('people-status');
const normalize = value => value.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLocaleLowerCase('pt-BR');
query.addEventListener('input', () => {
  const term = normalize(query.value.trim());
  let results = 0;
  for (const row of people) {
    row.hidden = !normalize(row.textContent).includes(term);
    if (!row.hidden) results++;
  }
  peopleStatus.textContent = results === 0 ? 'Nenhuma pessoa encontrada.' : results + (results === 1 ? ' pessoa encontrada.' : ' pessoas encontradas.');
  peopleStatus.hidden = !term;
});

window.addEventListener('hashchange', () => showProfile(location.hash.slice(1) || startingId));
depth.addEventListener('change', drawTree);
reset.addEventListener('click', () => recenter(startingId));
focusPerson.addEventListener('click', () => recenter(selected));
if (matchMedia('(max-width: 45rem)').matches) depth.value = '2';

tree.hidden = false;
document.getElementById('tree-link').href = '#arvore';
document.querySelector('.person-search').hidden = false;
document.querySelector('.profile-actions').hidden = false;
showProfile(profileById.has(location.hash.slice(1)) ? location.hash.slice(1) : startingId);
drawTree();
new ResizeObserver(drawWires).observe(viewport);
document.fonts.ready.then(drawWires);
