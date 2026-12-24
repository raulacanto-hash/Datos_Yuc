import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');
const PROCESSED_DIR = path.join(ROOT, 'data', 'processed');
const LAYERS_DIR = path.join(PROCESSED_DIR, 'layers');

fs.mkdirSync(LAYERS_DIR, { recursive: true });

// Contorno geográfico realista del Estado de Yucatán (WGS84 [lon, lat], sentido antihorario)
const YUCATAN_OUTLINE = [
  [-90.405, 20.860], // Celestún sur
  [-90.390, 21.005],
  [-90.320, 21.140], // Sisal oeste
  [-90.030, 21.168], // Sisal
  [-89.800, 21.230], // Chuburná Puerto
  [-89.660, 21.288], // Progreso
  [-89.490, 21.318], // Chicxulub / Uaymitún
  [-89.260, 21.345], // Telchac Puerto
  [-89.030, 21.372], // Santa Clara / Chabihau
  [-88.890, 21.395], // Dzilam de Bravo
  [-88.580, 21.485], // Costa reserva Dzilam
  [-88.240, 21.568], // San Felipe
  [-88.155, 21.605], // Río Lagartos
  [-87.850, 21.565], // Las Coloradas
  [-87.675, 21.520], // El Cuyo
  [-87.535, 21.460], // Extremo NE (frontera Q. Roo)
  [-87.555, 21.170], // Frontera este Tizimín / Q. Roo
  [-87.590, 20.820], // Frontera Chemax / Q. Roo
  [-87.750, 20.520], // Frontera Valladolid sur / Q. Roo
  [-88.060, 20.230], // Frontera Chichimilá / Tixcacalcupul
  [-88.450, 20.020], // Frontera Peto este
  [-88.910, 19.830], // Sur de Peto / Tzucacab
  [-89.300, 19.630], // Punto Put (extremo sur Tekax)
  [-89.560, 19.870], // Frontera Tekax / Campeche
  [-89.790, 20.130], // Frontera Santa Elena / Campeche
  [-90.060, 20.360], // Frontera Halachó / Campeche
  [-90.240, 20.540], // Frontera Maxcanú / Campeche
  [-90.360, 20.690], // Reserva Ría Celestún sur
];

// 28 municipios representativos cubriendo las 7 regiones de Yucatán (cifras reales INEGI Censo 2020)
export const SAMPLE_MUNICIPALITIES = [
  { cvegeo: '31050', cve_mun: '050', nombre: 'Mérida', region: 'Noroeste (ZM Mérida)', lon: -89.622, lat: 20.975, pob2020: 995129, pob2010: 830732, pob_fem: 511938, pob_mas: 483191, maya_pct: 10.6, escolaridad: 11.4, viviendas: 300161, internet_pct: 74.2, agua_pct: 98.4, drenaje_pct: 96.5, elec_pct: 99.6, salud_pct: 77.8, pea_pct: 64.9, densidad: 1126.4 },
  { cvegeo: '31041', cve_mun: '041', nombre: 'Kanasín', region: 'Noroeste (ZM Mérida)', lon: -89.545, lat: 20.930, pob2020: 141939, pob2010: 78709, pob_fem: 70948, pob_mas: 70991, maya_pct: 18.2, escolaridad: 9.7, viviendas: 40560, internet_pct: 61.3, agua_pct: 96.8, drenaje_pct: 93.1, elec_pct: 99.3, salud_pct: 73.1, pea_pct: 65.8, densidad: 1388.8 },
  { cvegeo: '31101', cve_mun: '101', nombre: 'Umán', region: 'Noroeste (ZM Mérida)', lon: -89.752, lat: 20.885, pob2020: 69147, pob2010: 50993, pob_fem: 34510, pob_mas: 34637, maya_pct: 20.4, escolaridad: 9.5, viviendas: 19480, internet_pct: 55.8, agua_pct: 96.4, drenaje_pct: 91.2, elec_pct: 99.2, salud_pct: 76.2, pea_pct: 64.1, densidad: 195.2 },
  { cvegeo: '31059', cve_mun: '059', nombre: 'Progreso', region: 'Litoral Centro', lon: -89.665, lat: 21.255, pob2020: 66008, pob2010: 53958, pob_fem: 33280, pob_mas: 32728, maya_pct: 7.9, escolaridad: 9.9, viviendas: 19870, internet_pct: 65.4, agua_pct: 97.6, drenaje_pct: 94.8, elec_pct: 99.4, salud_pct: 74.5, pea_pct: 63.2, densidad: 153.4 },
  { cvegeo: '31013', cve_mun: '013', nombre: 'Conkal', region: 'Noroeste (ZM Mérida)', lon: -89.518, lat: 21.080, pob2020: 16671, pob2010: 9143, pob_fem: 8395, pob_mas: 8276, maya_pct: 12.8, escolaridad: 10.9, viviendas: 5120, internet_pct: 70.5, agua_pct: 98.1, drenaje_pct: 95.3, elec_pct: 99.5, salud_pct: 79.4, pea_pct: 64.7, densidad: 263.4 },
  { cvegeo: '31038', cve_mun: '038', nombre: 'Hunucmá', region: 'Poniente', lon: -89.910, lat: 21.035, pob2020: 35137, pob2010: 30731, pob_fem: 17492, pob_mas: 17645, maya_pct: 22.9, escolaridad: 8.6, viviendas: 9240, internet_pct: 44.1, agua_pct: 95.2, drenaje_pct: 84.5, elec_pct: 98.9, salud_pct: 74.8, pea_pct: 60.5, densidad: 41.8 },
  { cvegeo: '31011', cve_mun: '011', nombre: 'Celestún', region: 'Poniente', lon: -90.310, lat: 20.865, pob2020: 8389, pob2010: 6831, pob_fem: 4075, pob_mas: 4314, maya_pct: 11.4, escolaridad: 7.9, viviendas: 2290, internet_pct: 36.2, agua_pct: 92.8, drenaje_pct: 86.1, elec_pct: 98.5, salud_pct: 68.4, pea_pct: 61.9, densidad: 14.0 },
  { cvegeo: '31048', cve_mun: '048', nombre: 'Maxcanú', region: 'Poniente', lon: -90.005, lat: 20.625, pob2020: 23991, pob2010: 21704, pob_fem: 11985, pob_mas: 12006, maya_pct: 46.8, escolaridad: 8.1, viviendas: 5980, internet_pct: 29.4, agua_pct: 94.1, drenaje_pct: 71.8, elec_pct: 98.7, salud_pct: 76.1, pea_pct: 56.8, densidad: 26.3 },
  { cvegeo: '31033', cve_mun: '033', nombre: 'Halachó', region: 'Poniente', lon: -90.095, lat: 20.475, pob2020: 21255, pob2010: 19072, pob_fem: 10682, pob_mas: 10573, maya_pct: 52.3, escolaridad: 8.2, viviendas: 5340, internet_pct: 31.8, agua_pct: 94.7, drenaje_pct: 73.2, elec_pct: 98.6, salud_pct: 77.9, pea_pct: 55.4, densidad: 36.6 },
  { cvegeo: '31002', cve_mun: '002', nombre: 'Acanceh', region: 'Centro', lon: -89.455, lat: 20.790, pob2020: 16772, pob2010: 15337, pob_fem: 8415, pob_mas: 8357, maya_pct: 44.1, escolaridad: 8.6, viviendas: 4290, internet_pct: 41.2, agua_pct: 95.8, drenaje_pct: 82.4, elec_pct: 99.1, salud_pct: 78.2, pea_pct: 59.3, densidad: 122.1 },
  { cvegeo: '31093', cve_mun: '093', nombre: 'Tixkokob', region: 'Centro', lon: -89.390, lat: 21.005, pob2020: 18420, pob2010: 17176, pob_fem: 9310, pob_mas: 9110, maya_pct: 29.7, escolaridad: 9.4, viviendas: 5110, internet_pct: 49.6, agua_pct: 97.1, drenaje_pct: 87.9, elec_pct: 99.3, salud_pct: 80.1, pea_pct: 60.8, densidad: 107.0 },
  { cvegeo: '31052', cve_mun: '052', nombre: 'Motul', region: 'Litoral Centro', lon: -89.280, lat: 21.135, pob2020: 37804, pob2010: 33978, pob_fem: 19190, pob_mas: 18614, maya_pct: 28.4, escolaridad: 9.1, viviendas: 10430, internet_pct: 46.8, agua_pct: 96.9, drenaje_pct: 86.2, elec_pct: 99.2, salud_pct: 81.2, pea_pct: 61.4, densidad: 118.0 },
  { cvegeo: '31028', cve_mun: '028', nombre: 'Dzilam de Bravo', region: 'Litoral Centro', lon: -88.885, lat: 21.315, pob2020: 2936, pob2010: 2463, pob_fem: 1412, pob_mas: 1524, maya_pct: 14.5, escolaridad: 8.4, viviendas: 890, internet_pct: 42.3, agua_pct: 95.4, drenaje_pct: 89.0, elec_pct: 98.8, salud_pct: 71.0, pea_pct: 62.1, densidad: 6.8 },
  { cvegeo: '31083', cve_mun: '083', nombre: 'Temax', region: 'Litoral Centro', lon: -88.940, lat: 21.135, pob2020: 7037, pob2010: 6817, pob_fem: 3482, pob_mas: 3555, maya_pct: 37.9, escolaridad: 7.7, viviendas: 1860, internet_pct: 27.5, agua_pct: 93.4, drenaje_pct: 74.1, elec_pct: 98.4, salud_pct: 74.3, pea_pct: 55.2, densidad: 20.9 },
  { cvegeo: '31040', cve_mun: '040', nombre: 'Izamal', region: 'Centro', lon: -89.020, lat: 20.925, pob2020: 28555, pob2010: 25980, pob_fem: 14390, pob_mas: 14165, maya_pct: 41.2, escolaridad: 8.6, viviendas: 7410, internet_pct: 39.5, agua_pct: 95.6, drenaje_pct: 81.4, elec_pct: 98.9, salud_pct: 78.6, pea_pct: 58.1, densidad: 62.2 },
  { cvegeo: '31068', cve_mun: '068', nombre: 'Sotuta', region: 'Centro', lon: -89.020, lat: 20.590, pob2020: 8967, pob2010: 8449, pob_fem: 4418, pob_mas: 4549, maya_pct: 68.4, escolaridad: 7.3, viviendas: 2210, internet_pct: 21.4, agua_pct: 92.1, drenaje_pct: 63.5, elec_pct: 97.6, salud_pct: 79.4, pea_pct: 53.7, densidad: 16.4 },
  { cvegeo: '31089', cve_mun: '089', nombre: 'Ticul', region: 'Sur', lon: -89.535, lat: 20.405, pob2020: 40495, pob2010: 37685, pob_fem: 20690, pob_mas: 19805, maya_pct: 48.9, escolaridad: 8.9, viviendas: 10380, internet_pct: 45.7, agua_pct: 96.5, drenaje_pct: 84.3, elec_pct: 99.1, salud_pct: 74.2, pea_pct: 60.4, densidad: 119.2 },
  { cvegeo: '31066', cve_mun: '066', nombre: 'Santa Elena', region: 'Sur', lon: -89.645, lat: 20.285, pob2020: 4220, pob2010: 3833, pob_fem: 2118, pob_mas: 2102, maya_pct: 66.2, escolaridad: 7.6, viviendas: 1045, internet_pct: 23.8, agua_pct: 93.0, drenaje_pct: 68.4, elec_pct: 98.2, salud_pct: 77.5, pea_pct: 54.9, densidad: 8.2 },
  { cvegeo: '31056', cve_mun: '056', nombre: 'Oxkutzcab', region: 'Sur', lon: -89.415, lat: 20.240, pob2020: 33854, pob2010: 29325, pob_fem: 17325, pob_mas: 16529, maya_pct: 58.6, escolaridad: 8.3, viviendas: 8290, internet_pct: 37.9, agua_pct: 95.1, drenaje_pct: 77.6, elec_pct: 98.8, salud_pct: 72.6, pea_pct: 58.3, densidad: 39.2 },
  { cvegeo: '31079', cve_mun: '079', nombre: 'Tekax', region: 'Sur', lon: -89.265, lat: 19.985, pob2020: 45062, pob2010: 40547, pob_fem: 22690, pob_mas: 22372, maya_pct: 57.4, escolaridad: 8.2, viviendas: 11260, internet_pct: 34.6, agua_pct: 93.8, drenaje_pct: 74.9, elec_pct: 97.9, salud_pct: 75.8, pea_pct: 56.2, densidad: 16.3 },
  { cvegeo: '31058', cve_mun: '058', nombre: 'Peto', region: 'Sur', lon: -88.885, lat: 20.095, pob2020: 25954, pob2010: 24159, pob_fem: 13018, pob_mas: 12936, maya_pct: 64.8, escolaridad: 8.1, viviendas: 6320, internet_pct: 33.4, agua_pct: 94.0, drenaje_pct: 72.1, elec_pct: 98.1, salud_pct: 77.2, pea_pct: 55.8, densidad: 24.6 },
  { cvegeo: '31091', cve_mun: '091', nombre: 'Tinum', region: 'Oriente', lon: -88.505, lat: 20.730, pob2020: 12700, pob2010: 11421, pob_fem: 6352, pob_mas: 6348, maya_pct: 72.5, escolaridad: 8.4, viviendas: 3090, internet_pct: 34.1, agua_pct: 94.9, drenaje_pct: 74.3, elec_pct: 98.5, salud_pct: 78.9, pea_pct: 57.6, densidad: 27.0 },
  { cvegeo: '31102', cve_mun: '102', nombre: 'Valladolid', region: 'Oriente', lon: -88.200, lat: 20.680, pob2020: 85460, pob2010: 74217, pob_fem: 43220, pob_mas: 42240, maya_pct: 55.2, escolaridad: 9.2, viviendas: 21490, internet_pct: 48.2, agua_pct: 95.3, drenaje_pct: 83.6, elec_pct: 98.7, salud_pct: 76.4, pea_pct: 61.1, densidad: 79.3 },
  { cvegeo: '31019', cve_mun: '019', nombre: 'Chemax', region: 'Oriente', lon: -87.865, lat: 20.715, pob2020: 38934, pob2010: 33490, pob_fem: 19380, pob_mas: 19554, maya_pct: 83.6, escolaridad: 6.4, viviendas: 8140, internet_pct: 17.8, agua_pct: 88.2, drenaje_pct: 54.6, elec_pct: 95.8, salud_pct: 79.1, pea_pct: 52.9, densidad: 27.8 },
  { cvegeo: '31021', cve_mun: '021', nombre: 'Chichimilá', region: 'Oriente', lon: -88.185, lat: 20.410, pob2020: 9406, pob2010: 7952, pob_fem: 4680, pob_mas: 4726, maya_pct: 81.4, escolaridad: 7.2, viviendas: 2180, internet_pct: 19.6, agua_pct: 91.4, drenaje_pct: 58.9, elec_pct: 97.1, salud_pct: 80.5, pea_pct: 54.2, densidad: 26.2 },
  { cvegeo: '31032', cve_mun: '032', nombre: 'Espita', region: 'Noreste', lon: -88.320, lat: 21.020, pob2020: 16779, pob2010: 15571, pob_fem: 8340, pob_mas: 8439, maya_pct: 67.2, escolaridad: 7.5, viviendas: 4050, internet_pct: 25.9, agua_pct: 93.2, drenaje_pct: 69.5, elec_pct: 98.0, salud_pct: 76.9, pea_pct: 55.1, densidad: 22.8 },
  { cvegeo: '31096', cve_mun: '096', nombre: 'Tizimín', region: 'Noreste', lon: -88.010, lat: 21.185, pob2020: 80672, pob2010: 73138, pob_fem: 40180, pob_mas: 40492, maya_pct: 42.1, escolaridad: 8.3, viviendas: 20920, internet_pct: 38.4, agua_pct: 93.5, drenaje_pct: 77.2, elec_pct: 97.8, salud_pct: 75.3, pea_pct: 59.0, densidad: 20.8 },
  { cvegeo: '31061', cve_mun: '061', nombre: 'Río Lagartos', region: 'Noreste', lon: -88.155, lat: 21.490, pob2020: 3974, pob2010: 3438, pob_fem: 1920, pob_mas: 2054, maya_pct: 12.1, escolaridad: 8.5, viviendas: 1120, internet_pct: 47.2, agua_pct: 96.2, drenaje_pct: 88.5, elec_pct: 99.0, salud_pct: 73.6, pea_pct: 63.4, densidad: 11.8 }
];

// Recorte de polígono contra semiplano ax + by <= c (Sutherland-Hodgman)
function clipPolygonHalfPlane(poly, a, b, c) {
  if (!poly || poly.length < 3) return [];
  const out = [];
  const n = poly.length;
  for (let i = 0; i < n; i++) {
    const curr = poly[i];
    const prev = poly[(i + n - 1) % n];
    const dCurr = a * curr[0] + b * curr[1] - c;
    const dPrev = a * prev[0] + b * prev[1] - c;
    const currIn = dCurr <= 1e-9;
    const prevIn = dPrev <= 1e-9;
    if (currIn !== prevIn) {
      const t = dPrev / (dPrev - dCurr);
      out.push([
        Number((prev[0] + t * (curr[0] - prev[0])).toFixed(5)),
        Number((prev[1] + t * (curr[1] - prev[1])).toFixed(5)),
      ]);
    }
    if (currIn) out.push(curr);
  }
  return out;
}

function buildVoronoiClippedMunicipios() {
  const features = [];
  for (let i = 0; i < SAMPLE_MUNICIPALITIES.length; i++) {
    const site = SAMPLE_MUNICIPALITIES[i];
    let poly = YUCATAN_OUTLINE.map((p) => [...p]);
    for (let j = 0; j < SAMPLE_MUNICIPALITIES.length; j++) {
      if (i === j) continue;
      const other = SAMPLE_MUNICIPALITIES[j];
      // Semiplano más cercano a site que a other:
      // (x - x1)^2 + (y - y1)^2 <= (x - x2)^2 + (y - y2)^2
      // => 2(x2 - x1)x + 2(y2 - y1)y <= x2^2 + y2^2 - x1^2 - y1^2
      const a = 2 * (other.lon - site.lon);
      const b = 2 * (other.lat - site.lat);
      const c = other.lon * other.lon + other.lat * other.lat - (site.lon * site.lon + site.lat * site.lat);
      poly = clipPolygonHalfPlane(poly, a, b, c);
      if (poly.length < 3) break;
    }
    if (poly.length >= 3) {
      const ring = [...poly, poly[0]];
      const crecPct = Number((((site.pob2020 - site.pob2010) / site.pob2010) * 100).toFixed(1));
      const tcma = Number(((Math.pow(site.pob2020 / site.pob2010, 1 / 10) - 1) * 100).toFixed(2));
      features.push({
        type: 'Feature',
        properties: {
          CVEGEO: site.cvegeo,
          CVE_ENT: '31',
          CVE_MUN: site.cve_mun,
          NOMGEO: site.nombre,
          REGION: site.region,
          POBTOT: site.pob2020,
          POB2010: site.pob2010,
          CREC_10_20: crecPct,
          TCMA_10_20: tcma,
          POBFEM: site.pob_fem,
          POBMAS: site.pob_mas,
          MAYA_PCT: site.maya_pct,
          GRAPROES: site.escolaridad,
          TVIVPARHAB: site.viviendas,
          INTERNET_PCT: site.internet_pct,
          AGUA_PCT: site.agua_pct,
          DRENAJE_PCT: site.drenaje_pct,
          ELEC_PCT: site.elec_pct,
          SALUD_PCT: site.salud_pct,
          PEA_PCT: site.pea_pct,
          DENSIDAD: site.densidad,
        },
        geometry: {
          type: 'Polygon',
          coordinates: [ring],
        },
      });
    }
  }
  return {
    type: 'FeatureCollection',
    name: 'municipios_yucatan',
    metadata: {
      sourceMode: 'muestra_inegi_2020',
      description: 'Polígonos esquemáticos de muestra (28 municipios representativos). Sube 31mun.shp en data/raw/cartografia/ y ejecuta npm run procesar-datos para los 106 polígonos oficiales del INEGI.',
      crs: 'EPSG:4326',
    },
    features,
  };
}

function buildLocalidadesLayer() {
  const topLocalidades = [
    { nombre: 'Mérida', mun: 'Mérida', cvegeo: '310500001', pob: 921771, lon: -89.6237, lat: 20.9674, tipo: 'Capital / Metrópoli' },
    { nombre: 'Kanasín', mun: 'Kanasín', cvegeo: '310410001', pob: 139753, lon: -89.5578, lat: 20.9344, tipo: 'Ciudad Metropolitana' },
    { nombre: 'Valladolid', mun: 'Valladolid', cvegeo: '311020001', pob: 56494, lon: -88.2016, lat: 20.6896, tipo: 'Ciudad Media / Pueblo Mágico' },
    { nombre: 'Umán', mun: 'Umán', cvegeo: '311010001', pob: 56409, lon: -89.7481, lat: 20.8886, tipo: 'Ciudad Metropolitana' },
    { nombre: 'Tizimín', mun: 'Tizimín', cvegeo: '310960001', pob: 52593, lon: -88.1511, lat: 21.1425, tipo: 'Ciudad Media' },
    { nombre: 'Progreso', mun: 'Progreso', cvegeo: '310590001', pob: 41965, lon: -89.6645, lat: 21.2812, tipo: 'Puerto / Ciudad Costera' },
    { nombre: 'Ticul', mun: 'Ticul', cvegeo: '310890001', pob: 35121, lon: -89.5338, lat: 20.3976, tipo: 'Centro Regional Sur' },
    { nombre: 'Tekax de Álvaro Obregón', mun: 'Tekax', cvegeo: '310790001', pob: 28461, lon: -89.2869, lat: 20.2030, tipo: 'Centro Regional Sur / Pueblo Mágico' },
    { nombre: 'Hunucmá', mun: 'Hunucmá', cvegeo: '310380001', pob: 28412, lon: -89.8744, lat: 21.0161, tipo: 'Centro Poniente' },
    { nombre: 'Oxkutzcab', mun: 'Oxkutzcab', cvegeo: '310560001', pob: 26175, lon: -89.4184, lat: 20.3036, tipo: 'Centro Citrícola Sur' },
    { nombre: 'Motul de Carrillo Puerto', mun: 'Motul', cvegeo: '310520001', pob: 26081, lon: -89.2833, lat: 21.0956, tipo: 'Centro Litoral / Pueblo Mágico' },
    { nombre: 'Peto', mun: 'Peto', cvegeo: '310580001', pob: 21456, lon: -88.9220, lat: 20.1258, tipo: 'Centro Sur' },
    { nombre: 'Izamal', mun: 'Izamal', cvegeo: '310400001', pob: 17841, lon: -89.0178, lat: 20.9317, tipo: 'Pueblo Mágico' },
    { nombre: 'Chemax', mun: 'Chemax', cvegeo: '310190001', pob: 16956, lon: -87.9355, lat: 20.6544, tipo: 'Centro Oriente' },
    { nombre: 'Maxcanú', mun: 'Maxcanú', cvegeo: '310480001', pob: 13983, lon: -90.0017, lat: 20.5858, tipo: 'Centro Poniente' },
    { nombre: 'Conkal', mun: 'Conkal', cvegeo: '310130001', pob: 13684, lon: -89.5194, lat: 21.0736, tipo: 'Ciudad Metropolitana' },
    { nombre: 'Espita', mun: 'Espita', cvegeo: '310320001', pob: 12320, lon: -88.3069, lat: 21.0119, tipo: 'Pueblo Mágico' },
    { nombre: 'Celestún', mun: 'Celestún', cvegeo: '310110001', pob: 8360, lon: -90.3983, lat: 20.8588, tipo: 'Puerto / Reserva Biosfera' },
    { nombre: 'Río Lagartos', mun: 'Río Lagartos', cvegeo: '310610001', pob: 2450, lon: -88.1565, lat: 21.5989, tipo: 'Puerto / Reserva Biosfera' },
  ];

  return {
    type: 'FeatureCollection',
    name: 'localidades_principales',
    features: topLocalidades.map((loc) => ({
      type: 'Feature',
      properties: {
        CVEGEO: loc.cvegeo,
        NOMGEO: loc.nombre,
        MUNICIPIO: loc.mun,
        POBTOT: loc.pob,
        TIPO: loc.tipo,
      },
      geometry: {
        type: 'Point',
        coordinates: [loc.lon, loc.lat],
      },
    })),
  };
}

function buildRegionesLayer() {
  const ring = [...YUCATAN_OUTLINE, YUCATAN_OUTLINE[0]];
  return {
    type: 'FeatureCollection',
    name: 'contorno_yucatan',
    features: [
      {
        type: 'Feature',
        properties: {
          CVEGEO: '31',
          NOMGEO: 'Yucatán',
          POBTOT: 2320898,
          MUNICIPIOS: 106,
          SUPERFICIE_KM2: 39524,
        },
        geometry: {
          type: 'Polygon',
          coordinates: [ring],
        },
      },
    ],
  };
}

export function buildIndicatorsData(municipiosList = SAMPLE_MUNICIPALITIES, sourceLabel = 'INEGI, Censo de Población y Vivienda 2020 (muestra inicial)') {
  const axes = [
    {
      id: 'demografia',
      number: '01',
      title: { es: 'Demografía y Sociedad', en: 'Demographics & Society', maya: 'Máako’ob yéetel Kaaj' },
      color: '#7A532E',
      tint: '#F0EAE1',
      icon: 'people',
      cards: [
        {
          id: 'T01',
          axisId: 'demografia',
          badge: '+18.7% · 2010–2020',
          title: 'Cuántos somos en el estado de Yucatán',
          narrative: 'En 2020 Yucatán alcanzó 2,320,898 habitantes en sus 106 municipios, según el Censo de Población y Vivienda del INEGI. En cuatro décadas la población estatal se multiplicó por 2.2, impulsada por el crecimiento de la {{Zona Metropolitana*}} de Mérida y polos regionales como Valladolid y Tizimín.',
          kpiValue: '2,320,898',
          kpiUnit: 'habitantes en Yucatán (Censo 2020)',
          municipalField: 'POBTOT',
          municipalUnit: 'habitantes en el municipio (2020)',
          chartType: 'bar-time',
          chartHint: 'Pasa el cursor o usa las flechas para consultar cada censo.',
          series: [
            { label: '1980', value: 1063733, display: '1,063,733' },
            { label: '1990', value: 1362940, display: '1,362,940' },
            { label: '1995', value: 1556622, display: '1,556,622' },
            { label: '2000', value: 1658210, display: '1,658,210' },
            { label: '2005', value: 1818948, display: '1,818,948' },
            { label: '2010', value: 1955577, display: '1,955,577' },
            { label: '2015', value: 2097175, display: '2,097,175' },
            { label: '2020', value: 2320898, display: '2,320,898' },
          ],
          note: 'Cifras censales históricas del INEGI (1980–2020). Al subir el archivo ITER oficial en data/raw/inegi/ se recalculan automáticamente los 106 municipios.',
          source: sourceLabel,
          mapLayerId: 'pob_total',
        },
        {
          id: 'T02',
          axisId: 'demografia',
          badge: '42.9% vive en Mérida',
          title: 'Dónde se concentra la población yucateca',
          narrative: 'Seis municipios concentran casi dos terceras partes (62.0%) de la población estatal. Mérida encabeza con 995 mil habitantes, seguida por Kanasín —el municipio de crecimiento más acelerado del estado— y cabeceras regionales como Valladolid, Tizimín, Umán y Progreso.',
          kpiValue: '62.0%',
          kpiUnit: 'reside en los 6 municipios más poblados',
          municipalField: 'POBTOT',
          municipalUnit: 'habitantes en el municipio seleccionado',
          chartType: 'bar-horizontal',
          series: [
            { label: 'Mérida', value: 995129, display: '995.1k', sub: '2010: 830.7k · +1.8% anual', highlight: true },
            { label: 'Kanasín', value: 141939, display: '141.9k', sub: '2010: 78.7k · +6.1% anual' },
            { label: 'Valladolid', value: 85460, display: '85.5k', sub: '2010: 74.2k · +1.4% anual' },
            { label: 'Tizimín', value: 80672, display: '80.7k', sub: '2010: 73.1k · +1.0% anual' },
            { label: 'Umán', value: 69147, display: '69.1k', sub: '2010: 51.0k · +3.1% anual' },
            { label: 'Progreso', value: 66008, display: '66.0k', sub: '2010: 54.0k · +2.0% anual' },
          ],
          note: 'Los 100 municipios restantes reúnen 882,543 habitantes distribuidos en más de 2,300 localidades según el {{ITER*}}.',
          source: sourceLabel,
          mapLayerId: 'pob_total',
        },
        {
          id: 'T03',
          axisId: 'demografia',
          badge: 'Edad mediana: 30 años',
          title: 'Estructura por edad y sexo de Yucatán',
          narrative: 'Las mujeres representan el 50.9% de la población (1,180,619) y los hombres el 49.1% (1,140,279), con un {{Índice de masculinidad*}} de 96.6 hombres por cada 100 mujeres. La base de la pirámide se angosta mientras crece el grupo adulto joven (20 a 39 años).',
          kpiValue: '50.9%',
          kpiUnit: 'mujeres · 49.1% hombres (Censo 2020)',
          chartType: 'pyramid',
          pyramid: [
            { group: '65+', men: 4.1, women: 4.6 },
            { group: '55–64', men: 4.4, women: 4.8 },
            { group: '45–54', men: 6.0, women: 6.4 },
            { group: '35–44', men: 7.1, women: 7.5 },
            { group: '25–34', men: 8.1, women: 8.3 },
            { group: '15–24', men: 8.4, women: 8.3 },
            { group: '0–14', men: 11.0, women: 11.0 },
          ],
          note: 'Porcentaje sobre la población total estatal. La población de 60 años y más ya supera el 12.6% del total.',
          source: sourceLabel,
          mapLayerId: 'pob_total',
        },
        {
          id: 'T04',
          axisId: 'demografia',
          badge: '+6.1% anual en Kanasín',
          title: 'Los municipios que más rápido crecieron',
          narrative: 'Entre 2010 y 2020 el crecimiento poblacional de Yucatán se concentró en la corona metropolitana de Mérida. Kanasín (+80.3% en la década), Conkal (+82.3%) y Umán (+35.6%) registraron tasas muy superiores al promedio estatal (+18.7%).',
          kpiValue: '+82.3%',
          kpiUnit: 'crecimiento decenal máximo (Conkal, 2010–2020)',
          municipalField: 'CREC_10_20',
          municipalUnit: '% variación poblacional 2010–2020',
          chartType: 'bar-horizontal',
          series: [
            { label: 'Conkal', value: 82.3, display: '+82.3%', sub: '9,143 → 16,671 hab.', highlight: true },
            { label: 'Kanasín', value: 80.3, display: '+80.3%', sub: '78,709 → 141,939 hab.', highlight: true },
            { label: 'Umán', value: 35.6, display: '+35.6%', sub: '50,993 → 69,147 hab.' },
            { label: 'Celestún', value: 22.8, display: '+22.8%', sub: '6,831 → 8,389 hab.' },
            { label: 'Progreso', value: 22.3, display: '+22.3%', sub: '53,958 → 66,008 hab.' },
            { label: 'Mérida', value: 19.8, display: '+19.8%', sub: '830,732 → 995,129 hab.' },
          ],
          note: 'Tasa de crecimiento acumulada entre los censos 2010 y 2020.',
          source: 'INEGI, Censos de Población y Vivienda 2010 y 2020',
          mapLayerId: 'crecimiento',
        },
      ],
    },
    {
      id: 'habitat',
      number: '02',
      title: { es: 'Vivienda y Hábitat', en: 'Housing & Habitat', maya: 'Otocho’ob yéetel Kajtalil' },
      color: '#B5503A',
      tint: '#F5ECE9',
      icon: 'home',
      cards: [
        {
          id: 'T05',
          axisId: 'habitat',
          badge: '3.5 hab. por vivienda',
          title: 'Cuántas viviendas particulares habitadas hay',
          narrative: 'Yucatán contabilizó 658,085 viviendas particulares habitadas en 2020, un incremento de 154 mil viviendas respecto a 2010. El tamaño promedio del hogar descendió de 3.9 a 3.5 ocupantes, reflejando familias más pequeñas y mayor demanda habitacional.',
          kpiValue: '658,085',
          kpiUnit: 'viviendas particulares habitadas (2020)',
          municipalField: 'TVIVPARHAB',
          municipalUnit: 'viviendas particulares habitadas (2020)',
          chartType: 'bar-time',
          chartHint: 'Explora la evolución del parque habitacional de Yucatán.',
          series: [
            { label: '1990', value: 273958, display: '273,958' },
            { label: '2000', value: 373284, display: '373,284' },
            { label: '2005', value: 441670, display: '441,670' },
            { label: '2010', value: 503106, display: '503,106' },
            { label: '2015', value: 572145, display: '572,145' },
            { label: '2020', value: 658085, display: '658,085' },
          ],
          note: 'Incluye viviendas particulares habitadas con moradores presentes en el levantamiento censal.',
          source: sourceLabel,
          mapLayerId: 'viviendas',
        },
        {
          id: 'T06',
          axisId: 'habitat',
          badge: 'Brecha rural-urbana',
          title: 'Acceso a servicios básicos en la vivienda',
          narrative: 'La cobertura de energía eléctrica alcanza 99.1% y el agua entubada 96.4% a nivel estatal. Sin embargo, el drenaje conectado a red o fosa séptica desciende por debajo de 65% en municipios rurales del Oriente y Centro, lo que representa un reto clave para el acuífero kárstico.',
          kpiValue: '96.4%',
          kpiUnit: 'de viviendas con disponibilidad de agua entubada',
          municipalField: 'AGUA_PCT',
          municipalUnit: '% viviendas con agua entubada en el municipio',
          chartType: 'stacked',
          segments: [
            { label: 'Energía eléctrica', value: 99.1, color: '#B5503A' },
            { label: 'Agua entubada', value: 96.4, color: '#D47A5E' },
            { label: 'Drenaje / fosa séptica', value: 89.2, color: '#7A532E' },
            { label: 'Piso firme (no tierra)', value: 97.6, color: '#495878' },
          ],
          note: 'Porcentaje sobre el total de viviendas particulares habitadas en 2020. Evita {{Hacinamiento*}} y mejora saneamiento del manto freático.',
          source: sourceLabel,
          mapLayerId: 'agua',
        },
        {
          id: 'T07',
          axisId: 'habitat',
          badge: '58.4% promedio estatal',
          title: 'Brecha de conectividad a internet en hogares',
          narrative: 'Mientras en Mérida 3 de cada 4 viviendas cuentan con internet (74.2%), en municipios del Oriente y Sur como Chemax (17.8%) o Sotuta (21.4%) el acceso en el hogar es cuatro veces menor. Cerrar esta brecha es decisivo para educación y teletrabajo.',
          kpiValue: '58.4%',
          kpiUnit: 'de viviendas con acceso a internet (2020)',
          municipalField: 'INTERNET_PCT',
          municipalUnit: '% viviendas con internet en el municipio',
          chartType: 'dot-range',
          rangeData: [
            { label: 'Noroeste (ZM Mérida)', min: 55.8, avg: 70.1, max: 74.2 },
            { label: 'Litoral Centro', min: 27.5, avg: 52.8, max: 65.4 },
            { label: 'Centro', min: 21.4, avg: 39.8, max: 49.6 },
            { label: 'Sur', min: 23.8, avg: 37.9, max: 45.7 },
            { label: 'Noreste', min: 25.9, avg: 36.2, max: 47.2 },
            { label: 'Oriente', min: 17.8, avg: 34.4, max: 48.2 },
            { label: 'Poniente', min: 29.4, avg: 36.1, max: 44.1 },
          ],
          note: 'Rango municipal (mínimo, promedio regional y máximo) del porcentaje de viviendas con internet.',
          source: sourceLabel,
          mapLayerId: 'internet',
        },
      ],
    },
    {
      id: 'ambiente',
      number: '03',
      title: { es: 'Territorio y Ambiente', en: 'Territory & Environment', maya: 'Lu’um yéetel K’áax' },
      color: '#1B8A5A',
      tint: '#E7F2EC',
      icon: 'leaf',
      cards: [
        {
          id: 'T08',
          axisId: 'ambiente',
          badge: '39,524 km² · 106 municipios',
          title: 'Extensión territorial y densidad poblacional',
          narrative: 'Yucatán ocupa el 2.0% del territorio nacional con una densidad promedio de 58.7 habitantes por km². El contraste es marcado: Kanasín y Mérida superan los 1,100 hab/km², mientras municipios costeros y del sur como Dzilam de Bravo o Santa Elena tienen menos de 10 hab/km².',
          kpiValue: '58.7',
          kpiUnit: 'habitantes por km² (promedio estatal)',
          municipalField: 'DENSIDAD',
          municipalUnit: 'habitantes por km² en el municipio',
          chartType: 'bar-horizontal',
          series: [
            { label: 'Kanasín', value: 1388.8, display: '1,389', sub: 'hab/km² · Mayor densidad', highlight: true },
            { label: 'Mérida', value: 1126.4, display: '1,126', sub: 'hab/km² · Núcleo urbano' },
            { label: 'Conkal', value: 263.4, display: '263', sub: 'hab/km² · Expansión norte' },
            { label: 'Umán', value: 195.2, display: '195', sub: 'hab/km² · Corredor industrial' },
            { label: 'Progreso', value: 153.4, display: '153', sub: 'hab/km² · Franja costera' },
            { label: 'Promedio estatal', value: 58.7, display: '58.7', sub: 'hab/km² · 106 municipios' },
          ],
          note: 'Calculada con base en el Marco Geoestadístico Nacional del INEGI y el Censo 2020.',
          source: 'INEGI, Marco Geoestadístico Nacional y Censo 2020',
          mapLayerId: 'densidad',
        },
        {
          id: 'T09',
          axisId: 'ambiente',
          badge: '378 km de litoral',
          title: 'Áreas Naturales Protegidas y corredores costeros',
          narrative: 'El estado resguarda ecosistemas clave como las reservas de la biosfera Ría Celestún y Ría Lagartos, la reserva estatal El Palmar, Dzilam y el Anillo de Cenotes —fundamental para la recarga hídrica subterránea de toda la península.',
          kpiValue: '17.4%',
          kpiUnit: 'de la superficie estatal bajo algún esquema de conservación',
          chartType: 'stacked',
          segments: [
            { label: 'Selva baja y mediana', value: 64.2, color: '#1B8A5A' },
            { label: 'Uso agropecuario / pastizal', value: 22.8, color: '#9A6B22' },
            { label: 'Manglar, petenes y humedales', value: 7.9, color: '#2C6B74' },
            { label: 'Asentamientos humanos', value: 5.1, color: '#7A532E' },
          ],
          note: 'Distribución indicativa de cobertura de suelo y vegetación (Serie VII INEGI). Puedes agregar tu capa de ANP en data/raw/cartografia/.',
          source: 'INEGI Uso de Suelo y Vegetación / SDS Yucatán',
          mapLayerId: 'densidad',
        },
        {
          id: 'T10',
          axisId: 'ambiente',
          badge: 'Anillo de Cenotes',
          title: 'Suelo kárstico y vulnerabilidad del acuífero',
          narrative: 'Yucatán carece de ríos superficiales: el 100% del agua potable proviene del manto freático subterráneo en roca caliza altamente permeable. Monitorear el drenaje y la expansión urbana en cada {{AGEB*}} resulta indispensable para proteger el agua subterránea.',
          kpiValue: '3,000+',
          kpiUnit: 'cenotes y dolinas registrados en el estado',
          chartType: 'bar-time',
          chartHint: 'Cobertura estatal de drenaje sanitario (1990–2020) como indicador de protección hídrica.',
          series: [
            { label: '1990', value: 45.2, display: '45.2%' },
            { label: '2000', value: 62.1, display: '62.1%' },
            { label: '2010', value: 79.4, display: '79.4%' },
            { label: '2015', value: 84.8, display: '84.8%' },
            { label: '2020', value: 89.2, display: '89.2%' },
          ],
          note: 'Porcentaje de viviendas particulares habitadas que disponen de drenaje o fosa séptica.',
          source: 'INEGI Censos 1990–2020 / CONAGUA',
          mapLayerId: 'agua',
        },
      ],
    },
    {
      id: 'movilidad',
      number: '04',
      title: { es: 'Movilidad y Conectividad', en: 'Mobility & Connectivity', maya: 'Xíimbal yéetel Béejo’ob' },
      color: '#2C6B74',
      tint: '#E7F0F2',
      icon: 'bike',
      cards: [
        {
          id: 'T11',
          axisId: 'movilidad',
          badge: 'Sistema Va y Ven + Tren Maya',
          title: 'Tenencia de vehículos y movilidad en hogares',
          narrative: 'En Yucatán, el 43.8% de las viviendas dispone de automóvil o camioneta y el 24.5% cuenta con motocicleta —vehículo predominante en cabeceras municipales del interior—, mientras que el 38.2% utiliza bicicleta en trayectos cotidianos.',
          kpiValue: '43.8%',
          kpiUnit: 'de viviendas con automóvil o camioneta (2020)',
          chartType: 'stacked',
          segments: [
            { label: 'Automóvil o camioneta', value: 43.8, color: '#2C6B74' },
            { label: 'Bicicleta como transporte', value: 38.2, color: '#1B8A5A' },
            { label: 'Motocicleta o motoneta', value: 24.5, color: '#B5503A' },
            { label: 'Sin vehículo motorizado', value: 39.4, color: '#495878' },
          ],
          note: 'Las categorías no son mutuamente excluyentes: un hogar puede disponer de más de un modo de transporte.',
          source: sourceLabel,
          mapLayerId: 'internet',
        },
        {
          id: 'T12',
          axisId: 'movilidad',
          badge: '11 municipios conurbados',
          title: 'Viajes metropolitanos diarios hacia Mérida',
          narrative: 'La integración funcional entre Mérida, Kanasín, Umán, Conkal, Progreso y Ucú genera cientos de miles de desplazamientos diarios por trabajo y estudio, concentrando la mayor demanda de transporte público y ciclovías.',
          kpiValue: '1.32 M',
          kpiUnit: 'habitantes en la Zona Metropolitana de Mérida',
          chartType: 'bar-horizontal',
          series: [
            { label: 'Mérida', value: 995129, display: '995.1k', sub: 'Núcleo laboral y de servicios', highlight: true },
            { label: 'Kanasín', value: 141939, display: '141.9k', sub: 'Mayor flujo diario oriente' },
            { label: 'Umán', value: 69147, display: '69.1k', sub: 'Corredor industrial suroeste' },
            { label: 'Progreso', value: 66008, display: '66.0k', sub: 'Eje portuario y costero norte' },
            { label: 'Conkal', value: 16671, display: '16.7k', sub: 'Corredor residencial noreste' },
          ],
          note: 'Delimitación de la {{Zona Metropolitana*}} de Mérida con datos del Censo 2020.',
          source: 'INEGI / SEDATU / CONAPO, Metrópolis de México 2020',
          mapLayerId: 'crecimiento',
        },
        {
          id: 'T13',
          axisId: 'movilidad',
          badge: 'Puerto de Altura + Aeropuerto',
          title: 'Nodos logísticos y conectividad regional',
          narrative: 'Yucatán articula su conectividad mediante el Puerto de Progreso, el Aeropuerto Internacional de Mérida (más de 3.6 millones de pasajeros anuales), la red carretera radial y las estaciones ferroviarias del corredor peninsular.',
          kpiValue: '12,480',
          kpiUnit: 'kilómetros de red carretera federal, estatal y rural',
          chartType: 'bar-time',
          chartHint: 'Evolución de pasajeros aéreos anuales en Mérida (millones).',
          series: [
            { label: '2016', value: 1.97, display: '1.97 M' },
            { label: '2018', value: 2.45, display: '2.45 M' },
            { label: '2019', value: 2.79, display: '2.79 M' },
            { label: '2021', value: 2.08, display: '2.08 M' },
            { label: '2022', value: 3.08, display: '3.08 M' },
            { label: '2023', value: 3.67, display: '3.67 M' },
          ],
          note: 'Cifras de tráfico total de pasajeros (ASUR / AFAC) e inventario vial INEGI.',
          source: 'INEGI Red Nacional de Caminos / AFAC',
          mapLayerId: 'pob_total',
        },
      ],
    },
    {
      id: 'bienestar',
      number: '05',
      title: { es: 'Bienestar y Educación', en: 'Wellbeing & Education', maya: 'Toj Óolal yéetel Kaambal' },
      color: '#495878',
      tint: '#EBEEF4',
      icon: 'shield',
      cards: [
        {
          id: 'T14',
          axisId: 'bienestar',
          badge: '9.6 años promedio estatal',
          title: 'Grado promedio de escolaridad por municipio',
          narrative: 'La población de 15 años y más en Yucatán alcanza un {{Grado de escolaridad*}} de 9.6 años (equivalente a poco más de secundaria concluida). Mérida supera los 11.4 años, mientras municipios rurales del Oriente registran entre 6.4 y 7.5 años.',
          kpiValue: '9.6',
          kpiUnit: 'años promedio de escolaridad (15+ años)',
          municipalField: 'GRAPROES',
          municipalUnit: 'años promedio de escolaridad en el municipio',
          chartType: 'dot-range',
          rangeData: [
            { label: 'Noroeste (ZM Mérida)', min: 9.5, avg: 10.6, max: 11.4 },
            { label: 'Litoral Centro', min: 7.7, avg: 8.8, max: 9.9 },
            { label: 'Centro', min: 7.3, avg: 8.5, max: 9.4 },
            { label: 'Sur', min: 7.6, avg: 8.2, max: 8.9 },
            { label: 'Poniente', min: 7.9, avg: 8.2, max: 8.6 },
            { label: 'Noreste', min: 7.5, avg: 8.1, max: 8.5 },
            { label: 'Oriente', min: 6.4, avg: 7.8, max: 9.2 },
          ],
          note: 'Brecha regional del indicador GRAPROES (INEGI Censo 2020).',
          source: sourceLabel,
          mapLayerId: 'escolaridad',
        },
        {
          id: 'T15',
          axisId: 'bienestar',
          badge: '77.1% con afiliación',
          title: 'Afiliación a servicios de salud en Yucatán',
          narrative: 'Más de tres cuartas partes de la población yucateca (77.1%) declaró estar afiliada a alguna institución de salud pública o privada en 2020. IMSS e INSABI/IMSS-Bienestar concentran la mayor cobertura en el estado.',
          kpiValue: '77.1%',
          kpiUnit: 'de la población con afiliación a servicios de salud',
          municipalField: 'SALUD_PCT',
          municipalUnit: '% población afiliada a servicios de salud',
          chartType: 'stacked',
          segments: [
            { label: 'IMSS', value: 44.6, color: '#495878' },
            { label: 'INSABI / Servicios Estatales', value: 24.3, color: '#1B8A5A' },
            { label: 'ISSSTE / Pemex / Sedena', value: 6.1, color: '#2C6B74' },
            { label: 'Seguro privado / otro', value: 2.1, color: '#9A6B22' },
            { label: 'Sin afiliación', value: 22.9, color: '#B5503A' },
          ],
          note: 'Distribución porcentual de la población total según condición de afiliación a servicios de salud.',
          source: sourceLabel,
          mapLayerId: 'salud',
        },
        {
          id: 'T16',
          axisId: 'bienestar',
          badge: 'Reducción histórica',
          title: 'Evolución de la alfabetización en el estado',
          narrative: 'La tasa de alfabetización en población de 15 años y más subió de 84.1% en 1990 a 94.0% en 2020. Persiste el desafío en población adulta mayor hablante monolingüe o bilingüe de municipios rurales.',
          kpiValue: '94.0%',
          kpiUnit: 'población de 15 años y más alfabeta (2020)',
          chartType: 'bar-time',
          chartHint: 'Porcentaje de población alfabeta de 15 años y más.',
          series: [
            { label: '1990', value: 84.1, display: '84.1%' },
            { label: '2000', value: 87.6, display: '87.6%' },
            { label: '2010', value: 90.7, display: '90.7%' },
            { label: '2015', value: 92.5, display: '92.5%' },
            { label: '2020', value: 94.0, display: '94.0%' },
          ],
          note: 'Cifras censales de población de 15 años y más que sabe leer y escribir un recado.',
          source: 'INEGI, Censos de Población y Vivienda 1990–2020',
          mapLayerId: 'escolaridad',
        },
      ],
    },
    {
      id: 'economia',
      number: '06',
      title: { es: 'Economía y Empleo', en: 'Economy & Jobs', maya: 'Meyaj yéetel Taak’in' },
      color: '#9A6B22',
      tint: '#F5EFE2',
      icon: 'briefcase',
      cards: [
        {
          id: 'T17',
          axisId: 'economia',
          badge: '62.8% tasa de participación',
          title: 'Población Económicamente Activa (PEA)',
          narrative: 'En 2020, el 62.8% de la población de 12 años y más en Yucatán formaba parte de la {{PEA*}}, con una tasa de ocupación de 98.4% sobre la PEA. Los servicios, el comercio y la manufactura ligera impulsan el empleo estatal.',
          kpiValue: '1,185,432',
          kpiUnit: 'personas económicamente activas (2020)',
          municipalField: 'PEA_PCT',
          municipalUnit: '% tasa de participación económica (12+ años)',
          chartType: 'bar-horizontal',
          series: [
            { label: 'Kanasín', value: 65.8, display: '65.8%', sub: 'Alta inserción metropolitana', highlight: true },
            { label: 'Mérida', value: 64.9, display: '64.9%', sub: 'Servicios, comercio e industria' },
            { label: 'Conkal', value: 64.7, display: '64.7%', sub: 'Empleo metropolitano' },
            { label: 'Umán', value: 64.1, display: '64.1%', sub: 'Parques industriales' },
            { label: 'Progreso', value: 63.2, display: '63.2%', sub: 'Logística portuaria y pesca' },
            { label: 'Promedio Yucatán', value: 62.8, display: '62.8%', sub: '106 municipios' },
          ],
          note: 'Porcentaje de la población de 12 años y más que trabajó o buscó trabajo en la semana de referencia.',
          source: sourceLabel,
          mapLayerId: 'pea',
        },
        {
          id: 'T18',
          axisId: 'economia',
          badge: '115,000+ unidades DENUE',
          title: 'Composición sectorial de la economía estatal',
          narrative: 'El sector terciario (comercio, servicios profesionales, logística, turismo y salud) aporta más de dos terceras partes del PIB estatal, complementado por manufactura aeroespacial/alimentaria y producción agropecuaria (porcicultura, apicultura y cítricos del Sur).',
          kpiValue: '68.4%',
          kpiUnit: 'participación del sector servicios y comercio en el PIB',
          chartType: 'stacked',
          segments: [
            { label: 'Comercio y servicios (Terciario)', value: 68.4, color: '#9A6B22' },
            { label: 'Industria y construcción (Secundario)', value: 27.5, color: '#7A532E' },
            { label: 'Agropecuario y pesca (Primario)', value: 4.1, color: '#1B8A5A' },
          ],
          note: 'Estructura del Producto Interno Bruto por Entidad Federativa (PIBE). Compatible con insumos DENUE en data/raw/inegi/.',
          source: 'INEGI, Sistema de Cuentas Nacionales (PIBE) y DENUE',
          mapLayerId: 'pea',
        },
        {
          id: 'T19',
          axisId: 'economia',
          badge: 'Comparativo peninsular',
          title: 'Dinamismo demográfico y económico en la Península',
          narrative: 'Yucatán funciona como el principal centro educativo, hospitalario, logístico y de servicios de la Península de Yucatán, complementando el perfil turístico de Quintana Roo y el perfil energético-agropecuario de Campeche.',
          kpiValue: '2.32 M',
          kpiUnit: 'habitantes · mayor población de la Península (2020)',
          chartType: 'bar-horizontal',
          series: [
            { label: 'Yucatán', value: 2320898, display: '2.32 M', sub: '106 municipios · Centro de servicios', highlight: true },
            { label: 'Quintana Roo', value: 1857985, display: '1.86 M', sub: '11 municipios · Polo turístico' },
            { label: 'Campeche', value: 928363, display: '0.93 M', sub: '13 municipios · Litoral poniente' },
          ],
          note: 'Comparativa poblacional oficial del Censo de Población y Vivienda 2020 en los tres estados peninsulares.',
          source: 'INEGI, Censo de Población y Vivienda 2020',
          mapLayerId: 'pob_total',
        },
      ],
    },
    {
      id: 'cultura',
      number: '07',
      title: { es: 'Lengua Maya, Cultura y Turismo', en: 'Maya Language, Culture & Tourism', maya: 'Maaya T’aan yéetel Miatsil' },
      color: '#8F3D5E',
      tint: '#F4EBF0',
      icon: 'sun',
      cards: [
        {
          id: 'T20',
          axisId: 'cultura',
          badge: '2º lugar nacional en % HLI',
          title: 'Hablantes de lengua maya en Yucatán',
          narrative: 'En 2020 se contabilizaron 525,092 personas de 3 años y más hablantes de lengua indígena (23.7% del estado), de las cuales más del 98% habla maya yucateco (<em>Maaya t’aan</em>). En municipios del Oriente como Chemax (83.6%) y Chichimilá (81.4%), es la lengua viva cotidiana.',
          kpiValue: '23.7%',
          kpiUnit: 'de la población de 3+ años habla lengua indígena (525,092 personas)',
          municipalField: 'MAYA_PCT',
          municipalUnit: '% hablantes de lengua maya en el municipio',
          chartType: 'bar-horizontal',
          series: [
            { label: 'Chemax', value: 83.6, display: '83.6%', sub: 'Oriente · Mayor proporción', highlight: true },
            { label: 'Chichimilá', value: 81.4, display: '81.4%', sub: 'Oriente' },
            { label: 'Tinum', value: 72.5, display: '72.5%', sub: 'Oriente (zona Chichén Itzá)' },
            { label: 'Sotuta', value: 68.4, display: '68.4%', sub: 'Centro' },
            { label: 'Espita', value: 67.2, display: '67.2%', sub: 'Noreste' },
            { label: 'Promedio Yucatán', value: 23.7, display: '23.7%', sub: '525,092 hablantes totales' },
          ],
          note: 'Indicador P3YM_HLI del Censo 2020. Además, más del 65% de la población estatal se autoadscribe como maya.',
          source: sourceLabel,
          mapLayerId: 'maya',
        },
        {
          id: 'T21',
          axisId: 'cultura',
          badge: '7 Pueblos Mágicos',
          title: 'Patrimonio cultural, arqueológico y Pueblos Mágicos',
          narrative: 'Yucatán cuenta con dos sitios Patrimonio Mundial de la UNESCO (Chichén Itzá y Uxmal), 17 zonas arqueológicas abiertas al público y 7 Pueblos Mágicos: Izamal, Valladolid, Sisal, Maní, Espita, Motul y Tekax.',
          kpiValue: '7',
          kpiUnit: 'Pueblos Mágicos y 17 zonas arqueológicas abiertas',
          chartType: 'bar-time',
          chartHint: 'Visitantes anuales a zonas arqueológicas de Yucatán (millones, INAH).',
          series: [
            { label: '2017', value: 3.15, display: '3.15 M' },
            { label: '2018', value: 3.28, display: '3.28 M' },
            { label: '2019', value: 3.04, display: '3.04 M' },
            { label: '2021', value: 1.98, display: '1.98 M' },
            { label: '2022', value: 3.19, display: '3.19 M' },
            { label: '2023', value: 3.12, display: '3.12 M' },
          ],
          note: 'Chichén Itzá concentra cerca del 75% de las visitas arqueológicas totales en la entidad.',
          source: 'INAH Estadística de Visitantes / SEFOTUR Yucatán',
          mapLayerId: 'maya',
        },
        {
          id: 'T22',
          axisId: 'cultura',
          badge: 'Diversidad regional',
          title: 'Distribución regional de la identidad maya',
          narrative: 'La presencia de hablantes de lengua maya varía de forma marcada entre las siete regiones del estado: supera el 60% en Oriente y Sur, ronda el 40% en el Centro y desciende en el corredor metropolitano y costero.',
          kpiValue: '525k',
          kpiUnit: 'hablantes de lengua maya en los 106 municipios',
          chartType: 'dot-range',
          rangeData: [
            { label: 'Oriente', min: 55.2, avg: 73.2, max: 83.6 },
            { label: 'Sur', min: 48.9, avg: 59.1, max: 66.2 },
            { label: 'Centro', min: 29.7, avg: 45.9, max: 68.4 },
            { label: 'Noreste', min: 12.1, avg: 40.5, max: 67.2 },
            { label: 'Poniente', min: 11.4, avg: 33.4, max: 52.3 },
            { label: 'Litoral Centro', min: 7.9, avg: 22.2, max: 37.9 },
            { label: 'Noroeste (ZM Mérida)', min: 10.6, avg: 15.5, max: 20.4 },
          ],
          note: 'Rango mínimo, promedio y máximo de % de población de 3 años y más hablante de lengua indígena por región.',
          source: sourceLabel,
          mapLayerId: 'maya',
        },
      ],
    },
  ];

  const glossary = {
    'Zona Metropolitana': 'Conjunto de municipios que comparten una continuidad urbana y alta interacción laboral y cotidiana alrededor de una ciudad central (en Yucatán: Mérida, Kanasín, Umán, Conkal, Progreso, Ucú y municipios aledaños).',
    'ITER': 'Integración Territorial: conjunto de datos del INEGI con los principales resultados del Censo de Población y Vivienda desagregados hasta nivel localidad.',
    'Índice de masculinidad': 'Número de hombres por cada 100 mujeres en una población determinada. Un valor menor a 100 indica mayoría femenina.',
    'Hacinamiento': 'Condición habitacional en la que habitan más de 2.5 personas por cuarto dormitorio en una vivienda particular.',
    'AGEB': 'Área Geoestadística Básica: unidad territorial fundamental del Marco Geoestadístico del INEGI usada para organizar información censal urbana (grupos de manzanas) y rural.',
    'Grado de escolaridad': 'Número promedio de años aprobados en el Sistema Educativo Nacional por la población de 15 años y más (6 = primaria, 9 = secundaria, 12 = preparatoria).',
    'PEA': 'Población Económicamente Activa: personas de 12 años y más que durante la semana de referencia trabajaron o buscaron activamente un empleo.',
  };

  return {
    meta: {
      stateName: 'Yucatán',
      cveEnt: '31',
      totalMunicipiosOficial: 106,
      loadedMunicipios: municipiosList.length,
      sourceMode: sourceLabel.includes('muestra') ? 'muestra' : 'oficial',
      updatedAt: new Date().toISOString(),
    },
    municipalities: municipiosList.map((m) => ({
      CVEGEO: m.cvegeo || m.CVEGEO,
      CVE_MUN: m.cve_mun || m.CVE_MUN,
      NOMGEO: m.nombre || m.NOMGEO,
      REGION: m.region || m.REGION || 'Yucatán',
      POBTOT: m.pob2020 ?? m.POBTOT ?? 0,
      POB2010: m.pob2010 ?? m.POB2010 ?? null,
      CREC_10_20: m.CREC_10_20 ?? (m.pob2010 ? Number((((m.pob2020 - m.pob2010) / m.pob2010) * 100).toFixed(1)) : null),
      MAYA_PCT: m.maya_pct ?? m.MAYA_PCT ?? 0,
      GRAPROES: m.escolaridad ?? m.GRAPROES ?? 0,
      TVIVPARHAB: m.viviendas ?? m.TVIVPARHAB ?? 0,
      INTERNET_PCT: m.internet_pct ?? m.INTERNET_PCT ?? 0,
      AGUA_PCT: m.agua_pct ?? m.AGUA_PCT ?? 0,
      DRENAJE_PCT: m.drenaje_pct ?? m.DRENAJE_PCT ?? 0,
      SALUD_PCT: m.salud_pct ?? m.SALUD_PCT ?? 0,
      PEA_PCT: m.pea_pct ?? m.PEA_PCT ?? 0,
      DENSIDAD: m.densidad ?? m.DENSIDAD ?? 0,
    })),
    glossary,
    axes,
  };
}

export function buildCatalog(indicators, mapLayersMeta) {
  const cards = [];
  for (const axis of indicators.axes) {
    for (const card of axis.cards) {
      const approxBytes = Buffer.byteLength(JSON.stringify(card.series || card.pyramid || card.segments || card.rangeData || []), 'utf8') + 640;
      cards.push({
        id: card.id,
        axisId: axis.id,
        axisNumber: axis.number,
        axisTitle: axis.title.es,
        title: card.title,
        source: card.source,
        format: 'CSV',
        sizeBytes: approxBytes,
        downloadUrl: `/api/download/card/${card.id}`,
      });
    }
  }

  return {
    updatedAt: new Date().toISOString(),
    license: 'CC BY 4.0',
    totalCards: cards.length,
    totalLayers: mapLayersMeta.length,
    cards,
    layers: mapLayersMeta,
  };
}

function main() {
  const munGeo = buildVoronoiClippedMunicipios();
  const locGeo = buildLocalidadesLayer();
  const regGeo = buildRegionesLayer();

  const munPath = path.join(PROCESSED_DIR, 'municipios.geojson');
  const locPath = path.join(LAYERS_DIR, 'localidades_principales.geojson');
  const regPath = path.join(LAYERS_DIR, 'contorno_yucatan.geojson');

  fs.writeFileSync(munPath, JSON.stringify(munGeo));
  fs.writeFileSync(locPath, JSON.stringify(locGeo));
  fs.writeFileSync(regPath, JSON.stringify(regGeo));

  const indicators = buildIndicatorsData(SAMPLE_MUNICIPALITIES);
  fs.writeFileSync(path.join(PROCESSED_DIR, 'indicators.json'), JSON.stringify(indicators, null, 2));

  const layersMeta = [
    {
      id: 'municipios',
      name: 'Municipios de Yucatán (con atributos INEGI)',
      category: 'Marco Geoestadístico',
      geometryType: 'Polígonos',
      features: munGeo.features.length,
      format: 'GeoJSON',
      sizeBytes: fs.statSync(munPath).size,
      downloadUrl: '/api/download/layer/municipios',
      file: 'municipios.geojson',
    },
    {
      id: 'localidades_principales',
      name: 'Localidades urbanas principales de Yucatán',
      category: 'Asentamientos humanos',
      geometryType: 'Puntos',
      features: locGeo.features.length,
      format: 'GeoJSON',
      sizeBytes: fs.statSync(locPath).size,
      downloadUrl: '/api/download/layer/localidades_principales',
      file: 'layers/localidades_principales.geojson',
    },
    {
      id: 'contorno_yucatan',
      name: 'Límite estatal de Yucatán',
      category: 'Marco Geoestadístico',
      geometryType: 'Polígono',
      features: regGeo.features.length,
      format: 'GeoJSON',
      sizeBytes: fs.statSync(regPath).size,
      downloadUrl: '/api/download/layer/contorno_yucatan',
      file: 'layers/contorno_yucatan.geojson',
    },
  ];

  const catalog = buildCatalog(indicators, layersMeta);
  fs.writeFileSync(path.join(PROCESSED_DIR, 'catalog.json'), JSON.stringify(catalog, null, 2));

  console.log(`✓ Muestra de Yucatán generada en data/processed/:`);
  console.log(`  - ${munGeo.features.length} polígonos municipales`);
  console.log(`  - ${locGeo.features.length} localidades principales`);
  console.log(`  - ${catalog.totalCards} tarjetas de indicadores en ${indicators.axes.length} ejes`);
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  main();
}
