const THEMATIC_LAYERS = [
  {
    id: 'pob_total',
    field: 'POBTOT',
    label: 'Población censada (2020)',
    unit: 'hab.',
    breaks: [3000, 8000, 20000, 50000],
    palette: ['#EFE8DC', '#D8B994', '#BA8654', '#8F5B2E', '#5A3416'],
    format: (v) => Number(v || 0).toLocaleString('es-MX'),
  },
  {
    id: 'rezago_alto',
    field: 'REZAGO_ALTO_PCT',
    label: 'AGEB en Rezago Social Alto / Muy alto (%)',
    unit: '%',
    breaks: [20, 45, 70, 90],
    palette: ['#E8F3EE', '#A9D2BE', '#E5BC67', '#D96B43', '#892E18'],
    format: (v) => `${Number(v || 0).toFixed(1)}%`,
  },
  {
    id: 'maya',
    field: 'MAYA_PCT',
    label: 'Hablantes de lengua maya (%)',
    unit: '%',
    breaks: [15, 30, 50, 70],
    palette: ['#F4E8EE', '#DFB6CA', '#C37CA0', '#9E4773', '#6E244A'],
    format: (v) => `${Number(v || 0).toFixed(1)}%`,
  },
  {
    id: 'escolaridad',
    field: 'GRAPROES',
    label: 'Grado promedio de escolaridad (años)',
    unit: 'años',
    breaks: [7.2, 7.9, 8.6, 9.6],
    palette: ['#E9EEF5', '#BCCAE0', '#879EC4', '#5571A0', '#2E446E'],
    format: (v) => `${Number(v || 0).toFixed(1)} años`,
  },
  {
    id: 'internet',
    field: 'INTERNET_PCT',
    label: 'Viviendas con internet (%)',
    unit: '%',
    breaks: [15, 25, 38, 52],
    palette: ['#E5F2EE', '#B1DACF', '#6EB8A8', '#338C7B', '#145C4F'],
    format: (v) => `${Number(v || 0).toFixed(1)}%`,
  },
  {
    id: 'viviendas',
    field: 'TVIVPARHAB',
    label: 'Viviendas particulares habitadas',
    unit: 'viv.',
    breaks: [800, 2000, 5000, 15000],
    palette: ['#F5EFE2', '#E5CF9F', '#D0A65B', '#A87828', '#734E10'],
    format: (v) => Number(v || 0).toLocaleString('es-MX'),
  },
  {
    id: 'agua',
    field: 'AGUA_PCT',
    label: 'Viviendas con agua entubada (%)',
    unit: '%',
    breaks: [90, 94, 96.5, 98],
    palette: ['#E8F3F7', '#B2D8E6', '#6DB5D1', '#2E89B0', '#125675'],
    format: (v) => `${Number(v || 0).toFixed(1)}%`,
  },
  {
    id: 'salud',
    field: 'SALUD_PCT',
    label: 'Afiliación a servicios de salud (%)',
    unit: '%',
    breaks: [70, 76, 82, 88],
    palette: ['#EDF1F7', '#C2CFE4', '#8FA6CC', '#5A76A8', '#334C7A'],
    format: (v) => `${Number(v || 0).toFixed(1)}%`,
  },
  {
    id: 'pea',
    field: 'PEA_PCT',
    label: 'Participación económica PEA (%)',
    unit: '%',
    breaks: [54, 60, 65, 70],
    palette: ['#F5F0E3', '#E3D1A1', '#C8AC5E', '#9C7E2B', '#6A5212'],
    format: (v) => `${Number(v || 0).toFixed(1)}%`,
  },
  {
    id: 'migracion',
    field: 'PNACOE_PCT',
    label: 'Nacidos en otra entidad (%)',
    unit: '%',
    breaks: [2, 5, 10, 18],
    palette: ['#F7EFE8', '#E9C6A8', '#D99464', '#B96231', '#7A3814'],
    format: (v) => `${Number(v || 0).toFixed(1)}%`,
  },
  {
    id: 'jefatura_fem',
    field: 'JEF_FEM_PCT',
    label: 'Hogares con jefatura femenina (%)',
    unit: '%',
    breaks: [20, 25, 30, 35],
    palette: ['#F5ECF3', '#DFBBD8', '#C084B5', '#964E8A', '#63265A'],
    format: (v) => `${Number(v || 0).toFixed(1)}%`,
  },
  {
    id: 'discapacidad',
    field: 'DISC_PCT',
    label: 'Población con discapacidad (%)',
    unit: '%',
    breaks: [4.5, 6.0, 7.5, 9.5],
    palette: ['#EDF2F4', '#BED2DC', '#84A8BA', '#4A788E', '#214A5E'],
    format: (v) => `${Number(v || 0).toFixed(1)}%`,
  },
  {
    id: 'densidad',
    field: 'DENSIDAD',
    label: 'Densidad poblacional (hab/km²)',
    unit: 'hab/km²',
    breaks: [15, 35, 75, 200],
    palette: ['#E7F2EC', '#B0D9C3', '#6CB892', '#2E9163', '#125E3B'],
    format: (v) => `${Number(v || 0).toLocaleString('es-MX')} hab/km²`,
  },
];

const REZAGO_COLORS = {
  'Muy alto': '#892E18',
  Alto: '#D95D48',
  Medio: '#E0A526',
  Bajo: '#4F9A8A',
  'Muy bajo': '#1B8A5A',
  'Sin dato': '#A8A49B',
};

const COLORBLIND_SCALE = ['#EFF3FF', '#BDD7E7', '#6BAED6', '#E66101', '#993404'];
const GRAYSCALE_SCALE = ['#ECECEC', '#C4C4C4', '#969696', '#636363', '#2B2B2B'];

const BASEMAPS = {
  vector: null,
  light: {
    url: 'https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png',
    attribution: '&copy; OpenStreetMap &copy; CARTO',
  },
  dark: {
    url: 'https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png',
    attribution: '&copy; OpenStreetMap &copy; CARTO',
  },
  satellite: {
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
    attribution: 'Tiles &copy; Esri',
  },
};

export class TerritoryMap {
  constructor({ catalog, onSelectMunicipalityForTemas, onOpenDownloads }) {
    this.catalog = catalog;
    this.onSelectMunicipalityForTemas = onSelectMunicipalityForTemas;
    this.onOpenDownloads = onOpenDownloads;

    this.map = null;
    this.tileLayer = null;
    this.munGeo = null;
    this.munLayer = null;
    this.overlayLayers = new Map();
    this.activeThematicId = 'pob_total';
    this.activeBasemap = 'vector';
    this.opacity = 0.82;
    this.selectedCvegeo = null;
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
      center: [20.72, -88.95],
      zoom: 8,
      minZoom: 6,
      maxZoom: 16,
      zoomControl: true,
    });

    this.renderThematicControls();
    this.renderOverlayControls();
    this.bindUIEvents();

    const resp = await fetch('/api/layers/municipios');
    this.munGeo = await resp.json();
    this.drawMunicipalLayer();
    this.renderLegend();
    this.renderTable();

    // Activar contorno de las 7 regiones oficiales por defecto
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
    if (val === null || val === undefined || Number.isNaN(Number(val))) return '#DCD8CE';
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
    if (this.munLayer) {
      this.map.removeLayer(this.munLayer);
    }

    const thematic = this.getActiveThematic();

    this.munLayer = L.geoJSON(this.munGeo, {
      style: (feature) => {
        const isSelected = feature.properties?.CVEGEO === this.selectedCvegeo;
        const val = feature.properties?.[thematic.field];
        return {
          fillColor: this.getColorForValue(val, thematic),
          weight: isSelected ? 2.8 : 0.85,
          opacity: 1,
          color: isSelected ? '#1A1916' : 'rgba(26,25,22,0.45)',
          fillOpacity: this.opacity,
        };
      },
      onEachFeature: (feature, layer) => {
        const p = feature.properties || {};
        const val = thematic.format(p[thematic.field]);
        layer.bindTooltip(
          `<strong>${p.NOMGEO || p.CVEGEO}</strong> <span style="opacity:.7">(${p.REGION || 'Yucatán'})</span><br/><span style="font-family:JetBrains Mono,monospace;font-size:11px">${thematic.label}: <b>${val}</b></span>`,
          { sticky: true, direction: 'top' }
        );
        layer.on({
          mouseover: (e) => {
            e.target.setStyle({ weight: 2.2, color: '#1A1916' });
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

    // Mantener capas superpuestas por encima de municipios
    for (const overlay of this.overlayLayers.values()) {
      if (this.map.hasLayer(overlay) && overlay.bringToFront) {
        overlay.bringToFront();
      }
    }

    if (!this.selectedCvegeo && this.munLayer.getBounds().isValid()) {
      this.map.fitBounds(this.munLayer.getBounds(), { padding: [22, 22] });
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
      input.closest('.layer-option')?.classList.toggle('is-active', active);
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
      const label = document.createElement('label');
      label.className = `layer-option${layer.id === this.activeThematicId ? ' is-active' : ''}`;
      label.innerHTML = `
        <input type="radio" name="thematicLayer" value="${layer.id}" ${layer.id === this.activeThematicId ? 'checked' : ''} />
        <span class="layer-swatch" style="background:${layer.palette[3]}"></span>
        <span>${layer.label}</span>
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
      label.className = 'layer-option';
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
            fillColor: REZAGO_COLORS[rez] || '#A8A49B',
            color: 'rgba(26,25,22,0.45)',
            weight: 0.6,
            fillOpacity: 0.85,
          };
        },
        onEachFeature: (feature, lyr) => {
          const p = feature.properties || {};
          lyr.bindTooltip(
            `<strong>AGEB ${p.CVE_AGEB || p.CVEGEO} · ${p.MUNICIPIO || ''}</strong><br/>` +
              `<span style="font-family:JetBrains Mono,monospace;font-size:11px">Rezago Social: <b>${p.REZAGO}</b><br/>` +
              `Pob: ${Number(p.POBTOT || 0).toLocaleString('es-MX')} · Esc: ${p.GRAPROES || 0} años · Net: ${p.INTERNET_PCT || 0}%</span>`,
            { sticky: true, direction: 'top' }
          );
        },
      }).addTo(this.map);
    } else if (layerId === 'regiones_yucatan') {
      layer = L.geoJSON(geo, {
        interactive: false,
        style: () => ({
          color: '#1A1916',
          weight: 2.2,
          dashArray: '5 4',
          fill: false,
        }),
      }).addTo(this.map);
    } else if (layerId === 'secciones_ine') {
      layer = L.geoJSON(geo, {
        style: () => ({
          color: '#2E446E',
          weight: 1.0,
          fillColor: '#495878',
          fillOpacity: 0.1,
        }),
        onEachFeature: (feature, lyr) => {
          const p = feature.properties || {};
          lyr.bindTooltip(
            `<strong>Sección ${p.SECCION} · ${p.MUNICIPIO}</strong><br/>` +
              `<span style="font-family:JetBrains Mono,monospace;font-size:11px">DF ${p.DISTRITO_F} · DL ${p.DISTRITO_L}<br/>` +
              `Pob. 18+: ${Number(p.P_18YMAS || 0).toLocaleString('es-MX')} · Pob. tot: ${Number(p.POBTOT || 0).toLocaleString('es-MX')}</span>`,
            { sticky: true, direction: 'top' }
          );
        },
      }).addTo(this.map);
    } else {
      layer = L.geoJSON(geo, {
        pointToLayer: (_feature, latlng) =>
          L.circleMarker(latlng, {
            radius: 5.5,
            fillColor: '#D95D48',
            color: '#1A1916',
            weight: 1.2,
            fillOpacity: 0.88,
          }),
        style: () => ({
          color: '#1A1916',
          weight: 1.8,
          fillOpacity: 0.12,
        }),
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
      stage.style.background = key === 'dark' ? '#1c1c1c' : '#ede9df';
    } else {
      stage.style.background = '#ede9df';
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
        <p class="legend-title">AGEB · Grado de Rezago Social (CONEVAL)</p>
        <div class="legend-scale">
          ${items
            .map(
              (k) => `
            <div class="legend-item">
              <span class="legend-box" style="background:${REZAGO_COLORS[k]}"></span>
              <span>${k}</span>
            </div>`
            )
            .join('')}
        </div>
      `;
      return;
    }

    const thematic = this.getActiveThematic();
    const colors = this.getScaleColors(thematic);
    const b = thematic.breaks;
    const fmt = (n) => (Number.isInteger(n) ? n.toLocaleString('es-MX') : n);

    const ranges = [
      `≤ ${fmt(b[0])} ${thematic.unit}`,
      `${fmt(b[0])} – ${fmt(b[1])} ${thematic.unit}`,
      `${fmt(b[1])} – ${fmt(b[2])} ${thematic.unit}`,
      `${fmt(b[2])} – ${fmt(b[3])} ${thematic.unit}`,
      `> ${fmt(b[3])} ${thematic.unit}`,
    ];

    legend.innerHTML = `
      <p class="legend-title">${thematic.label}</p>
      <div class="legend-scale">
        ${colors
          .map(
            (c, i) => `
          <div class="legend-item">
            <span class="legend-box" style="background:${c}"></span>
            <span>${ranges[i]}</span>
          </div>`
          )
          .join('')}
      </div>
    `;
  }

  inspectMunicipality(props, bounds) {
    this.selectedCvegeo = props.CVEGEO;
    this.drawMunicipalLayer();
    if (bounds && bounds.isValid()) {
      this.map.fitBounds(bounds, { padding: [70, 70], maxZoom: 12 });
    }

    const panel = document.getElementById('map-inspector');
    panel.hidden = false;
    document.getElementById('insp-cvegeo').textContent = `CVEGEO ${props.CVEGEO || '31'} · ${props.AREA_KM2 || 0} km²`;
    document.getElementById('insp-name').textContent = props.NOMGEO || 'Municipio';
    document.getElementById('insp-region').textContent = `Región ${props.REGION || 'Yucatán'} · ${props.AGEBS_TOT || 0} AGEB · ${props.SECCIONES_INE || 0} sec.`;

    const stats = [
      { label: 'Población 2020', val: Number(props.POBTOT || 0).toLocaleString('es-MX') },
      { label: 'Lengua maya', val: `${Number(props.MAYA_PCT || 0).toFixed(1)}%` },
      { label: 'Escolaridad', val: `${Number(props.GRAPROES || 0).toFixed(1)} años` },
      { label: 'Internet hogar', val: `${Number(props.INTERNET_PCT || 0).toFixed(1)}%` },
      { label: 'Viviendas hab.', val: Number(props.TVIVPARHAB || 0).toLocaleString('es-MX') },
      { label: 'AGEB rezago alto', val: `${Number(props.REZAGO_ALTO_PCT || 0).toFixed(1)}%` },
      { label: 'Agua entubada', val: `${Number(props.AGUA_PCT || 0).toFixed(1)}%` },
      { label: 'Salud afiliada', val: `${Number(props.SALUD_PCT || 0).toFixed(1)}%` },
    ];

    document.getElementById('insp-metrics').innerHTML = stats
      .map(
        (s) => `
      <div class="insp-stat">
        <span class="insp-stat-label">${s.label}</span>
        <span class="insp-stat-val">${s.val}</span>
      </div>`
      )
      .join('');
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
      </tr>`
      )
      .join('');

    tbody.querySelectorAll('tr').forEach((tr) => {
      tr.addEventListener('click', () => {
        this.focusMunicipalityByCvegeo(tr.dataset.cvegeo);
      });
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

    const opacitySlider = document.getElementById('layer-opacity');
    const opacityValue = document.getElementById('opacity-value');
    opacitySlider.addEventListener('input', () => {
      this.opacity = Number(opacitySlider.value) / 100;
      opacityValue.textContent = `${opacitySlider.value}%`;
      if (this.munLayer) this.munLayer.setStyle({ fillOpacity: this.opacity });
    });

    const searchInput = document.getElementById('map-mun-search');
    searchInput.addEventListener('input', () => {
      const q = searchInput.value.trim().toLowerCase();
      this.renderTable(q);
      if (q.length >= 2 && this.munGeo) {
        const match = this.munGeo.features.find((f) =>
          String(f.properties?.NOMGEO || '').toLowerCase().includes(q)
        );
        if (match) {
          this.focusMunicipalityByCvegeo(match.properties.CVEGEO);
        }
      }
    });

    document.getElementById('insp-close').addEventListener('click', () => {
      document.getElementById('map-inspector').hidden = true;
      this.selectedCvegeo = null;
      this.drawMunicipalLayer();
    });

    document.getElementById('insp-goto-temas').addEventListener('click', () => {
      if (this.selectedCvegeo && this.onSelectMunicipalityForTemas) {
        this.onSelectMunicipalityForTemas(this.selectedCvegeo);
      }
    });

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

    const sidebar = document.getElementById('map-sidebar');
    document.getElementById('open-sidebar-btn')?.addEventListener('click', () => {
      sidebar.classList.add('is-open');
    });
    document.getElementById('toggle-sidebar-btn')?.addEventListener('click', () => {
      sidebar.classList.remove('is-open');
    });
  }
}
