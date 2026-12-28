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

import csv
import json
import subprocess
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_IND = ROOT / "data" / "raw" / "indicadores"
RAW_INEGI = ROOT / "data" / "raw" / "inegi"
RAW_CARTO = ROOT / "data" / "raw" / "cartografia"
PROCESSED = ROOT / "data" / "processed"
LAYERS_DIR = PROCESSED / "layers"

INC_XLSX = RAW_IND / "INC_Delictiva_Mun.xlsx"
ATUS_XLSX = RAW_IND / "ATUS_Mun.xlsx"
RS_XLSX = RAW_INEGI / "rs_25_yuc.xlsx"
ITER_CSV = RAW_INEGI / "ITER_31CSV20.csv"
LOC_SHP = RAW_CARTO / "31l.shp"

MUN_GEOJSON = PROCESSED / "municipios.geojson"
LOC_GEOJSON = LAYERS_DIR / "localidades_yucatan.geojson"
INDICATORS_JSON = PROCESSED / "indicators.json"
CATALOG_JSON = PROCESSED / "catalog.json"

ADDED_CARD_IDS = {"T23", "T24", "T25", "T26", "T27"}
BIENESTAR_RS_CARD_IDS = {"T14", "T28", "T29"}
ADDED_AXIS_ID = "seguridad"
AGEB_FIELDS = ("AGEBS_TOT", "AGEBS_ALTO_MUYALTO", "REZAGO_ALTO_PCT")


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


def load_rezago_municipal(valid_cves):
    """Carga rs_25_yuc.xlsx (Índice y Grado de Rezago Social Municipal 2015, 2020 y 2025)."""
    rows = read_first_sheet_xlsx(RS_XLSX)
    hdr = rows[0]
    by_cve = {}
    unmatched = []

    for row in rows[1:]:
        rec = {str(hdr[k]).strip(): row.get(k) for k in hdr if hdr.get(k)}
        raw_cve = str(rec.get("Columna1") or "").strip()
        if not raw_cve:
            continue
        cve = raw_cve.zfill(5)
        if cve not in valid_cves:
            unmatched.append((cve, rec.get("MUN")))
            continue

        by_cve[cve] = {
            "IRS_2015": round(to_float(rec.get("IRS_15")), 3),
            "GRS_2015": str(rec.get("GRS_15") or "").strip(),
            "IRS_2020": round(to_float(rec.get("IRS_20")), 3),
            "GRS_2020": str(rec.get("GRS_20") or "").strip(),
            "IRS_2025": round(to_float(rec.get("IRS_2025")), 3),
            "GRS_2025": str(rec.get("GRS_2025") or "").strip(),
            "IRS_LUG_NAC": to_int(rec.get("Lugar nacional"), 0),
            "IRS_LUG_EST": to_int(rec.get("Lugar estatal"), 0),
            "IRS_CAMBIO_1525": round(to_float(rec.get("Cambio_1525")), 3),
            "IRS_MOV_1525": str(rec.get("Movilidad") or "").strip(),
            "IRS_CAMBIO_2025": round(to_float(rec.get("Cambio_2025")), 3),
            "IRS_MOV_2025": str(rec.get("Cambio_20252") or "").strip(),
        }

    if unmatched:
        raise ValueError(f"CVEGEOs sin coincidencia en rs_25_yuc.xlsx: {unmatched}")
    return by_cve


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


def export_localidades(mun_names_by_cve):
    """Exporta polígonos oficiales de localidades (31l.shp -> WGS84) enriquecidos con población y viviendas 2020."""
    LAYERS_DIR.mkdir(parents=True, exist_ok=True)
    if LOC_SHP.exists():
        if LOC_GEOJSON.exists():
            LOC_GEOJSON.unlink()
        subprocess.run(
            [
                "ogr2ogr",
                "-f", "GeoJSON",
                "-t_srs", "EPSG:4326",
                "-lco", "COORDINATE_PRECISION=5",
                "-makevalid",
                str(LOC_GEOJSON),
                str(LOC_SHP),
            ],
            check=True,
        )
        gj = json.loads(LOC_GEOJSON.read_text(encoding="utf-8"))
        gj.pop("crs", None)

        iter_locs = {}
        if ITER_CSV.exists():
            with open(ITER_CSV, "r", encoding="utf-8-sig", newline="") as f:
                for row in csv.DictReader(f):
                    if str(row.get("ENTIDAD", "")).strip() != "31":
                        continue
                    mun = str(row.get("MUN", "")).strip().zfill(3)
                    loc = str(row.get("LOC", "")).strip().zfill(4)
                    if mun == "000" or loc in ("0000", "9998", "9999"):
                        continue
                    key = f"31{mun}{loc}"
                    iter_locs[key] = {
                        "POBTOT": to_int(row.get("POBTOT"), 0),
                        "TVIVPARHAB": to_int(row.get("TVIVPARHAB"), 0),
                        "MUNICIPIO": str(row.get("NOM_MUN") or "").strip(),
                    }

        for feat in gj.get("features", []):
            p = feat.get("properties") or {}
            cve_loc_full = str(p.get("CVEGEO") or "").strip().zfill(9)
            cve_mun = str(p.get("CVE_ENT") or "31").zfill(2) + str(p.get("CVE_MUN") or "").zfill(3)
            st = iter_locs.get(cve_loc_full, {})
            ambito_raw = str(p.get("AMBITO") or "").strip().lower()
            ambito = "Urbana" if ambito_raw.startswith("urb") else "Rural"
            feat["properties"] = {
                "CVEGEO": cve_loc_full,
                "CVE_MUN": cve_mun,
                "NOMGEO": str(p.get("NOMGEO") or "").strip(),
                "MUNICIPIO": st.get("MUNICIPIO") or mun_names_by_cve.get(cve_mun, ""),
                "AMBITO": ambito,
                "POBTOT": st.get("POBTOT", 0),
                "TVIVPARHAB": st.get("TVIVPARHAB", 0),
                "AREA_KM2": round(to_float(p.get("Area_km2"), 0.0), 2),
            }

        LOC_GEOJSON.write_text(json.dumps(gj, ensure_ascii=False), encoding="utf-8")
        return gj
    elif LOC_GEOJSON.exists():
        return json.loads(LOC_GEOJSON.read_text(encoding="utf-8"))
    return None


def rebuild_catalog(indicators, mun_geojson, loc_geojson=None):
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

    # Eliminar capa de AGEB en disco si existiera para mantener análisis 100% municipal/regional
    ageb_layer_file = LAYERS_DIR / "agebs_rezago_social.geojson"
    if ageb_layer_file.exists():
        ageb_layer_file.unlink()

    existing_catalog = json.loads(CATALOG_JSON.read_text(encoding="utf-8"))
    layers = [
        l
        for l in existing_catalog.get("layers", [])
        if l.get("id") not in ("agebs_rezago_social", "localidades_yucatan")
    ]
    for layer in layers:
        if layer.get("id") == "municipios":
            layer["name"] = "División municipal de Yucatán (106 municipios)"
            layer["features"] = len(mun_geojson["features"])
            layer["sizeBytes"] = MUN_GEOJSON.stat().st_size

    if loc_geojson and LOC_GEOJSON.exists():
        layers.append({
            "id": "localidades_yucatan",
            "name": "Localidades de Yucatán (Urbanas y Rurales)",
            "category": "Localidades",
            "geometryType": "Polígonos",
            "features": len(loc_geojson["features"]),
            "format": "GeoJSON",
            "sizeBytes": LOC_GEOJSON.stat().st_size,
            "downloadUrl": "/api/download/layer/localidades_yucatan",
            "file": "layers/localidades_yucatan.geojson",
        })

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
    if not RS_XLSX.exists():
        raise FileNotFoundError(f"Falta insumo municipal de rezago social: {RS_XLSX}")

    mun_geojson = json.loads(MUN_GEOJSON.read_text(encoding="utf-8"))
    indicators = json.loads(INDICATORS_JSON.read_text(encoding="utf-8"))

    valid_cves = {f["properties"]["CVEGEO"] for f in mun_geojson["features"]}
    cve_by_norm = {norm_name(f["properties"]["NOMGEO"]): f["properties"]["CVEGEO"] for f in mun_geojson["features"]}

    inc_state, inc_by_cve = load_incidencia(cve_by_norm)
    atus_state, atus_by_cve = load_atus(valid_cves)
    rs_by_cve = load_rezago_municipal(valid_cves)

    default_atus = {"ATUS_2024": 0, "ATUS_2025": 0, "ATUS_DIF": 0, "ATUS_VAR_PCT": None}
    default_inc = {"INC_DEL_2023": 0.0, "INC_DEL_2024": 0.0, "INC_DEL_2025": 0.0, "INC_DEL_VAR_PCT": None}

    # 1. Enriquecer municipios.geojson (y retirar métricas AGEB)
    for feat in mun_geojson["features"]:
        props = feat["properties"]
        cve = props["CVEGEO"]
        for k in AGEB_FIELDS:
            props.pop(k, None)
        props.update(inc_by_cve.get(cve, default_inc))
        props.update(atus_by_cve.get(cve, default_atus))
        if cve in rs_by_cve:
            props.update(rs_by_cve[cve])

    now_iso = datetime.now(timezone.utc).isoformat()
    src_files = list(mun_geojson.get("metadata", {}).get("sourceFiles", []))
    for fname in ("INC_Delictiva_Mun.xlsx", "ATUS_Mun.xlsx", "rs_25_yuc.xlsx"):
        if fname not in src_files:
            src_files.append(fname)
    mun_geojson.setdefault("metadata", {})["sourceFiles"] = src_files
    mun_geojson["metadata"]["updatedAt"] = now_iso
    MUN_GEOJSON.write_text(json.dumps(mun_geojson, ensure_ascii=False), encoding="utf-8")

    # 2. Enriquecer lista de municipios en indicators.json (y retirar métricas AGEB)
    mun_list = indicators["municipalities"]
    for m in mun_list:
        cve = m["CVEGEO"]
        for k in AGEB_FIELDS:
            m.pop(k, None)
        m.update(inc_by_cve.get(cve, default_inc))
        m.update(atus_by_cve.get(cve, default_atus))
        if cve in rs_by_cve:
            m.update(rs_by_cve[cve])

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
                "chartType": "line-time",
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
                "kpiUnit": "delitos por 100 mil hab. en Yucatán (tasa estatal 2025)",
                "municipalField": "INC_DEL_2023",
                "municipalUnit": "tasa de incidencia delictiva por 100 mil hab. (2023)",
                "chartType": "regional-avg",
                "rangeData": regional_range(mun_list, "INC_DEL_2025"),
                "note": "Rango municipal (mínimo, promedio simple regional y máximo) de la tasa de incidencia delictiva 2025 por región.",
                "source": src_sesnsp,
                "mapLayerId": "incidencia_delictiva",
            },
        ],
    }

    # Estadísticas derivadas para Rezago Social Municipal (2015–2025)
    tot_mun = len(mun_list)
    tot_pob = sum(int(m.get("POBTOT") or 0) for m in mun_list)
    rs_counts_25 = {
        g: sum(1 for m in mun_list if m.get("GRS_2025") == g)
        for g in ("Muy alto", "Alto", "Medio", "Bajo", "Muy bajo")
    }
    rs_pop_25 = {
        g: sum(int(m.get("POBTOT") or 0) for m in mun_list if m.get("GRS_2025") == g)
        for g in ("Muy alto", "Alto", "Medio", "Bajo", "Muy bajo")
    }
    rs_alto_15 = sum(1 for m in mun_list if m.get("GRS_2015") == "Alto")
    rs_alto_20 = sum(1 for m in mun_list if m.get("GRS_2020") == "Alto")
    rs_alto_25 = rs_counts_25["Alto"]

    irs_avg_15 = round(sum(float(m.get("IRS_2015") or 0.0) for m in mun_list) / max(1, tot_mun), 3)
    irs_avg_20 = round(sum(float(m.get("IRS_2020") or 0.0) for m in mun_list) / max(1, tot_mun), 3)
    irs_avg_25 = round(sum(float(m.get("IRS_2025") or 0.0) for m in mun_list) / max(1, tot_mun), 3)
    irs_dif_15_20 = round(irs_avg_20 - irs_avg_15, 3)
    irs_dif_20_25 = round(irs_avg_25 - irs_avg_20, 3)

    mejoro_15_25 = sum(1 for m in mun_list if m.get("IRS_MOV_1525") == "Mejoró")
    mejoro_20_25 = sum(1 for m in mun_list if m.get("IRS_MOV_2025") == "Mejoró")
    mejoro_20_25_pct = round(mejoro_20_25 / max(1, tot_mun) * 100.0, 1)

    top_rs = sorted(mun_list, key=lambda x: float(x.get("IRS_2025") or 0.0), reverse=True)[:6]
    low_rs = sorted(mun_list, key=lambda x: float(x.get("IRS_2025") or 0.0))[:3]
    top_mejora = sorted(mun_list, key=lambda x: float(x.get("IRS_CAMBIO_2025") or 0.0))[:3]

    src_rs = "CONEVAL e INEGI, Índice de Rezago Social Municipal (2015–2025)"

    bienestar_rs_cards = [
        {
            "id": "T14",
            "axisId": "bienestar",
            "badge": f"{tot_mun} municipios evaluados · 2025",
            "title": "Grado de Rezago Social municipal en Yucatán (2025)",
            "narrative": (
                f"En 2025, ningún municipio de Yucatán presenta {{{{Grado de Rezago Social*}}}} Muy alto: "
                f"{rs_alto_25} municipios registran grado Alto ({round(rs_alto_25 / tot_mun * 100, 1)}%, "
                f"con {fmt_int(rs_pop_25['Alto'])} habitantes), {rs_counts_25['Medio']} grado Medio "
                f"({round(rs_counts_25['Medio'] / tot_mun * 100, 1)}%), {rs_counts_25['Bajo']} grado Bajo "
                f"({round(rs_counts_25['Bajo'] / tot_mun * 100, 1)}%) y {rs_counts_25['Muy bajo']} grado Muy bajo "
                f"({round(rs_counts_25['Muy bajo'] / tot_mun * 100, 1)}%, donde reside el "
                f"{round(rs_pop_25['Muy bajo'] / max(1, tot_pob) * 100, 1)}% de la población estatal)."
            ),
            "kpiValue": f"{rs_alto_25}",
            "kpiUnit": f"municipios con Grado de Rezago Social Alto en 2025 ({round(rs_alto_25 / tot_mun * 100, 1)}% del total; 0 en Muy alto)",
            "municipalField": "GRS_2025",
            "municipalUnit": "Grado de Rezago Social municipal (2025)",
            "chartType": "stacked",
            "segments": [
                {
                    "label": f"Alto ({rs_counts_25['Alto']} municipios)",
                    "value": round(rs_counts_25["Alto"] / tot_mun * 100, 1),
                    "color": "#D96B43",
                },
                {
                    "label": f"Medio ({rs_counts_25['Medio']} municipios)",
                    "value": round(rs_counts_25["Medio"] / tot_mun * 100, 1),
                    "color": "#D4831A",
                },
                {
                    "label": f"Bajo ({rs_counts_25['Bajo']} municipios)",
                    "value": round(rs_counts_25["Bajo"] / tot_mun * 100, 1),
                    "color": "#3A9D8F",
                },
                {
                    "label": f"Muy bajo ({rs_counts_25['Muy bajo']} municipios)",
                    "value": round(rs_counts_25["Muy bajo"] / tot_mun * 100, 1),
                    "color": "#0E8A72",
                },
            ],
            "note": f"Clasificación oficial del Índice de Rezago Social a nivel municipal (2025) para los {tot_mun} municipios de Yucatán.",
            "source": src_rs,
            "mapLayerId": "rezago_social",
        },
        {
            "id": "T28",
            "axisId": "bienestar",
            "badge": f"{mejoro_20_25} mun. mejoraron (2020–2025)",
            "title": "Evolución del Índice de Rezago Social municipal (2015–2025)",
            "narrative": (
                f"Entre 2020 y 2025, {mejoro_20_25} de los {tot_mun} municipios de Yucatán ({mejoro_20_25_pct}%) "
                f"redujeron su {{{{Índice de Rezago Social*}}}} y {mejoro_15_25} acumulan mejora neta frente a 2015. "
                f"El promedio municipal pasó de {irs_avg_15:.3f} en 2015 a {irs_avg_20:.3f} en 2020 y descendió a "
                f"{irs_avg_25:.3f} en 2025 (valores más negativos reflejan menor rezago)."
            ),
            "kpiValue": f"{mejoro_20_25} de {tot_mun}",
            "kpiUnit": f"municipios mejoraron su Índice de Rezago Social entre 2020 y 2025 ({mejoro_20_25_pct}%)",
            "municipalField": "IRS_2025",
            "municipalUnit": "Índice de Rezago Social municipal 2025 (menor valor = menor rezago)",
            "chartType": "line-time",
            "deltaMode": "sub",
            "series": [
                {
                    "label": "2015",
                    "value": irs_avg_15,
                    "display": f"{irs_avg_15:.3f} pts",
                    "sub": f"{rs_alto_15} mun. en grado Alto",
                },
                {
                    "label": "2020",
                    "value": irs_avg_20,
                    "display": f"{irs_avg_20:.3f} pts",
                    "sub": f"{irs_dif_15_20:+.3f} pts vs 2015 · {rs_alto_20} en Alto",
                },
                {
                    "label": "2025",
                    "value": irs_avg_25,
                    "display": f"{irs_avg_25:.3f} pts",
                    "sub": f"{irs_dif_20_25:+.3f} pts vs 2020 · {mejoro_20_25} mejoraron",
                },
            ],
            "note": (
                "Promedio simple municipal del Índice de Rezago Social en los 106 municipios. "
                "Un descenso hacia valores más negativos indica menor rezago social."
            ),
            "source": src_rs,
            "mapLayerId": "rezago_social",
        },
        {
            "id": "T29",
            "axisId": "bienestar",
            "badge": "Top 6 estatal · 2025",
            "title": "Municipios con mayor rezago social en Yucatán (2025)",
            "narrative": (
                f"En 2025, los niveles más altos del {{{{Índice de Rezago Social*}}}} se registran en "
                f"{top_rs[0]['NOMGEO']} ({top_rs[0]['IRS_2025']:.3f}), {top_rs[1]['NOMGEO']} "
                f"({top_rs[1]['IRS_2025']:.3f}) y {top_rs[2]['NOMGEO']} ({top_rs[2]['IRS_2025']:.3f}), "
                f"todos con grado Alto. En contraste, {low_rs[0]['NOMGEO']} ({low_rs[0]['IRS_2025']:.3f}), "
                f"{low_rs[1]['NOMGEO']} ({low_rs[1]['IRS_2025']:.3f}) y {low_rs[2]['NOMGEO']} "
                f"({low_rs[2]['IRS_2025']:.3f}) presentan el menor rezago del estado (grado Muy bajo)."
            ),
            "kpiValue": f"{top_rs[0]['IRS_2025']:.3f}",
            "kpiUnit": f"índice máximo municipal en 2025 ({top_rs[0]['NOMGEO']} · lugar #1 estatal · Grado {top_rs[0]['GRS_2025']})",
            "municipalField": "IRS_LUG_EST",
            "municipalUnit": "lugar estatal de rezago social 2025 (1 = mayor rezago, 106 = menor rezago)",
            "chartType": "bar-horizontal",
            "series": [
                {
                    "label": m["NOMGEO"],
                    "value": m["IRS_2025"],
                    "display": f"{m['IRS_2025']:.3f}",
                    "sub": (
                        f"Grado {m['GRS_2025']} · 2020: {m['IRS_2020']:.3f} · {m['REGION']} · "
                        f"{m['IRS_MOV_2025']} (20–25)"
                    ),
                    "highlight": idx < 3,
                }
                for idx, m in enumerate(top_rs)
            ],
            "note": (
                f"Entre 2020 y 2025, los mayores avances en reducción del índice correspondieron a "
                f"{top_mejora[0]['NOMGEO']} ({top_mejora[0]['IRS_CAMBIO_2025']:+.3f}), "
                f"{top_mejora[1]['NOMGEO']} ({top_mejora[1]['IRS_CAMBIO_2025']:+.3f}) y "
                f"{top_mejora[2]['NOMGEO']} ({top_mejora[2]['IRS_CAMBIO_2025']:+.3f})."
            ),
            "source": src_rs,
            "mapLayerId": "rezago_social",
        },
    ]

    # 3. Insertar tarjetas ATUS en Eje 04 (Movilidad) y tarjetas municipales RS en Eje 05 (Bienestar)
    for axis in indicators["axes"]:
        if axis["id"] == "movilidad":
            axis["cards"] = [c for c in axis["cards"] if c["id"] not in ADDED_CARD_IDS]
            axis["cards"].extend(atus_cards)
        elif axis["id"] == "bienestar":
            other_cards = [c for c in axis["cards"] if c["id"] not in BIENESTAR_RS_CARD_IDS]
            axis["cards"] = bienestar_rs_cards + other_cards

    # 4. Insertar o reemplazar Eje 08 (Seguridad Pública) de forma idempotente
    indicators["axes"] = [a for a in indicators["axes"] if a["id"] != ADDED_AXIS_ID]
    indicators["axes"].append(seguridad_axis)

    # 5. Glosario (100% municipal/regional, sin términos AGEB)
    glossary = indicators.setdefault("glossary", {})
    glossary.pop("AGEB", None)
    glossary.update({
        "CONEVAL": (
            "Consejo Nacional de Evaluación de la Política de Desarrollo Social: instancia que diseñó la metodología "
            "del Índice de Rezago Social municipal, actualizada en 2025 junto con el INEGI."
        ),
        "Índice de Rezago Social": (
            "Medida resumen que sintetiza indicadores municipales de educación, acceso a servicios de salud, "
            "servicios básicos, calidad de vivienda y activos en el hogar. A mayor valor positivo, mayor rezago; "
            "valores más negativos indican menor rezago social."
        ),
        "Grado de Rezago Social": (
            "Clasificación municipal en cinco estratos (Muy bajo, Bajo, Medio, Alto y Muy alto) derivada del "
            "Índice de Rezago Social para priorizar políticas públicas territoriales."
        ),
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
    meta.pop("totalAgebs", None)
    meta["incidenciaEstatal2023"] = inc_23
    meta["incidenciaEstatal2024"] = inc_24
    meta["incidenciaEstatal2025"] = inc_25
    meta["atusEstatal2024"] = atus_24_tot
    meta["atusEstatal2025"] = atus_25_tot
    meta["rezagoAltoMun2025"] = rs_alto_25
    meta["rezagoMedioMun2025"] = rs_counts_25["Medio"]
    meta["rezagoMejoraron2025"] = mejoro_20_25
    meta["irsPromedio2025"] = irs_avg_25
    meta_src = list(meta.get("sourceFiles", []))
    for fname in ("INC_Delictiva_Mun.xlsx", "ATUS_Mun.xlsx", "rs_25_yuc.xlsx"):
        if fname not in meta_src:
            meta_src.append(fname)
    meta["sourceFiles"] = meta_src
    meta["updatedAt"] = now_iso

    INDICATORS_JSON.write_text(json.dumps(indicators, ensure_ascii=False, indent=2), encoding="utf-8")
    mun_names_by_cve = {m["CVEGEO"]: m["NOMGEO"] for m in mun_list}
    loc_geojson = export_localidades(mun_names_by_cve)
    catalog = rebuild_catalog(indicators, mun_geojson, loc_geojson)

    print("=== Integración completada (Rezago Social 2015–2025 + SESNSP + ATUS + Localidades) ===")
    print(f"  Municipios actualizados: {len(mun_list)}")
    print(f"  Localidades exportadas:  {len(loc_geojson['features']) if loc_geojson else 0}")
    print(f"  Ejes totales:            {len(indicators['axes'])}")
    print(f"  Tarjetas totales:        {catalog['totalCards']}")
    print(f"  Capas cartográficas:     {catalog['totalLayers']}")
    print(f"  Rezago Alto 2025:        {rs_alto_25} mun. (IRS prom.: {irs_avg_25:.3f}; mejoraron 20-25: {mejoro_20_25})")
    print(f"  Incidencia estatal 2025: {inc_25:.1f} / 100 mil hab. (2024: {inc_24:.1f}, 2023: {inc_23:.1f})")
    print(f"  Accidentes ATUS 2025:    {atus_25_tot:,} (2024: {atus_24_tot:,}, {atus_var_tot:+.1f}%)")


if __name__ == "__main__":
    main()
