/**
 * Pipeline ETL de Datos Yucatán
 * -----------------------------
 * Lee los insumos reales del usuario colocados en:
 *   - data/raw/cartografia/  (.shp + .dbf + .prj, o .geojson)
 *   - data/raw/inegi/        (.csv de ITER, RESAGEBURB, Censo 2020, tablas municipales)
 *
 * Reproyecta automáticamente desde ITRF2008 / LCC de INEGI (EPSG:6372) o UTM 16N (EPSG:32616)
 * hacia WGS84 (EPSG:4326), une los indicadores INEGI por CVEGEO/CVE_MUN y actualiza data/processed/.
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import * as shapefile from 'shapefile';
import proj4 from 'proj4';
import { buildIndicatorsData, buildCatalog, SAMPLE_MUNICIPALITIES } from './generar_muestra_yucatan.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');
const RAW_INEGI = path.join(ROOT, 'data', 'raw', 'inegi');
const RAW_CARTO = path.join(ROOT, 'data', 'raw', 'cartografia');
const PROCESSED = path.join(ROOT, 'data', 'processed');
const LAYERS_DIR = path.join(PROCESSED, 'layers');

fs.mkdirSync(RAW_INEGI, { recursive: true });
fs.mkdirSync(RAW_CARTO, { recursive: true });
fs.mkdirSync(LAYERS_DIR, { recursive: true });

// Definiciones de proyección oficiales del INEGI México
const PROJ_INEGI_CCL = '+proj=lcc +lat_1=17.5 +lat_2=29.5 +lat_0=12 +lon_0=-102 +x_0=2500000 +y_0=0 +ellps=GRS80 +units=m +no_defs';
const PROJ_UTM16N = '+proj=utm +zone=16 +datum=WGS84 +units=m +no_defs';
const PROJ_WGS84 = 'EPSG:4326';

function detectProjection(prjText, sampleCoords) {
  if (prjText) {
    const upper = prjText.toUpperCase();
    if (upper.includes('LAMBERT') || upper.includes('CCL') || upper.includes('6372') || upper.includes('ITRF')) {
      return PROJ_INEGI_CCL;
    }
    if (upper.includes('UTM') && upper.includes('16')) {
      return PROJ_UTM16N;
    }
    if (upper.includes('WGS_1984') || upper.includes('GCS_WGS_1984') || upper.includes('4326')) {
      return null; // Ya está en WGS84
    }
  }
  // Heurística por rango de coordenadas si falta .prj
  if (sampleCoords && (Math.abs(sampleCoords[0]) > 180 || Math.abs(sampleCoords[1]) > 90)) {
    // En Yucatán CCL tiene X ~ 3,600,000 - 4,000,000 y Y ~ 900,000 - 1,150,000
    if (sampleCoords[0] > 1500000) return PROJ_INEGI_CCL;
    return PROJ_UTM16N;
  }
  return null;
}

function getFirstCoordinate(geometry) {
  if (!geometry || !geometry.coordinates) return null;
  let c = geometry.coordinates;
  while (Array.isArray(c) && Array.isArray(c[0])) c = c[0];
  return Array.isArray(c) && typeof c[0] === 'number' ? c : null;
}

function transformCoords(coords, converter) {
  if (typeof coords[0] === 'number') {
    const [x, y] = converter ? converter(coords) : coords;
    return [Number(x.toFixed(5)), Number(y.toFixed(5))];
  }
  return coords.map((child) => transformCoords(child, converter));
}

function reprojectFeatureCollection(fc, prjText) {
  const sample = fc.features.map((f) => getFirstCoordinate(f.geometry)).find(Boolean);
  const srcProj = detectProjection(prjText, sample);
  const converter = srcProj ? (pt) => proj4(srcProj, PROJ_WGS84, pt) : null;
  if (srcProj) {
    console.log(`  ↻ Reproyectando geometrías hacia WGS84 (EPSG:4326)...`);
  }
  return {
    ...fc,
    features: fc.features
      .filter((f) => f && f.geometry)
      .map((f) => ({
        ...f,
        geometry: {
          ...f.geometry,
          coordinates: transformCoords(f.geometry.coordinates, converter),
        },
      })),
  };
}

async function readShapefileAsGeoJSON(shpPath) {
  const base = shpPath.slice(0, -4);
  const dbfPath = `${base}.dbf`;
  const prjPath = `${base}.prj`;
  const cpgPath = `${base}.cpg`;

  let encoding = 'latin1';
  if (fs.existsSync(cpgPath)) {
    const cpg = fs.readFileSync(cpgPath, 'utf8').trim().toLowerCase();
    if (cpg.includes('utf')) encoding = 'utf-8';
  }
  const prjText = fs.existsSync(prjPath) ? fs.readFileSync(prjPath, 'utf8') : '';

  const features = [];
  const source = await shapefile.open(shpPath, fs.existsSync(dbfPath) ? dbfPath : undefined, { encoding });
  while (true) {
    const result = await source.read();
    if (result.done) break;
    features.push(result.value);
  }
  return reprojectFeatureCollection({ type: 'FeatureCollection', features }, prjText);
}

// Parser CSV robusto compatible con comillas, UTF-8 BOM y valores '*' o 'N/D' del INEGI
function parseCSV(filePath) {
  let content = fs.readFileSync(filePath, 'utf8');
  if (content.charCodeAt(0) === 0xfeff) content = content.slice(1);
  // Si detecta caracteres corruptos de Latin-1, relee como latin1
  if (content.includes('\uFFFD')) {
    content = fs.readFileSync(filePath, 'latin1');
  }
  const lines = content.split(/\r?\n/).filter((l) => l.trim().length > 0);
  if (lines.length < 2) return [];

  const splitLine = (line) => {
    const res = [];
    let cur = '';
    let inQuotes = false;
    for (let i = 0; i < line.length; i++) {
      const ch = line[i];
      if (ch === '"') {
        if (inQuotes && line[i + 1] === '"') {
          cur += '"';
          i++;
        } else {
          inQuotes = !inQuotes;
        }
      } else if (ch === ',' && !inQuotes) {
        res.push(cur.trim());
        cur = '';
      } else {
        cur += ch;
      }
    }
    res.push(cur.trim());
    return res;
  };

  const headers = splitLine(lines[0]).map((h) => h.replace(/^"|"$/g, '').trim());
  const rows = [];
  for (let i = 1; i < lines.length; i++) {
    const vals = splitLine(lines[i]);
    const row = {};
    for (let j = 0; j < headers.length; j++) {
      row[headers[j]] = vals[j] ?? '';
    }
    rows.push(row);
  }
  return rows;
}

function toNum(v) {
  if (v === undefined || v === null) return null;
  const s = String(v).trim().replace(/,/g, '');
  if (!s || s === '*' || s.toUpperCase() === 'N/D') return null;
  const n = Number(s);
  return Number.isFinite(n) ? n : null;
}

function pad3(v) {
  return String(v ?? '').replace(/\D/g, '').padStart(3, '0');
}

function loadInegiTabular() {
  const csvFiles = fs.readdirSync(RAW_INEGI).filter((f) => f.toLowerCase().endsWith('.csv'));
  if (csvFiles.length === 0) return null;

  const munMap = new Map();
  let stateRow = null;
  let filesUsed = [];

  for (const file of csvFiles) {
    const full = path.join(RAW_INEGI, file);
    const rows = parseCSV(full);
    if (!rows.length) continue;
    const cols = Object.keys(rows[0]);
    const hasIter = cols.includes('MUN') && cols.includes('LOC') && cols.includes('POBTOT');
    const hasCvegeo = cols.includes('CVEGEO') || cols.includes('CVE_MUN');

    if (hasIter) {
      filesUsed.push(file);
      for (const r of rows) {
        const ent = String(r.ENTIDAD || '31').padStart(2, '0');
        if (ent !== '31') continue;
        const mun = pad3(r.MUN);
        const loc = String(r.LOC || '').padStart(4, '0');
        if (mun === '000' && loc === '0000') {
          stateRow = r;
        } else if (mun !== '000' && loc === '0000') {
          const cvegeo = `31${mun}`;
          const pob = toNum(r.POBTOT) || 0;
          const viv = toNum(r.TVIVPARHAB) || 0;
          const p3 = toNum(r.P_3YMAS) || pob * 0.95;
          const hli = toNum(r.P3YM_HLI) || 0;
          const inter = toNum(r.VPH_INTER) || 0;
          const agua = toNum(r.VPH_AGUADV) || 0;
          const dren = toNum(r.VPH_DRENAJ) || 0;
          const elec = toNum(r.VPH_C_ELEC) || 0;
          const salud = toNum(r.PDER_SS) || 0;
          const p12 = toNum(r.P_12YMAS) || pob * 0.78;
          const pea = toNum(r.PEA) || 0;

          munMap.set(cvegeo, {
            ...(munMap.get(cvegeo) || {}),
            CVEGEO: cvegeo,
            CVE_MUN: mun,
            NOMGEO: r.NOM_MUN || `Municipio ${mun}`,
            POBTOT: pob,
            POBFEM: toNum(r.POBFEM) || 0,
            POBMAS: toNum(r.POBMAS) || 0,
            MAYA_PCT: p3 > 0 ? Number(((hli / p3) * 100).toFixed(1)) : 0,
            GRAPROES: toNum(r.GRAPROES) || 0,
            TVIVPARHAB: viv,
            INTERNET_PCT: viv > 0 ? Number(((inter / viv) * 100).toFixed(1)) : 0,
            AGUA_PCT: viv > 0 ? Number(((agua / viv) * 100).toFixed(1)) : 0,
            DRENAJE_PCT: viv > 0 ? Number(((dren / viv) * 100).toFixed(1)) : 0,
            ELEC_PCT: viv > 0 ? Number(((elec / viv) * 100).toFixed(1)) : 0,
            SALUD_PCT: pob > 0 ? Number(((salud / pob) * 100).toFixed(1)) : 0,
            PEA_PCT: p12 > 0 ? Number(((pea / p12) * 100).toFixed(1)) : 0,
          });
        }
      }
    } else if (hasCvegeo) {
      filesUsed.push(file);
      for (const r of rows) {
        const cvegeo = r.CVEGEO
          ? String(r.CVEGEO).padStart(5, '0')
          : `31${pad3(r.CVE_MUN)}`;
        const prev = munMap.get(cvegeo) || { CVEGEO: cvegeo, CVE_MUN: cvegeo.slice(2) };
        const merged = { ...prev };
        for (const [k, v] of Object.entries(r)) {
          const num = toNum(v);
          merged[k] = num !== null && !['CVEGEO', 'CVE_MUN', 'CVE_ENT', 'NOMGEO', 'NOM_MUN', 'REGION'].includes(k) ? num : v;
        }
        munMap.set(cvegeo, merged);
      }
    }
  }

  return filesUsed.length ? { munMap, stateRow, filesUsed } : null;
}

async function run() {
  console.log('=== Procesador de Insumos INEGI y Cartografía · Datos Yucatán ===');
  const inegiData = loadInegiTabular();

  const cartoFiles = fs.readdirSync(RAW_CARTO).filter((f) => {
    const low = f.toLowerCase();
    return low.endsWith('.shp') || low.endsWith('.geojson') || low.endsWith('.json');
  });

  if (!inegiData && cartoFiles.length === 0) {
    console.log('ℹ No se encontraron archivos nuevos en data/raw/inegi/ ni data/raw/cartografia/.');
    console.log('  Manteniendo los datos iniciales de muestra en data/processed/.');
    console.log('  Coloca tus archivos .shp/.geojson y .csv del INEGI y vuelve a ejecutar: npm run procesar-datos');
    return;
  }

  // Cargar GeoJSON municipal actual como base si no se subió nuevo 31mun
  const munOutPath = path.join(PROCESSED, 'municipios.geojson');
  let munGeo = fs.existsSync(munOutPath) ? JSON.parse(fs.readFileSync(munOutPath, 'utf8')) : null;
  const extraLayersMeta = [];

  for (const file of cartoFiles) {
    const full = path.join(RAW_CARTO, file);
    const low = file.toLowerCase();
    const stem = path.basename(file, path.extname(file));
    console.log(`→ Leyendo cartografía: ${file}`);

    let fc;
    if (low.endsWith('.shp')) {
      fc = await readShapefileAsGeoJSON(full);
    } else {
      const raw = JSON.parse(fs.readFileSync(full, 'utf8'));
      fc = reprojectFeatureCollection(raw, '');
    }

    const isMunicipal = low.includes('mun') || (fc.features.length >= 95 && fc.features.length <= 115 && fc.features[0]?.geometry?.type?.includes('Polygon'));
    if (isMunicipal) {
      console.log(`  ✓ Detectada como capa municipal principal (${fc.features.length} polígonos)`);
      munGeo = {
        ...fc,
        name: 'municipios_yucatan',
        metadata: {
          sourceMode: 'oficial_inegi',
          sourceFile: file,
          crs: 'EPSG:4326',
          updatedAt: new Date().toISOString(),
        },
      };
    } else {
      const safeId = stem.toLowerCase().replace(/[^a-z0-9_-]/g, '_');
      const outLayerPath = path.join(LAYERS_DIR, `${safeId}.geojson`);
      fs.writeFileSync(outLayerPath, JSON.stringify(fc));
      extraLayersMeta.push({
        id: safeId,
        name: stem.replace(/[_-]+/g, ' '),
        category: 'Cartografía INEGI cargada',
        geometryType: fc.features[0]?.geometry?.type || 'Geometría',
        features: fc.features.length,
        format: 'GeoJSON',
        sizeBytes: fs.statSync(outLayerPath).size,
        downloadUrl: `/api/download/layer/${safeId}`,
        file: `layers/${safeId}.geojson`,
      });
      console.log(`  ✓ Publicada como capa adicional: layers/${safeId}.geojson (${fc.features.length} elementos)`);
    }
  }

  // Unir atributos INEGI a los polígonos municipales por CVEGEO / CVE_MUN
  if (munGeo && inegiData) {
    console.log(`→ Uniendo indicadores INEGI (${inegiData.filesUsed.join(', ')}) a ${munGeo.features.length} municipios...`);
    let matched = 0;
    for (const feat of munGeo.features) {
      const props = feat.properties || {};
      const cvegeo = props.CVEGEO
        ? String(props.CVEGEO).padStart(5, '0')
        : props.CVE_MUN
          ? `31${pad3(props.CVE_MUN)}`
          : null;
      if (cvegeo && inegiData.munMap.has(cvegeo)) {
        feat.properties = { ...props, ...inegiData.munMap.get(cvegeo) };
        matched++;
      }
    }
    console.log(`  ✓ ${matched} municipios vinculados con datos INEGI.`);
  }

  if (munGeo) {
    fs.writeFileSync(munOutPath, JSON.stringify(munGeo));
  }

  // Reconstruir indicators.json con los municipios actualizados
  const finalMunList = munGeo
    ? munGeo.features.map((f) => f.properties)
    : SAMPLE_MUNICIPALITIES;

  const sourceLabel = inegiData
    ? `INEGI (${inegiData.filesUsed.join(', ')})`
    : 'INEGI, Marco Geoestadístico y Censo 2020';

  const indicators = buildIndicatorsData(finalMunList, sourceLabel);
  indicators.meta.sourceMode = inegiData || cartoFiles.length ? 'oficial' : 'muestra';
  fs.writeFileSync(path.join(PROCESSED, 'indicators.json'), JSON.stringify(indicators, null, 2));

  // Reconstruir catálogo con todas las capas en data/processed/layers/
  const allLayersMeta = [
    {
      id: 'municipios',
      name: 'Municipios de Yucatán (con atributos INEGI)',
      category: 'Marco Geoestadístico',
      geometryType: 'Polígonos',
      features: munGeo ? munGeo.features.length : 0,
      format: 'GeoJSON',
      sizeBytes: fs.existsSync(munOutPath) ? fs.statSync(munOutPath).size : 0,
      downloadUrl: '/api/download/layer/municipios',
      file: 'municipios.geojson',
    },
  ];

  const existingLayerFiles = fs.readdirSync(LAYERS_DIR).filter((f) => f.endsWith('.geojson'));
  for (const lf of existingLayerFiles) {
    const id = lf.replace(/\.geojson$/, '');
    const full = path.join(LAYERS_DIR, lf);
    const parsed = JSON.parse(fs.readFileSync(full, 'utf8'));
    const extra = extraLayersMeta.find((e) => e.id === id);
    allLayersMeta.push(
      extra || {
        id,
        name: id.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase()),
        category: 'Capas territoriales',
        geometryType: parsed.features?.[0]?.geometry?.type || 'Geometría',
        features: parsed.features?.length || 0,
        format: 'GeoJSON',
        sizeBytes: fs.statSync(full).size,
        downloadUrl: `/api/download/layer/${id}`,
        file: `layers/${lf}`,
      }
    );
  }

  const catalog = buildCatalog(indicators, allLayersMeta);
  fs.writeFileSync(path.join(PROCESSED, 'catalog.json'), JSON.stringify(catalog, null, 2));

  console.log('✓ Procesamiento completo. Reinicia el servidor (npm start) para ver los datos actualizados.');
}

run().catch((err) => {
  console.error('Error al procesar insumos:', err);
  process.exit(1);
});
