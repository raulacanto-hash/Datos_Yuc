# Datos Yucatán — Biblioteca de Indicadores y Visor Territorial

Portal editorial de indicadores socioeconómicos, datos abiertos del INEGI y cartografía interactiva para el **Estado de Yucatán** (vista estatal y por municipio).

## Módulos

- **`01 Las Claves` (`/temas`)**: Biblioteca editorial de indicadores organizada en 7 ejes temáticos, con tarjetas narrativas, cifras destacadas, gráficas interactivas, glosario contextual, filtro estatal/municipal y descarga directa de datos.
- **`02 El Territorio` (`/mapa`)**: Visor cartográfico interactivo con capas temáticas coropléticas, panel de capas activas, selector de mapas base (Claro, Oscuro, Satélite y Vector), leyenda dinámica, ficha municipal y tabla de atributos.
- **Datos Abiertos**: Modal de descarga por lotes en CSV, GeoJSON y ZIP, más catálogo completo.
- **Accesibilidad e Idiomas**: Modos de daltonismo, tonos de gris, texto grande, menos movimiento y selector **Español (`ES`) · English (`EN`) · Maaya t'aan (`MAYA`)**.

## Dónde subir tus insumos del INEGI y cartografía

| Tipo de insumo | Carpeta destino | Formatos aceptados |
|---|---|---|
| Tablas INEGI (ITER, Censo 2020, Intercensal, CONEVAL, etc.) | `data/raw/inegi/` | `.csv` (UTF-8 o Latin-1) |
| Cartografía Marco Geoestadístico (municipios `31mun`, localidades `31l`, AGEB `31a`, capas temáticas) | `data/raw/cartografia/` | `.shp` (+ `.dbf`, `.shx`, `.prj`, `.cpg`) o `.geojson` |

## Comandos principales

```bash
# Instalar dependencias
bun install   # o npm install

# Procesar tus archivos reales de data/raw/ hacia data/processed/
npm run procesar-datos

# Iniciar el portal (puerto 8080 por defecto)
npm start
```
