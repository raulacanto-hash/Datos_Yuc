import { t } from './i18n.js';

function getPaletteForMode(accent) {
  const mode = document.documentElement.getAttribute('data-color-mode') || 'normal';
  if (mode === 'colorblind') {
    return { primary: '#0072B2', secondary: '#E66101', muted: '#9DBAD1', dark: '#1A1916' };
  }
  if (mode === 'grayscale') {
    return { primary: '#2C2C2C', secondary: '#666666', muted: '#B8B8B8', dark: '#1A1916' };
  }
  return { primary: accent, secondary: '#D95D48', muted: `${accent}44`, dark: '#2A2825' };
}

export function renderCardChart(container, card, axisColor, lang) {
  const pal = getPaletteForMode(axisColor);
  container.innerHTML = '';

  if (card.chartType === 'bar-time' && card.series?.length) {
    renderBarTimeChart(container, card, pal);
  } else if (card.chartType === 'bar-horizontal' && card.series?.length) {
    renderHorizontalBars(container, card, pal);
  } else if (card.chartType === 'pyramid' && card.pyramid?.length) {
    renderPyramidChart(container, card, pal, lang);
  } else if (card.chartType === 'stacked' && card.segments?.length) {
    renderStackedChart(container, card, pal);
  } else if (card.chartType === 'dot-range' && card.rangeData?.length) {
    renderDotRangeChart(container, card, pal);
  }
}

function renderBarTimeChart(container, card, pal) {
  const data = card.series;
  const maxVal = Math.max(...data.map((d) => d.value), 1);
  let activeIdx = data.length - 1;

  const svgNS = 'http://www.w3.org/2000/svg';
  const width = 460;
  const height = 118;
  const padBottom = 22;
  const plotH = height - padBottom - 8;
  const gap = 8;
  const barW = Math.max(18, (width - gap * (data.length - 1)) / data.length);

  const svg = document.createElementNS(svgNS, 'svg');
  svg.setAttribute('viewBox', `0 0 ${width} ${height}`);
  svg.setAttribute('class', 'chart-bar-time-svg');
  svg.setAttribute('role', 'img');
  svg.setAttribute('aria-label', card.title);

  const rects = [];
  const labels = [];

  data.forEach((d, idx) => {
    const x = idx * (barW + gap);
    const bh = Math.max(4, (d.value / maxVal) * plotH);
    const y = plotH - bh + 8;

    const rect = document.createElementNS(svgNS, 'rect');
    rect.setAttribute('x', String(x));
    rect.setAttribute('y', String(y));
    rect.setAttribute('width', String(barW));
    rect.setAttribute('height', String(bh));
    rect.setAttribute('rx', '3');
    rect.setAttribute('class', 'chart-bar-rect');
    rect.setAttribute('tabindex', '0');
    rect.setAttribute('aria-label', `${d.label}: ${d.display}`);

    const label = document.createElementNS(svgNS, 'text');
    label.setAttribute('x', String(x + barW / 2));
    label.setAttribute('y', String(height - 5));
    label.setAttribute('text-anchor', 'middle');
    label.setAttribute('font-family', 'JetBrains Mono, monospace');
    label.setAttribute('font-size', '10.5');
    label.textContent = d.label;

    const select = () => {
      activeIdx = idx;
      updateActive();
    };
    rect.addEventListener('mouseenter', select);
    rect.addEventListener('click', select);
    rect.addEventListener('focus', select);

    svg.appendChild(rect);
    svg.appendChild(label);
    rects.push(rect);
    labels.push(label);
  });

  const footer = document.createElement('div');
  footer.className = 'chart-stepper-row';

  const readout = document.createElement('div');
  readout.className = 'chart-readout';

  const btnGroup = document.createElement('div');
  btnGroup.className = 'stepper-btns';

  const prevBtn = document.createElement('button');
  prevBtn.type = 'button';
  prevBtn.className = 'stepper-btn';
  prevBtn.setAttribute('aria-label', 'Dato anterior');
  prevBtn.textContent = '‹';

  const nextBtn = document.createElement('button');
  nextBtn.type = 'button';
  nextBtn.className = 'stepper-btn';
  nextBtn.setAttribute('aria-label', 'Dato siguiente');
  nextBtn.textContent = '›';

  prevBtn.addEventListener('click', () => {
    activeIdx = (activeIdx - 1 + data.length) % data.length;
    updateActive();
  });
  nextBtn.addEventListener('click', () => {
    activeIdx = (activeIdx + 1) % data.length;
    updateActive();
  });

  btnGroup.append(prevBtn, nextBtn);
  footer.append(readout, btnGroup);
  container.append(svg, footer);

  function updateActive() {
    rects.forEach((r, i) => {
      r.setAttribute('fill', i === activeIdx ? pal.primary : pal.muted);
    });
    labels.forEach((l, i) => {
      l.setAttribute('fill', i === activeIdx ? '#1A1916' : '#706B61');
      l.setAttribute('font-weight', i === activeIdx ? '700' : '400');
    });
    const cur = data[activeIdx];
    readout.innerHTML = `<strong>${cur.label}:</strong> ${cur.display}`;
  }

  updateActive();
}

function renderHorizontalBars(container, card, pal) {
  const maxVal = Math.max(...card.series.map((d) => d.value), 1);
  const list = document.createElement('div');
  list.className = 'hbar-list';

  card.series.forEach((row) => {
    const pct = Math.max(3, (row.value / maxVal) * 100);
    const item = document.createElement('div');
    item.className = 'hbar-item';

    const barColor = row.highlight ? pal.secondary : pal.dark;
    item.innerHTML = `
      <span class="hbar-label">${row.label}</span>
      <div class="hbar-track-col">
        <div class="hbar-track">
          <div class="hbar-fill" style="width:${pct.toFixed(1)}%;background:${barColor}"></div>
        </div>
        ${row.sub ? `<span class="hbar-sub">${row.sub}</span>` : ''}
      </div>
      <span class="hbar-val">${row.display}</span>
    `;
    list.appendChild(item);
  });

  container.appendChild(list);
}

function renderPyramidChart(container, card, pal, lang) {
  const maxPct = Math.max(...card.pyramid.flatMap((r) => [r.men, r.women]), 12);

  const header = document.createElement('div');
  header.className = 'pyramid-header';
  header.innerHTML = `<span>← ${t(lang, 'menLabel')} (%)</span><span>${t(lang, 'womenLabel')} (%) →</span>`;
  container.appendChild(header);

  card.pyramid.forEach((row) => {
    const line = document.createElement('div');
    line.className = 'pyramid-row';
    const mW = (row.men / maxPct) * 100;
    const wW = (row.women / maxPct) * 100;
    line.innerHTML = `
      <div class="pyr-left">
        <span>${row.men.toFixed(1)}%</span>
        <div class="pyr-bar" style="width:${mW.toFixed(1)}%;background:${pal.primary}"></div>
      </div>
      <div class="pyr-group">${row.group}</div>
      <div class="pyr-right">
        <div class="pyr-bar" style="width:${wW.toFixed(1)}%;background:${pal.secondary}"></div>
        <span>${row.women.toFixed(1)}%</span>
      </div>
    `;
    container.appendChild(line);
  });
}

function renderStackedChart(container, card, pal) {
  const mode = document.documentElement.getAttribute('data-color-mode') || 'normal';
  const cbPalette = ['#0072B2', '#E66101', '#56B4E9', '#CC79A7', '#4D4D4D'];
  const list = document.createElement('div');
  list.className = 'stacked-list';

  card.segments.forEach((seg, idx) => {
    const color = mode === 'colorblind' ? cbPalette[idx % cbPalette.length] : mode === 'grayscale' ? '#333' : seg.color || pal.primary;
    const row = document.createElement('div');
    row.className = 'stacked-row';
    row.innerHTML = `
      <div class="stacked-top">
        <span>${seg.label}</span>
        <span class="stacked-val">${seg.value}%</span>
      </div>
      <div class="stacked-track">
        <div class="stacked-fill" style="width:${Math.min(100, seg.value)}%;background:${color}"></div>
      </div>
    `;
    list.appendChild(row);
  });
  container.appendChild(list);
}

function renderDotRangeChart(container, card, pal) {
  const minAll = 0;
  const maxAll = Math.max(...card.rangeData.map((r) => r.max), 10);
  const scale = (v) => ((v - minAll) / (maxAll - minAll)) * 100;

  const list = document.createElement('div');
  list.className = 'range-list';

  card.rangeData.forEach((r) => {
    const left = scale(r.min);
    const width = Math.max(2, scale(r.max) - left);
    const avgLeft = scale(r.avg);
    const row = document.createElement('div');
    row.className = 'range-row';
    row.innerHTML = `
      <span class="range-label">${r.label}</span>
      <div class="range-track" title="Mín: ${r.min} · Prom: ${r.avg} · Máx: ${r.max}">
        <div class="range-axis-line"></div>
        <div class="range-span" style="left:${left.toFixed(1)}%;width:${width.toFixed(1)}%;background:${pal.primary}"></div>
        <div class="range-dot" style="left:${avgLeft.toFixed(1)}%;background:${pal.secondary}"></div>
      </div>
      <span class="range-nums">${r.min}–${r.max}</span>
    `;
    list.appendChild(row);
  });
  container.appendChild(list);
}
