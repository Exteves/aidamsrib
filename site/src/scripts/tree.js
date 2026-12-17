import { BufferGeometry, CanvasTexture, DoubleSide, Group, Line, LineBasicMaterial, LineDashedMaterial, LineLoop, MOUSE, Mesh, MeshBasicMaterial, OrthographicCamera, PlaneGeometry, Raycaster, RingGeometry, SRGBColorSpace, Scene, Sprite, SpriteMaterial, TOUCH, Vector2, Vector3, WebGLRenderer } from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { ancestorSlots, compactLandscape, fanAngles, profileUrl, birthSummary } from '../lib/model.js';
import { perspective, connectionsFor, normalizeSearch, readingZoom, sectorLabelBox, readableCountryPlace } from '../lib/tree-navigation.js';

const $ = (id) => document.getElementById(id);
const data = JSON.parse($('tree-data').textContent);
const allRelations = data.relacoes;
const scope = $('perspective');
const people = new Map(data.pessoas.map((person) => [person.id, person]));
const params = new URLSearchParams(location.search);
if ([...scope.options].some((opt) => opt.value === params.get('vinculos'))) scope.value = params.get('vinculos');
data.relacoes = perspective(allRelations, scope.value);
const state = { root: people.has(params.get('pessoa')) ? params.get('pessoa') : data.raiz,
  view: params.get('visao') === 'fan' ? 'fan' : 'landscape',
  generations: [3,4,5,6,7].includes(Number(params.get('geracoes'))) ? Number(params.get('geracoes')) : 4,
  family: params.get('familia') !== '0' };
let selected = state.root, selectedRelation = null, lastTrigger = null, graphApi = null;
let selectedPath = null;
let graphCleanup = () => {};
const personName = (id) => people.get(id)?.nome ?? id;
const flagChecks = new Map();
function supportsFlag(flag) {
  if (!flag) return true;
  if (!flagChecks.has(flag)) {
    const context = document.createElement('canvas').getContext('2d');
    if (!context) return false;
    context.font = '40px "Source Sans 3",sans-serif';
    const separate = [...flag].reduce((sum, glyph) => sum + context.measureText(glyph).width, 0);
    flagChecks.set(flag, context.measureText(flag).width < separate * .85);
  }
  return flagChecks.get(flag);
}
const sourceText = (refs = []) => refs.map((ref) => typeof ref === 'string' ? ref : ref.id).join(', ');
function renderFamily() {
  const connections = connectionsFor(state.root, data.relacoes);
  const count = data.relacoes.filter((r) => r.tipo === 'filiacao' && r.filho === state.root).length;
  $('perspective-note').textContent = scope.value === 'investigativa'
    ? 'Inclui hipóteses. Vínculos alternativos aparecem na lista de familiares.'
    : (count ? 'Somente vínculos com natureza explícita.' : 'Sem filiação explícita nesta perspectiva para a pessoa central.') + ' Consulte o perfil para ver todas as relações.';
  $('family-context-name').textContent = personName(state.root);
  const items = connections.map(({ id, relation, role }) => {
    const item = document.createElement('li'), info = document.createElement('div');
    const label = document.createElement('span'); label.className = 'connection-role'; label.textContent = role;
    const button = document.createElement('button'); button.type = 'button'; button.textContent = personName(id);
    button.dataset.personId = id; button.dataset.relationId = relation.id;
    button.setAttribute('aria-controls', 'pessoa-painel'); button.setAttribute('aria-pressed', 'false');
    const status = document.createElement('small'); status.textContent = `${relation.estado}${relation.natureza ? ` · ${relation.natureza}` : ''}`;
    const link = document.createElement('a'); link.href = profileUrl(id, data.arvore); link.textContent = 'Ver perfil'; link.setAttribute('aria-label', `Ver perfil de ${personName(id)}`);
    info.append(label, button, status); item.append(info, link); return item;
  });
  $('family-connections').replaceChildren(...items);
  $('family-context-empty').hidden = items.length > 0;
}
function updateState() {
  $('central').value = state.root; $('geracoes').value = state.generations; $('descendentes').checked = state.family;
  $('landscape').setAttribute('aria-pressed', String(state.view === 'landscape'));
  $('fan').setAttribute('aria-pressed', String(state.view === 'fan'));
  $('perfil-central').href = profileUrl(state.root, data.arvore);
  const url = new URL(location.href);
  for (const [key, value] of Object.entries({ pessoa: state.root, visao: state.view, geracoes: state.generations, familia: state.family ? '1' : '0' })) url.searchParams.set(key, value);
  url.searchParams.set('vinculos', scope.value);
  history.replaceState(null, '', url);
}
function closePanel(restore = false) {
  $('pessoa-painel').hidden = true;
  if (restore) (lastTrigger?.isConnected && lastTrigger.getClientRects().length ? lastTrigger : $('central')).focus();
}
function selectState() {
  graphApi?.highlight();
  for (const button of document.querySelectorAll('[data-person-id]')) button.setAttribute('aria-pressed', String(button.dataset.personId === selected && button.dataset.relationId === selectedRelation));
  $('zoom-person').textContent = 'Ler pessoa';
  $('zoom-person').setAttribute('aria-label', `Ler ${personName(selected)} no gráfico`);
  const plotted = !!graphApi?.hasTarget(selected, selectedRelation);
  $('zoom-person').disabled = !plotted;
  $('painel-visibilidade').textContent = !graphApi
    ? 'Visualização gráfica indisponível. Continue pelos vínculos em texto e pelo perfil completo.'
    : plotted ? 'Use o zoom guiado para ler esta pessoa no gráfico ou abra o perfil completo.'
      : 'Este vínculo está disponível em texto. Coloque a pessoa no centro para explorar suas conexões no gráfico.';
}
function showPerson(id, relation, trigger = null, path = null) {
  const person = people.get(id); if (!person) return;
  selected = id; selectedRelation = relation?.id ?? null; selectedPath = path; lastTrigger = trigger;
  $('painel-id').textContent = `${id} · Nome: ${person.estado}`;
  $('painel-nome').textContent = person.nome;
  $('painel-detalhes').textContent = `${readableCountryPlace(birthSummary(person), supportsFlag(birthSummary(person).flag))} · ${birthSummary(person).date}`;
  const connection = relation?.tipo === 'filiacao' ? `${personName(relation.progenitor)} → ${personName(relation.filho)}` : relation?.pessoas?.map(personName).join(' + ');
  $('painel-vinculo').textContent = relation ? `${connection} · ${relation.estado}${relation.natureza ? `, ${relation.natureza}` : ''}. Fontes: ${sourceText(relation.fontes)}.` : 'Pessoa central. Consulte o perfil para eventos, relações e evidências.';
  $('painel-perfil').href = profileUrl(id, data.arvore);
  $('pessoa-painel').hidden = false; selectState();
  if (trigger) $('painel-nome').focus();
}
function redraw() { updateState(); graphApi?.draw(); selectState(); }
// Animated when the chart is available: the chosen person slides from where they were into the centre.
function moveCenter(id, from = null) {
  if (!people.has(id) || id === state.root) return;
  if (graphApi?.recenter) graphApi.recenter(id, from);
  else changeCenter(id);
  $('tree-status').textContent = `${personName(id)} agora é a pessoa central.`;
}
function changeCenter(id) {
  if (!people.has(id)) return;
  state.root = id; selected = id; selectedRelation = null; selectedPath = null; closePanel(); renderFamily(); redraw();
}
const cards = [...document.querySelectorAll('[data-person-name]')];
function filterPeople() {
  const query = $('busca').value.trim(), normalized = normalizeSearch(query);
  let count = 0;
  for (const card of cards) { card.hidden = !normalizeSearch(card.dataset.personName).includes(normalized); if (!card.hidden) count++; }
  $('people-count').textContent = query ? `${count} de ${cards.length} pessoas encontradas.` : `${cards.length} pessoas disponíveis.`;
  $('people-empty').hidden = count > 0; $('people-query').textContent = query; $('clear-search').hidden = !query;
}
$('busca').addEventListener('input', filterPeople);
$('clear-search').onclick = () => { $('busca').value = ''; filterPeople(); $('busca').focus(); };
$('family-connections').addEventListener('click', (event) => {
  const button = event.target.closest('button[data-person-id]'); if (!button) return;
  showPerson(button.dataset.personId, data.relacoes.find((relation) => relation.id === button.dataset.relationId), button);
});
$('fechar-painel').onclick = () => closePanel(true);
$('pessoa-painel').addEventListener('keydown', (event) => { if (event.key === 'Escape') { closePanel(true); event.preventDefault(); } });
scope.onchange = () => {
  data.relacoes = perspective(allRelations, scope.value);
  changeCenter(state.root);
};
$('landscape').onclick = () => { state.view = 'landscape'; redraw(); };
$('fan').onclick = () => { state.view = 'fan'; redraw(); };
$('central').onchange = (event) => moveCenter(event.target.value);
$('geracoes').onchange = (event) => { state.generations = Number(event.target.value); redraw(); };
$('descendentes').onchange = (event) => { state.family = event.target.checked; redraw(); };
$('reenquadrar').onclick = () => graphApi?.fit();
$('zoom-in').onclick = () => graphApi?.zoom(1.6);
$('zoom-out').onclick = () => graphApi?.zoom(1 / 1.6);
$('zoom-person').onclick = () => graphApi?.focus(selected, selectedRelation);
$('mudar-centro').onclick = () => { moveCenter(selected); $('central').focus(); };
for (const disclosure of document.querySelectorAll('.toolbar-settings')) {
  document.addEventListener('click', (event) => { if (!disclosure.contains(event.target)) disclosure.open = false; });
  disclosure.addEventListener('keydown', (event) => { if (event.key === 'Escape' && disclosure.open) { disclosure.open = false; disclosure.querySelector('summary').focus(); event.preventDefault(); } });
}
for (const element of document.querySelectorAll('[data-birth-flag]')) {
  if (element.dataset.birthFlag && !supportsFlag(element.dataset.birthFlag)) element.textContent = element.textContent.replace(element.dataset.birthFlag, `[${element.dataset.birthCountry}]`);
}
renderFamily(); updateState(); selectState();
for (const id of ['zoom-in', 'zoom-out', 'reenquadrar']) $(id).disabled = true;
// Without the canvas, the family links, people register and profiles carry the whole tree.
function graphUnavailable(error, status) {
  graphCleanup(); graphCleanup = () => {}; graphApi = null; selectState();
  $('mapa').hidden = true;
  $('zoom-hint').textContent = 'Visualização gráfica indisponível. Explore a família em texto ou abra os perfis abaixo.';
  for (const id of ['zoom-in', 'zoom-out', 'reenquadrar', 'zoom-person']) $(id).disabled = true;
  $('mapa-status').textContent = status;
  console.warn('Three.js:', error);
}
try {
  await document.fonts.load('500 31px "Source Sans 3"');
  const host = $('mapa');
  const renderer = new WebGLRenderer({ antialias:true,alpha:true });
  renderer.setPixelRatio(Math.min(devicePixelRatio,2));
  renderer.domElement.setAttribute('aria-hidden','true');
  host.append(renderer.domElement);
  // A lost GPU context (driver reset, too many tabs) leaves a blank canvas; fall back to the text views.
  renderer.domElement.addEventListener('webglcontextlost', (event) => {
    event.preventDefault();
    graphUnavailable(new Error('webglcontextlost'), 'A visualização gráfica foi interrompida pelo navegador. Recarregue a página para restaurá-la; perfis e vínculos continuam acessíveis abaixo.');
  });
  const scene = new Scene();
  const graph = new Group(); scene.add(graph);
  const camera = new OrthographicCamera(-20,20,12,-12,0.1,1000);
  camera.position.z = 100;
  const controls = new OrbitControls(camera,renderer.domElement);
  controls.enableRotate = false; controls.enableDamping = !matchMedia('(prefers-reduced-motion: reduce)').matches; controls.screenSpacePanning = true;
  controls.mouseButtons.LEFT = MOUSE.PAN;
  controls.touches.ONE = TOUCH.PAN;
  const ray = new Raycaster();
  let targets = [], labels = [], traces = [], sectorLabels = [], bounds, start;
  controls.minZoom = .5; controls.maxZoom = 160;
  // The canvas reads the same tokens as the page. three.js colors do not parse oklch(), so a 1x1
  // canvas resolves each token to sRGB once; the 2D label textures take the same strings.
  const probe = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
  const styles = getComputedStyle(document.documentElement);
  const token = (name) => {
    probe.clearRect(0,0,1,1); probe.fillStyle = styles.getPropertyValue(`--color-${name}`).trim() || 'gray'; probe.fillRect(0,0,1,1);
    const [r,g,b] = probe.getImageData(0,0,1,1).data; return `rgb(${r}, ${g}, ${b})`;
  };
  const palette = Object.fromEntries(['accent', 'accent-ink', 'focus', 'gules', 'surface', 'paper-2', 'or', 'tree-empty', 'tree-unknown-line', 'tree-unknown-border', 'tree-label-muted'].map((name) => [name, token(name)]));
  const colors = { documentado:palette.accent, relato:palette.focus, hipotese:palette.gules };
  const branches = [1,2,3,4].map((n) => token(`tree-branch-${n}`));
  function clear() {
    graph.traverse((o) => { o.geometry?.dispose(); for (const m of Array.isArray(o.material) ? o.material : [o.material]) { m?.map?.dispose(); m?.dispose(); } });
    graph.clear(); targets = []; labels = []; traces = []; sectorLabels = [];
  }
  function label(text, x, y, width, height, options = {}) {
    const canvas = document.createElement('canvas');
    canvas.width = 768;
    canvas.height = options.heading || options.unknown && !options.transparent ? 124 : 288;
    const ctx = canvas.getContext('2d');
    const ink = options.root ? palette['accent-ink'] : options.unknown ? palette['tree-label-muted'] : palette.accent;
    if (!options.transparent) {
      ctx.fillStyle = options.root ? palette.accent : options.unknown ? palette['paper-2'] : palette.surface;
      ctx.beginPath(); ctx.roundRect(3, 3, 762, canvas.height - 6, 13); ctx.fill();
      ctx.strokeStyle = options.root ? palette.or : options.branch ?? palette['tree-unknown-border'];
      ctx.lineWidth = 6;
      if (options.unknown) ctx.setLineDash([14, 10]);
      ctx.stroke();
      ctx.setLineDash([]);
      if (colors[options.estado]) {
        ctx.fillStyle = colors[options.estado]; ctx.fillRect(28, 269, 712, 8);
      }
    }
    const centered = options.transparent || options.unknown;
    const textX = centered ? 384 : 28;
    ctx.textAlign = centered ? 'center' : 'left';
    ctx.fillStyle = ink;
    const fontSize = options.overview ? 86 : options.heading ? 84 : options.unknown ? 65 : 61;
    ctx.font = `600 ${fontSize}px "Source Sans 3",sans-serif`;
    const words = text.split(' '); const lines = []; let line = '';
    for (const word of words) { const next = line ? `${line} ${word}` : word; if (ctx.measureText(next).width > 710 && line) { lines.push(line); line = word; } else line = next; }
    lines.push(line);
    const shown = lines.slice(0, 3);
    if (shown.length < lines.length) shown[shown.length - 1] += '…';
    const lineHeight = options.overview ? 86 : 58;
    const nameY = options.birth ? (options.role ? 88 : 64) : (canvas.height - (shown.length - 1) * lineHeight) / 2 + fontSize * .28;
    shown.forEach((line, i) => ctx.fillText(line, textX, nameY + i * lineHeight, 712));
    if (options.role) {
      ctx.font = '600 34px "Source Sans 3",sans-serif';
      ctx.fillStyle = palette['tree-label-muted'];
      ctx.fillText(options.role, textX, 38);
    }
    const fitText = (text, y) => {
      ctx.font = '40px "Source Sans 3",sans-serif'; ctx.fillStyle = options.root ? ink : palette['tree-label-muted'];
      let display = text;
      while (ctx.measureText(display).width > 710 && display.length > 1) display = display.slice(0,-1);
      ctx.fillText(display === text ? text : `${display.slice(0,-1)}…`,textX,y);
    };
    if (options.birth) {
      const place = readableCountryPlace(options.birth, supportsFlag(options.birth.flag));
      fitText(place, 218); fitText(options.birth.date, 259);
    }

    const texture = new CanvasTexture(canvas);
    texture.colorSpace = SRGBColorSpace;
    const sprite = new Sprite(new SpriteMaterial({map:texture,depthTest:false}));
    sprite.position.set(x,y,2); sprite.scale.set(width,height,1);
    graph.add(sprite);
    if (options.id) {
      sprite.userData = { id: options.id, relation: options.relation, path: options.path };
      labels.push(sprite);
      if (!options.sector) targets.push(sprite);
    }
    return sprite;
  }
  function edge(a,b,relation,path,shared = false) {
    const direction = Math.sign(b.x - a.x);
    const from = a.x + (a.halfWidth ?? 0) * direction;
    const to = b.x - (b.halfWidth ?? 0) * direction;
    const middle = (a.x+b.x)/2;
    const points = [new Vector3(middle,a.y,0),new Vector3(middle,b.y,0),new Vector3(to,b.y,0)];
    if (!shared) points.unshift(new Vector3(from,a.y,0));
    const opts = {color:colors[relation?.estado] ?? palette['tree-unknown-line']};
    const mat = relation?.estado === 'documentado' ? new LineBasicMaterial(opts) : new LineDashedMaterial({...opts,dashSize:.18,gapSize:.1});
    const line = new Line(new BufferGeometry().setFromPoints(points),mat); line.computeLineDistances(); graph.add(line);
    const highlight = new Line(
      new BufferGeometry().setFromPoints(points.map((point) => new Vector3(point.x + .055, point.y + .07, .2))),
      new LineBasicMaterial({ color: palette.or }),
    );
    highlight.visible = false;
    graph.add(highlight);
    traces.push({ path, highlight });
  }
  function personCard(node, options = {}) {
    const { id, x, y, relation, path } = node;
    const p = people.get(id);
    label(p?.nome ?? 'Lacuna no ramo', x, y, p ? 5 : 4.4, p ? 1.9 : .86, {
      id, relation, path, estado: relation?.estado ?? p?.estado, unknown: !p,
      birth: p ? birthSummary(p) : null, ...options,
    });
  }
  function fit() {
    if (!bounds || !host.clientWidth || !host.clientHeight) return;
    const aspect = host.clientWidth/host.clientHeight;
    const height = Math.max(bounds.height+3,(bounds.width+3)/aspect);
    camera.left = -height*aspect/2; camera.right = height*aspect/2; camera.top = height/2; camera.bottom = -height/2;
    camera.position.set(bounds.x,bounds.y,100); controls.target.set(bounds.x,bounds.y,0); camera.zoom = 1; camera.updateProjectionMatrix(); controls.update();
  }
  function draw() {
    clear();
    const slots = ancestorSlots(state.root,data.relacoes,state.generations);
    const near = state.family ? connectionsFor(state.root, data.relacoes).filter(({ relation }) => relation.filho !== state.root) : [];
    if (state.view === 'landscape') {
      const nodes = compactLandscape(slots);
      const positions = new Map(nodes.map((node) => [node.path, { ...node, halfWidth: node.id ? 2.5 : 2.2 }]));
      const maxDepth = Math.max(...nodes.map((node) => node.generation));
      const right = Math.max(...nodes.map((node) => node.x));
      const familyTop = (near.length - 1) * 1.225;
      const top = Math.max(familyTop, ...nodes.map((node) => node.y)) + 2.2;
      const bottom = Math.min(-familyTop, ...nodes.map((node) => node.y)) - 1.2;
      const left = near.length ? -6.6 : 0;
      const columns = ['Pessoa central', 'Pais', 'Avós', 'Bisavós', 'Trisavós', 'Tetravós', 'Pentavós'].slice(0, maxDepth + 1);
      for (const [index, title] of columns.entries()) {
        const x = right * index / Math.max(1, maxDepth);
        const band = new Mesh(new PlaneGeometry(5.35, top - bottom + .65), new MeshBasicMaterial({ color: palette['paper-2'] }));
        band.position.set(x, (top + bottom) / 2, -1);
        graph.add(band);
        label(title, x, top, 5, .67, { transparent: true, heading: true });
      }
      if (near.length) label('Família imediata', left, top, 5, .67, { transparent: true, heading: true });
      for (const node of positions.values()) {
        if (node.generation) {
          const parentPath = node.path.slice(0, -1);
          const descendant = positions.get(parentPath);
          if (node.path.endsWith('0')) {
            const stem = new BufferGeometry().setFromPoints([
              new Vector3(descendant.x + descendant.halfWidth, descendant.y, 0),
              new Vector3((descendant.x + node.x) / 2, descendant.y, 0),
            ]);
            graph.add(new Line(stem, new LineBasicMaterial({ color: palette['tree-unknown-border'] })));
          }
          edge(descendant, node, node.relation, node.path, true);
        }
        personCard(node, { root: node.path === 'r', branch: branches[node.path[1] === '1' ? 2 : 0] });
      }
      near.forEach(({ id, relation, role }, index) => {
        const node = { id, relation, x: left, y: familyTop - index * 2.45, halfWidth: 2.5, path: `familia-${index}` };
        edge(positions.get('r'), node, relation, node.path);
        personCard(node, { role });
      });
      bounds = { x: (right + left) / 2, y: (top + bottom) / 2, width: right - left + 5.5, height: top - bottom + .7 };
    } else {
      for (const s of slots) {
        const {start,end} = fanAngles(s);
        const inner = s.generation === 0 ? 0 : s.generation*3;
        const outer = (s.generation+1)*3-.12;
        const branch = s.generation ? Math.min(3,Math.floor(s.index/2**Math.max(0,s.generation-2))) : 0;
        const gap = (s.generation < 3 ? .09 : .045) / outer;
        const low = start + gap, high = end - gap;
        const geometry = new RingGeometry(inner, outer, Math.max(4, Math.ceil((end - start) * 45)), 1, low, high - low);
        const fill = s.id ? (s.generation ? branches[branch] : palette.accent) : palette['tree-empty'];
        const mesh = new Mesh(geometry, new MeshBasicMaterial({ color: fill, side: DoubleSide }));
        mesh.userData = { id: s.id, relation: s.relation, path: s.path };
        graph.add(mesh);
        if (s.id) targets.push(mesh);
        if (s.id && s.generation) traces.push({ path: s.path, material: mesh.material, color: fill });
        const outline = [];
        for (let i=0;i<=24;i++) { const a=low+(high-low)*i/24; outline.push(new Vector3(Math.cos(a)*outer,Math.sin(a)*outer,.1)); }
        for (let i=24;i>=0;i--) { const a=low+(high-low)*i/24; outline.push(new Vector3(Math.cos(a)*inner,Math.sin(a)*inner,.1)); }
        const confidence = s.relation?.estado ?? people.get(s.id)?.estado;
        const borderOptions = {color: s.generation ? colors[confidence] ?? palette['tree-unknown-border'] : palette.or};
        const borderMaterial = confidence === 'documentado' ? new LineBasicMaterial(borderOptions) : new LineDashedMaterial({...borderOptions,dashSize:.1,gapSize:.08});
        const border = new LineLoop(new BufferGeometry().setFromPoints(outline),borderMaterial);
        border.computeLineDistances(); graph.add(border);
        const p = people.get(s.id);
        const box = sectorLabelBox(inner, outer, low, high);
        const style = { transparent: true, root: !s.generation, unknown: !p };
        if (p) {
          const name = label(p.nome, box.x, box.y, box.width, box.height, { ...style, overview: true });
          const detail = label(p.nome, box.x, box.y, box.width, box.height, {
            ...style, id: s.id, relation: s.relation, path: s.path, sector: true, birth: birthSummary(p),
          });
          sectorLabels.push({ name, detail });
        } else if (s.generation < 3) {
          label('Lacuna', box.x, box.y, box.width, box.height, style);
        }
      }
      bounds = {x:0,y:state.generations*1.5,width:state.generations*6,height:state.generations*3};
      near.forEach(({ id, relation, role }, index) => {
        const node = { id, relation, x: (index - (near.length - 1) / 2) * 5.5, y: -3.2, path: `familia-${index}` };
        edge({x:0,y:0}, { x: node.x, y: node.y + .95 }, relation, node.path);
        personCard(node, { role });
      });
      if (near.length) {
        bounds.width = Math.max(bounds.width, near.length * 5.5);
        bounds.height += 4.3; bounds.y -= 2.15;
      }
    }
    $('mapa-status').textContent = state.view === 'fan'
      ? `Fan Chart: ${state.generations} gerações. Ramo paterno à esquerda e materno à direita. Setores neutros indicam lacunas.`
      : `Landscape: até ${state.generations} gerações. Família imediata à esquerda e ascendentes em colunas à direita.`;
    fit(); selectState(); updateGuide();
  }
  // Recentring transition: the chosen card swells while the rest fades, the chart redraws around the new central
  // person, and the camera glides from where that person was on screen to the new full view.
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
  const materialsOf = (o) => (o.material ? (Array.isArray(o.material) ? o.material : [o.material]) : []);
  let tween = 0, moving = false;
  const animate = (duration, step) => new Promise((resolve) => {
    cancelAnimationFrame(tween);
    const begin = performance.now();
    const tick = (now) => {
      const k = Math.min(1, (now - begin) / duration);
      step(1 - (1 - k) ** 3);
      if (k < 1) tween = requestAnimationFrame(tick); else resolve();
    };
    tween = requestAnimationFrame(tick);
  });
  const fade = (amount, keep = new Set()) => graph.traverse((o) => {
    for (const m of materialsOf(o)) {
      if (m.userData.base === undefined) m.userData.base = { opacity: m.opacity, transparent: m.transparent };
      m.transparent = true;
      m.opacity = m.userData.base.opacity * (keep.has(o) ? 1 : amount);
    }
  });
  const unfade = () => graph.traverse((o) => {
    for (const m of materialsOf(o)) if (m.userData.base) { m.opacity = m.userData.base.opacity; m.transparent = m.userData.base.transparent; delete m.userData.base; }
  });
  async function recenter(id, from) {
    if (moving) return;
    if (reducedMotion.matches) { changeCenter(id); return; }
    moving = true;
    try {
      const spot = from ? from.position.clone().project(camera) : new Vector3(0, 0, 0);
      const before = { zoom: camera.zoom, half: (camera.top - camera.bottom) / 2 };
      const scale = from?.scale.clone();
      await animate(240, (e) => {
        fade(1 - .85 * e, new Set(from ? [from] : []));
        if (from) from.scale.set(scale.x * (1 + .08 * e), scale.y * (1 + .08 * e), 1);
      });
      changeCenter(id);
      const end = { x: camera.position.x, y: camera.position.y, zoom: camera.zoom };
      const half = { w: (camera.right - camera.left) / 2, h: (camera.top - camera.bottom) / 2 };
      // Same pixels per unit as before the redraw, with the central card (at the origin) where the click was.
      const zoom = from ? before.zoom * half.h / before.half : end.zoom * 1.12;
      const start = { x: -spot.x * half.w / zoom, y: -spot.y * half.h / zoom, zoom };
      const keep = new Set(labels.filter((l) => l.userData.id === id && Math.hypot(l.position.x, l.position.y) < .5));
      fade(.15, keep);
      await animate(from ? 640 : 420, (e) => {
        const x = start.x + (end.x - start.x) * e, y = start.y + (end.y - start.y) * e;
        camera.position.set(x, y, 100); controls.target.set(x, y, 0);
        camera.zoom = start.zoom + (end.zoom - start.zoom) * e; camera.updateProjectionMatrix();
        fade(.15 + .85 * e, keep);
      });
      unfade(); controls.update(); updateGuide();
    } finally {
      moving = false;
    }
  }
  const targetFor = (id, relationId) => labels.find(({ userData }) => userData.id === id &&
    (!relationId || userData.relation?.id === relationId) && (!selectedPath || userData.path === selectedPath));
  function updateGuide() {
    const pixelsPerUnit = host.clientWidth * camera.zoom / (camera.right - camera.left);
    for (const { name, detail } of sectorLabels) {
      const width = name.scale.x * pixelsPerUnit;
      name.visible = width >= 29 && width < 132;
      detail.visible = width >= 132;
    }
    const centered = bounds && Math.abs(controls.target.x - bounds.x) < .01 && Math.abs(controls.target.y - bounds.y) < .01;
    const overview = camera.zoom <= 1.05 && centered;
    const message = overview ? 'Visão completa. Use “Ler pessoa” para aproximar.' : camera.zoom > 1.05 ? 'Leitura ampliada. Use “Visão completa” para reenquadrar.' : 'Área deslocada. Use “Visão completa” para reenquadrar.';
    if ($('zoom-hint').textContent !== message) $('zoom-hint').textContent = message;
    $('zoom-out').disabled = camera.zoom <= controls.minZoom;
    $('zoom-in').disabled = camera.zoom >= controls.maxZoom;
  }
  graphApi = {
    draw, fit: () => { fit(); updateGuide(); },
    highlight() {
      const path = targetFor(selected, selectedRelation)?.userData.path;
      for (const trace of traces) {
        const active = Boolean(path?.startsWith(trace.path));
        if (trace.highlight) trace.highlight.visible = active;
        else trace.material.color.set(active ? palette.or : trace.color);
      }
    },
    hasTarget: (id, relationId) => !!targetFor(id, relationId),
    recenter,
    zoom(factor) { camera.zoom = Math.max(controls.minZoom, Math.min(controls.maxZoom, camera.zoom * factor)); camera.updateProjectionMatrix(); controls.update(); updateGuide(); },
    focus(id, relationId) {
      const target = targetFor(id, relationId); if (!target) return;
      camera.zoom = readingZoom(target.scale.x, host.clientWidth, camera.right - camera.left);
      camera.position.set(target.position.x, target.position.y, 100); controls.target.set(target.position.x, target.position.y, 0);
      camera.updateProjectionMatrix(); controls.update(); updateGuide();
    }
  };
  controls.addEventListener('change', updateGuide);
  for (const id of ['zoom-in', 'zoom-out', 'reenquadrar']) $(id).disabled = false;
  // Keyboard navigation for the focused chart: arrows pan, + and - zoom, 0 or Home reframes.
  host.addEventListener('keydown', (event) => {
    const step = (camera.right - camera.left) / camera.zoom * .08;
    const moves = { ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, step], ArrowDown: [0, -step] };
    if (moves[event.key]) {
      const [dx, dy] = moves[event.key];
      camera.position.x += dx; camera.position.y += dy; controls.target.x += dx; controls.target.y += dy;
      controls.update(); updateGuide();
    } else if (event.key === '+' || event.key === '=') graphApi.zoom(1.25);
    else if (event.key === '-') graphApi.zoom(.8);
    else if (event.key === '0' || event.key === 'Home') graphApi.fit();
    else return;
    event.preventDefault();
  });
  const personAt = (e) => {
    const rect=renderer.domElement.getBoundingClientRect();
    ray.setFromCamera(new Vector2((e.clientX-rect.left)/rect.width*2-1,-(e.clientY-rect.top)/rect.height*2+1),camera);
    const hit=ray.intersectObjects(targets,false)[0];
    return hit && people.has(hit.object.userData.id) ? hit.object : null;
  };
  renderer.domElement.addEventListener('pointerdown',(e) => {start=[e.clientX,e.clientY];});
  // A click on a person makes them the central person; a click on the central person opens their details.
  renderer.domElement.addEventListener('pointerup',(e) => {
    if (!start || Math.hypot(e.clientX-start[0],e.clientY-start[1])>6) return;
    start=null;
    const target = personAt(e);
    if (!target) return;
    const { id, relation, path } = target.userData;
    if (id === state.root) showPerson(id, relation, null, path);
    else moveCenter(id, target);
  });
  // The pointer shows which cards can be clicked; dragging still pans the chart.
  let hoverFrame = 0;
  renderer.domElement.addEventListener('pointermove',(e) => {
    if (e.buttons || hoverFrame) return;
    hoverFrame = requestAnimationFrame(() => { hoverFrame = 0; renderer.domElement.style.cursor = personAt(e) ? 'pointer' : ''; });
  });
  renderer.domElement.addEventListener('pointerleave',() => { renderer.domElement.style.cursor = ''; });
  const resize=new ResizeObserver(() => {
    renderer.setSize(host.clientWidth,host.clientHeight);
    if (camera.zoom === 1) fit();
    else { const halfHeight = camera.top; const aspect = host.clientWidth / host.clientHeight; camera.left = -halfHeight * aspect; camera.right = halfHeight * aspect; camera.updateProjectionMatrix(); }
    updateGuide();
  }); resize.observe(host);
  graphCleanup = () => { renderer.setAnimationLoop(null); resize.disconnect(); controls.dispose(); clear(); renderer.dispose(); renderer.domElement.remove(); };
  renderer.setAnimationLoop(() => {controls.update();renderer.render(scene,camera);});
  draw();
  window.addEventListener('pagehide',(event) => {
    if (event.persisted) return;
    graphCleanup();
  });
} catch(error) {
  graphUnavailable(error, 'Visualização indisponível neste navegador. Todos os perfis e fontes continuam acessíveis na lista de pessoas.');
}
