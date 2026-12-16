// Family timeline: decade stepping and the play animation. Plain script so the artifact can inline it.
(() => {
  const STEP_MS = 2400;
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

    // Labels and markers keep their on-screen size whatever the map's width.
    const resize = () => {
      const box = svg.viewBox.baseVal;
      if (svg.clientWidth && svg.clientHeight) svg.style.setProperty('--s', String(Math.min(box.width / svg.clientWidth, box.height / svg.clientHeight)));
    };
    resize();
    if ('ResizeObserver' in window) new ResizeObserver(resize).observe(svg);

    const show = (index, { scroll = false } = {}) => {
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
    };

    const stop = () => {
      clearInterval(timer);
      timer = null;
      play.setAttribute('aria-pressed', 'false');
      playLabel.textContent = 'Reproduzir';
    };
    const start = () => {
      if (current === panels.length - 1) show(0, { scroll: true });
      play.setAttribute('aria-pressed', 'true');
      playLabel.textContent = 'Pausar';
      timer = setInterval(() => {
        if (current >= panels.length - 1) { stop(); return; }
        show(current + 1, { scroll: true });
        if (current === panels.length - 1) stop();
      }, STEP_MS);
    };

    play.addEventListener('click', () => (timer ? stop() : start()));
    steps.forEach((step) => step.addEventListener('click', () => { stop(); show(current + Number(step.dataset.step), { scroll: true }); }));
    ticks.forEach((tick, i) => tick.addEventListener('click', () => { stop(); show(i); }));
    document.addEventListener('visibilitychange', () => { if (document.hidden && timer) stop(); });

    const fromHash = panels.findIndex((panel) => `#${panel.id}` === location.hash);
    controls.hidden = false;
    root.dataset.ready = '';
    show(fromHash >= 0 ? fromHash : 0);
  }
})();
