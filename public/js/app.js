import { applyTranslations, t } from './i18n.js';
import { renderCardChart } from './charts.js';
import { TerritoryMap } from './map.js';
import { DownloadsModal } from './downloads.js';

const AXIS_ICONS = {
  people:
    '<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="9" cy="7" r="3"/><path d="M3 20v-1a5 5 0 0 1 5-5h2a5 5 0 0 1 5 5v1"/><circle cx="17" cy="8" r="2.5"/><path d="M17 14a4 4 0 0 1 4 4v2"/></svg>',
  home:
    '<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 11l9-7 9 7"/><path d="M5 10v10h14V10"/><rect x="9.5" y="14" width="5" height="6"/></svg>',
  leaf:
    '<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 20A7 7 0 0 1 4 13C4 7 11 4 20 4c0 9-3 16-9 16Z"/><path d="M4 20l8-8"/></svg>',
  bike:
    '<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="6" cy="17" r="3.5"/><circle cx="18" cy="17" r="3.5"/><path d="M6 17l4-8h5l3 8M10 9l2 8M9 6h3"/></svg>',
  shield:
    '<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l7 3v6c0 4.5-3 7.8-7 9-4-1.2-7-4.5-7-9V6l7-3Z"/><path d="M9 12l2 2 4-4"/></svg>',
  briefcase:
    '<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 13h18"/></svg>',
  sun:
    '<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v3M12 19v3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M2 12h3M19 12h3M4.9 19.1L7 17M17 7l2.1-2.1"/></svg>',
  lock:
    '<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l7 3v5c0 4.8-3 8.4-7 10-4-1.6-7-5.2-7-10V6l7-3Z"/><path d="M12 8v4"/><circle cx="12" cy="15.5" r="0.8" fill="currentColor"/></svg>',
};

const state = {
  lang: localStorage.getItem('yuc_lang') || 'es',
  route: window.location.pathname === '/mapa' ? 'mapa' : 'temas',
  activeAxisId: 'demografia',
  selectedMunicipality: 'estatal',
  indicators: null,
  catalog: null,
  territoryMap: null,
  downloadsModal: null,
};

function formatMunicipalValue(field, val) {
  if (val === null || val === undefined || val === '') return 'N/D';
  if (typeof val === 'string' && Number.isNaN(Number(val))) return val;
  if (field === 'CREC_10_20' || field.endsWith('_VAR_PCT')) return `${val > 0 ? '+' : ''}${Number(val).toFixed(1)}%`;
  if (field.endsWith('_PCT')) return `${Number(val).toFixed(1)}%`;
  if (field === 'IRS_LUG_EST' || field === 'IRS_LUG_NAC') return `#${Number(val)}`;
  if (field.startsWith('IRS_')) return `${Number(val).toFixed(3)}`;
  if (field === 'GRAPROES' || field.startsWith('INC_DEL_')) return `${Number(val).toFixed(1)}`;
  return Number(val).toLocaleString('es-MX');
}

function hydrateGlossaryText(text) {
  return String(text || '').replace(/\{\{([^}]+)\}\}/g, (_match, rawTerm) => {
    const clean = rawTerm.replace(/\*$/, '').trim();
    return `<button type="button" class="glossary-trigger" data-term="${clean}">${rawTerm}</button>`;
  });
}

function getSelectedMunObj() {
  if (state.selectedMunicipality === 'estatal' || !state.indicators) return null;
  return state.indicators.municipalities.find((m) => m.CVEGEO === state.selectedMunicipality) || null;
}

function populateMunicipalitySelect() {
  const select = document.getElementById('municipality-select');
  const currentVal = state.selectedMunicipality;
  select.innerHTML = `<option value="estatal">${t(state.lang, 'scopeStateOption')}</option>`;

  const sorted = [...(state.indicators?.municipalities || [])].sort((a, b) =>
    a.NOMGEO.localeCompare(b.NOMGEO, 'es')
  );
  sorted.forEach((m) => {
    const opt = document.createElement('option');
    opt.value = m.CVEGEO;
    opt.textContent = `${m.NOMGEO} (${m.REGION || 'Yucatán'})`;
    select.appendChild(opt);
  });
  select.value = currentVal;

  const indicatorEl = document.getElementById('source-mode-indicator');
  indicatorEl.textContent =
    state.indicators?.meta?.sourceMode === 'oficial'
      ? t(state.lang, 'officialNotice')
      : t(state.lang, 'sampleNotice');
}

function renderAxesNav() {
  const nav = document.getElementById('axes-nav');
  nav.innerHTML = '';

  state.indicators.axes.forEach((axis) => {
    const isActive = axis.id === state.activeAxisId;
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = `axis-tab${isActive ? ' is-active' : ''}`;
    btn.style.setProperty('--tab-accent', axis.color);
    btn.setAttribute('aria-pressed', String(isActive));
    btn.innerHTML = `
      <span class="axis-badge" aria-hidden="true">${AXIS_ICONS[axis.icon] || AXIS_ICONS.people}</span>
      <span class="axis-tab-num">${axis.number}</span>
      <span class="axis-tab-title">${axis.title[state.lang] || axis.title.es}</span>
      <span class="axis-tab-count">${axis.cards.length} ${t(state.lang, 'topicsWord')}</span>
    `;
    btn.addEventListener('click', () => {
      state.activeAxisId = axis.id;
      renderAxesNav();
      renderActiveAxis();
    });
    nav.appendChild(btn);
  });
}

function updateHeroKpiStrip() {
  const mun = getSelectedMunObj();
  const pobEl = document.getElementById('hkpi-pob');
  const vivEl = document.getElementById('hkpi-viv');
  const escEl = document.getElementById('hkpi-esc');
  const mayaEl = document.getElementById('hkpi-maya');
  if (!pobEl) return;

  if (mun) {
    pobEl.textContent = Number(mun.POBTOT || 0).toLocaleString('es-MX');
    vivEl.textContent = Number(mun.TVIVPARHAB || 0).toLocaleString('es-MX');
    escEl.textContent = `${Number(mun.GRAPROES || 0).toFixed(1)} años`;
    mayaEl.textContent = `${Number(mun.MAYA_PCT || 0).toFixed(1)}%`;
  } else {
    const meta = state.indicators?.meta || {};
    pobEl.textContent = Number(meta.totalPoblacion || 2320898).toLocaleString('es-MX');
    vivEl.textContent = Number(meta.totalViviendas || 658085).toLocaleString('es-MX');
    escEl.textContent = '9.6 años';
    mayaEl.textContent = '23.7%';
  }
}

function renderActiveAxis() {
  updateHeroKpiStrip();
  const axes = state.indicators.axes;
  const axisIdx = Math.max(
    0,
    axes.findIndex((a) => a.id === state.activeAxisId)
  );
  const axis = axes[axisIdx];
  const nextAxis = axes[(axisIdx + 1) % axes.length];
  const mun = getSelectedMunObj();

  document.documentElement.style.setProperty('--active-axis-color', axis.color);
  document.documentElement.style.setProperty('--active-axis-tint', axis.tint);

  document.getElementById('axis-counter').textContent = `${t(state.lang, 'axisPrefix')} ${axis.number} / ${String(axes.length).padStart(2, '0')}`;
  document.getElementById('axis-heading').textContent = axis.title[state.lang] || axis.title.es;
  document.getElementById('axis-count-pill').textContent = `${axis.cards.length} ${t(state.lang, 'topicsWord')}`;

  const grid = document.getElementById('cards-grid');
  grid.innerHTML = '';

  axis.cards.forEach((card) => {
    const article = document.createElement('article');
    article.className = 'indicator-card';
    article.style.setProperty('--card-accent', axis.color);
    article.style.setProperty('--card-tint', axis.tint);

    const hasMunValue = mun && card.municipalField && mun[card.municipalField] !== undefined && mun[card.municipalField] !== null;
    const displayKpi = hasMunValue ? formatMunicipalValue(card.municipalField, mun[card.municipalField]) : card.kpiValue;
    const displayUnit = hasMunValue ? card.municipalUnit || card.kpiUnit : card.kpiUnit;
    const scopeTag = hasMunValue ? `<span class="card-kpi-scope-tag">${mun.NOMGEO} · CVEGEO ${mun.CVEGEO}</span>` : '';

    article.innerHTML = `
      <div class="card-top-row">
        <div class="card-axis-meta">
          <span class="card-mini-badge" aria-hidden="true">${AXIS_ICONS[axis.icon] || AXIS_ICONS.people}</span>
          <span class="card-axis-kicker">${axis.title[state.lang] || axis.title.es}</span>
        </div>
        <span class="card-delta-pill">${card.badge}</span>
      </div>
      <h3 class="card-title">${card.title}</h3>
      <p class="card-narrative">${hydrateGlossaryText(card.narrative)}</p>
      <div class="card-kpi-block">
        ${scopeTag}
        <div class="card-kpi-value">${displayKpi}</div>
        <div class="card-kpi-unit">${displayUnit}</div>
      </div>
      <div class="card-chart-box"></div>
      <p class="card-footnote">${hydrateGlossaryText(card.note)}</p>
      <p class="card-source">Fuente: ${card.source}</p>
      <div class="card-actions">
        <a href="/api/download/card/${card.id}" class="card-action-link">↓ ${t(state.lang, 'downloadCard')}</a>
        ${
          card.mapLayerId
            ? `<button type="button" class="card-map-link" data-map-layer="${card.mapLayerId}">${t(state.lang, 'viewOnMap')}</button>`
            : ''
        }
      </div>
    `;

    renderCardChart(article.querySelector('.card-chart-box'), card, axis.color, state.lang);

    article.querySelectorAll('.glossary-trigger').forEach((btn) => {
      btn.addEventListener('click', (e) => showGlossary(e.currentTarget, btn.dataset.term));
    });

    article.querySelector('.card-map-link')?.addEventListener('click', () => {
      navigateTo('mapa', { capa: card.mapLayerId });
    });

    grid.appendChild(article);
  });

  // Next axis CTA
  const nextBtn = document.getElementById('next-axis-btn');
  document.getElementById('next-axis-title').textContent = `${nextAxis.number} ${nextAxis.title[state.lang] || nextAxis.title.es}`;
  document.getElementById('next-axis-count').textContent = `${nextAxis.cards.length} ${t(state.lang, 'topicsToExplore')}`;
  nextBtn.onclick = () => {
    state.activeAxisId = nextAxis.id;
    renderAxesNav();
    renderActiveAxis();
    document.getElementById('axes-nav').scrollIntoView({ behavior: 'smooth', block: 'start' });
  };
}

function showGlossary(anchorEl, term) {
  const def = state.indicators?.glossary?.[term];
  if (!def) return;
  const pop = document.getElementById('glossary-popover');
  document.getElementById('glossary-term').textContent = term;
  document.getElementById('glossary-def').textContent = def;
  pop.hidden = false;

  const rect = anchorEl.getBoundingClientRect();
  const left = Math.min(window.innerWidth - 360, Math.max(16, rect.left));
  const top = rect.bottom + 8 + 140 > window.innerHeight ? Math.max(16, rect.top - 130) : rect.bottom + 8;
  pop.style.left = `${left}px`;
  pop.style.top = `${top}px`;
}

function navigateTo(route, params = {}, pushHistory = true) {
  state.route = route === 'mapa' ? 'mapa' : 'temas';
  const viewTemas = document.getElementById('view-temas');
  const viewMapa = document.getElementById('view-mapa');
  const footer = document.querySelector('.site-footer');

  viewTemas.hidden = state.route !== 'temas';
  viewMapa.hidden = state.route !== 'mapa';
  footer.hidden = state.route === 'mapa';

  document.getElementById('nav-temas').classList.toggle('is-active', state.route === 'temas');
  document.getElementById('nav-mapa').classList.toggle('is-active', state.route === 'mapa');

  document.title =
    state.route === 'mapa'
      ? 'El Territorio | Datos Yucatán'
      : 'Las Claves | Datos Yucatán';

  if (pushHistory) {
    const qs = new URLSearchParams(params).toString();
    const url = `/${state.route}${qs ? `?${qs}` : ''}`;
    window.history.pushState({ route: state.route, params }, '', url);
  }

  if (state.route === 'mapa' && state.territoryMap) {
    state.territoryMap.init(params.capa || new URLSearchParams(window.location.search).get('capa'));
  }
}

function setupAccessibility() {
  const toggleBtn = document.getElementById('a11y-toggle');
  const menu = document.getElementById('a11y-menu');

  const savedColor = localStorage.getItem('yuc_color_mode') || 'normal';
  const savedText = localStorage.getItem('yuc_text_size') || 'normal';
  const savedMotion = localStorage.getItem('yuc_reduced_motion') === 'true';

  document.documentElement.setAttribute('data-color-mode', savedColor);
  document.documentElement.setAttribute('data-text-size', savedText);
  document.documentElement.setAttribute('data-reduced-motion', String(savedMotion));

  const radio = menu.querySelector(`input[name="colorMode"][value="${savedColor}"]`);
  if (radio) radio.checked = true;
  document.getElementById('a11y-large-text').checked = savedText === 'large';
  document.getElementById('a11y-reduced-motion').checked = savedMotion;

  toggleBtn.addEventListener('click', (e) => {
    e.stopPropagation();
    const isOpen = !menu.hidden;
    menu.hidden = isOpen;
    toggleBtn.setAttribute('aria-expanded', String(!isOpen));
  });

  document.addEventListener('click', (e) => {
    if (!menu.hidden && !menu.contains(e.target) && e.target !== toggleBtn) {
      menu.hidden = true;
      toggleBtn.setAttribute('aria-expanded', 'false');
    }
    const pop = document.getElementById('glossary-popover');
    if (!pop.hidden && !pop.contains(e.target) && !e.target.classList.contains('glossary-trigger')) {
      pop.hidden = true;
    }
  });

  menu.querySelectorAll('input[name="colorMode"]').forEach((input) => {
    input.addEventListener('change', () => {
      document.documentElement.setAttribute('data-color-mode', input.value);
      localStorage.setItem('yuc_color_mode', input.value);
      if (state.indicators) renderActiveAxis();
      state.territoryMap?.restyle();
    });
  });

  document.getElementById('a11y-large-text').addEventListener('change', (e) => {
    const val = e.target.checked ? 'large' : 'normal';
    document.documentElement.setAttribute('data-text-size', val);
    localStorage.setItem('yuc_text_size', val);
  });

  document.getElementById('a11y-reduced-motion').addEventListener('change', (e) => {
    document.documentElement.setAttribute('data-reduced-motion', String(e.target.checked));
    localStorage.setItem('yuc_reduced_motion', String(e.target.checked));
  });
}

function setupLanguageSwitcher() {
  const buttons = document.querySelectorAll('.lang-btn');
  const setLang = (lang) => {
    state.lang = lang;
    localStorage.setItem('yuc_lang', lang);
    buttons.forEach((b) => b.classList.toggle('is-active', b.dataset.lang === lang));
    applyTranslations(lang);
    if (state.indicators) {
      populateMunicipalitySelect();
      renderAxesNav();
      renderActiveAxis();
    }
  };

  buttons.forEach((btn) => {
    btn.addEventListener('click', () => setLang(btn.dataset.lang));
  });
  setLang(state.lang);
}

async function bootstrap() {
  setupAccessibility();
  setupLanguageSwitcher();

  document.getElementById('glossary-close').addEventListener('click', () => {
    document.getElementById('glossary-popover').hidden = true;
  });

  const [indResp, catResp] = await Promise.all([fetch('/api/indicators'), fetch('/api/catalog')]);
  state.indicators = await indResp.json();
  state.catalog = await catResp.json();

  state.downloadsModal = new DownloadsModal(state.catalog);
  state.territoryMap = new TerritoryMap({
    catalog: state.catalog,
    indicators: state.indicators,
    onSelectMunicipalityForTemas: (cvegeo) => {
      state.selectedMunicipality = cvegeo;
      const sel = document.getElementById('municipality-select');
      sel.value = cvegeo;
      document.getElementById('scope-reset-btn').hidden = false;
      renderActiveAxis();
      navigateTo('temas');
      window.scrollTo({ top: 0, behavior: 'smooth' });
    },
    onOpenDownloads: (tab) => state.downloadsModal.open(tab),
  });

  populateMunicipalitySelect();
  renderAxesNav();
  renderActiveAxis();

  // Scope selector (works across both Las Claves and El Territorio!)
  const select = document.getElementById('municipality-select');
  const resetBtn = document.getElementById('scope-reset-btn');
  select.addEventListener('change', () => {
    state.selectedMunicipality = select.value;
    resetBtn.hidden = select.value === 'estatal';
    renderActiveAxis();
    if (state.route === 'mapa' && state.territoryMap?.initialized) {
      if (select.value === 'estatal') state.territoryMap.renderStateSummary();
      else state.territoryMap.focusMunicipalityByCvegeo(select.value);
    }
  });
  resetBtn.addEventListener('click', () => {
    state.selectedMunicipality = 'estatal';
    select.value = 'estatal';
    resetBtn.hidden = true;
    renderActiveAxis();
    if (state.route === 'mapa' && state.territoryMap?.initialized) {
      state.territoryMap.renderStateSummary();
    }
  });

  // Navigation links
  document.querySelectorAll('[data-route]').forEach((el) => {
    el.addEventListener('click', (e) => {
      e.preventDefault();
      navigateTo(el.dataset.route);
    });
  });

  document.getElementById('brand-home').addEventListener('click', (e) => {
    e.preventDefault();
    navigateTo('temas');
  });

  document.getElementById('open-picker-btn')?.addEventListener('click', () => {
    state.downloadsModal.open('cards');
  });
  document.getElementById('header-open-dl')?.addEventListener('click', () => {
    state.downloadsModal.open('cards');
  });
  document.getElementById('footer-open-dl')?.addEventListener('click', () => {
    state.downloadsModal.open('cards');
  });

  window.addEventListener('popstate', () => {
    const route = window.location.pathname === '/mapa' ? 'mapa' : 'temas';
    const capa = new URLSearchParams(window.location.search).get('capa');
    navigateTo(route, capa ? { capa } : {}, false);
  });

  // Initial route
  const initialCapa = new URLSearchParams(window.location.search).get('capa');
  navigateTo(state.route, initialCapa ? { capa: initialCapa } : {}, false);
}

bootstrap().catch((err) => console.error('Error iniciando Datos Yucatán:', err));
