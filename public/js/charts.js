import { t } from './i18n.js';

function getPaletteForMode(accent) {
  const mode = document.documentElement.getAttribute('data-color-mode') || 'normal';
  if (mode === 'colorblind') {
    return { primary: '#0072B2', secondary: '#E66101', muted: '#9DBAD1', dark: '#2E4C63', soft: '#E6F2FA' };
  }
  if (mode === 'grayscale') {
    return { primary: '#2C2C2C', secondary: '#555555', muted: '#B8B8B8', dark: '#555555', soft: '#ECECEC' };
  }
  return { primary: '#11573B', secondary: '#11573B', muted: '#CFE2D9', dark: '#507266', soft: '#E6F2EC' };
}

function detectUnitSuffix(card) {
  const txt = `${card.kpiValue || ''} ${card.kpiUnit || ''} ${card.municipalUnit || ''} ${card.note || ''}`.toLowerCase();
  if (txt.includes('%') || txt.includes('porcentaje')) return '%';
  if (txt.includes('años') || txt.includes('escolaridad')) return ' años';
  return '';
}

export function renderCardChart(container, card, axisColor, lang) {
  const pal = getPaletteForMode(axisColor);
  container.innerHTML = '';

  if ((card.chartType === 'line-time' || card.chartType === 'bar-time') && card.series?.length) {
    renderTrendLineChart(container, card, pal);
  } else if (card.chartType === 'bar-horizontal' && card.series?.length) {
    renderHorizontalBars(container, card, pal);
  } else if (card.chartType === 'pyramid' && card.pyramid?.length) {
    renderPyramidChart(container, card, pal, lang);
  } else if (card.chartType === 'stacked' && card.segments?.length) {
    renderStackedChart(container, card, pal);
  } else if ((card.chartType === 'dot-range' || card.chartType === 'regional-avg') && card.rangeData?.length) {
    renderRegionalComparisonChart(container, card, pal);
  }
}

/**
 * Gráfica de línea de tendencia / evolución temporal (reemplaza barras temporales)
 */
function renderTrendLineChart(container, card, pal) {
  const data = card.series;
  const vals = data.map((d) => Number(d.value) || 0);
  const rawMax = Math.max(...vals);
  const rawMin = Math.min(...vals);
  const hasNegative = rawMin < 0;
  const isDecimalScale = Math.max(Math.abs(rawMax), Math.abs(rawMin)) < 5;

  let minAxis;
  let maxAxis;
  if (hasNegative || isDecimalScale) {
    const pad = Math.max((rawMax - rawMin) * 0.35, 0.04);
    const step = 0.05;
    minAxis = Math.floor((rawMin - pad) / step) * step;
    maxAxis = Math.ceil((rawMax + pad) / step) * step;
    if (maxAxis < 0 && rawMax > -0.12) maxAxis = 0;
  } else {
    minAxis = rawMin > 0 && rawMin / Math.max(rawMax, 1) > 0.45 ? Math.floor((rawMin * 0.75) / 10) * 10 : 0;
    maxAxis = Math.ceil((rawMax * 1.12) / 10) * 10 || rawMax * 1.15;
  }
  const span = Math.max(maxAxis - minAxis, 0.01);

  let activeIdx = data.length - 1;

  const svgNS = 'http://www.w3.org/2000/svg';
  const width = 460;
  const height = 158;
  const padL = isDecimalScale ? 48 : 44;
  const padR = 32;
  const padT = 26;
  const padB = 28;
  const plotW = width - padL - padR;
  const plotH = height - padT - padB;

  const svg = document.createElementNS(svgNS, 'svg');
  svg.setAttribute('viewBox', `0 0 ${width} ${height}`);
  svg.setAttribute('class', 'chart-trend-svg');
  svg.setAttribute('role', 'img');
  svg.setAttribute('aria-label', card.title);

  // Degradado suave bajo la línea de tendencia
  const gradId = `trend-grad-${card.id || Math.random().toString(36).slice(2, 7)}`;
  const defs = document.createElementNS(svgNS, 'defs');
  const grad = document.createElementNS(svgNS, 'linearGradient');
  grad.setAttribute('id', gradId);
  grad.setAttribute('x1', '0');
  grad.setAttribute('y1', '0');
  grad.setAttribute('x2', '0');
  grad.setAttribute('y2', '1');

  const stop1 = document.createElementNS(svgNS, 'stop');
  stop1.setAttribute('offset', '0%');
  stop1.setAttribute('stop-color', pal.primary);
  stop1.setAttribute('stop-opacity', '0.20');

  const stop2 = document.createElementNS(svgNS, 'stop');
  stop2.setAttribute('offset', '100%');
  stop2.setAttribute('stop-color', pal.primary);
  stop2.setAttribute('stop-opacity', '0.0');

  grad.append(stop1, stop2);
  defs.appendChild(grad);
  svg.appendChild(defs);

  // 3 líneas horizontales de referencia (mín, medio, máx)
  const ticks = [minAxis, minAxis + span / 2, maxAxis];
  ticks.forEach((tv) => {
    const y = padT + plotH - ((tv - minAxis) / span) * plotH;
    const gridLine = document.createElementNS(svgNS, 'line');
    gridLine.setAttribute('x1', String(padL));
    gridLine.setAttribute('x2', String(width - padR));
    gridLine.setAttribute('y1', y.toFixed(1));
    gridLine.setAttribute('y2', y.toFixed(1));
    gridLine.setAttribute('stroke', '#DCE4E0');
    gridLine.setAttribute('stroke-dasharray', tv === minAxis ? '' : '3 3');
    gridLine.setAttribute('stroke-width', '1');
    svg.appendChild(gridLine);

    const tickLabel = document.createElementNS(svgNS, 'text');
    tickLabel.setAttribute('x', String(padL - 7));
    tickLabel.setAttribute('y', (y + 3.5).toFixed(1));
    tickLabel.setAttribute('text-anchor', 'end');
    tickLabel.setAttribute('font-family', 'JetBrains Mono, monospace');
    tickLabel.setAttribute('font-size', '9.5');
    tickLabel.setAttribute('fill', '#7B8A85');
    tickLabel.textContent = isDecimalScale ? tv.toFixed(2) : Number.isInteger(tv) ? String(tv) : tv.toFixed(0);
    svg.appendChild(tickLabel);
  });

  // Coordenadas de los nodos (con margen interno para que las etiquetas no toquen el eje Y)
  const insetL = 26;
  const insetR = 16;
  const innerW = Math.max(plotW - insetL - insetR, 40);
  const points = data.map((d, idx) => {
    const ratioX = data.length === 1 ? 0.5 : idx / (data.length - 1);
    const x = padL + insetL + ratioX * innerW;
    const y = padT + plotH - (((Number(d.value) || 0) - minAxis) / span) * plotH;
    return { x, y, d };
  });

  // Área bajo la curva
  const baselineY = padT + plotH;
  const areaD = [
    `M ${points[0].x.toFixed(1)} ${baselineY}`,
    ...points.map((p) => `L ${p.x.toFixed(1)} ${p.y.toFixed(1)}`),
    `L ${points[points.length - 1].x.toFixed(1)} ${baselineY}`,
    'Z',
  ].join(' ');
  const areaPath = document.createElementNS(svgNS, 'path');
  areaPath.setAttribute('d', areaD);
  areaPath.setAttribute('fill', `url(#${gradId})`);
  svg.appendChild(areaPath);

  // Línea de tendencia principal
  const lineD = points
    .map((p, i) => `${i === 0 ? 'M' : 'L'} ${p.x.toFixed(1)} ${p.y.toFixed(1)}`)
    .join(' ');
  const linePath = document.createElementNS(svgNS, 'path');
  linePath.setAttribute('d', lineD);
  linePath.setAttribute('fill', 'none');
  linePath.setAttribute('stroke', pal.primary);
  linePath.setAttribute('stroke-width', '2.8');
  linePath.setAttribute('stroke-linecap', 'round');
  linePath.setAttribute('stroke-linejoin', 'round');
  svg.appendChild(linePath);

  // Nodos, etiquetas directas y etiquetas del eje X
  const halos = [];
  const dots = [];
  const valLabels = [];
  const xLabels = [];

  points.forEach((p, idx) => {
    const halo = document.createElementNS(svgNS, 'circle');
    halo.setAttribute('cx', p.x.toFixed(1));
    halo.setAttribute('cy', p.y.toFixed(1));
    halo.setAttribute('r', '11');
    halo.setAttribute('fill', pal.primary);
    halo.setAttribute('fill-opacity', '0');
    svg.appendChild(halo);

    const dot = document.createElementNS(svgNS, 'circle');
    dot.setAttribute('cx', p.x.toFixed(1));
    dot.setAttribute('cy', p.y.toFixed(1));
    dot.setAttribute('r', '5');
    dot.setAttribute('stroke', '#ffffff');
    dot.setAttribute('stroke-width', '2.2');
    dot.setAttribute('class', 'chart-trend-dot');
    dot.setAttribute('tabindex', '0');
    dot.setAttribute('aria-label', `${p.d.label}: ${p.d.display}`);
    svg.appendChild(dot);

    // Valor directo sobre cada punto (siempre legible de un vistazo)
    const shortVal = String(p.d.display || p.d.value).split(' ')[0];
    const vText = document.createElementNS(svgNS, 'text');
    vText.setAttribute('x', p.x.toFixed(1));
    vText.setAttribute('y', (p.y - 11).toFixed(1));
    vText.setAttribute('text-anchor', 'middle');
    vText.setAttribute('font-family', 'JetBrains Mono, monospace');
    vText.setAttribute('font-size', '10.5');
    vText.textContent = shortVal;
    svg.appendChild(vText);

    // Etiqueta del año / periodo en eje X
    const xText = document.createElementNS(svgNS, 'text');
    xText.setAttribute('x', p.x.toFixed(1));
    xText.setAttribute('y', String(height - 7));
    xText.setAttribute('text-anchor', 'middle');
    xText.setAttribute('font-family', 'JetBrains Mono, monospace');
    xText.setAttribute('font-size', '11');
    xText.textContent = p.d.label;
    svg.appendChild(xText);

    // Zona interactiva amplia invisible para hover/click cómodo
    const hit = document.createElementNS(svgNS, 'circle');
    hit.setAttribute('cx', p.x.toFixed(1));
    hit.setAttribute('cy', p.y.toFixed(1));
    hit.setAttribute('r', '18');
    hit.setAttribute('fill', 'transparent');
    hit.style.cursor = 'pointer';

    const select = () => {
      activeIdx = idx;
      updateActive();
    };
    hit.addEventListener('mouseenter', select);
    hit.addEventListener('click', select);
    dot.addEventListener('focus', select);
    svg.appendChild(hit);

    halos.push(halo);
    dots.push(dot);
    valLabels.push(vText);
    xLabels.push(xText);
  });

  // Pie interactivo con lectura del periodo y variación vs. periodo anterior
  const footer = document.createElement('div');
  footer.className = 'chart-stepper-row';

  const readout = document.createElement('div');
  readout.className = 'chart-readout';

  const btnGroup = document.createElement('div');
  btnGroup.className = 'stepper-btns';

  const prevBtn = document.createElement('button');
  prevBtn.type = 'button';
  prevBtn.className = 'stepper-btn';
  prevBtn.setAttribute('aria-label', 'Periodo anterior');
  prevBtn.textContent = '‹';

  const nextBtn = document.createElement('button');
  nextBtn.type = 'button';
  nextBtn.className = 'stepper-btn';
  nextBtn.setAttribute('aria-label', 'Periodo siguiente');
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
    dots.forEach((dot, i) => {
      const isCur = i === activeIdx;
      dot.setAttribute('fill', isCur ? pal.primary : '#ffffff');
      dot.setAttribute('stroke', isCur ? '#ffffff' : pal.primary);
      dot.setAttribute('r', isCur ? '6.5' : '4.8');
      halos[i].setAttribute('fill-opacity', isCur ? '0.16' : '0');
    });
    valLabels.forEach((lbl, i) => {
      lbl.setAttribute('fill', i === activeIdx ? '#1A2421' : '#657570');
      lbl.setAttribute('font-weight', i === activeIdx ? '700' : '500');
    });
    xLabels.forEach((lbl, i) => {
      lbl.setAttribute('fill', i === activeIdx ? '#11573B' : '#7B8A85');
      lbl.setAttribute('font-weight', i === activeIdx ? '700' : '500');
    });

    const cur = data[activeIdx];
    let deltaHtml = '';
    if (card.deltaMode === 'sub') {
      if (cur.sub) {
        deltaHtml = ` <span class="trend-delta-pill">${cur.sub}</span>`;
      }
    } else if (activeIdx > 0) {
      const prev = data[activeIdx - 1];
      const prevVal = Number(prev.value);
      const curVal = Number(cur.value);
      if (prevVal > 0) {
        const pctDiff = ((curVal - prevVal) / prevVal) * 100;
        const sign = pctDiff > 0 ? '+' : '';
        deltaHtml = ` <span class="trend-delta-pill">${sign}${pctDiff.toFixed(1)}% vs ${prev.label}</span>`;
      } else if (cur.sub) {
        deltaHtml = ` <span class="trend-delta-pill">${cur.sub}</span>`;
      }
    }
    readout.innerHTML = `<strong>${cur.label}:</strong> ${cur.display}${deltaHtml}`;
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

    const barColor = row.highlight ? pal.primary : pal.dark;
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
        <div class="pyr-bar" style="width:${wW.toFixed(1)}%;background:${pal.dark}"></div>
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

/**
 * Gráfica regional clara: barras ordenadas por promedio regional + rango mínimo y máximo explícito
 * (reemplaza la anterior gráfica de punto-rango que resultaba confusa)
 */
function renderRegionalComparisonChart(container, card, pal) {
  const rows = [...card.rangeData].sort((a, b) => Number(b.avg) - Number(a.avg));
  const maxAvg = Math.max(...rows.map((r) => Number(r.avg) || 0), 1);
  const unit = detectUnitSuffix(card);

  const head = document.createElement('div');
  head.className = 'regional-chart-head';
  head.innerHTML = `
    <span class="regional-legend-item"><span class="regional-swatch" style="background:${pal.primary}"></span>Promedio municipal por región</span>
    <span class="regional-legend-note">Debajo: mín. y máx. municipal</span>
  `;
  container.appendChild(head);

  const list = document.createElement('div');
  list.className = 'hbar-list';

  rows.forEach((r, idx) => {
    const pctW = Math.max(4, (Number(r.avg) / maxAvg) * 100);
    const item = document.createElement('div');
    item.className = 'hbar-item';
    const barColor = idx === 0 ? pal.primary : pal.dark;
    const avgTxt = `${r.avg}${unit}`;
    const rangeTxt = `Mín. ${r.min}${unit} · Máx. ${r.max}${unit}`;

    item.innerHTML = `
      <span class="hbar-label">${r.label}</span>
      <div class="hbar-track-col">
        <div class="hbar-track">
          <div class="hbar-fill" style="width:${pctW.toFixed(1)}%;background:${barColor}"></div>
        </div>
        <span class="hbar-sub">${rangeTxt}</span>
      </div>
      <span class="hbar-val">${avgTxt}</span>
    `;
    list.appendChild(item);
  });

  container.appendChild(list);
}
