const THEMATIC_LAYERS = [
  { id: 'pob_total', shortLabel: 'Población', field: 'POBTOT', label: 'Población total (2020)', unit: 'hab.', dot: '#11573B', breaks: [4000, 10000, 25000, 60000], palette: ['#E7F4EE', '#A9D9C4', '#58B48F', '#1B815B', '#0E4C34'], format: (v) => Number(v || 0).toLocaleString('es-MX') },
  { id: 'rezago_alto', shortLabel: 'Rezago Social', field: 'REZAGO_ALTO_PCT', label: 'AGEB en Rezago Alto/Muy alto (%)', unit: '%', dot: '#DC4C3E', breaks: [20, 45, 70, 90], palette: ['#E8F4EE', '#AAD6C2', '#F2C15A', '#E06D44', '#A62B28'], format: (v) => `${Number(v || 0).toFixed(1)}%` },
  { id: 'maya', shortLabel: 'Lengua maya', field: 'MAYA_PCT', label: 'Hablantes de lengua maya (%)', unit: '%', dot: '#8B3A62', breaks: [15, 30, 50, 70], palette: ['#F6EAF0', '#E2B7CB', '#C67B9F', '#943764', '#5F1A3B'], format: (v) => `${Number(v || 0).toFixed(1)}%` },
  { id: 'escolaridad', shortLabel: 'Escolaridad', field: 'GRAPROES', label: 'Grado promedio de escolaridad', unit: 'años', dot: '#1E64B4', breaks: [7.2, 7.9, 8.6, 9.6], palette: ['#EAF1F9', '#B9D0EC', '#7CA6DB', '#2B68B4', '#163B6E'], format: (v) => `${Number(v || 0).toFixed(1)} años` },
  { id: 'internet', shortLabel: 'Internet', field: 'INTERNET_PCT', label: 'Viviendas con internet (%)', unit: '%', dot: '#0F8B8D', breaks: [15, 25, 38, 52], palette: ['#E4F4F4', '#A6DADA', '#5BB8B9', '#198689', '#0B4E50'], format: (v) => `${Number(v || 0).toFixed(1)}%` },
  { id: 'viviendas', shortLabel: 'Viviendas', field: 'TVIVPARHAB', label: 'Viviendas habitadas', unit: 'viv.', dot: '#E07A2F', breaks: [1000, 2500, 6000, 18000], palette: ['#FDF3E8', '#F5D3AD', '#E9A761', '#CE6B24', '#863D0D'], format: (v) => Number(v || 0).toLocaleString('es-MX') },
  { id: 'auto', shortLabel: 'Automóvil', field: 'AUTO_PCT', label: 'Viviendas con automóvil (%)', unit: '%', dot: '#3973AC', breaks: [12, 20, 30, 45], palette: ['#E8F1F8', '#B3D1EB', '#6EA6DA', '#2570B2', '#10406C'], format: (v) => `${Number(v || 0).toFixed(1)}%` },
  { id: 'agua', shortLabel: 'Agua entubada', field: 'AGUA_PCT', label: 'Viviendas con agua entubada (%)', unit: '%', dot: '#2A9D8F', breaks: [90, 94, 96.5, 98], palette: ['#E6F4F3', '#AEDBD7', '#66B9B2', '#268C84', '#11544F'], format: (v) => `${Number(v || 0).toFixed(1)}%` },
  { id: 'salud', shortLabel: 'Salud', field: 'SALUD_PCT', label: 'Afiliación a servicios de salud (%)', unit: '%', dot: '#5B5EA6', breaks: [70, 76, 82, 88], palette: ['#EEEFF8', '#C5C8E8', '#9095D1', '#5359A6', '#2E326E'], format: (v) => `${Number(v || 0).toFixed(1)}%` },
  { id: 'pea', shortLabel: 'Empleo PEA', field: 'PEA_PCT', label: 'Participación económica PEA (%)', unit: '%', dot: '#D49A2A', breaks: [54, 60, 65, 70], palette: ['#FBF4E4', '#F1D79F', '#E2B04F', '#BC7B14', '#784A06'], format: (v) => `${Number(v || 0).toFixed(1)}%` },
  { id: 'migracion', shortLabel: 'Migración', field: 'PNACOE_PCT', label: 'Nacidos en otra entidad (%)', unit: '%', dot: '#C85A32', breaks: [2, 5, 10, 18], palette: ['#F9EFE9', '#EBC4AE', '#DB8E66', '#B85629', '#732F0E'], format: (v) => `${Number(v || 0).toFixed(1)}%` },
  { id: 'densidad', shortLabel: 'Densidad', field: 'DENSIDAD', label: 'Densidad poblacional (hab/km²)', unit: 'hab/km²', dot: '#2E7D32', breaks: [15, 35, 75, 200], palette: ['#E8F5E9', '#B1DFB4', '#6EC074', '#2E8B35', '#15541A'], format: (v) => `${Number(v || 0).toLocaleString('es-MX')} hab/km²` },
  { id: 'incidencia_delictiva', shortLabel: 'Incidencia del.', field: 'INC_DEL_2025', label: 'Incidencia delictiva 2025 (tasa / 100k)', unit: '/ 100k', dot: '#A62B28', breaks: [40, 75, 125, 200], palette: ['#FDECEC', '#F8BFBF', '#EB7A7A', '#C83737', '#7F1D1D'], format: (v) => `${Number(v || 0).toFixed(1)} / 100k` },
  { id: 'atus_2025', shortLabel: 'Accidentes ATUS', field: 'ATUS_2025', label: 'Accidentes de tránsito ATUS (2025)', unit: 'acc.', dot: '#D97706', breaks: [0, 25, 100, 300], palette: ['#F2F4F3', '#FDE68A', '#F59E0B', '#D97706', '#92400E'], format: (v) => `${Number(v || 0).toLocaleString('es-MX')} acc.` },
];

const REZAGO_COLORS = {
  'Muy alto': '#A62B28',
  Alto: '#E06D44',
  Medio: '#E5A93B',
  Bajo: '#45A188',
  'Muy bajo': '#11573B',
  'Sin dato': '#9BA8A3',
};

const COLORBLIND_SCALE = ['#EFF3FF', '#BDD7E7', '#6BAED6', '#E66101', '#993404'];
const GRAYSCALE_SCALE = ['#ECECEC', '#C4C4C4', '#969696', '#636363', '#2B2B2B'];

const BASEMAPS = {
  osm: {
    url: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors',
  },
  light: {
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}',
    attribution: 'Tiles &copy; Esri &mdash; Esri, DeLorme, NAVTEQ',
  },
  satellite: {
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
    attribution: 'Tiles &copy; Esri',
  },
  none: null,
};

export class TerritoryMap {
  constructor({ catalog, indicators, onSelectMunicipalityForTemas, onOpenDownloads }) {
    this.catalog = catalog;
    this.indicators = indicators;
    this.onSelectMunicipalityForTemas = onSelectMunicipalityForTemas;
    this.onOpenDownloads = onOpenDownloads;

    this.map = null;
    this.tileLayer = null;
    this.munGeo = null;
    this.munLayer = null;
    this.overlayLayers = new Map();
    this.activeThematicId = 'pob_total';
    this.activeBasemap = 'osm';
    this.opacity = 0.72;
    this.selectedCvegeo = null;
    this.selectedProps = null;
    this.compareList = [];
    this.sortCol = 'POBTOT';
    this.sortDesc = true;
    this.initialized = false;
  }

  async init(initialLayerId) {
    if (initialLayerId && THEMATIC_LAYERS.some((l) => l.id === initialLayerId)) {
      this.activeThematicId = initialLayerId;
    }

    if (this.initialized) {
      this.refreshThematicSelection();
      setTimeout(() => this.map?.invalidateSize(), 60);
      return;
    }

    this.initialized = true;
    this.map = L.map('leaflet-map', {
      center: [20.72, -88.75],
      zoom: 8,
      minZoom: 6,
      maxZoom: 18,
      zoomControl: true,
    });

    this.setBasemap(this.activeBasemap);

    this.renderThematicControls();
    this.renderOverlayControls();
    this.bindUIEvents();
    this.renderStateSummary();

    const resp = await fetch('/api/layers/municipios');
    this.munGeo = await resp.json();
    this.drawMunicipalLayer();
    this.renderLegend();
    this.renderTable();

    // Precargar 2 municipios representativos en Comparar para demostrar el comparador al instante
    const merida = this.findMunProps('31050');
    const valladolid = this.findMunProps('31102');
    if (merida) this.compareList.push(merida);
    if (valladolid) this.compareList.push(valladolid);
    this.renderCompareList();

    // Activar contorno de 7 regiones por defecto
    const regMeta = (this.catalog?.layers || []).find((l) => l.id === 'regiones_yucatan');
    if (regMeta) {
      const cb = document.querySelector('input[data-overlay-id="regiones_yucatan"]');
      if (cb) {
        cb.checked = true;
        this.toggleOverlay('regiones_yucatan', true);
      }
    }

    setTimeout(() => this.map.invalidateSize(), 120);
  }

  findMunProps(cvegeo) {
    return this.munGeo?.features?.find((f) => f.properties?.CVEGEO === cvegeo)?.properties || null;
  }

  getActiveThematic() {
    return THEMATIC_LAYERS.find((l) => l.id === this.activeThematicId) || THEMATIC_LAYERS[0];
  }

  getScaleColors(thematic) {
    const mode = document.documentElement.getAttribute('data-color-mode') || 'normal';
    if (mode === 'colorblind') return COLORBLIND_SCALE;
    if (mode === 'grayscale') return GRAYSCALE_SCALE;
    return thematic.palette;
  }

  getColorForValue(val, thematic) {
    const colors = this.getScaleColors(thematic);
    if (val === null || val === undefined || Number.isNaN(Number(val))) return '#DCE4E0';
    const num = Number(val);
    const b = thematic.breaks;
    if (num <= b[0]) return colors[0];
    if (num <= b[1]) return colors[1];
    if (num <= b[2]) return colors[2];
    if (num <= b[3]) return colors[3];
    return colors[4];
  }

  drawMunicipalLayer() {
    if (!this.munGeo || !this.map) return;
    if (this.munLayer) this.map.removeLayer(this.munLayer);

    const thematic = this.getActiveThematic();

    this.munLayer = L.geoJSON(this.munGeo, {
      style: (feature) => {
        const isSelected = feature.properties?.CVEGEO === this.selectedCvegeo;
        const val = feature.properties?.[thematic.field];
        return {
          fillColor: this.getColorForValue(val, thematic),
          weight: isSelected ? 2.6 : 0.85,
          opacity: 1,
          color: isSelected ? '#11573B' : 'rgba(26,36,33,0.38)',
          fillOpacity: this.opacity,
        };
      },
      onEachFeature: (feature, layer) => {
        const p = feature.properties || {};
        const val = thematic.format(p[thematic.field]);
        layer.bindTooltip(
          `<strong>${p.NOMGEO || p.CVEGEO}</strong> · ${val}<br/><span style="opacity:.78;font-size:11px">Haz clic para ver detalles</span>`,
          { sticky: true, direction: 'top', className: 'yuc-dark-tooltip' }
        );
        layer.on({
          mouseover: (e) => {
            e.target.setStyle({ weight: 2.2, color: '#11573B' });
            if (e.target.bringToFront) e.target.bringToFront();
          },
          mouseout: (e) => {
            this.munLayer.resetStyle(e.target);
          },
          click: () => {
            this.inspectMunicipality(p, layer.getBounds());
          },
        });
      },
    }).addTo(this.map);

    for (const overlay of this.overlayLayers.values()) {
      if (this.map.hasLayer(overlay) && overlay.bringToFront) {
        overlay.bringToFront();
      }
    }

    if (!this.selectedCvegeo && this.munLayer.getBounds().isValid()) {
      this.map.fitBounds(this.munLayer.getBounds(), { paddingTopLeft: [30, 50], paddingBottomRight: [370, 30] });
    }
  }

  restyle() {
    if (!this.initialized) return;
    this.drawMunicipalLayer();
    this.renderLegend();
  }

  setThematicLayer(layerId) {
    if (!THEMATIC_LAYERS.some((l) => l.id === layerId)) return;
    this.activeThematicId = layerId;
    this.refreshThematicSelection();
  }

  refreshThematicSelection() {
    document.querySelectorAll('input[name="thematicLayer"]').forEach((input) => {
      const active = input.value === this.activeThematicId;
      input.checked = active;
      const opt = input.closest('.dot-option');
      if (opt) {
        opt.classList.toggle('is-active', active);
        const box = opt.querySelector('.dot-check-box');
        if (box) box.textContent = active ? '✓' : '';
      }
    });
    if (this.munGeo) {
      this.drawMunicipalLayer();
      this.renderLegend();
    }
  }

  renderThematicControls() {
    const list = document.getElementById('thematic-layer-list');
    list.innerHTML = '';

    THEMATIC_LAYERS.forEach((layer) => {
      const isActive = layer.id === this.activeThematicId;
      const label = document.createElement('label');
      label.className = `dot-option${isActive ? ' is-active' : ''}`;
      label.innerHTML = `
        <input type="radio" name="thematicLayer" value="${layer.id}" ${isActive ? 'checked' : ''} />
        <span class="dot-check-box">${isActive ? '✓' : ''}</span>
        <span class="dot-swatch" style="background:${layer.dot}"></span>
        <span>${layer.shortLabel}</span>
      `;
      label.querySelector('input').addEventListener('change', () => {
        this.activeThematicId = layer.id;
        this.refreshThematicSelection();
      });
      list.appendChild(label);
    });
  }

  renderOverlayControls() {
    const list = document.getElementById('overlay-layer-list');
    list.innerHTML = '';
    const extraLayers = (this.catalog?.layers || []).filter((l) => l.id !== 'municipios');

    extraLayers.forEach((layer) => {
      const label = document.createElement('label');
      label.className = 'overlay-item';
      label.innerHTML = `
        <input type="checkbox" data-overlay-id="${layer.id}" />
        <span>${layer.name} <small class="mono-small">(${layer.features.toLocaleString('es-MX')})</small></span>
      `;
      label.querySelector('input').addEventListener('change', (e) => {
        this.toggleOverlay(layer.id, e.target.checked);
      });
      list.appendChild(label);
    });
  }

  async toggleOverlay(layerId, visible) {
    if (!this.map) return;
    if (!visible) {
      const existing = this.overlayLayers.get(layerId);
      if (existing) this.map.removeLayer(existing);
      this.renderLegend();
      return;
    }

    if (this.overlayLayers.has(layerId)) {
      const existing = this.overlayLayers.get(layerId);
      existing.addTo(this.map);
      if (existing.bringToFront) existing.bringToFront();
      this.renderLegend();
      return;
    }

    const resp = await fetch(`/api/layers/${layerId}`);
    if (!resp.ok) return;
    const geo = await resp.json();

    let layer;
    if (layerId === 'agebs_rezago_social') {
      layer = L.geoJSON(geo, {
        style: (feature) => {
          const rez = feature.properties?.REZAGO || 'Sin dato';
          return {
            fillColor: REZAGO_COLORS[rez] || '#9BA8A3',
            color: 'rgba(26,36,33,0.45)',
            weight: 0.6,
            fillOpacity: 0.85,
          };
        },
        onEachFeature: (feature, lyr) => {
          const p = feature.properties || {};
          lyr.bindTooltip(
            `<strong>AGEB ${p.CVE_AGEB || p.CVEGEO} · ${p.MUNICIPIO || ''}</strong><br/>` +
              `Rezago Social: <b>${p.REZAGO}</b> · Pob: ${Number(p.POBTOT || 0).toLocaleString('es-MX')}`,
            { sticky: true, direction: 'top', className: 'yuc-dark-tooltip' }
          );
        },
      }).addTo(this.map);
    } else if (layerId === 'zmm_2026') {
      layer = L.geoJSON(geo, {
        interactive: false,
        style: () => ({
          color: '#E07A2F',
          weight: 2.5,
          fillColor: '#F2A83B',
          fillOpacity: 0.1,
        }),
      }).addTo(this.map);
    } else if (layerId === 'regiones_yucatan') {
      layer = L.geoJSON(geo, {
        interactive: false,
        style: () => ({
          color: '#11573B',
          weight: 2.0,
          dashArray: '5 4',
          fill: false,
        }),
      }).addTo(this.map);
    } else {
      layer = L.geoJSON(geo, {
        style: () => ({ color: '#11573B', weight: 1.8, fillOpacity: 0.12 }),
      }).addTo(this.map);
    }

    this.overlayLayers.set(layerId, layer);
    this.renderLegend();
  }

  setBasemap(key) {
    this.activeBasemap = key;
    if (this.tileLayer) {
      this.map.removeLayer(this.tileLayer);
      this.tileLayer = null;
    }
    const cfg = BASEMAPS[key];
    const stage = document.getElementById('leaflet-map');
    if (cfg) {
      this.tileLayer = L.tileLayer(cfg.url, { attribution: cfg.attribution, maxZoom: 18 }).addTo(this.map);
      this.tileLayer.bringToBack();
      stage.style.background = key === 'dark' ? '#18201e' : '#e9eeec';
    } else {
      stage.style.background = '#e9eeec';
    }
    document.querySelectorAll('.basemap-btn').forEach((b) => {
      b.classList.toggle('is-active', b.dataset.basemap === key);
    });
  }

  renderLegend() {
    const legend = document.getElementById('map-legend');
    const agebActive = this.overlayLayers.has('agebs_rezago_social') && this.map.hasLayer(this.overlayLayers.get('agebs_rezago_social'));

    if (agebActive) {
      const items = ['Muy alto', 'Alto', 'Medio', 'Bajo', 'Muy bajo'];
      legend.innerHTML = `
        <p class="legend-title">AGEB · Rezago Social (CONEVAL)</p>
        <div class="legend-scale">
          ${items.map((k) => `<div class="legend-item"><span class="legend-box" style="background:${REZAGO_COLORS[k]}"></span><span>${k}</span></div>`).join('')}
        </div>
      `;
      return;
    }

    const thematic = this.getActiveThematic();
    const colors = this.getScaleColors(thematic);
    const b = thematic.breaks;
    const fmt = (n) => (Number.isInteger(n) ? n.toLocaleString('es-MX') : n);
    const ranges = [
      b[0] === 0 ? `0 ${thematic.unit}` : `≤ ${fmt(b[0])} ${thematic.unit}`,
      `${b[0] === 0 ? 1 : fmt(b[0])} – ${fmt(b[1])} ${thematic.unit}`,
      `${fmt(b[1])} – ${fmt(b[2])} ${thematic.unit}`,
      `${fmt(b[2])} – ${fmt(b[3])} ${thematic.unit}`,
      `> ${fmt(b[3])} ${thematic.unit}`,
    ];

    legend.innerHTML = `
      <p class="legend-title">${thematic.label}</p>
      <div class="legend-scale">
        ${colors.map((c, i) => `<div class="legend-item"><span class="legend-box" style="background:${c}"></span><span>${ranges[i]}</span></div>`).join('')}
      </div>
    `;
  }

  renderStateSummary() {
    const meta = this.indicators?.meta || {};
    document.getElementById('insp-card-heading').textContent = 'Ficha Territorial';
    document.getElementById('insp-name').textContent = 'Estado de Yucatán';
    document.getElementById('insp-badge').textContent = '106 mun.';
    document.getElementById('insp-region').textContent = '7 regiones · 2,434 localidades · 1,532 AGEB';
    document.getElementById('insp-actions').hidden = true;

    const stats = [
      { label: 'Población 2020', val: Number(meta.totalPoblacion || 2320898).toLocaleString('es-MX') },
      { label: 'Viviendas hab.', val: Number(meta.totalViviendas || 658085).toLocaleString('es-MX') },
      { label: 'Incidencia 2025', val: `${Number(meta.incidenciaEstatal2025 || 212.8).toFixed(1)} / 100k` },
      { label: 'Accidentes ATUS 25', val: Number(meta.atusEstatal2025 || 9360).toLocaleString('es-MX') },
    ];
    document.getElementById('insp-metrics').innerHTML = stats
      .map((s) => `<div class="insp-stat"><span class="insp-stat-label">${s.label}</span><span class="insp-stat-val">${s.val}</span></div>`)
      .join('');
  }

  inspectMunicipality(props, bounds) {
    this.selectedCvegeo = props.CVEGEO;
    this.selectedProps = props;
    this.drawMunicipalLayer();
    if (bounds && bounds.isValid()) {
      this.map.fitBounds(bounds, { paddingTopLeft: [40, 60], paddingBottomRight: [380, 40], maxZoom: 12 });
    }

    document.getElementById('insp-card-heading').textContent = 'Ficha Municipal';
    document.getElementById('insp-name').textContent = props.NOMGEO || 'Municipio';
    document.getElementById('insp-badge').textContent = props.EN_ZMM ? `CVE ${props.CVEGEO} · ZMM` : `CVE ${props.CVEGEO}`;
    document.getElementById('insp-region').textContent = `Región ${props.REGION || 'Yucatán'} · ${props.AREA_KM2 || 0} km² · ${props.AGEBS_TOT || 0} AGEB`;
    document.getElementById('insp-actions').hidden = false;

    const stats = [
      { label: 'Población 2020', val: Number(props.POBTOT || 0).toLocaleString('es-MX') },
      { label: 'Lengua maya', val: `${Number(props.MAYA_PCT || 0).toFixed(1)}%` },
      { label: 'Escolaridad', val: `${Number(props.GRAPROES || 0).toFixed(1)} años` },
      { label: 'Internet hogar', val: `${Number(props.INTERNET_PCT || 0).toFixed(1)}%` },
      { label: 'Incidencia 2025', val: `${Number(props.INC_DEL_2025 || 0).toFixed(1)} / 100k` },
      { label: 'Accidentes ATUS 25', val: Number(props.ATUS_2025 || 0).toLocaleString('es-MX') },
    ];

    document.getElementById('insp-metrics').innerHTML = stats
      .map((s) => `<div class="insp-stat"><span class="insp-stat-label">${s.label}</span><span class="insp-stat-val">${s.val}</span></div>`)
      .join('');

    // Asegurar que la tarjeta de ficha esté expandida
    const inspCard = document.getElementById('insp-card-body')?.closest('.dock-card');
    if (inspCard) {
      inspCard.classList.remove('is-minimized');
      const btn = inspCard.querySelector('.dock-collapse-btn');
      if (btn) btn.textContent = '−';
    }
  }

  addToCompare(props) {
    if (!props) return;
    if (this.compareList.some((m) => m.CVEGEO === props.CVEGEO)) return;
    if (this.compareList.length >= 4) this.compareList.shift();
    this.compareList.push(props);
    this.renderCompareList();
  }

  removeFromCompare(cvegeo) {
    this.compareList = this.compareList.filter((m) => m.CVEGEO !== cvegeo);
    this.renderCompareList();
  }

  renderCompareList() {
    const container = document.getElementById('compare-list');
    const btn = document.getElementById('open-compare-modal-btn');
    if (!container || !btn) return;

    if (this.compareList.length === 0) {
      container.innerHTML = '<p class="compare-empty">Haz clic en un municipio y pulsa «+ Comparar» para analizar hasta 4 municipios lado a lado.</p>';
      btn.disabled = true;
      return;
    }

    container.innerHTML = this.compareList
      .map(
        (m) => `
      <div class="compare-row">
        <div>
          <span class="compare-row-name">${m.NOMGEO}</span>
          <span class="compare-row-meta">Población ${Number(m.POBTOT || 0).toLocaleString('es-MX')} · ${m.REGION}</span>
        </div>
        <button type="button" class="compare-remove-btn" data-remove-cve="${m.CVEGEO}">Quitar</button>
      </div>`
      )
      .join('');

    container.querySelectorAll('[data-remove-cve]').forEach((el) => {
      el.addEventListener('click', () => this.removeFromCompare(el.dataset.removeCve));
    });

    btn.disabled = this.compareList.length < 2;
  }

  openCompareModal() {
    if (this.compareList.length < 2) return;
    const modal = document.getElementById('compare-modal');
    const body = document.getElementById('compare-modal-body');

    const rows = [
      { label: 'Región', fn: (m) => m.REGION },
      { label: 'Superficie (km²)', fn: (m) => `${Number(m.AREA_KM2 || 0).toLocaleString('es-MX')} km²`, num: true },
      { label: 'Población total 2020', fn: (m) => Number(m.POBTOT || 0).toLocaleString('es-MX'), num: true },
      { label: 'Densidad (hab/km²)', fn: (m) => Number(m.DENSIDAD || 0).toLocaleString('es-MX'), num: true },
      { label: 'Viviendas habitadas', fn: (m) => Number(m.TVIVPARHAB || 0).toLocaleString('es-MX'), num: true },
      { label: 'Grado de escolaridad', fn: (m) => `${Number(m.GRAPROES || 0).toFixed(1)} años`, num: true },
      { label: 'Hablantes de lengua maya', fn: (m) => `${Number(m.MAYA_PCT || 0).toFixed(1)}%`, num: true },
      { label: 'Viviendas con internet', fn: (m) => `${Number(m.INTERNET_PCT || 0).toFixed(1)}%`, num: true },
      { label: 'Agua entubada', fn: (m) => `${Number(m.AGUA_PCT || 0).toFixed(1)}%`, num: true },
      { label: 'Afiliación a salud', fn: (m) => `${Number(m.SALUD_PCT || 0).toFixed(1)}%`, num: true },
      { label: 'Participación económica (PEA)', fn: (m) => `${Number(m.PEA_PCT || 0).toFixed(1)}%`, num: true },
      { label: 'AGEB en Rezago Alto/Muy alto', fn: (m) => `${Number(m.REZAGO_ALTO_PCT || 0).toFixed(1)}%`, num: true },
      { label: 'Incidencia delictiva 2025 (SESNSP)', fn: (m) => `${Number(m.INC_DEL_2025 || 0).toFixed(1)} / 100k`, num: true },
      { label: 'Incidencia delictiva 2024 (SESNSP)', fn: (m) => `${Number(m.INC_DEL_2024 || 0).toFixed(1)} / 100k`, num: true },
      { label: 'Accidentes de tránsito 2025 (ATUS)', fn: (m) => Number(m.ATUS_2025 || 0).toLocaleString('es-MX'), num: true },
      { label: 'Accidentes de tránsito 2024 (ATUS)', fn: (m) => Number(m.ATUS_2024 || 0).toLocaleString('es-MX'), num: true },
    ];

    body.innerHTML = `
      <table class="compare-table">
        <thead>
          <tr>
            <th>Indicador</th>
            ${this.compareList.map((m) => `<th class="num">${m.NOMGEO}<br/><small class="mono-small">CVE ${m.CVEGEO}</small></th>`).join('')}
          </tr>
        </thead>
        <tbody>
          ${rows
            .map(
              (r) => `
            <tr>
              <td><strong>${r.label}</strong></td>
              ${this.compareList.map((m) => `<td class="${r.num ? 'num' : ''}">${r.fn(m)}</td>`).join('')}
            </tr>`
            )
            .join('')}
        </tbody>
      </table>
    `;
    modal.hidden = false;
  }

  renderTable(filterText = '') {
    if (!this.munGeo) return;
    const tbody = document.getElementById('map-table-body');
    const q = filterText.trim().toLowerCase();

    let rows = this.munGeo.features.map((f) => f.properties || {});
    if (q) {
      rows = rows.filter(
        (p) =>
          String(p.NOMGEO || '').toLowerCase().includes(q) ||
          String(p.REGION || '').toLowerCase().includes(q) ||
          String(p.CVEGEO || '').includes(q)
      );
    }

    rows.sort((a, b) => {
      const av = a[this.sortCol];
      const bv = b[this.sortCol];
      if (typeof av === 'number' && typeof bv === 'number') {
        return this.sortDesc ? bv - av : av - bv;
      }
      return this.sortDesc
        ? String(bv || '').localeCompare(String(av || ''), 'es')
        : String(av || '').localeCompare(String(bv || ''), 'es');
    });

    document.getElementById('table-count-label').textContent = `${rows.length} de 106 municipios`;

    tbody.innerHTML = rows
      .map(
        (p) => `
      <tr data-cvegeo="${p.CVEGEO}">
        <td class="mono-small">${p.CVEGEO || ''}</td>
        <td><strong>${p.NOMGEO || ''}</strong></td>
        <td>${p.REGION || 'Yucatán'}</td>
        <td class="num">${Number(p.POBTOT || 0).toLocaleString('es-MX')}</td>
        <td class="num">${Number(p.MAYA_PCT || 0).toFixed(1)}%</td>
        <td class="num">${Number(p.GRAPROES || 0).toFixed(1)}</td>
        <td class="num">${Number(p.INTERNET_PCT || 0).toFixed(1)}%</td>
        <td class="num">${Number(p.INC_DEL_2025 || 0).toFixed(1)}</td>
        <td class="num">${Number(p.ATUS_2025 || 0).toLocaleString('es-MX')}</td>
      </tr>`
      )
      .join('');

    tbody.querySelectorAll('tr').forEach((tr) => {
      tr.addEventListener('click', () => this.focusMunicipalityByCvegeo(tr.dataset.cvegeo));
    });
  }

  focusMunicipalityByCvegeo(cvegeo) {
    if (!this.munLayer) return;
    this.munLayer.eachLayer((lyr) => {
      if (lyr.feature?.properties?.CVEGEO === cvegeo) {
        this.inspectMunicipality(lyr.feature.properties, lyr.getBounds());
      }
    });
  }

  bindUIEvents() {
    document.querySelectorAll('.basemap-btn').forEach((btn) => {
      btn.addEventListener('click', () => this.setBasemap(btn.dataset.basemap));
    });

    // Fullscreen toggle
    document.getElementById('map-fullscreen-btn')?.addEventListener('click', () => {
      const el = document.getElementById('map-workspace');
      if (!document.fullscreenElement) el.requestFullscreen?.().catch(() => {});
      else document.exitFullscreen?.().catch(() => {});
    });

    // Right dock hide/show toggle
    const dock = document.getElementById('map-right-dock');
    const toggleBtn = document.getElementById('dock-toggle-btn');
    toggleBtn?.addEventListener('click', () => {
      const collapsed = dock.classList.toggle('is-collapsed');
      toggleBtn.setAttribute('aria-expanded', String(!collapsed));
      document.getElementById('dock-chevron').textContent = collapsed ? '‹' : '›';
      document.getElementById('dock-handle-label').textContent = collapsed ? 'Panel' : 'Ocultar';
    });

    // Individual dock card collapse ("−" / "+")
    document.querySelectorAll('.dock-card[data-collapsible]').forEach((card) => {
      const btn = card.querySelector('.dock-collapse-btn');
      btn?.addEventListener('click', () => {
        const min = card.classList.toggle('is-minimized');
        btn.textContent = min ? '+' : '−';
      });
    });

    // Search form ("Ir")
    const searchInput = document.getElementById('map-mun-search');
    const runSearch = () => {
      const q = searchInput.value.trim().toLowerCase();
      this.renderTable(q);
      if (q.length >= 2 && this.munGeo) {
        const match = this.munGeo.features.find(
          (f) =>
            String(f.properties?.NOMGEO || '').toLowerCase().includes(q) ||
            String(f.properties?.CVEGEO || '').includes(q)
        );
        if (match) this.focusMunicipalityByCvegeo(match.properties.CVEGEO);
      }
    };
    document.getElementById('map-search-form')?.addEventListener('submit', (e) => {
      e.preventDefault();
      runSearch();
    });
    searchInput.addEventListener('input', () => this.renderTable(searchInput.value));

    // Opacity
    const opacitySlider = document.getElementById('layer-opacity');
    const opacityValue = document.getElementById('opacity-value');
    opacitySlider.addEventListener('input', () => {
      this.opacity = Number(opacitySlider.value) / 100;
      opacityValue.textContent = `${opacitySlider.value}%`;
      if (this.munLayer) this.munLayer.setStyle({ fillOpacity: this.opacity });
    });

    // Inspector actions
    document.getElementById('insp-add-compare')?.addEventListener('click', () => {
      if (this.selectedProps) this.addToCompare(this.selectedProps);
    });
    document.getElementById('insp-goto-temas')?.addEventListener('click', () => {
      if (this.selectedCvegeo && this.onSelectMunicipalityForTemas) {
        this.onSelectMunicipalityForTemas(this.selectedCvegeo);
      }
    });

    // Compare modal
    document.getElementById('open-compare-modal-btn')?.addEventListener('click', () => this.openCompareModal());
    const closeCompare = () => {
      document.getElementById('compare-modal').hidden = true;
    };
    document.getElementById('close-compare-modal')?.addEventListener('click', closeCompare);
    document.getElementById('close-compare-footer-btn')?.addEventListener('click', closeCompare);
    document.getElementById('compare-modal')?.addEventListener('click', (e) => {
      if (e.target.id === 'compare-modal') closeCompare();
    });

    // Table drawer
    const tableDrawer = document.getElementById('map-table-drawer');
    document.getElementById('toggle-table-btn').addEventListener('click', () => {
      tableDrawer.hidden = !tableDrawer.hidden;
    });
    document.getElementById('close-table-btn').addEventListener('click', () => {
      tableDrawer.hidden = true;
    });

    document.querySelectorAll('#map-data-table th[data-sort]').forEach((th) => {
      th.addEventListener('click', () => {
        const col = th.dataset.sort;
        if (this.sortCol === col) this.sortDesc = !this.sortDesc;
        else {
          this.sortCol = col;
          this.sortDesc = col !== 'NOMGEO' && col !== 'CVEGEO';
        }
        this.renderTable(searchInput.value);
      });
    });

    document.getElementById('map-open-downloads').addEventListener('click', () => {
      if (this.onOpenDownloads) this.onOpenDownloads('layers');
    });
  }
}
