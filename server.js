import express from 'express';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import archiver from 'archiver';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PROCESSED_DIR = path.join(__dirname, 'data', 'processed');
const LAYERS_DIR = path.join(PROCESSED_DIR, 'layers');
const PUBLIC_DIR = path.join(__dirname, 'public');
const LEAFLET_DIST = path.join(__dirname, 'node_modules', 'leaflet', 'dist');

const app = express();
const PORT = Number(process.env.PORT) || 8080;
const HOST = process.env.K_SERVICE ? '0.0.0.0' : '127.0.0.1';

function readJSON(filePath) {
  return JSON.parse(fs.readFileSync(filePath, 'utf8'));
}

function escapeCsv(val) {
  const str = String(val ?? '');
  if (str.includes(',') || str.includes('"') || str.includes('\n')) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

function cardToCsv(card, axisTitle) {
  const lines = [];
  lines.push(`# Datos Yucatan - ${card.id}: ${card.title}`);
  lines.push(`# Eje: ${axisTitle}`);
  lines.push(`# Fuente: ${card.source}`);

  if (card.series) {
    lines.push('etiqueta,valor,formato,detalle');
    for (const row of card.series) {
      lines.push([row.label, row.value, row.display || row.value, row.sub || ''].map(escapeCsv).join(','));
    }
  } else if (card.pyramid) {
    lines.push('grupo_edad,hombres_pct,mujeres_pct');
    for (const row of card.pyramid) {
      lines.push([row.group, row.men, row.women].map(escapeCsv).join(','));
    }
  } else if (card.segments) {
    lines.push('categoria,porcentaje');
    for (const row of card.segments) {
      lines.push([row.label, row.value].map(escapeCsv).join(','));
    }
  } else if (card.rangeData) {
    lines.push('region,minimo,promedio,maximo');
    for (const row of card.rangeData) {
      lines.push([row.label, row.min, row.avg, row.max].map(escapeCsv).join(','));
    }
  }
  return '\uFEFF' + lines.join('\n') + '\n';
}

function resolveLayerFile(layerId) {
  const safeId = String(layerId || '').replace(/[^a-zA-Z0-9_-]/g, '');
  if (safeId === 'municipios') {
    const p = path.join(PROCESSED_DIR, 'municipios.geojson');
    return fs.existsSync(p) ? p : null;
  }
  const p = path.join(LAYERS_DIR, `${safeId}.geojson`);
  return fs.existsSync(p) ? p : null;
}

app.use('/vendor/leaflet', express.static(LEAFLET_DIST, { maxAge: '7d' }));
app.use(express.static(PUBLIC_DIR));

app.get('/api/status', (_req, res) => {
  try {
    const indicators = readJSON(path.join(PROCESSED_DIR, 'indicators.json'));
    const catalog = readJSON(path.join(PROCESSED_DIR, 'catalog.json'));
    res.json({
      ok: true,
      sourceMode: indicators.meta.sourceMode,
      loadedMunicipios: indicators.meta.loadedMunicipios,
      totalCards: catalog.totalCards,
      totalLayers: catalog.totalLayers,
      updatedAt: indicators.meta.updatedAt,
    });
  } catch (err) {
    res.status(500).json({ ok: false, error: 'Datos procesados no disponibles' });
  }
});

app.get('/api/indicators', (_req, res) => {
  try {
    res.json(readJSON(path.join(PROCESSED_DIR, 'indicators.json')));
  } catch (err) {
    res.status(500).json({ error: 'No se pudieron cargar los indicadores' });
  }
});

app.get('/api/catalog', (_req, res) => {
  try {
    res.json(readJSON(path.join(PROCESSED_DIR, 'catalog.json')));
  } catch (err) {
    res.status(500).json({ error: 'No se pudo cargar el catálogo de datos abiertos' });
  }
});

app.get('/api/layers/:id', (req, res) => {
  const filePath = resolveLayerFile(req.params.id);
  if (!filePath) return res.status(404).json({ error: 'Capa no encontrada' });
  res.setHeader('Content-Type', 'application/geo+json; charset=utf-8');
  fs.createReadStream(filePath).pipe(res);
});

app.get('/api/download/card/:id', (req, res) => {
  try {
    const indicators = readJSON(path.join(PROCESSED_DIR, 'indicators.json'));
    for (const axis of indicators.axes) {
      const card = axis.cards.find((c) => c.id === req.params.id);
      if (card) {
        const csv = cardToCsv(card, axis.title.es);
        res.setHeader('Content-Type', 'text/csv; charset=utf-8');
        res.setHeader('Content-Disposition', `attachment; filename="${card.id}_datos_yucatan.csv"`);
        return res.send(csv);
      }
    }
    res.status(404).json({ error: 'Tarjeta no encontrada' });
  } catch (err) {
    res.status(500).json({ error: 'Error generando CSV' });
  }
});

app.get('/api/download/layer/:id', (req, res) => {
  const filePath = resolveLayerFile(req.params.id);
  if (!filePath) return res.status(404).json({ error: 'Capa no encontrada' });
  const safeId = req.params.id.replace(/[^a-zA-Z0-9_-]/g, '');
  res.setHeader('Content-Type', 'application/geo+json; charset=utf-8');
  res.setHeader('Content-Disposition', `attachment; filename="${safeId}_yucatan.geojson"`);
  fs.createReadStream(filePath).pipe(res);
});

app.get('/api/download/catalog.csv', (_req, res) => {
  try {
    const catalog = readJSON(path.join(PROCESSED_DIR, 'catalog.json'));
    const lines = ['tipo,id,categoria,titulo,formato,tamano_bytes,fuente'];
    for (const c of catalog.cards) {
      lines.push(['tarjeta', c.id, c.axisTitle, c.title, c.format, c.sizeBytes, c.source].map(escapeCsv).join(','));
    }
    for (const l of catalog.layers) {
      lines.push(['capa', l.id, l.category, l.name, l.format, l.sizeBytes, 'INEGI / Datos Yucatán'].map(escapeCsv).join(','));
    }
    res.setHeader('Content-Type', 'text/csv; charset=utf-8');
    res.setHeader('Content-Disposition', 'attachment; filename="catalogo_datos_yucatan.csv"');
    res.send('\uFEFF' + lines.join('\n') + '\n');
  } catch (err) {
    res.status(500).json({ error: 'Error generando catálogo' });
  }
});

app.get('/api/download/bundle', (req, res) => {
  try {
    const indicators = readJSON(path.join(PROCESSED_DIR, 'indicators.json'));
    const catalog = readJSON(path.join(PROCESSED_DIR, 'catalog.json'));

    const mode = req.query.type || 'custom';
    const selectedCards = req.query.cards ? String(req.query.cards).split(',').filter(Boolean) : [];
    const selectedLayers = req.query.layers ? String(req.query.layers).split(',').filter(Boolean) : [];

    const zipName =
      mode === 'cards'
        ? 'datos_yucatan_tarjetas.zip'
        : mode === 'layers'
          ? 'datos_yucatan_capas_geojson.zip'
          : 'datos_yucatan_paquete.zip';

    res.setHeader('Content-Type', 'application/zip');
    res.setHeader('Content-Disposition', `attachment; filename="${zipName}"`);

    const archive = archiver('zip', { zlib: { level: 6 } });
    archive.on('error', (err) => {
      if (!res.headersSent) res.status(500).end();
      console.error('Zip error:', err);
    });
    archive.pipe(res);

    const includeCards = mode === 'cards' ? catalog.cards.map((c) => c.id) : selectedCards;
    const includeLayers = mode === 'layers' ? catalog.layers.map((l) => l.id) : selectedLayers;

    for (const axis of indicators.axes) {
      for (const card of axis.cards) {
        if (includeCards.includes(card.id)) {
          archive.append(cardToCsv(card, axis.title.es), { name: `tarjetas/${card.id}.csv` });
        }
      }
    }

    for (const layerId of includeLayers) {
      const fp = resolveLayerFile(layerId);
      if (fp) {
        archive.file(fp, { name: `capas/${layerId}.geojson` });
      }
    }

    archive.append(
      'Datos Abiertos — Portal Datos Yucatán\nLicencia: CC BY 4.0\nFuentes base: INEGI (Censo de Población y Vivienda 2020, Marco Geoestadístico y ATUS 2024–2025), CONEVAL y SESNSP (Incidencia Delictiva 2023–2025)\n',
      { name: 'LEEME_LICENCIA.txt' }
    );

    archive.finalize();
  } catch (err) {
    console.error(err);
    if (!res.headersSent) res.status(500).json({ error: 'Error al empacar descarga' });
  }
});

// SPA routes (sin módulo "El Recorrido")
app.get(['/', '/temas', '/mapa'], (_req, res) => {
  res.sendFile(path.join(PUBLIC_DIR, 'index.html'));
});

app.listen(PORT, HOST, () => {
  console.log(`Datos Yucatán listo en http://localhost:${PORT}`);
});
