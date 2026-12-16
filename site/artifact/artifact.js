// Family artifact: choose a person in the tree to bring up their card, the partner they had the child with and that child.
(() => {
  const stage = document.getElementById('arvore');
  if (!stage) return;
  const scroller = stage.querySelector('.tree-scroll');
  const nodes = [...stage.querySelectorAll('.tree-node')];
  const links = [...stage.querySelectorAll('.link')];
  const profiles = [...document.querySelectorAll('.profile')];
  const profileById = new Map(profiles.map((profile) => [profile.id, profile]));
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const root = nodes.find((node) => node.classList.contains('is-root')) ?? nodes[0];
  let selected = null;

  const restart = (element, name) => {
    element.classList.remove(name);
    void element.getBoundingClientRect(); // Restart the CSS animation on every choice.
    element.classList.add(name);
  };

  // Keep the chosen person, the partner and the child in view inside the tree without moving the page.
  const reveal = (group, smooth = true) => {
    const placed = group.filter((node) => node.offsetParent && !node.classList.contains('is-loose'));
    if (!placed.length) return;
    const left = Math.min(...placed.map((node) => node.offsetLeft));
    const right = Math.max(...placed.map((node) => node.offsetLeft + node.offsetWidth));
    const top = Math.min(...placed.map((node) => node.offsetTop));
    const bottom = Math.max(...placed.map((node) => node.offsetTop + node.offsetHeight));
    scroller.scrollTo({
      left: (left + right - scroller.clientWidth) / 2,
      top: (top + bottom - scroller.clientHeight) / 2,
      behavior: smooth && !reduced.matches ? 'smooth' : 'auto',
    });
  };

  function choose(node, { scroll = true, announce = true } = {}) {
    const pid = node.dataset.person;
    const profile = profileById.get(pid);
    if (!profile) return;
    selected = node;
    const occ = node.dataset.occ;
    const child = node.dataset.child;
    // The couple is everyone drawn above the same child; with no child below (the root), light up their own parents.
    const family = child !== undefined ? child : occ;
    const partners = nodes.filter((other) => other !== node && other.dataset.child !== undefined && other.dataset.child === family);
    for (const other of nodes) {
      other.classList.toggle('is-selected', other === node);
      other.classList.toggle('is-partner', partners.includes(other) && child !== undefined);
      other.classList.toggle('is-parent', child === undefined && partners.includes(other));
      other.classList.toggle('is-child', child !== undefined && other.dataset.occ === child);
      if (other === node) other.setAttribute('aria-pressed', 'true');
      else other.setAttribute('aria-pressed', 'false');
    }
    for (const link of links) {
      const lit = family !== undefined && link.dataset.to === family;
      link.classList.toggle('is-lit', lit);
      if (lit && !reduced.matches) restart(link, 'is-drawing');
    }
    for (const other of profiles) other.hidden = other !== profile;
    if (!reduced.matches) restart(profile, 'is-entering');
    const childNode = child !== undefined ? nodes.find((other) => other.dataset.occ === child) : null;
    const group = [node, ...partners, ...(childNode ? [childNode] : [])];
    if (scroll) reveal(group);
    if (announce) history.replaceState(null, '', `#${pid}`);
    // On a narrow screen the card sits below the tree: bring it up when it is out of sight.
    const box = profile.getBoundingClientRect();
    if (scroll && (box.top > innerHeight || box.bottom < 0)) profile.scrollIntoView({ block: 'start', behavior: reduced.matches ? 'auto' : 'smooth' });
    return group;
  }

  const nodeFor = (pid) => (selected?.dataset.person === pid ? selected : nodes.find((node) => node.dataset.person === pid));

  for (const node of nodes) node.addEventListener('click', () => choose(node));
  // Links to a person anywhere on the page (profiles, the timeline, the people list) open the card in the tree.
  document.addEventListener('click', (event) => {
    if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const link = event.target.closest('a[href^="#"]');
    const node = link && nodeFor(link.hash.slice(1));
    if (!node) return;
    event.preventDefault();
    stage.scrollIntoView({ block: 'start', behavior: reduced.matches ? 'auto' : 'smooth' });
    choose(node, { scroll: true });
  });
  window.addEventListener('hashchange', () => {
    const node = nodeFor(location.hash.slice(1));
    if (node) choose(node, { announce: false });
  });

  const people = [...document.querySelectorAll('.people-list li')];
  const query = document.getElementById('find-person');
  const status = document.getElementById('people-status');
  const normalize = (value) => value.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLocaleLowerCase('pt-BR');
  query.addEventListener('input', () => {
    const term = normalize(query.value.trim());
    let results = 0;
    for (const row of people) {
      row.hidden = !normalize(row.textContent).includes(term);
      if (!row.hidden) results++;
    }
    status.textContent = results === 0 ? 'Nenhuma pessoa encontrada.' : `${results} ${results === 1 ? 'pessoa encontrada' : 'pessoas encontradas'}.`;
    status.hidden = !term;
  });
  document.querySelector('.person-search').hidden = false;

  stage.dataset.ready = '';
  const start = nodeFor(location.hash.slice(1)) ?? root;
  // Open on the root, at the bottom of the tree, with their parents above.
  const group = start ? choose(start, { scroll: false, announce: false }) : [];
  if (group?.length) reveal(group, false);
})();
