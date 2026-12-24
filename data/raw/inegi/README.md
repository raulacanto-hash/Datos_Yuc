# Carpeta de Insumos Tabulares del INEGI (`data/raw/inegi/`)

Coloca aquí tus archivos tabulares del **INEGI** (y otras fuentes oficiales) para Yucatán (`ENTIDAD = 31`).

## Archivos soportados automáticamente por `npm run procesar-datos`

1. **ITER (Censo de Población y Vivienda 2020 — Principales resultados por localidad)**

   - Ejemplo: `ITER_31CSV20.csv` o `conjunto_de_datos_iter_31CSV20.csv`
   - Columnas clave que detecta el script: `ENTIDAD`, `MUN`, `NOM_MUN`, `LOC`, `NOM_LOC`, `POBTOT`, `POBFEM`, `POBMAS`, `P3YM_HLI`, `GRAPROES`, `TVIVPARHAB`, `VPH_INTER`, `VPH_AGUADV`, `VPH_DRENAJ`, `VPH_C_ELEC`, `PEA`, `POCUPADA`, `PDER_SS`, `P_0A2`, `P_3A5`, `P_6A11`, `P_12A14`, `P_15A17`, `P_18A24`, `P_60YMAS`.
   - El script extrae automáticamente el total estatal (`MUN=000`, `LOC=0000`), el total por cada uno de los 106 municipios (`LOC=0000`) y las principales localidades urbanas.
2. **RESAGEBURB (Resultados por AGEB y Manzana Urbana)**

   - Ejemplo: `RESAGEBURB_31CSV20.csv`
   - Se utiliza para enriquecer capas a nivel AGEB (`31a.shp`) cuando también se carga su cartografía.
3. **Tablas personalizadas / Encuesta Intercensal / DENUE / CONEVAL**

   - Cualquier `.csv` en UTF-8 o Latin-1 que incluya `CVEGEO` (5 dígitos, ej. `31050` para Mérida) o `CVE_MUN` (3 dígitos, ej. `050`).

## Cómo actualizar el portal después de subir archivos

```bash
npm run procesar-datos
```
