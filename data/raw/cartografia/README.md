# Carpeta de Cartografía del INEGI (`data/raw/cartografia/`)

Coloca aquí las capas vectoriales del **Marco Geoestadístico del INEGI** (u otras capas cartográficas de Yucatán).

## Formatos soportados automáticamente por `npm run procesar-datos`

1. **Shapefile del INEGI (recomendado)**
   - Sube juntos los archivos con el mismo nombre base: `.shp`, `.dbf`, `.shx`, `.prj` y `.cpg`.
   - Nombres estándar del Marco Geoestadístico de Yucatán (entidad `31`):
     - `31mun.shp` (+ `.dbf`, `.shx`, `.prj`, `.cpg`) → **106 municipios de Yucatán** (capa principal).
     - `31l.shp` o `31lpr.shp` → **Localidades** (polígonos o puntos).
     - `31a.shp` → **AGEB urbanas** (opcional, para zoom urbano).
     - `31ent.shp` → **Contorno estatal** (opcional).
   - **Reproyección automática**: si tu Shapefile viene en la proyección nativa del INEGI (`ITRF2008 / Mexico ITRF2008 LCC`, EPSG:6372) o UTM 16N (`EPSG:32616`), el script lo detecta automáticamente mediante el archivo `.prj` y lo reproyecta a **WGS84 (`EPSG:4326`)** listo para el mapa web.

2. **GeoJSON (`.geojson` o `.json`)**
   - Ejemplo: `31mun.geojson`, `municipios_yucatan.geojson`, `agebs_merida.geojson`, `areas_naturales.geojson`.
   - Cualquier archivo `.geojson` adicional en esta carpeta se publica automáticamente como capa disponible en el módulo **02 El Territorio** y en el catálogo de **Datos Abiertos**.

## Cómo actualizar el portal después de subir archivos

```bash
npm run procesar-datos
```
