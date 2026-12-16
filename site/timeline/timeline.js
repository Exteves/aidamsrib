// Family timeline: decade stepping and the play animation. Plain script so the artifact can inline it.
(() => {
  const STEP_MS = 3200;
  const TRAVEL_MS = 1600;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const ease = (k) => (k < 0.5 ? 4 * k * k * k : 1 - (-2 * k + 2) ** 3 / 2);
  for (const root of document.querySelectorAll('[data-timeline]')) {
    const panels = [...root.querySelectorAll('[data-decade-panel]')];
    const layers = [...root.querySelectorAll('.decade-layer')];
    const ticks = [...root.querySelectorAll('[data-decade-button]')];
    const controls = root.querySelector('[data-timeline-controls]');
    const play = root.querySelector('[data-play]');
    const playLabel = root.querySelector('[data-play-label]');
    const status = root.querySelector('[data-status]');
    const steps = [...root.querySelectorAll('[data-step]')];
    const svg = root.querySelector('.timeline-svg');
    const ruler = root.querySelector('.timeline-ruler');
    if (!panels.length || !controls) continue;
    let current = 0;
    let timer = null;
    let frame = 0;

    // Each traveller rides its arrow while the arrow draws, then hands over to the portrait at the destination.
    const travel = (layer) => {
      cancelAnimationFrame(frame);
      for (const other of layers) delete other.dataset.arrived;
      for (const moving of root.querySelectorAll('.traveler.is-moving')) moving.classList.remove('is-moving');
      const routes = [...layer.querySelectorAll('.traveler')].map((traveler) => {
        const path = root.querySelector(`#${CSS.escape(traveler.dataset.trail)}`);
        return path && { traveler, path, length: path.getTotalLength() };
      }).filter(Boolean);
      if (!routes.length || reduced.matches) { layer.dataset.arrived = ''; return; }
      // A person's later moves in the decade wait for the earlier ones (data-step).
      const last = Math.max(...routes.map(({ traveler }) => Number(traveler.dataset.step || 0)));
      const begin = performance.now();
      const step = (now) => {
        const elapsed = (now - begin) / TRAVEL_MS;
        for (const { traveler, path, length } of routes) {
          const k = Math.min(1, Math.max(0, elapsed - Number(traveler.dataset.step || 0)));
          const point = path.getPointAtLength(length * ease(k));
          traveler.setAttribute('transform', `translate(${point.x.toFixed(1)} ${point.y.toFixed(1)})`);
          traveler.classList.toggle('is-moving', k > 0 && k < 1);
        }
        if (elapsed < last + 1) frame = requestAnimationFrame(step);
        else layer.dataset.arrived = '';
      };
      frame = requestAnimationFrame(step);
    };

    // Labels and markers keep their on-screen size whatever the map's width.
    const resize = () => {
      const box = svg.viewBox.baseVal;
      if (svg.clientWidth && svg.clientHeight) svg.style.setProperty('--s', String(Math.min(box.width / svg.clientWidth, box.height / svg.clientHeight)));
    };
    resize();
    if ('ResizeObserver' in window) new ResizeObserver(resize).observe(svg);

    const show = (index, { scroll = false } = {}) => {
      const previous = current;
      current = Math.max(0, Math.min(panels.length - 1, index));
      layers.forEach((layer, i) => { layer.dataset.state = i < current ? 'past' : i === current ? 'current' : 'future'; });
      panels.forEach((panel, i) => { panel.hidden = i !== current; });
      ticks.forEach((tick, i) => {
        if (i === current) {
          tick.setAttribute('aria-current', 'true');
          // Keep the current decade in view inside the ruler without scrolling the page.
          if (scroll && ruler) ruler.scrollTo({ left: tick.offsetLeft - (ruler.clientWidth - tick.offsetWidth) / 2, behavior: 'auto' });
        } else tick.removeAttribute('aria-current');
      });
      const panel = panels[current];
      status.textContent = `${panel.dataset.label}: ${panel.dataset.summary}`;
      steps.forEach((step) => { step.disabled = Number(step.dataset.step) < 0 ? current === 0 : current === panels.length - 1; });
      if (layers[current] && (previous !== current || first)) travel(layers[current]);
      first = false;
    };
    let first = true;

    const stop = () => {
      clearTimeout(timer);
      timer = null;
      play.setAttribute('aria-pressed', 'false');
      playLabel.textContent = 'Reproduzir';
    };
    const start = () => {
      if (current === panels.length - 1) show(0, { scroll: true });
      play.setAttribute('aria-pressed', 'true');
      playLabel.textContent = 'Pausar';
      // Each decade holds long enough for its moves, births and deaths to play out.
      const next = () => {
        timer = setTimeout(() => {
          if (current >= panels.length - 1) { stop(); return; }
          show(current + 1, { scroll: true });
          if (current === panels.length - 1) stop();
          else next();
        }, Number(layers[current]?.dataset.hold) || STEP_MS);
      };
      next();
    };

    play.addEventListener('click', () => (timer ? stop() : start()));
    steps.forEach((step) => step.addEventListener('click', () => { stop(); show(current + Number(step.dataset.step), { scroll: true }); }));
    ticks.forEach((tick, i) => tick.addEventListener('click', () => { stop(); show(i); }));
    document.addEventListener('visibilitychange', () => { if (document.hidden && timer) stop(); });

    const fromHash = panels.findIndex((panel) => `#${panel.id}` === location.hash);
    controls.hidden = false;
    root.dataset.ready = '';
    show(fromHash >= 0 ? fromHash : 0);
    // Transitions start once the first decade is in place, so loading never replays every arrow backwards.
    requestAnimationFrame(() => requestAnimationFrame(() => { root.dataset.settled = ''; }));
  }
})();
