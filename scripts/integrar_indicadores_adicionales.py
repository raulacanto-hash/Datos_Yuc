#!/usr/bin/env python3
"""
Integrador de Indicadores Adicionales -> Portal Datos Yucatán
-------------------------------------------------------------
Lee las bases oficiales en data/raw/indicadores/:
  - INC_Delictiva_Mun.xlsx  (SESNSP · Tasa de incidencia delictiva municipal 2023-2025 por 100 mil hab.)
  - ATUS_Mun.xlsx           (INEGI ATUS · Accidentes de tránsito terrestre municipales 2024-2025)

Enriquece de forma idempotente:
  - data/processed/municipios.geojson
  - data/processed/indicators.json
  - data/processed/catalog.json

No requiere dependencias externas (usa solo biblioteca estándar de Python).
"""

import json
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_IND = ROOT / "data" / "raw" / "indicadores"
PROCESSED = ROOT / "data" / "processed"
LAYERS_DIR = PROCESSED / "layers"

INC_XLSX = RAW_IND / "INC_Delictiva_Mun.xlsx"
ATUS_XLSX = RAW_IND / "ATUS_Mun.xlsx"

MUN_GEOJSON = PROCESSED / "municipios.geojson"
INDICATORS_JSON = PROCESSED / "indicators.json"
CATALOG_JSON = PROCESSED / "catalog.json"

ADDED_CARD_IDS = {"T23", "T24", "T25", "T26", "T27"}
ADDED_AXIS_ID = "seguridad"


def norm_name(text: str) -> str:
    s = unicodedata.normalize("NFD", str(text or "").strip().lower())
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn")


def to_float(val, default=0.0):
    if val is None or str(val).strip() == "":
        return default
    try:
        return float(str(val).strip().replace(",", ""))
    except ValueError:
        return default


def to_int(val, default=0):
    return int(round(to_float(val, default)))


def fmt_int(n) -> str:
    return f"{int(round(n or 0)):,}"


def pct_change(prev, curr):
    if prev is None or prev == 0:
        return None
    return round(((curr - prev) / prev) * 100.0, 1)


def read_first_sheet_xlsx(path: Path):
    """Lee la primera hoja de un archivo .xlsx como lista de dicts {col_letter: value}."""
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    rel_attr = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
    with zipfile.ZipFile(path) as z:
        shared_strings = []
        if "xl/sharedStrings.xml" in z.namelist():
            sst = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in sst.findall(".//m:si", ns):
                shared_strings.append("".join(t.text or "" for t in si.findall(".//m:t", ns)))

        wb = ET.fromstring(z.read("xl/workbook.xml"))
        rels = {
            el.attrib["Id"]: el.attrib["Target"]
            for el in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        }
        first_sheet = wb.findall(".//m:sheet", ns)[0]
        target = rels[first_sheet.attrib[rel_attr]]
        if not target.startswith("xl/"):
            target = "xl/" + target.lstrip("/")

        ws = ET.fromstring(z.read(target))
        rows = []
        for row_el in ws.findall(".//m:row", ns):
            row = {}
            for cell in row_el.findall("m:c", ns):
                col = "".join(ch for ch in cell.attrib.get("r", "") if ch.isalpha())
                cell_type = cell.attrib.get("t")
                v_el = cell.find("m:v", ns)
                if v_el is None:
                    inline = cell.find("m:is", ns)
                    val = (
                        "".join(t.text or "" for t in inline.findall(".//m:t", ns))
                        if inline is not None
                        else None
                    )
                elif cell_type == "s":
                    val = shared_strings[int(v_el.text)]
                else:
                    val = v_el.text
                row[col] = val
            if any(v is not None and str(v).strip() != "" for v in row.values()):
                rows.append(row)
        return rows


def load_incidencia(cve_by_norm):
    """Carga INC_Delictiva_Mun.xlsx (tasa por 100 mil habitantes 2023-2025)."""
    rows = read_first_sheet_xlsx(INC_XLSX)
    state_rates = {"2023": 0.0, "2024": 0.0, "2025": 0.0}
    by_cve = {}
    unmatched = []

    for row in rows[1:]:
        mun_name = str(row.get("A") or "").strip()
        if not mun_name:
            continue
        r23 = round(to_float(row.get("B")), 1)
        r24 = round(to_float(row.get("C")), 1)
        r25 = round(to_float(row.get("D")), 1)

        if norm_name(mun_name) == "yucatan":
            state_rates = {"2023": r23, "2024": r24, "2025": r25}
            continue

        cve = cve_by_norm.get(norm_name(mun_name))
        if not cve:
            unmatched.append(mun_name)
            continue

        by_cve[cve] = {
            "INC_DEL_2023": r23,
            "INC_DEL_2024": r24,
            "INC_DEL_2025": r25,
            "INC_DEL_VAR_PCT": pct_change(r24, r25),
        }

    if unmatched:
        raise ValueError(f"Municipios sin coincidencia en INC_Delictiva_Mun.xlsx: {unmatched}")
    return state_rates, by_cve


def load_atus(valid_cves):
    """Carga ATUS_Mun.xlsx (accidentes de tránsito terrestre 2024-2025)."""
    rows = read_first_sheet_xlsx(ATUS_XLSX)
    state_totals = {"2024": 0, "2025": 0}
    by_cve = {}
    unmatched = []

    for row in rows[1:]:
        raw_cve = str(row.get("A") or "").strip()
        mun_name = str(row.get("B") or "").strip()
        v24 = to_int(row.get("C"), 0)
        v25 = to_int(row.get("D"), 0)

        if raw_cve == "31" or norm_name(mun_name) == "yucatan":
            state_totals = {"2024": v24, "2025": v25}
            continue

        cve = raw_cve.zfill(5)
        if cve not in valid_cves:
            unmatched.append((cve, mun_name))
            continue

        by_cve[cve] = {
            "ATUS_2024": v24,
            "ATUS_2025": v25,
            "ATUS_DIF": v25 - v24,
            "ATUS_VAR_PCT": pct_change(v24, v25),
        }

    if unmatched:
        raise ValueError(f"CVEGEOs sin coincidencia en ATUS_Mun.xlsx: {unmatched}")
    return state_totals, by_cve


def regional_range(mun_list, field):
    by_reg = defaultdict(list)
    for m in mun_list:
        by_reg[m["REGION"]].append(float(m.get(field) or 0.0))
    out = []
    for reg, vals in sorted(by_reg.items(), key=lambda kv: sum(kv[1]) / max(1, len(kv[1])), reverse=True):
        out.append({
            "label": reg,
            "min": round(min(vals), 1),
            "avg": round(sum(vals) / len(vals), 1),
            "max": round(max(vals), 1),
        })
    return out


def rebuild_catalog(indicators, mun_geojson):
    cards = []
    for axis in indicators["axes"]:
        for card in axis["cards"]:
            payload = (
                card.get("series")
                or card.get("pyramid")
                or card.get("segments")
                or card.get("rangeData")
                or []
            )
            approx = len(json.dumps(payload, ensure_ascii=False).encode("utf-8")) + 640
            cards.append({
                "id": card["id"],
                "axisId": axis["id"],
                "axisNumber": axis["number"],
                "axisTitle": axis["title"]["es"],
                "title": card["title"],
                "source": card["source"],
                "format": "CSV",
                "sizeBytes": approx,
                "downloadUrl": f"/api/download/card/{card['id']}",
            })

    existing_catalog = json.loads(CATALOG_JSON.read_text(encoding="utf-8"))
    layers = existing_catalog.get("layers", [])
    for layer in layers:
        if layer.get("id") == "municipios":
            layer["name"] = "106 Municipios de Yucatán (Censo 2020, Seguridad y Vialidad)"
            layer["features"] = len(mun_geojson["features"])
            layer["sizeBytes"] = MUN_GEOJSON.stat().st_size

    catalog = {
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "license": "CC BY 4.0",
        "totalCards": len(cards),
        "totalLayers": len(layers),
        "cards": cards,
        "layers": layers,
    }
    CATALOG_JSON.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
    return catalog


def main():
    if not INC_XLSX.exists() or not ATUS_XLSX.exists():
        raise FileNotFoundError(
            f"Faltan insumos en {RAW_IND}: se requieren INC_Delictiva_Mun.xlsx y ATUS_Mun.xlsx"
        )

    mun_geojson = json.loads(MUN_GEOJSON.read_text(encoding="utf-8"))
    indicators = json.loads(INDICATORS_JSON.read_text(encoding="utf-8"))

    valid_cves = {f["properties"]["CVEGEO"] for f in mun_geojson["features"]}
    cve_by_norm = {norm_name(f["properties"]["NOMGEO"]): f["properties"]["CVEGEO"] for f in mun_geojson["features"]}

    inc_state, inc_by_cve = load_incidencia(cve_by_norm)
    atus_state, atus_by_cve = load_atus(valid_cves)

    default_atus = {"ATUS_2024": 0, "ATUS_2025": 0, "ATUS_DIF": 0, "ATUS_VAR_PCT": None}
    default_inc = {"INC_DEL_2023": 0.0, "INC_DEL_2024": 0.0, "INC_DEL_2025": 0.0, "INC_DEL_VAR_PCT": None}

    # 1. Enriquecer municipios.geojson
    for feat in mun_geojson["features"]:
        props = feat["properties"]
        cve = props["CVEGEO"]
        props.update(inc_by_cve.get(cve, default_inc))
        props.update(atus_by_cve.get(cve, default_atus))

    now_iso = datetime.now(timezone.utc).isoformat()
    src_files = list(mun_geojson.get("metadata", {}).get("sourceFiles", []))
    for fname in ("INC_Delictiva_Mun.xlsx", "ATUS_Mun.xlsx"):
        if fname not in src_files:
            src_files.append(fname)
    mun_geojson.setdefault("metadata", {})["sourceFiles"] = src_files
    mun_geojson["metadata"]["updatedAt"] = now_iso
    MUN_GEOJSON.write_text(json.dumps(mun_geojson, ensure_ascii=False), encoding="utf-8")

    # 2. Enriquecer lista de municipios en indicators.json
    mun_list = indicators["municipalities"]
    for m in mun_list:
        cve = m["CVEGEO"]
        m.update(inc_by_cve.get(cve, default_inc))
        m.update(atus_by_cve.get(cve, default_atus))

    # Estadísticas derivadas para tarjetas ATUS (2024-2025)
    atus_24_tot = atus_state["2024"]
    atus_25_tot = atus_state["2025"]
    atus_dif_tot = atus_25_tot - atus_24_tot
    atus_var_tot = pct_change(atus_24_tot, atus_25_tot) or 0.0
    muns_with_atus_25 = sum(1 for m in mun_list if (m.get("ATUS_2025") or 0) > 0)
    top_atus = sorted(mun_list, key=lambda x: x.get("ATUS_2025") or 0, reverse=True)[:6]
    top6_atus_share = round((sum(m["ATUS_2025"] for m in top_atus) / max(1, atus_25_tot)) * 100.0, 1)

    reg_atus = defaultdict(lambda: [0, 0])
    for m in mun_list:
        reg_atus[m["REGION"]][0] += int(m.get("ATUS_2024") or 0)
        reg_atus[m["REGION"]][1] += int(m.get("ATUS_2025") or 0)
    reg_atus_sorted = sorted(reg_atus.items(), key=lambda kv: kv[1][1], reverse=True)

    # Estadísticas derivadas para tarjetas SESNSP (2023-2025)
    inc_23 = inc_state["2023"]
    inc_24 = inc_state["2024"]
    inc_25 = inc_state["2025"]
    inc_var_24_25 = pct_change(inc_24, inc_25) or 0.0
    top_inc = sorted(mun_list, key=lambda x: x.get("INC_DEL_2025") or 0.0, reverse=True)[:6]
    zero_inc_25 = sum(1 for m in mun_list if (m.get("INC_DEL_2025") or 0.0) == 0.0)
    merida = next((m for m in mun_list if m["CVEGEO"] == "31050"), None)
    merida_inc_25 = merida["INC_DEL_2025"] if merida else 0.0

    src_atus = "INEGI, Accidentes de Tránsito Terrestre en Zonas Urbanas y Suburbanas (ATUS 2024–2025)"
    src_sesnsp = "Secretariado Ejecutivo del Sistema Nacional de Seguridad Pública (SESNSP, 2023–2025)"

    atus_cards = [
        {
            "id": "T23",
            "axisId": "movilidad",
            "badge": f"{atus_var_tot:+.1f}% vs 2024 · {muns_with_atus_25} mun. con registro",
            "title": "Accidentes de tránsito terrestre en Yucatán (ATUS)",
            "narrative": (
                f"Durante 2025, la estadística {{{{ATUS*}}}} del INEGI registró {fmt_int(atus_25_tot)} accidentes "
                f"de tránsito terrestre en zonas urbanas y suburbanas de Yucatán, un incremento de {fmt_int(atus_dif_tot)} "
                f"siniestros ({atus_var_tot:+.1f}%) frente a 2024 ({fmt_int(atus_24_tot)}). Seis municipios concentran "
                f"el {top6_atus_share}% de todos los hechos viales del estado."
            ),
            "kpiValue": fmt_int(atus_25_tot),
            "kpiUnit": f"accidentes de tránsito registrados en 2025 ({atus_var_tot:+.1f}% vs 2024)",
            "municipalField": "ATUS_2025",
            "municipalUnit": "accidentes de tránsito terrestre (ATUS 2025)",
            "chartType": "bar-horizontal",
            "series": [
                {
                    "label": m["NOMGEO"],
                    "value": m["ATUS_2025"],
                    "display": fmt_int(m["ATUS_2025"]),
                    "sub": (
                        f"2024: {fmt_int(m['ATUS_2024'])} "
                        f"({m['ATUS_VAR_PCT']:+.1f}%)" if m.get("ATUS_VAR_PCT") is not None else f"2024: {fmt_int(m['ATUS_2024'])}"
                    ) + f" · {m['REGION']}",
                    "highlight": idx < 2,
                }
                for idx, m in enumerate(top_atus)
            ],
            "note": (
                f"Se registraron siniestros en {muns_with_atus_25} municipios en 2025 (los 53 restantes reportaron 0 "
                "en zonas urbanas y suburbanas). Destaca el descenso en Mérida (-11.5%) y el repunte en Kanasín (+35.1%)."
            ),
            "source": src_atus,
            "mapLayerId": "atus_2025",
        },
        {
            "id": "T24",
            "axisId": "movilidad",
            "badge": f"2024: {fmt_int(atus_24_tot)} → 2025: {fmt_int(atus_25_tot)}",
            "title": "Distribución regional de accidentes viales (ATUS 2024–2025)",
            "narrative": (
                f"La región Noroeste concentra {fmt_int(reg_atus_sorted[0][1][1])} siniestros "
                f"({round(reg_atus_sorted[0][1][1] / max(1, atus_25_tot) * 100, 1)}% del total estatal), impulsada "
                f"por la dinámica metropolitana de Mérida, Kanasín, Progreso y Umán. En 2025 crecieron los registros "
                f"en 6 de las 7 regiones, con mayor alza porcentual en Poniente (+73.5%) y Sur (+23.6%)."
            ),
            "kpiValue": f"+{fmt_int(atus_dif_tot)}" if atus_dif_tot >= 0 else fmt_int(atus_dif_tot),
            "kpiUnit": f"variación estatal 2024–2025 (de {fmt_int(atus_24_tot)} a {fmt_int(atus_25_tot)} accidentes)",
            "municipalField": "ATUS_2024",
            "municipalUnit": "accidentes de tránsito registrados en 2024 (ATUS)",
            "chartType": "bar-horizontal",
            "series": [
                {
                    "label": reg,
                    "value": vals[1],
                    "display": fmt_int(vals[1]),
                    "sub": (
                        f"2024: {fmt_int(vals[0])} ({pct_change(vals[0], vals[1]):+.1f}%) · "
                        f"{round(vals[1] / max(1, atus_25_tot) * 100, 1)}% estatal"
                    ),
                    "highlight": idx == 0,
                }
                for idx, (reg, vals) in enumerate(reg_atus_sorted)
            ],
            "note": "Agregación por las 7 regiones oficiales de Yucatán a partir de la base municipal ATUS 2024–2025.",
            "source": src_atus,
            "mapLayerId": "atus_2025",
        },
    ]

    seguridad_axis = {
        "id": ADDED_AXIS_ID,
        "number": "08",
        "title": {
            "es": "Seguridad Pública",
            "en": "Public Safety",
            "maya": "Kanan Kaaj",
        },
        "color": "#A62B28",
        "tint": "#FFFFFF",
        "icon": "lock",
        "cards": [
            {
                "id": "T25",
                "axisId": ADDED_AXIS_ID,
                "badge": f"{inc_var_24_25:+.1f}% vs 2024 · 106 municipios",
                "title": "Evolución de la tasa de incidencia delictiva estatal",
                "narrative": (
                    f"De acuerdo con el {{{{SESNSP*}}}}, Yucatán registró una {{{{Tasa de incidencia delictiva*}}}} "
                    f"de {inc_25:.1f} delitos por cada 100 mil habitantes en 2025, manteniéndose entre las tasas más bajas "
                    f"del país pese al repunte de {inc_var_24_25:+.1f}% frente a 2024 ({inc_24:.1f}). En 2023 la tasa "
                    f"estatal fue de {inc_23:.1f}."
                ),
                "kpiValue": f"{inc_25:.1f}",
                "kpiUnit": "delitos por cada 100 mil habitantes en Yucatán (2025)",
                "municipalField": "INC_DEL_2025",
                "municipalUnit": "tasa de incidencia delictiva por 100 mil hab. (2025)",
                "chartType": "bar-time",
                "series": [
                    {
                        "label": "2023",
                        "value": inc_23,
                        "display": f"{inc_23:.1f} / 100 mil hab.",
                        "sub": "Tasa estatal anual SESNSP",
                    },
                    {
                        "label": "2024",
                        "value": inc_24,
                        "display": f"{inc_24:.1f} / 100 mil hab.",
                        "sub": f"{pct_change(inc_23, inc_24):+.1f}% respecto a 2023",
                    },
                    {
                        "label": "2025",
                        "value": inc_25,
                        "display": f"{inc_25:.1f} / 100 mil hab.",
                        "sub": f"{inc_var_24_25:+.1f}% respecto a 2024",
                    },
                ],
                "note": "Tasa anual estatal del fuero común por cada 100,000 habitantes (carpeta de investigación iniciada).",
                "source": src_sesnsp,
                "mapLayerId": "incidencia_delictiva",
            },
            {
                "id": "T26",
                "axisId": ADDED_AXIS_ID,
                "badge": f"{zero_inc_25} mun. con tasa 0 en 2025",
                "title": "Municipios con mayor tasa de incidencia delictiva (2025)",
                "narrative": (
                    f"Al ajustar por población, las tasas municipales más altas de 2025 se observaron en "
                    f"{top_inc[0]['NOMGEO']} ({top_inc[0]['INC_DEL_2025']:.1f}), {top_inc[1]['NOMGEO']} "
                    f"({top_inc[1]['INC_DEL_2025']:.1f}) y {top_inc[2]['NOMGEO']} ({top_inc[2]['INC_DEL_2025']:.1f}) "
                    f"por cada 100 mil habitantes; Mérida registró {merida_inc_25:.1f}. En contraste, {zero_inc_25} "
                    "municipios no reportaron delitos en 2025."
                ),
                "kpiValue": f"{top_inc[0]['INC_DEL_2025']:.1f}",
                "kpiUnit": f"tasa máxima municipal por 100 mil hab. ({top_inc[0]['NOMGEO']}, 2025)",
                "municipalField": "INC_DEL_2024",
                "municipalUnit": "tasa de incidencia delictiva por 100 mil hab. (2024)",
                "chartType": "bar-horizontal",
                "series": [
                    {
                        "label": m["NOMGEO"],
                        "value": m["INC_DEL_2025"],
                        "display": f"{m['INC_DEL_2025']:.1f}",
                        "sub": f"2024: {m['INC_DEL_2024']:.1f} · 2023: {m['INC_DEL_2023']:.1f} · {m['REGION']}",
                        "highlight": idx < 2,
                    }
                    for idx, m in enumerate(top_inc)
                ],
                "note": "En municipios poco poblados, pocos registros anuales generan variaciones amplias en la tasa por 100 mil hab.",
                "source": src_sesnsp,
                "mapLayerId": "incidencia_delictiva",
            },
            {
                "id": "T27",
                "axisId": ADDED_AXIS_ID,
                "badge": "Distribución en 7 regiones",
                "title": "Brecha regional de la incidencia delictiva (2025)",
                "narrative": (
                    "El promedio municipal de incidencia delictiva en 2025 es más elevado en las regiones Poniente "
                    "(148.3), Litoral Centro (146.4) y Noroeste (132.8), mientras que Oriente (70.8) y Centro (86.4) "
                    "registran los promedios municipales más bajos del estado."
                ),
                "kpiValue": f"{inc_25:.1f}",
                "kpiUnit": "tasa estatal 2025 · compara el rango mínimo, promedio y máximo regional",
                "municipalField": "INC_DEL_2023",
                "municipalUnit": "tasa de incidencia delictiva por 100 mil hab. (2023)",
                "chartType": "dot-range",
                "rangeData": regional_range(mun_list, "INC_DEL_2025"),
                "note": "Rango municipal (mínimo, promedio simple regional y máximo) de la tasa de incidencia delictiva 2025 por región.",
                "source": src_sesnsp,
                "mapLayerId": "incidencia_delictiva",
            },
        ],
    }

    # 3. Insertar tarjetas ATUS en Eje 04 (Movilidad) de forma idempotente
    for axis in indicators["axes"]:
        if axis["id"] == "movilidad":
            axis["cards"] = [c for c in axis["cards"] if c["id"] not in ADDED_CARD_IDS]
            axis["cards"].extend(atus_cards)

    # 4. Insertar o reemplazar Eje 08 (Seguridad Pública) de forma idempotente
    indicators["axes"] = [a for a in indicators["axes"] if a["id"] != ADDED_AXIS_ID]
    indicators["axes"].append(seguridad_axis)

    # 5. Glosario
    indicators.setdefault("glossary", {}).update({
        "SESNSP": (
            "Secretariado Ejecutivo del Sistema Nacional de Seguridad Pública: instancia federal que recopila "
            "y publica las carpetas de investigación iniciadas del fuero común reportadas por las fiscalías estatales."
        ),
        "Tasa de incidencia delictiva": (
            "Número de presuntos delitos registrados en carpetas de investigación por cada 100,000 habitantes, "
            "lo que permite comparar la seguridad entre municipios de distinto tamaño poblacional."
        ),
        "ATUS": (
            "Estadística de Accidentes de Tránsito Terrestre en Zonas Urbanas y Suburbanas (INEGI): registro "
            "anual de siniestros viales levantado a partir de reportes de tránsito municipales y estatales."
        ),
    })

    # 6. Metadata
    meta = indicators.setdefault("meta", {})
    meta["incidenciaEstatal2023"] = inc_23
    meta["incidenciaEstatal2024"] = inc_24
    meta["incidenciaEstatal2025"] = inc_25
    meta["atusEstatal2024"] = atus_24_tot
    meta["atusEstatal2025"] = atus_25_tot
    meta_src = list(meta.get("sourceFiles", []))
    for fname in ("INC_Delictiva_Mun.xlsx", "ATUS_Mun.xlsx"):
        if fname not in meta_src:
            meta_src.append(fname)
    meta["sourceFiles"] = meta_src
    meta["updatedAt"] = now_iso

    INDICATORS_JSON.write_text(json.dumps(indicators, ensure_ascii=False, indent=2), encoding="utf-8")
    catalog = rebuild_catalog(indicators, mun_geojson)

    print("=== Integración completada (SESNSP + ATUS) ===")
    print(f"  Municipios actualizados: {len(mun_list)}")
    print(f"  Ejes totales:            {len(indicators['axes'])}")
    print(f"  Tarjetas totales:        {catalog['totalCards']}")
    print(f"  Incidencia estatal 2025: {inc_25:.1f} / 100 mil hab. (2024: {inc_24:.1f}, 2023: {inc_23:.1f})")
    print(f"  Accidentes ATUS 2025:    {atus_25_tot:,} (2024: {atus_24_tot:,}, {atus_var_tot:+.1f}%)")


if __name__ == "__main__":
    main()
