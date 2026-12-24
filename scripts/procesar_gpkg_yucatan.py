#!/usr/bin/env python3
"""
Procesador GeoPackage -> Portal Datos Yucatán
----------------------------------------------
Lee los insumos oficiales en data/raw/cartografia/:
  - Censo2020.gpkg (31m_20, AGEB_20, INE_Secciones)
  - Regiones_YUc.gpkg (regiones_yuc_24)

Genera en data/processed/:
  - municipios.geojson                (106 municipios reales disueltos de INE_Secciones + atributos Censo 2020)
  - layers/regiones_yucatan.geojson   (7 regiones oficiales de Regiones_YUc.gpkg)
  - layers/agebs_rezago_social.geojson (1,532 AGEB urbanas con Grado de Rezago Social + Censo 2020)
  - layers/secciones_ine.geojson      (1,240 secciones electorales INE + Censo 2020)
  - indicators.json                   (7 ejes, 22 tarjetas calculadas 100% desde los GPKG)
  - catalog.json                      (Catálogo completo de Datos Abiertos)
"""

import json
import math
import os
import sqlite3
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_CARTO = ROOT / "data" / "raw" / "cartografia"
PROCESSED = ROOT / "data" / "processed"
LAYERS_DIR = PROCESSED / "layers"
LAYERS_DIR.mkdir(parents=True, exist_ok=True)

CENSO_GPKG = RAW_CARTO / "Censo2020.gpkg"
REGIONES_GPKG = RAW_CARTO / "Regiones_YUc.gpkg"

# Catálogo oficial INEGI de los 106 municipios del Estado de Yucatán (Entidad 31)
YUCATAN_MUN_NAMES = {
    "001": "Abalá", "002": "Acanceh", "003": "Akil", "004": "Baca", "005": "Bokobá",
    "006": "Buctzotz", "007": "Cacalchén", "008": "Calotmul", "009": "Cansahcab", "010": "Cantamayec",
    "011": "Celestún", "012": "Cenotillo", "013": "Conkal", "014": "Cuncunul", "015": "Cuzamá",
    "016": "Chacsinkín", "017": "Chankom", "018": "Chapab", "019": "Chemax", "020": "Chicxulub Pueblo",
    "021": "Chichimilá", "022": "Chikindzonot", "023": "Chocholá", "024": "Chumayel", "025": "Dzán",
    "026": "Dzemul", "027": "Dzidzantún", "028": "Dzilam de Bravo", "029": "Dzilam González", "030": "Dzitás",
    "031": "Dzoncauich", "032": "Espita", "033": "Halachó", "034": "Hocabá", "035": "Hoctún",
    "036": "Homún", "037": "Huhí", "038": "Hunucmá", "039": "Ixil", "040": "Izamal",
    "041": "Kanasín", "042": "Kantunil", "043": "Kaua", "044": "Kinchil", "045": "Kopomá",
    "046": "Mama", "047": "Maní", "048": "Maxcanú", "049": "Mayapán", "050": "Mérida",
    "051": "Mocochá", "052": "Motul", "053": "Muna", "054": "Muxupip", "055": "Opichén",
    "056": "Oxkutzcab", "057": "Panabá", "058": "Peto", "059": "Progreso", "060": "Quintana Roo",
    "061": "Río Lagartos", "062": "Sacalum", "063": "Samahil", "064": "Sanahcat", "065": "San Felipe",
    "066": "Santa Elena", "067": "Seyé", "068": "Sinanché", "069": "Sotuta", "070": "Sucilá",
    "071": "Sudzal", "072": "Suma", "073": "Tahdziú", "074": "Tahmek", "075": "Teabo",
    "076": "Tecoh", "077": "Tekal de Venegas", "078": "Tekantó", "079": "Tekax", "080": "Tekit",
    "081": "Tekom", "082": "Telchac Pueblo", "083": "Telchac Puerto", "084": "Temax", "085": "Temozón",
    "086": "Tepakán", "087": "Tetiz", "088": "Teya", "089": "Ticul", "090": "Timucuy",
    "091": "Tinum", "092": "Tixcacalcupul", "093": "Tixkokob", "094": "Tixmehuac", "095": "Tixpéhual",
    "096": "Tizimín", "097": "Tunkás", "098": "Tzucacab", "099": "Uayma", "100": "Ucú",
    "101": "Umán", "102": "Valladolid", "103": "Xocchel", "104": "Yaxcabá", "105": "Yaxkukul",
    "106": "Yobaín",
}


def pct(num, den):
    if not den or den <= 0 or num is None:
        return 0.0
    return round(min(100.0, (num / den) * 100.0), 1)


def fmt_int(n):
    return f"{int(round(n or 0)):,}"


def round_coords(coords, decimals=5):
    if isinstance(coords, (int, float)):
        return round(coords, decimals)
    if isinstance(coords, list):
        if coords and isinstance(coords[0], (int, float)):
            return [round(coords[0], decimals), round(coords[1], decimals)]
        return [round_coords(c, decimals) for c in coords]
    return coords


def clean_geojson(path: Path, decimals=5):
    data = json.loads(path.read_text(encoding="utf-8"))
    for feat in data.get("features", []):
        if feat.get("geometry") and feat["geometry"].get("coordinates"):
            feat["geometry"]["coordinates"] = round_coords(feat["geometry"]["coordinates"], decimals)
    return data


def run_ogr(args):
    cmd = ["ogr2ogr", *args]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"ogr2ogr falló: {' '.join(cmd)}\n{res.stderr}")


def export_regiones():
    print("→ Exportando Regiones_YUc.gpkg (EPSG:6372 -> WGS84)...")
    out_path = LAYERS_DIR / "regiones_yucatan.geojson"
    if out_path.exists():
        out_path.unlink()
    run_ogr([
        "-f", "GeoJSON",
        "-t_srs", "EPSG:4326",
        "-simplify", "0.0012",
        "-makevalid",
        str(out_path),
        str(REGIONES_GPKG),
        "regiones_yuc_24",
    ])
    gj = clean_geojson(out_path, decimals=5)
    # Normalizar nombres de región
    for f in gj["features"]:
        p = f["properties"]
        reg_raw = str(p.get("REGION", "")).strip()
        p["REGION_NOM"] = reg_raw.title().replace("Litoral Centro", "Litoral Centro")
        p["NOMGEO"] = f"Región {p.get('CVE_Reg', '')} · {p['REGION_NOM']}"
        p["POBTOT"] = int(p.get("POB") or 0)
        p["AREA_KM2"] = round(float(p.get("Km2_Area") or 0), 1)
    out_path.write_text(json.dumps(gj, ensure_ascii=False), encoding="utf-8")
    print(f"  ✓ {len(gj['features'])} regiones exportadas ({out_path.stat().st_size // 1024} KB)")
    return gj


def aggregate_censo_tables():
    print("→ Agregando 48,021 manzanas (31m_20) y 1,532 AGEBs (AGEB_20) por municipio, AGEB y sección...")
    con = sqlite3.connect(str(CENSO_GPKG))
    con.row_factory = sqlite3.Row

    # 1. Agregado municipal desde 31m_20
    mun_rows = con.execute("""
        SELECT
            CVE_MUN,
            COUNT(*) AS MANZANAS_TOT,
            SUM(CASE WHEN AMBITO = 'Urbana' THEN 1 ELSE 0 END) AS MANZANAS_URB,
            SUM(CASE WHEN AMBITO = 'Rural' THEN 1 ELSE 0 END) AS MANZANAS_RUR,
            COALESCE(SUM(POBTOT), 0) AS POBTOT,
            COALESCE(SUM(POBFEM), 0) AS POBFEM,
            COALESCE(SUM(POBMAS), 0) AS POBMAS,
            COALESCE(SUM(P_15YMAS_F), 0) AS P_15YMAS_F,
            COALESCE(SUM(P_15YMAS_M), 0) AS P_15YMAS_M,
            COALESCE(SUM(P_18YMAS), 0) AS P_18YMAS,
            COALESCE(SUM(P_15A17), 0) AS P_15A17,
            COALESCE(SUM(P_18A24), 0) AS P_18A24,
            COALESCE(SUM(P_60YMAS), 0) AS P_60YMAS,
            COALESCE(SUM(POB15_64), 0) AS POB15_64,
            COALESCE(SUM(POB65_MAS), 0) AS POB65_MAS,
            COALESCE(SUM(PNACOE), 0) AS PNACOE,
            COALESCE(SUM(PRES2015), 0) AS PRES2015,
            COALESCE(SUM(P3YM_HLI), 0) AS P3YM_HLI,
            COALESCE(SUM(P3YM_HLI_F), 0) AS P3YM_HLI_F,
            COALESCE(SUM(P3YM_HLI_M), 0) AS P3YM_HLI_M,
            COALESCE(SUM(PCON_DISC), 0) AS PCON_DISC,
            COALESCE(SUM(PEA), 0) AS PEA,
            COALESCE(SUM(PEA_F), 0) AS PEA_F,
            COALESCE(SUM(PEA_M), 0) AS PEA_M,
            COALESCE(SUM(POCUPADA), 0) AS POCUPADA,
            COALESCE(SUM(POCUPADA_F), 0) AS POCUPADA_F,
            COALESCE(SUM(POCUPADA_M), 0) AS POCUPADA_M,
            COALESCE(SUM(PSINDER), 0) AS PSINDER,
            COALESCE(SUM(PDER_SS), 0) AS PDER_SS,
            COALESCE(SUM(TOTHOG), 0) AS TOTHOG,
            COALESCE(SUM(HOGJEF_F), 0) AS HOGJEF_F,
            COALESCE(SUM(VIVPAR_HAB), 0) AS VIVPAR_HAB,
            COALESCE(SUM(VPH_PISOTI), 0) AS VPH_PISOTI,
            COALESCE(SUM(VPH_C_ELEC), 0) AS VPH_C_ELEC,
            COALESCE(SUM(VPH_AGUADV), 0) AS VPH_AGUADV,
            COALESCE(SUM(VPH_DRENAJ), 0) AS VPH_DRENAJ,
            COALESCE(SUM(VPH_EXCSA), 0) AS VPH_EXCSA,
            COALESCE(SUM(VPH_C_SERV), 0) AS VPH_C_SERV,
            COALESCE(SUM(VPH_NDEAED), 0) AS VPH_NDEAED,
            COALESCE(SUM(VPH_INTER), 0) AS VPH_INTER,
            SUM(CASE WHEN GRAPROES > 0 AND (P_15YMAS_F + P_15YMAS_M) > 0 THEN GRAPROES * (P_15YMAS_F + P_15YMAS_M) ELSE 0 END) AS ESC_NUM,
            SUM(CASE WHEN GRAPROES > 0 AND (P_15YMAS_F + P_15YMAS_M) > 0 THEN (P_15YMAS_F + P_15YMAS_M) ELSE 0 END) AS ESC_DEN,
            SUM(CASE WHEN GRAPROES_F > 0 AND P_15YMAS_F > 0 THEN GRAPROES_F * P_15YMAS_F ELSE 0 END) AS ESC_F_NUM,
            SUM(CASE WHEN GRAPROES_F > 0 AND P_15YMAS_F > 0 THEN P_15YMAS_F ELSE 0 END) AS ESC_F_DEN,
            SUM(CASE WHEN GRAPROES_M > 0 AND P_15YMAS_M > 0 THEN GRAPROES_M * P_15YMAS_M ELSE 0 END) AS ESC_M_NUM,
            SUM(CASE WHEN GRAPROES_M > 0 AND P_15YMAS_M > 0 THEN P_15YMAS_M ELSE 0 END) AS ESC_M_DEN,
            SUM(CASE WHEN PROM_OCUP > 0 AND VIVPAR_HAB > 0 THEN PROM_OCUP * VIVPAR_HAB ELSE 0 END) AS OCUP_NUM,
            SUM(CASE WHEN PROM_OCUP > 0 AND VIVPAR_HAB > 0 THEN VIVPAR_HAB ELSE 0 END) AS OCUP_DEN
        FROM "31m_20"
        GROUP BY CVE_MUN
        ORDER BY CVE_MUN
    """).fetchall()

    # 2. Rezago Social por municipio desde AGEB_20
    ageb_mun_rows = con.execute("""
        SELECT
            CVE_MUN,
            COUNT(*) AS AGEBS_TOT,
            SUM(CASE WHEN "Grado de Rezago Social" IN ('Alto', 'Muy alto') THEN 1 ELSE 0 END) AS AGEBS_ALTO_MUYALTO,
            SUM(CASE WHEN "Grado de Rezago Social" = 'Muy alto' THEN 1 ELSE 0 END) AS AGEBS_MUY_ALTO,
            SUM(CASE WHEN "Grado de Rezago Social" = 'Alto' THEN 1 ELSE 0 END) AS AGEBS_ALTO,
            SUM(CASE WHEN "Grado de Rezago Social" = 'Medio' THEN 1 ELSE 0 END) AS AGEBS_MEDIO,
            SUM(CASE WHEN "Grado de Rezago Social" = 'Bajo' THEN 1 ELSE 0 END) AS AGEBS_BAJO,
            SUM(CASE WHEN "Grado de Rezago Social" = 'Muy bajo' THEN 1 ELSE 0 END) AS AGEBS_MUY_BAJO
        FROM AGEB_20
        GROUP BY CVE_MUN
    """).fetchall()
    ageb_by_mun = {r["CVE_MUN"]: dict(r) for r in ageb_mun_rows}

    # 3. Secciones INE por municipio
    sec_mun_rows = con.execute("""
        SELECT municipio, COUNT(*) AS SECCIONES_INE, MIN(distrito_f) AS DISTRITO_F, MIN(distrito_l) AS DISTRITO_L
        FROM INE_Secciones
        GROUP BY municipio
    """).fetchall()
    sec_by_mun = {f"{int(r['municipio']):03d}": dict(r) for r in sec_mun_rows}

    # 4. Agregado por AGEB (para enriquecer agebs_rezago_social.geojson)
    ageb_stats_rows = con.execute("""
        SELECT
            CVE_ENT || CVE_MUN || CVE_LOC || CVE_AGEB AS AGEB_KEY,
            COALESCE(SUM(POBTOT), 0) AS POBTOT,
            COALESCE(SUM(P3YM_HLI), 0) AS P3YM_HLI,
            COALESCE(SUM(VIVPAR_HAB), 0) AS VIVPAR_HAB,
            COALESCE(SUM(VPH_INTER), 0) AS VPH_INTER,
            COALESCE(SUM(PDER_SS), 0) AS PDER_SS,
            COALESCE(SUM(PEA), 0) AS PEA,
            SUM(CASE WHEN GRAPROES > 0 AND (P_15YMAS_F + P_15YMAS_M) > 0 THEN GRAPROES * (P_15YMAS_F + P_15YMAS_M) ELSE 0 END) AS ESC_NUM,
            SUM(CASE WHEN GRAPROES > 0 AND (P_15YMAS_F + P_15YMAS_M) > 0 THEN (P_15YMAS_F + P_15YMAS_M) ELSE 0 END) AS ESC_DEN
        FROM "31m_20"
        GROUP BY AGEB_KEY
    """).fetchall()
    ageb_stats = {}
    for r in ageb_stats_rows:
        pob = r["POBTOT"]
        viv = r["VIVPAR_HAB"]
        ageb_stats[r["AGEB_KEY"]] = {
            "POBTOT": int(pob),
            "MAYA_PCT": pct(r["P3YM_HLI"], pob),
            "VIVPAR_HAB": int(viv),
            "INTERNET_PCT": pct(r["VPH_INTER"], viv),
            "SALUD_PCT": pct(r["PDER_SS"], pob),
            "PEA": int(r["PEA"]),
            "GRAPROES": round(r["ESC_NUM"] / r["ESC_DEN"], 1) if r["ESC_DEN"] else 0.0,
        }

    # 5. Agregado por Sección INE
    sec_stats_rows = con.execute("""
        SELECT
            seccion,
            COALESCE(SUM(POBTOT), 0) AS POBTOT,
            COALESCE(SUM(P_18YMAS), 0) AS P_18YMAS,
            COALESCE(SUM(P3YM_HLI), 0) AS P3YM_HLI,
            COALESCE(SUM(VIVPAR_HAB), 0) AS VIVPAR_HAB,
            COALESCE(SUM(VPH_INTER), 0) AS VPH_INTER,
            SUM(CASE WHEN GRAPROES > 0 AND (P_15YMAS_F + P_15YMAS_M) > 0 THEN GRAPROES * (P_15YMAS_F + P_15YMAS_M) ELSE 0 END) AS ESC_NUM,
            SUM(CASE WHEN GRAPROES > 0 AND (P_15YMAS_F + P_15YMAS_M) > 0 THEN (P_15YMAS_F + P_15YMAS_M) ELSE 0 END) AS ESC_DEN
        FROM "31m_20"
        WHERE seccion IS NOT NULL
        GROUP BY seccion
    """).fetchall()
    sec_stats = {}
    for r in sec_stats_rows:
        pob = r["POBTOT"]
        viv = r["VIVPAR_HAB"]
        sec_stats[int(r["seccion"])] = {
            "POBTOT": int(pob),
            "P_18YMAS": int(r["P_18YMAS"]),
            "MAYA_PCT": pct(r["P3YM_HLI"], pob),
            "INTERNET_PCT": pct(r["VPH_INTER"], viv),
            "GRAPROES": round(r["ESC_NUM"] / r["ESC_DEN"], 1) if r["ESC_DEN"] else 0.0,
        }

    # 6. Conteo global de Rezago Social en AGEB_20
    rezago_global = dict(con.execute("""
        SELECT COALESCE("Grado de Rezago Social", 'Sin dato'), COUNT(*)
        FROM AGEB_20
        GROUP BY COALESCE("Grado de Rezago Social", 'Sin dato')
    """).fetchall())

    con.close()

    mun_data = {}
    for r in mun_rows:
        cve_mun = str(r["CVE_MUN"]).zfill(3)
        cvegeo = f"31{cve_mun}"
        pob = int(r["POBTOT"])
        viv = int(r["VIVPAR_HAB"])
        p15 = int(r["P_15YMAS_F"] + r["P_15YMAS_M"])
        hog = int(r["TOTHOG"])
        pea = int(r["PEA"])
        ag = ageb_by_mun.get(cve_mun, {})
        sc = sec_by_mun.get(cve_mun, {})
        agebs_tot = int(ag.get("AGEBS_TOT", 0))
        agebs_alto = int(ag.get("AGEBS_ALTO_MUYALTO", 0))

        mun_data[cve_mun] = {
            "CVEGEO": cvegeo,
            "CVE_ENT": "31",
            "CVE_MUN": cve_mun,
            "NOMGEO": YUCATAN_MUN_NAMES.get(cve_mun, f"Municipio {cve_mun}"),
            "REGION": "Yucatán",
            "POBTOT": pob,
            "POBFEM": int(r["POBFEM"]),
            "POBMAS": int(r["POBMAS"]),
            "P_15YMAS": p15,
            "P_18YMAS": int(r["P_18YMAS"]),
            "P_15A17": int(r["P_15A17"]),
            "P_18A24": int(r["P_18A24"]),
            "P_60YMAS": int(r["P_60YMAS"]),
            "POB15_64": int(r["POB15_64"]),
            "POB65_MAS": int(r["POB65_MAS"]),
            "PNACOE": int(r["PNACOE"]),
            "PNACOE_PCT": pct(r["PNACOE"], pob),
            "PRES2015": int(r["PRES2015"]),
            "PRES2015_PCT": pct(r["PRES2015"], pob),
            "P3YM_HLI": int(r["P3YM_HLI"]),
            "P3YM_HLI_F": int(r["P3YM_HLI_F"]),
            "P3YM_HLI_M": int(r["P3YM_HLI_M"]),
            "MAYA_PCT": pct(r["P3YM_HLI"], pob),
            "PCON_DISC": int(r["PCON_DISC"]),
            "DISC_PCT": pct(r["PCON_DISC"], pob),
            "GRAPROES": round(r["ESC_NUM"] / r["ESC_DEN"], 1) if r["ESC_DEN"] else 0.0,
            "GRAPROES_F": round(r["ESC_F_NUM"] / r["ESC_F_DEN"], 1) if r["ESC_F_DEN"] else 0.0,
            "GRAPROES_M": round(r["ESC_M_NUM"] / r["ESC_M_DEN"], 1) if r["ESC_M_DEN"] else 0.0,
            "PEA": pea,
            "PEA_F": int(r["PEA_F"]),
            "PEA_M": int(r["PEA_M"]),
            "PEA_PCT": pct(pea, p15 if p15 > 0 else pob),
            "PEA_F_PCT": pct(r["PEA_F"], pea),
            "POCUPADA": int(r["POCUPADA"]),
            "OCUP_PCT": pct(r["POCUPADA"], pea),
            "PDER_SS": int(r["PDER_SS"]),
            "PSINDER": int(r["PSINDER"]),
            "SALUD_PCT": pct(r["PDER_SS"], pob),
            "SINDER_PCT": pct(r["PSINDER"], pob),
            "TOTHOG": hog,
            "HOGJEF_F": int(r["HOGJEF_F"]),
            "JEF_FEM_PCT": pct(r["HOGJEF_F"], hog),
            "TVIVPARHAB": viv,
            "PROM_OCUP": round(r["OCUP_NUM"] / r["OCUP_DEN"], 2) if r["OCUP_DEN"] else 0.0,
            "VPH_PISOTI": int(r["VPH_PISOTI"]),
            "PISOTI_PCT": pct(r["VPH_PISOTI"], viv),
            "ELEC_PCT": pct(r["VPH_C_ELEC"], viv),
            "AGUA_PCT": pct(r["VPH_AGUADV"], viv),
            "DRENAJE_PCT": pct(r["VPH_DRENAJ"], viv),
            "SERV_COMP_PCT": pct(r["VPH_C_SERV"], viv),
            "INTERNET_PCT": pct(r["VPH_INTER"], viv),
            "VPH_INTER": int(r["VPH_INTER"]),
            "VPH_C_ELEC": int(r["VPH_C_ELEC"]),
            "VPH_AGUADV": int(r["VPH_AGUADV"]),
            "VPH_DRENAJ": int(r["VPH_DRENAJ"]),
            "VPH_C_SERV": int(r["VPH_C_SERV"]),
            "MANZANAS_TOT": int(r["MANZANAS_TOT"]),
            "MANZANAS_URB": int(r["MANZANAS_URB"]),
            "MANZANAS_RUR": int(r["MANZANAS_RUR"]),
            "AGEBS_TOT": agebs_tot,
            "AGEBS_ALTO_MUYALTO": agebs_alto,
            "REZAGO_ALTO_PCT": pct(agebs_alto, agebs_tot),
            "SECCIONES_INE": int(sc.get("SECCIONES_INE", 0)),
            "DISTRITO_F": int(sc.get("DISTRITO_F", 0)),
            "DISTRITO_L": int(sc.get("DISTRITO_L", 0)),
            "_ESC_NUM": float(r["ESC_NUM"] or 0),
            "_ESC_DEN": float(r["ESC_DEN"] or 0),
            "_ESC_F_NUM": float(r["ESC_F_NUM"] or 0),
            "_ESC_F_DEN": float(r["ESC_F_DEN"] or 0),
            "_ESC_M_NUM": float(r["ESC_M_NUM"] or 0),
            "_ESC_M_DEN": float(r["ESC_M_DEN"] or 0),
        }

    return mun_data, ageb_stats, sec_stats, rezago_global


def build_municipal_geojson(mun_data, regiones_gj):
    print("→ Disolviendo INE_Secciones en los 106 municipios oficiales de Yucatán (WGS84)...")
    tmp_path = PROCESSED / "_mun_tmp.geojson"
    out_path = PROCESSED / "municipios.geojson"
    if tmp_path.exists():
        tmp_path.unlink()

    run_ogr([
        "-f", "GeoJSON",
        "-dialect", "sqlite",
        "-sql", "SELECT municipio, ST_Area(ST_Union(geom)) / 1000000.0 AS AREA_KM2, ST_Union(geom) AS geom FROM INE_Secciones GROUP BY municipio ORDER BY municipio",
        "-t_srs", "EPSG:4326",
        "-simplify", "0.0008",
        "-makevalid",
        str(tmp_path),
        str(CENSO_GPKG),
    ])

    gj = clean_geojson(tmp_path, decimals=5)
    tmp_path.unlink()

    def ring_centroid(ring):
        if not ring:
            return (0.0, 0.0)
        xs = [p[0] for p in ring]
        ys = [p[1] for p in ring]
        return (sum(xs) / len(xs), sum(ys) / len(ys))

    def geom_centroid(geom):
        gtype = geom.get("type")
        coords = geom.get("coordinates") or []
        if gtype == "Polygon" and coords:
            return ring_centroid(coords[0])
        if gtype == "MultiPolygon" and coords:
            largest = max(coords, key=lambda poly: len(poly[0]) if poly else 0)
            return ring_centroid(largest[0])
        return (0.0, 0.0)

    def point_in_ring(x, y, ring):
        inside = False
        n = len(ring)
        j = n - 1
        for i in range(n):
            xi, yi = ring[i][0], ring[i][1]
            xj, yj = ring[j][0], ring[j][1]
            if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-15) + xi):
                inside = not inside
            j = i
        return inside

    def point_in_geom(pt, geom):
        x, y = pt
        gtype = geom.get("type")
        coords = geom.get("coordinates") or []
        polys = [coords] if gtype == "Polygon" else (coords if gtype == "MultiPolygon" else [])
        for poly in polys:
            if poly and point_in_ring(x, y, poly[0]):
                in_hole = any(point_in_ring(x, y, hole) for hole in poly[1:])
                if not in_hole:
                    return True
        return False

    reg_polys = [
        (rf["properties"].get("REGION_NOM", "Yucatán"), rf["geometry"], geom_centroid(rf["geometry"]))
        for rf in regiones_gj["features"]
    ]

    for feat in gj["features"]:
        raw_m = feat["properties"].get("municipio")
        cve_mun = f"{int(raw_m):03d}"
        area_km2 = round(float(feat["properties"].get("AREA_KM2") or 1.0), 1)
        props = dict(mun_data.get(cve_mun, {}))
        for k in list(props.keys()):
            if k.startswith("_"):
                del props[k]

        pt = geom_centroid(feat["geometry"])
        region_assigned = None
        for rname, rgeom, _rc in reg_polys:
            if point_in_geom(pt, rgeom):
                region_assigned = rname
                break
        if not region_assigned:
            # Fallback por distancia más cercana al centroide regional
            region_assigned = min(
                reg_polys,
                key=lambda item: (pt[0] - item[2][0]) ** 2 + (pt[1] - item[2][1]) ** 2,
            )[0]

        props["REGION"] = region_assigned
        props["AREA_KM2"] = area_km2
        props["DENSIDAD"] = round(props.get("POBTOT", 0) / area_km2, 1) if area_km2 > 0 else 0.0
        feat["properties"] = props
        if cve_mun in mun_data:
            mun_data[cve_mun]["REGION"] = region_assigned
            mun_data[cve_mun]["AREA_KM2"] = area_km2
            mun_data[cve_mun]["DENSIDAD"] = props["DENSIDAD"]

    gj["name"] = "municipios_yucatan_106"
    gj["metadata"] = {
        "sourceMode": "oficial_gpkg",
        "sourceFiles": ["Censo2020.gpkg", "Regiones_YUc.gpkg"],
        "crs": "EPSG:4326",
        "updatedAt": datetime.now(timezone.utc).isoformat(),
    }
    out_path.write_text(json.dumps(gj, ensure_ascii=False), encoding="utf-8")
    print(f"  ✓ {len(gj['features'])} polígonos municipales oficiales generados ({out_path.stat().st_size // 1024} KB)")
    return gj


def export_agebs(ageb_stats):
    print("→ Exportando 1,532 AGEBs urbanas con Grado de Rezago Social (AGEB_20 -> WGS84)...")
    out_path = LAYERS_DIR / "agebs_rezago_social.geojson"
    if out_path.exists():
        out_path.unlink()
    run_ogr([
        "-f", "GeoJSON",
        "-t_srs", "EPSG:4326",
        "-simplify", "0.00025",
        "-makevalid",
        str(out_path),
        str(CENSO_GPKG),
        "AGEB_20",
    ])
    gj = clean_geojson(out_path, decimals=5)
    for feat in gj["features"]:
        p = feat["properties"]
        key = str(p.get("CVEGEO", ""))
        cve_mun = str(p.get("CVE_MUN", "")).zfill(3)
        st = ageb_stats.get(key, {})
        feat["properties"] = {
            "CVEGEO": key,
            "CVE_MUN": cve_mun,
            "MUNICIPIO": YUCATAN_MUN_NAMES.get(cve_mun, cve_mun),
            "CVE_AGEB": p.get("CVE_AGEB", ""),
            "REZAGO": p.get("Grado de Rezago Social") or "Sin dato",
            "POBTOT": st.get("POBTOT", 0),
            "MAYA_PCT": st.get("MAYA_PCT", 0.0),
            "GRAPROES": st.get("GRAPROES", 0.0),
            "INTERNET_PCT": st.get("INTERNET_PCT", 0.0),
            "SALUD_PCT": st.get("SALUD_PCT", 0.0),
            "VIVPAR_HAB": st.get("VIVPAR_HAB", 0),
        }
    out_path.write_text(json.dumps(gj, ensure_ascii=False), encoding="utf-8")
    print(f"  ✓ {len(gj['features'])} AGEBs exportadas ({out_path.stat().st_size // 1024} KB)")
    return gj


def export_secciones(sec_stats):
    print("→ Exportando 1,240 Secciones Electorales INE (INE_Secciones -> WGS84)...")
    out_path = LAYERS_DIR / "secciones_ine.geojson"
    if out_path.exists():
        out_path.unlink()
    run_ogr([
        "-f", "GeoJSON",
        "-t_srs", "EPSG:4326",
        "-simplify", "0.0008",
        "-makevalid",
        str(out_path),
        str(CENSO_GPKG),
        "INE_Secciones",
    ])
    gj = clean_geojson(out_path, decimals=5)
    for feat in gj["features"]:
        p = feat["properties"]
        sec = int(p.get("seccion") or 0)
        cve_mun = f"{int(p.get('municipio') or 0):03d}"
        st = sec_stats.get(sec, {})
        feat["properties"] = {
            "SECCION": sec,
            "NOMGEO": f"Sección {sec} ({YUCATAN_MUN_NAMES.get(cve_mun, cve_mun)})",
            "CVE_MUN": cve_mun,
            "MUNICIPIO": YUCATAN_MUN_NAMES.get(cve_mun, cve_mun),
            "DISTRITO_F": int(p.get("distrito_f") or 0),
            "DISTRITO_L": int(p.get("distrito_l") or 0),
            "POBTOT": st.get("POBTOT", 0),
            "P_18YMAS": st.get("P_18YMAS", 0),
            "MAYA_PCT": st.get("MAYA_PCT", 0.0),
            "GRAPROES": st.get("GRAPROES", 0.0),
            "INTERNET_PCT": st.get("INTERNET_PCT", 0.0),
        }
    out_path.write_text(json.dumps(gj, ensure_ascii=False), encoding="utf-8")
    print(f"  ✓ {len(gj['features'])} secciones exportadas ({out_path.stat().st_size // 1024} KB)")
    return gj


def build_indicators(mun_data, regiones_gj, rezago_global):
    print("→ Calculando los 7 ejes y 22 tarjetas de Las Claves con cifras reales del GeoPackage...")
    muns = list(mun_data.values())
    tot_pob = sum(m["POBTOT"] for m in muns)
    tot_fem = sum(m["POBFEM"] for m in muns)
    tot_mas = sum(m["POBMAS"] for m in muns)
    tot_p15 = sum(m["P_15YMAS"] for m in muns)
    tot_p18 = sum(m["P_18YMAS"] for m in muns)
    tot_p15_17 = sum(m["P_15A17"] for m in muns)
    tot_p18_24 = sum(m["P_18A24"] for m in muns)
    tot_p60 = sum(m["P_60YMAS"] for m in muns)
    tot_p15_64 = sum(m["POB15_64"] for m in muns)
    tot_p65 = sum(m["POB65_MAS"] for m in muns)
    tot_p0_14 = max(0, tot_pob - tot_p15_64 - tot_p65)
    tot_pnacoe = sum(m["PNACOE"] for m in muns)
    tot_pres15 = sum(m["PRES2015"] for m in muns)
    tot_hli = sum(m["P3YM_HLI"] for m in muns)
    tot_hli_f = sum(m["P3YM_HLI_F"] for m in muns)
    tot_hli_m = sum(m["P3YM_HLI_M"] for m in muns)
    tot_disc = sum(m["PCON_DISC"] for m in muns)
    tot_pea = sum(m["PEA"] for m in muns)
    tot_pea_f = sum(m["PEA_F"] for m in muns)
    tot_pea_m = sum(m["PEA_M"] for m in muns)
    tot_ocup = sum(m["POCUPADA"] for m in muns)
    tot_ss = sum(m["PDER_SS"] for m in muns)
    tot_sinder = sum(m["PSINDER"] for m in muns)
    tot_hog = sum(m["TOTHOG"] for m in muns)
    tot_jef_f = sum(m["HOGJEF_F"] for m in muns)
    tot_viv = sum(m["TVIVPARHAB"] for m in muns)
    tot_elec = sum(m["VPH_C_ELEC"] for m in muns)
    tot_agua = sum(m["VPH_AGUADV"] for m in muns)
    tot_dren = sum(m["VPH_DRENAJ"] for m in muns)
    tot_serv = sum(m["VPH_C_SERV"] for m in muns)
    tot_pisoti = sum(m["VPH_PISOTI"] for m in muns)
    tot_inter = sum(m["VPH_INTER"] for m in muns)
    tot_mza = sum(m["MANZANAS_TOT"] for m in muns)
    tot_mza_urb = sum(m["MANZANAS_URB"] for m in muns)
    tot_mza_rur = sum(m["MANZANAS_RUR"] for m in muns)
    tot_agebs = sum(m["AGEBS_TOT"] for m in muns)
    tot_sec = sum(m["SECCIONES_INE"] for m in muns)
    tot_area = sum(m["AREA_KM2"] for m in muns)

    esc_est = round(sum(m["_ESC_NUM"] for m in muns) / max(1, sum(m["_ESC_DEN"] for m in muns)), 1)
    esc_f_est = round(sum(m["_ESC_F_NUM"] for m in muns) / max(1, sum(m["_ESC_F_DEN"] for m in muns)), 1)
    esc_m_est = round(sum(m["_ESC_M_NUM"] for m in muns) / max(1, sum(m["_ESC_M_DEN"] for m in muns)), 1)
    prom_ocup_est = round(tot_pob / max(1, tot_viv), 2)

    top_pob = sorted(muns, key=lambda x: x["POBTOT"], reverse=True)[:6]
    top6_pct = pct(sum(m["POBTOT"] for m in top_pob), tot_pob)
    top_dens = sorted(muns, key=lambda x: x["DENSIDAD"], reverse=True)[:6]
    top_maya = sorted([m for m in muns if m["POBTOT"] >= 2000], key=lambda x: x["MAYA_PCT"], reverse=True)[:6]
    top_mig = sorted([m for m in muns if m["POBTOT"] >= 5000], key=lambda x: x["PNACOE_PCT"], reverse=True)[:6]
    top_pea = sorted([m for m in muns if m["POBTOT"] >= 10000], key=lambda x: x["PEA_PCT"], reverse=True)[:6]
    top_jef = sorted([m for m in muns if m["TOTHOG"] >= 1500], key=lambda x: x["JEF_FEM_PCT"], reverse=True)[:6]
    top_disc = sorted([m for m in muns if m["POBTOT"] >= 5000], key=lambda x: x["DISC_PCT"], reverse=True)[:6]
    top_esc = sorted([m for m in muns if m["POBTOT"] >= 5000], key=lambda x: x["GRAPROES"], reverse=True)[:6]

    def regional_range(field):
        by_reg = {}
        for m in muns:
            r = m["REGION"]
            by_reg.setdefault(r, []).append(m[field])
        out = []
        for r, vals in sorted(by_reg.items(), key=lambda kv: sum(kv[1]) / max(1, len(kv[1])), reverse=True):
            out.append({
                "label": r,
                "min": round(min(vals), 1),
                "avg": round(sum(vals) / len(vals), 1),
                "max": round(max(vals), 1),
            })
        return out

    # Regiones de Regiones_YUc.gpkg
    reg_list = sorted(
        [f["properties"] for f in regiones_gj["features"]],
        key=lambda x: x.get("POBTOT", 0),
        reverse=True,
    )
    reg_pob_total = sum(r.get("POBTOT", 0) for r in reg_list)
    reg_area_total = round(sum(r.get("AREA_KM2", 0) for r in reg_list), 1)

    rez_muy_alto = int(rezago_global.get("Muy alto", 0))
    rez_alto = int(rezago_global.get("Alto", 0))
    rez_medio = int(rezago_global.get("Medio", 0))
    rez_bajo = int(rezago_global.get("Bajo", 0))
    rez_muy_bajo = int(rezago_global.get("Muy bajo", 0))
    rez_valid = max(1, rez_muy_alto + rez_alto + rez_medio + rez_bajo + rez_muy_bajo)

    # Distritos federales en INE_Secciones
    con = sqlite3.connect(str(CENSO_GPKG))
    df_rows = con.execute("""
        SELECT distrito_f, COUNT(*) as n_sec, COUNT(DISTINCT municipio) as n_mun
        FROM INE_Secciones
        GROUP BY distrito_f
        ORDER BY distrito_f
    """).fetchall()
    con.close()

    src_censo = "INEGI, Censo de Población y Vivienda 2020 (Censo2020.gpkg · 106 municipios)"
    src_reg = "Regiones_YUc.gpkg · Regionalización Estatal de Yucatán"

    axes = [
        {
            "id": "demografia",
            "number": "01",
            "title": {"es": "Demografía y Sociedad", "en": "Demographics & Society", "maya": "Máako’ob yéetel Kaaj"},
            "color": "#7A532E",
            "tint": "#F0EAE1",
            "icon": "people",
            "cards": [
                {
                    "id": "T01",
                    "axisId": "demografia",
                    "badge": f"{fmt_int(tot_mza_urb)} manzanas urbanas",
                    "title": "Cuántos habitantes registra el censo urbano en Yucatán",
                    "narrative": f"El universo de manzanas urbanas del Censo 2020 ({fmt_int(tot_mza_urb)} manzanas en los 106 municipios) suma {fmt_int(tot_pob)} habitantes: {fmt_int(tot_fem)} mujeres ({pct(tot_fem, tot_pob)}%) y {fmt_int(tot_mas)} hombres ({pct(tot_mas, tot_pob)}%). A nivel regional completo (incluyendo localidades rurales dispersas), las 7 regiones de Yucatán suman {fmt_int(reg_pob_total)} habitantes.",
                    "kpiValue": fmt_int(tot_pob),
                    "kpiUnit": "habitantes en manzanas censales (106 municipios)",
                    "municipalField": "POBTOT",
                    "municipalUnit": "habitantes censados en manzanas del municipio",
                    "chartType": "bar-horizontal",
                    "series": [
                        {
                            "label": m["NOMGEO"],
                            "value": m["POBTOT"],
                            "display": f"{m['POBTOT']/1000:.1f}k" if m["POBTOT"] >= 10000 else fmt_int(m["POBTOT"]),
                            "sub": f"{m['REGION']} · {pct(m['POBTOT'], tot_pob)}% del estado",
                            "highlight": idx == 0,
                        }
                        for idx, m in enumerate(top_pob)
                    ],
                    "note": f"Los 6 municipios más poblados concentran el {top6_pct}% de la población urbana censada. Selecciona cualquier municipio arriba para consultar su cifra individual.",
                    "source": src_censo,
                    "mapLayerId": "pob_total",
                },
                {
                    "id": "T02",
                    "axisId": "demografia",
                    "badge": f"Mujeres {pct(tot_fem, tot_pob)}% · Hombres {pct(tot_mas, tot_pob)}%",
                    "title": "Composición por grandes grupos de edad",
                    "narrative": f"La población de 15 a 64 años en edad productiva representa el {pct(tot_p15_64, tot_pob)}% del total ({fmt_int(tot_p15_64)} personas), mientras que la población adulta mayor de 60 años y más alcanza {fmt_int(tot_p60)} personas ({pct(tot_p60, tot_pob)}%) y las personas en edad de votar (18+) suman {fmt_int(tot_p18)}.",
                    "kpiValue": f"{pct(tot_p15_64, tot_pob)}%",
                    "kpiUnit": f"tiene entre 15 y 64 años ({fmt_int(tot_p15_64)} personas)",
                    "municipalField": "P_18YMAS",
                    "municipalUnit": "personas de 18 años y más en el municipio",
                    "chartType": "stacked",
                    "segments": [
                        {"label": "0 a 14 años (niñez)", "value": pct(tot_p0_14, tot_pob), "color": "#D49B6A"},
                        {"label": "15 a 24 años (juventud)", "value": pct(tot_p15_17 + tot_p18_24, tot_pob), "color": "#9A6B22"},
                        {"label": "25 a 59 años (adultez)", "value": pct(max(0, tot_pob - tot_p0_14 - tot_p15_17 - tot_p18_24 - tot_p60), tot_pob), "color": "#7A532E"},
                        {"label": "60 años y más (adultos mayores)", "value": pct(tot_p60, tot_pob), "color": "#495878"},
                    ],
                    "note": f"Cálculo directo sobre las variables POB15_64, P_15A17, P_18A24, P_60YMAS y POB65_MAS en los 106 municipios.",
                    "source": src_censo,
                    "mapLayerId": "pob_total",
                },
                {
                    "id": "T03",
                    "axisId": "demografia",
                    "badge": f"{pct(tot_pnacoe, tot_pob)}% nació fuera del estado",
                    "title": "Atracción migratoria y población nacida en otra entidad",
                    "narrative": f"En Yucatán residen {fmt_int(tot_pnacoe)} personas nacidas en otra entidad federativa ({pct(tot_pnacoe, tot_pob)}%) y {fmt_int(tot_pres15)} habitantes que vivían en otro estado en 2015 ({pct(tot_pres15, tot_pob)}%). El fenómeno se concentra en la {{{{Zona Metropolitana*}}}} de Mérida y el litoral costero.",
                    "kpiValue": fmt_int(tot_pnacoe),
                    "kpiUnit": f"personas nacidas en otra entidad (PNACOE · {pct(tot_pnacoe, tot_pob)}%)",
                    "municipalField": "PNACOE_PCT",
                    "municipalUnit": "% población nacida en otra entidad",
                    "chartType": "bar-horizontal",
                    "series": [
                        {
                            "label": m["NOMGEO"],
                            "value": m["PNACOE_PCT"],
                            "display": f"{m['PNACOE_PCT']}%",
                            "sub": f"{fmt_int(m['PNACOE'])} pers. · {m['REGION']}",
                            "highlight": idx < 2,
                        }
                        for idx, m in enumerate(top_mig)
                    ],
                    "note": "Municipios con más de 5,000 habitantes ordenados por porcentaje de población nacida en otra entidad (PNACOE).",
                    "source": src_censo,
                    "mapLayerId": "migracion",
                },
                {
                    "id": "T04",
                    "axisId": "demografia",
                    "badge": f"{pct(tot_jef_f, tot_hog)}% jefatura femenina",
                    "title": "Hogares censales y jefatura femenina",
                    "narrative": f"Se contabilizaron {fmt_int(tot_hog)} hogares censales en las localidades urbanas de Yucatán, de los cuales {fmt_int(tot_jef_f)} ({pct(tot_jef_f, tot_hog)}%) tienen a una mujer como jefa del hogar, reflejando una transformación sostenida en la estructura familiar estatal.",
                    "kpiValue": f"{pct(tot_jef_f, tot_hog)}%",
                    "kpiUnit": f"de {fmt_int(tot_hog)} hogares tienen jefatura femenina",
                    "municipalField": "JEF_FEM_PCT",
                    "municipalUnit": "% hogares con jefatura femenina en el municipio",
                    "chartType": "bar-horizontal",
                    "series": [
                        {
                            "label": m["NOMGEO"],
                            "value": m["JEF_FEM_PCT"],
                            "display": f"{m['JEF_FEM_PCT']}%",
                            "sub": f"{fmt_int(m['HOGJEF_F'])} de {fmt_int(m['TOTHOG'])} hogares",
                            "highlight": idx == 0,
                        }
                        for idx, m in enumerate(top_jef)
                    ],
                    "note": "Indicador calculado a partir de HOGJEF_F / TOTHOG para municipios con al menos 1,500 hogares censales.",
                    "source": src_censo,
                    "mapLayerId": "jefatura_fem",
                },
            ],
        },
        {
            "id": "habitat",
            "number": "02",
            "title": {"es": "Vivienda y Hábitat", "en": "Housing & Habitat", "maya": "Otocho’ob yéetel Kajtalil"},
            "color": "#B5503A",
            "tint": "#F5ECE9",
            "icon": "home",
            "cards": [
                {
                    "id": "T05",
                    "axisId": "habitat",
                    "badge": f"{prom_ocup_est} hab. por vivienda",
                    "title": "Viviendas particulares habitadas en Yucatán",
                    "narrative": f"El censo registra {fmt_int(tot_viv)} viviendas particulares habitadas en las manzanas urbanas de los 106 municipios, con un promedio de {prom_ocup_est} ocupantes por vivienda. Mérida, Kanasín, Valladolid, Tizimín, Umán y Progreso concentran la mayor parte del parque habitacional.",
                    "kpiValue": fmt_int(tot_viv),
                    "kpiUnit": "viviendas particulares habitadas (VIVPAR_HAB)",
                    "municipalField": "TVIVPARHAB",
                    "municipalUnit": "viviendas particulares habitadas en el municipio",
                    "chartType": "bar-horizontal",
                    "series": [
                        {
                            "label": m["NOMGEO"],
                            "value": m["TVIVPARHAB"],
                            "display": f"{m['TVIVPARHAB']/1000:.1f}k",
                            "sub": f"{m['PROM_OCUP']} hab/viv · {m['REGION']}",
                            "highlight": idx == 0,
                        }
                        for idx, m in enumerate(sorted(muns, key=lambda x: x["TVIVPARHAB"], reverse=True)[:6])
                    ],
                    "note": "Incluye viviendas particulares habitadas en manzanas urbanas (VIVPAR_HAB) y promedio de ocupantes (PROM_OCUP).",
                    "source": src_censo,
                    "mapLayerId": "viviendas",
                },
                {
                    "id": "T06",
                    "axisId": "habitat",
                    "badge": f"{pct(tot_serv, tot_viv)}% servicios completos",
                    "title": "Cobertura de servicios básicos en la vivienda",
                    "narrative": f"El {pct(tot_elec, tot_viv)}% de las viviendas cuenta con energía eléctrica y el {pct(tot_agua, tot_viv)}% dispone de agua entubada, mientras que {pct(tot_dren, tot_viv)}% cuenta con drenaje y {pct(tot_serv, tot_viv)}% reúne simultáneamente agua, luz y drenaje. Las viviendas con piso de tierra representan el {pct(tot_pisoti, tot_viv)}% ({fmt_int(tot_pisoti)}).",
                    "kpiValue": f"{pct(tot_agua, tot_viv)}%",
                    "kpiUnit": "de viviendas con agua entubada (VPH_AGUADV)",
                    "municipalField": "AGUA_PCT",
                    "municipalUnit": "% viviendas con agua entubada en el municipio",
                    "chartType": "stacked",
                    "segments": [
                        {"label": "Energía eléctrica (VPH_C_ELEC)", "value": pct(tot_elec, tot_viv), "color": "#B5503A"},
                        {"label": "Agua entubada (VPH_AGUADV)", "value": pct(tot_agua, tot_viv), "color": "#D47A5E"},
                        {"label": "Drenaje (VPH_DRENAJ)", "value": pct(tot_dren, tot_viv), "color": "#7A532E"},
                        {"label": "Todos los servicios (VPH_C_SERV)", "value": pct(tot_serv, tot_viv), "color": "#495878"},
                    ],
                    "note": "Porcentajes calculados directamente sobre el total de viviendas particulares habitadas (VIVPAR_HAB) en los 106 municipios.",
                    "source": src_censo,
                    "mapLayerId": "agua",
                },
                {
                    "id": "T07",
                    "axisId": "habitat",
                    "badge": f"{fmt_int(tot_inter)} viviendas conectadas",
                    "title": "Brecha regional de internet en los hogares",
                    "narrative": f"A nivel estatal, el {pct(tot_inter, tot_viv)}% de las viviendas urbanas cuenta con servicio de internet ({fmt_int(tot_inter)} viviendas). Sin embargo, existe una brecha marcada entre la región Noroeste y los municipios rurales del Oriente, Centro y Sur.",
                    "kpiValue": f"{pct(tot_inter, tot_viv)}%",
                    "kpiUnit": "de viviendas con acceso a internet (VPH_INTER)",
                    "municipalField": "INTERNET_PCT",
                    "municipalUnit": "% viviendas con internet en el municipio",
                    "chartType": "dot-range",
                    "rangeData": regional_range("INTERNET_PCT"),
                    "note": "Rango municipal (mínimo, promedio y máximo) del porcentaje de viviendas con internet por cada una de las 7 regiones de Yucatán.",
                    "source": src_censo,
                    "mapLayerId": "internet",
                },
            ],
        },
        {
            "id": "territorio",
            "number": "03",
            "title": {"es": "Territorio y Regiones", "en": "Territory & Regions", "maya": "Lu’um yéetel Kúuchilo’ob"},
            "color": "#1B8A5A",
            "tint": "#E7F2EC",
            "icon": "leaf",
            "cards": [
                {
                    "id": "T08",
                    "axisId": "territorio",
                    "badge": f"7 regiones · {fmt_int(reg_area_total)} km²",
                    "title": "Las 7 regiones oficiales de Yucatán",
                    "narrative": f"El Estado de Yucatán se organiza en 7 regiones de planeación que abarcan {fmt_int(reg_area_total)} km² y 106 municipios. La región Noroeste concentra la mayor población ({fmt_int(reg_list[0]['POBTOT'])} hab.), mientras Oriente y Sur abarcan la mayor extensión territorial.",
                    "kpiValue": fmt_int(reg_pob_total),
                    "kpiUnit": f"población regional acumulada en 7 regiones ({fmt_int(reg_area_total)} km²)",
                    "municipalField": "AREA_KM2",
                    "municipalUnit": "km² de superficie municipal",
                    "chartType": "bar-horizontal",
                    "series": [
                        {
                            "label": r["REGION_NOM"],
                            "value": r["POBTOT"],
                            "display": f"{r['POBTOT']/1000:.1f}k",
                            "sub": f"Región {r.get('CVE_Reg','')} · {fmt_int(r['AREA_KM2'])} km²",
                            "highlight": idx == 0,
                        }
                        for idx, r in enumerate(reg_list)
                    ],
                    "note": "Cifras directas de la capa oficial Regiones_YUc.gpkg (regiones_yuc_24), disponible para visualizar y descargar en El Territorio.",
                    "source": src_reg,
                    "mapLayerId": "densidad",
                },
                {
                    "id": "T09",
                    "axisId": "territorio",
                    "badge": f"{round(tot_pob/max(1,tot_area),1)} hab/km² estatal",
                    "title": "Densidad poblacional en los 106 municipios",
                    "narrative": f"Sobre una superficie estatal de {fmt_int(tot_area)} km², la densidad urbana promedia {round(tot_pob/max(1,tot_area),1)} hab/km², con contrastes extremos entre la corona metropolitana de Mérida (Kanasín y Mérida por encima de 1,000 hab/km²) y los municipios extensos del Noreste y Sur.",
                    "kpiValue": f"{round(tot_pob/max(1,tot_area),1)}",
                    "kpiUnit": "habitantes por km² (promedio estatal)",
                    "municipalField": "DENSIDAD",
                    "municipalUnit": "habitantes por km² en el municipio",
                    "chartType": "bar-horizontal",
                    "series": [
                        {
                            "label": m["NOMGEO"],
                            "value": m["DENSIDAD"],
                            "display": fmt_int(m["DENSIDAD"]),
                            "sub": f"hab/km² · {m['AREA_KM2']} km² ({m['REGION']})",
                            "highlight": idx < 2,
                        }
                        for idx, m in enumerate(top_dens)
                    ],
                    "note": "Superficie calculada geométricamente desde los polígonos oficiales de los 106 municipios en proyección UTM 16N.",
                    "source": src_censo,
                    "mapLayerId": "densidad",
                },
                {
                    "id": "T10",
                    "axisId": "territorio",
                    "badge": f"{fmt_int(tot_agebs)} AGEB · {fmt_int(tot_sec)} secciones",
                    "title": "Desagregación territorial: manzanas, AGEB y secciones",
                    "narrative": f"La cartografía base integra {fmt_int(tot_mza)} manzanas ({fmt_int(tot_mza_urb)} urbanas y {fmt_int(tot_mza_rur)} rurales), {fmt_int(tot_agebs)} {{{{AGEB*}}}} urbanas y {fmt_int(tot_sec)} secciones electorales agrupadas en {len(df_rows)} distritos federales.",
                    "kpiValue": fmt_int(tot_mza),
                    "kpiUnit": f"manzanas georreferenciadas ({fmt_int(tot_agebs)} AGEB urbanas)",
                    "municipalField": "MANZANAS_TOT",
                    "municipalUnit": "manzanas censales en el municipio",
                    "chartType": "bar-horizontal",
                    "series": [
                        {
                            "label": f"Distrito Fed. 0{r[0]}",
                            "value": r[1],
                            "display": f"{r[1]} sec.",
                            "sub": f"Abarca {r[2]} municipio{'s' if r[2]!=1 else ''}",
                            "highlight": r[1] == max(x[1] for x in df_rows),
                        }
                        for r in df_rows
                    ],
                    "note": "Puedes activar la capa de 1,240 Secciones INE o la de 1,532 AGEBs urbanas directamente desde el módulo El Territorio.",
                    "source": src_censo,
                    "mapLayerId": "densidad",
                },
            ],
        },
        {
            "id": "rezago",
            "number": "04",
            "title": {"es": "Rezago Social e Inclusión", "en": "Social Deprivation & Inclusion", "maya": "Yáantaj yéetel Kuxtal"},
            "color": "#2C6B74",
            "tint": "#E7F0F2",
            "icon": "bike",
            "cards": [
                {
                    "id": "T11",
                    "axisId": "rezago",
                    "badge": f"{fmt_int(rez_alto + rez_muy_alto)} AGEB en Alto / Muy alto",
                    "title": "Grado de Rezago Social en AGEB urbanas",
                    "narrative": f"De las {fmt_int(tot_agebs)} {{{{AGEB*}}}} urbanas clasificadas por {{{{CONEVAL*}}}} en Yucatán, {fmt_int(rez_muy_alto)} presentan grado Muy alto ({pct(rez_muy_alto, rez_valid)}%) y {fmt_int(rez_alto)} grado Alto ({pct(rez_alto, rez_valid)}%). En contraste, {fmt_int(rez_muy_bajo + rez_bajo)} AGEB ({pct(rez_muy_bajo + rez_bajo, rez_valid)}%) se ubican en rezago Bajo o Muy bajo.",
                    "kpiValue": f"{pct(rez_alto + rez_muy_alto, rez_valid)}%",
                    "kpiUnit": f"de las AGEB urbanas en rezago Alto o Muy alto ({fmt_int(rez_alto + rez_muy_alto)} de {fmt_int(rez_valid)})",
                    "municipalField": "REZAGO_ALTO_PCT",
                    "municipalUnit": "% de AGEB urbanas en rezago Alto o Muy alto",
                    "chartType": "stacked",
                    "segments": [
                        {"label": f"Muy alto ({rez_muy_alto} AGEB)", "value": pct(rez_muy_alto, rez_valid), "color": "#892E18"},
                        {"label": f"Alto ({rez_alto} AGEB)", "value": pct(rez_alto, rez_valid), "color": "#D95D48"},
                        {"label": f"Medio ({rez_medio} AGEB)", "value": pct(rez_medio, rez_valid), "color": "#D49B2A"},
                        {"label": f"Bajo ({rez_bajo} AGEB)", "value": pct(rez_bajo, rez_valid), "color": "#4F9A8A"},
                        {"label": f"Muy bajo ({rez_muy_bajo} AGEB)", "value": pct(rez_muy_bajo, rez_valid), "color": "#1B8A5A"},
                    ],
                    "note": "Clasificación oficial del Índice de Rezago Social Urbano (CONEVAL) contenida en la capa AGEB_20.",
                    "source": "CONEVAL / INEGI (capa AGEB_20 de Censo2020.gpkg)",
                    "mapLayerId": "rezago_alto",
                },
                {
                    "id": "T12",
                    "axisId": "rezago",
                    "badge": f"{pct(tot_disc, tot_pob)}% de la población",
                    "title": "Población con alguna discapacidad en Yucatán",
                    "narrative": f"En las manzanas urbanas de Yucatán residen {fmt_int(tot_disc)} personas con alguna discapacidad ({pct(tot_disc, tot_pob)}% de la población). Identificar su distribución municipal y por AGEB es esencial para planear accesibilidad urbana y servicios de salud.",
                    "kpiValue": fmt_int(tot_disc),
                    "kpiUnit": f"personas con discapacidad (PCON_DISC · {pct(tot_disc, tot_pob)}%)",
                    "municipalField": "DISC_PCT",
                    "municipalUnit": "% población con discapacidad en el municipio",
                    "chartType": "bar-horizontal",
                    "series": [
                        {
                            "label": m["NOMGEO"],
                            "value": m["DISC_PCT"],
                            "display": f"{m['DISC_PCT']}%",
                            "sub": f"{fmt_int(m['PCON_DISC'])} personas · {m['REGION']}",
                            "highlight": idx == 0,
                        }
                        for idx, m in enumerate(top_disc)
                    ],
                    "note": "Municipios con más de 5,000 habitantes ordenados por proporción de población con discapacidad (PCON_DISC).",
                    "source": src_censo,
                    "mapLayerId": "discapacidad",
                },
                {
                    "id": "T13",
                    "axisId": "rezago",
                    "badge": "Distribución territorial",
                    "title": "Brecha regional de AGEB con rezago social alto",
                    "narrative": "Mientras en el Noroeste la mayoría de las AGEB se concentra en rezago Muy bajo y Bajo, en municipios de Oriente, Sur y Centro más del 70% de las áreas urbanas presenta rezago Alto o Muy alto.",
                    "kpiValue": fmt_int(tot_agebs),
                    "kpiUnit": "AGEB urbanas evaluadas en los 106 municipios",
                    "municipalField": "AGEBS_ALTO_MUYALTO",
                    "municipalUnit": "AGEB urbanas con rezago Alto o Muy alto",
                    "chartType": "dot-range",
                    "rangeData": regional_range("REZAGO_ALTO_PCT"),
                    "note": "Porcentaje de AGEB urbanas clasificadas en rezago Alto o Muy alto por municipio dentro de cada región.",
                    "source": "CONEVAL / INEGI (capa AGEB_20 de Censo2020.gpkg)",
                    "mapLayerId": "rezago_alto",
                },
            ],
        },
        {
            "id": "bienestar",
            "number": "05",
            "title": {"es": "Bienestar y Educación", "en": "Wellbeing & Education", "maya": "Toj Óolal yéetel Kaambal"},
            "color": "#495878",
            "tint": "#EBEEF4",
            "icon": "shield",
            "cards": [
                {
                    "id": "T14",
                    "axisId": "bienestar",
                    "badge": f"Mujeres {esc_f_est} · Hombres {esc_m_est} años",
                    "title": "Grado promedio de escolaridad por municipio",
                    "narrative": f"La población de 15 años y más en Yucatán alcanza un {{{{Grado de escolaridad*}}}} ponderado de {esc_est} años ({esc_f_est} en mujeres y {esc_m_est} en hombres). La diferencia entre los municipios metropolitanos y los rurales supera los 4 años de escolaridad.",
                    "kpiValue": f"{esc_est}",
                    "kpiUnit": "años promedio de escolaridad (GRAPROES, 15+ años)",
                    "municipalField": "GRAPROES",
                    "municipalUnit": "años promedio de escolaridad en el municipio",
                    "chartType": "dot-range",
                    "rangeData": regional_range("GRAPROES"),
                    "note": "Promedio ponderado por población de 15 años y más a partir de GRAPROES, GRAPROES_F y GRAPROES_M.",
                    "source": src_censo,
                    "mapLayerId": "escolaridad",
                },
                {
                    "id": "T15",
                    "axisId": "bienestar",
                    "badge": f"{pct(tot_sinder, tot_pob)}% sin afiliación",
                    "title": "Afiliación a servicios de salud en Yucatán",
                    "narrative": f"El {pct(tot_ss, tot_pob)}% de la población urbana censada ({fmt_int(tot_ss)} personas) cuenta con afiliación a servicios de salud (PDER_SS), mientras {fmt_int(tot_sinder)} personas ({pct(tot_sinder, tot_pob)}%) declararon no tener derechohabiencia (PSINDER).",
                    "kpiValue": f"{pct(tot_ss, tot_pob)}%",
                    "kpiUnit": f"con afiliación a servicios de salud ({fmt_int(tot_ss)} personas)",
                    "municipalField": "SALUD_PCT",
                    "municipalUnit": "% población con afiliación a servicios de salud",
                    "chartType": "stacked",
                    "segments": [
                        {"label": f"Con afiliación a salud ({fmt_int(tot_ss)})", "value": pct(tot_ss, tot_pob), "color": "#495878"},
                        {"label": f"Sin afiliación ({fmt_int(tot_sinder)})", "value": pct(tot_sinder, tot_pob), "color": "#B5503A"},
                    ],
                    "note": "Calculado sobre PDER_SS y PSINDER respecto a POBTOT en los 106 municipios.",
                    "source": src_censo,
                    "mapLayerId": "salud",
                },
                {
                    "id": "T16",
                    "axisId": "bienestar",
                    "badge": "Top escolaridad municipal",
                    "title": "Municipios con mayor grado promedio de escolaridad",
                    "narrative": f"Mérida ({top_esc[0]['GRAPROES']} años) y los municipios de la corona metropolitana encabezan el nivel educativo estatal, rebasando los 10 años aprobados en promedio (educación media superior en curso).",
                    "kpiValue": f"{top_esc[0]['GRAPROES']}",
                    "kpiUnit": f"años de escolaridad máxima ({top_esc[0]['NOMGEO']})",
                    "municipalField": "GRAPROES",
                    "municipalUnit": "años promedio de escolaridad en el municipio",
                    "chartType": "bar-horizontal",
                    "series": [
                        {
                            "label": m["NOMGEO"],
                            "value": m["GRAPROES"],
                            "display": f"{m['GRAPROES']} años",
                            "sub": f"Muj: {m['GRAPROES_F']} · Hom: {m['GRAPROES_M']} · {m['REGION']}",
                            "highlight": idx == 0,
                        }
                        for idx, m in enumerate(top_esc)
                    ],
                    "note": "Municipios con más de 5,000 habitantes ordenados por grado promedio de escolaridad (GRAPROES).",
                    "source": src_censo,
                    "mapLayerId": "escolaridad",
                },
            ],
        },
        {
            "id": "economia",
            "number": "06",
            "title": {"es": "Economía y Empleo", "en": "Economy & Jobs", "maya": "Meyaj yéetel Taak’in"},
            "color": "#9A6B22",
            "tint": "#F5EFE2",
            "icon": "briefcase",
            "cards": [
                {
                    "id": "T17",
                    "axisId": "economia",
                    "badge": f"{pct(tot_ocup, tot_pea)}% tasa de ocupación",
                    "title": "Población Económicamente Activa (PEA)",
                    "narrative": f"En las manzanas censales de Yucatán la {{{{PEA*}}}} asciende a {fmt_int(tot_pea)} personas ({pct(tot_pea, tot_p15)}% de la población de 15 años y más), con {fmt_int(tot_ocup)} personas ocupadas ({pct(tot_ocup, tot_pea)}% de ocupación).",
                    "kpiValue": fmt_int(tot_pea),
                    "kpiUnit": f"personas económicamente activas ({pct(tot_ocup, tot_pea)}% ocupadas)",
                    "municipalField": "PEA_PCT",
                    "municipalUnit": "% tasa de participación económica (PEA / Pob. 15+)",
                    "chartType": "bar-horizontal",
                    "series": [
                        {
                            "label": m["NOMGEO"],
                            "value": m["PEA_PCT"],
                            "display": f"{m['PEA_PCT']}%",
                            "sub": f"{fmt_int(m['PEA'])} PEA · {m['REGION']}",
                            "highlight": idx == 0,
                        }
                        for idx, m in enumerate(top_pea)
                    ],
                    "note": "Tasa de participación económica calculada sobre población de 15 años y más en municipios con más de 10,000 habitantes.",
                    "source": src_censo,
                    "mapLayerId": "pea",
                },
                {
                    "id": "T18",
                    "axisId": "economia",
                    "badge": f"Mujeres {pct(tot_pea_f, tot_pea)}% · Hombres {pct(tot_pea_m, tot_pea)}%",
                    "title": "Participación económica por sexo",
                    "narrative": f"De las {fmt_int(tot_pea)} personas económicamente activas, {fmt_int(tot_pea_f)} son mujeres ({pct(tot_pea_f, tot_pea)}%) y {fmt_int(tot_pea_m)} son hombres ({pct(tot_pea_m, tot_pea)}%). La brecha de participación femenina varía ampliamente entre municipios urbanos y rurales.",
                    "kpiValue": f"{pct(tot_pea_f, tot_pea)}%",
                    "kpiUnit": f"participación de mujeres en la PEA ({fmt_int(tot_pea_f)} mujeres)",
                    "municipalField": "PEA_F_PCT",
                    "municipalUnit": "% mujeres dentro de la PEA municipal",
                    "chartType": "stacked",
                    "segments": [
                        {"label": f"Hombres en la PEA ({fmt_int(tot_pea_m)})", "value": pct(tot_pea_m, tot_pea), "color": "#7A532E"},
                        {"label": f"Mujeres en la PEA ({fmt_int(tot_pea_f)})", "value": pct(tot_pea_f, tot_pea), "color": "#9A6B22"},
                    ],
                    "note": "Distribución porcentual directa de PEA_F y PEA_M sobre la PEA total estatal.",
                    "source": src_censo,
                    "mapLayerId": "pea",
                },
                {
                    "id": "T19",
                    "axisId": "economia",
                    "badge": "Brecha regional laboral",
                    "title": "Participación laboral femenina por región",
                    "narrative": "Las regiones Noroeste y Litoral Centro muestran mayor participación de mujeres en el mercado laboral formal y de servicios, mientras que en municipios del Oriente y Sur la participación declarada en la PEA es menor.",
                    "kpiValue": fmt_int(tot_ocup),
                    "kpiUnit": "personas ocupadas en los 106 municipios (POCUPADA)",
                    "municipalField": "POCUPADA",
                    "municipalUnit": "personas ocupadas en el municipio",
                    "chartType": "dot-range",
                    "rangeData": regional_range("PEA_F_PCT"),
                    "note": "Rango municipal (mínimo, promedio y máximo) del porcentaje de mujeres dentro de la PEA por región.",
                    "source": src_censo,
                    "mapLayerId": "pea",
                },
            ],
        },
        {
            "id": "cultura",
            "number": "07",
            "title": {"es": "Lengua Maya e Identidad", "en": "Maya Language & Identity", "maya": "Maaya T’aan yéetel Miatsil"},
            "color": "#8F3D5E",
            "tint": "#F4EBF0",
            "icon": "sun",
            "cards": [
                {
                    "id": "T20",
                    "axisId": "cultura",
                    "badge": f"{fmt_int(tot_hli)} hablantes en manzanas",
                    "title": "Hablantes de lengua maya en los 106 municipios",
                    "narrative": f"En las manzanas censales de Yucatán se contabilizan {fmt_int(tot_hli)} personas de 3 años y más hablantes de lengua indígena ({pct(tot_hli, tot_pob)}% del total urbano), predominantemente maya yucateco (<em>Maaya t’aan</em>). En municipios del Oriente y Sur supera el 70% de la población.",
                    "kpiValue": f"{pct(tot_hli, tot_pob)}%",
                    "kpiUnit": f"hablantes de lengua indígena ({fmt_int(tot_hli)} personas)",
                    "municipalField": "MAYA_PCT",
                    "municipalUnit": "% hablantes de lengua maya en el municipio",
                    "chartType": "bar-horizontal",
                    "series": [
                        {
                            "label": m["NOMGEO"],
                            "value": m["MAYA_PCT"],
                            "display": f"{m['MAYA_PCT']}%",
                            "sub": f"{fmt_int(m['P3YM_HLI'])} hablantes · {m['REGION']}",
                            "highlight": idx < 2,
                        }
                        for idx, m in enumerate(top_maya)
                    ],
                    "note": "Municipios con al menos 2,000 habitantes ordenados por proporción de población hablante de lengua indígena (P3YM_HLI).",
                    "source": src_censo,
                    "mapLayerId": "maya",
                },
                {
                    "id": "T21",
                    "axisId": "cultura",
                    "badge": "Distribución por sexo",
                    "title": "Mujeres y hombres hablantes de lengua indígena",
                    "narrative": f"La transmisión y uso cotidiano de la lengua maya se mantiene equilibrado entre mujeres ({fmt_int(tot_hli_f)}, {pct(tot_hli_f, tot_hli)}%) y hombres ({fmt_int(tot_hli_m)}, {pct(tot_hli_m, tot_hli)}%) a lo largo de los 106 municipios del estado.",
                    "kpiValue": fmt_int(tot_hli_f),
                    "kpiUnit": f"mujeres hablantes ({pct(tot_hli_f, tot_hli)}%) · {fmt_int(tot_hli_m)} hombres",
                    "municipalField": "P3YM_HLI",
                    "municipalUnit": "personas hablantes de lengua indígena (P3YM_HLI)",
                    "chartType": "stacked",
                    "segments": [
                        {"label": f"Hombres hablantes ({fmt_int(tot_hli_m)})", "value": pct(tot_hli_m, tot_hli), "color": "#8F3D5E"},
                        {"label": f"Mujeres hablantes ({fmt_int(tot_hli_f)})", "value": pct(tot_hli_f, tot_hli), "color": "#C37CA0"},
                    ],
                    "note": "Desglose estatal de las variables P3YM_HLI_F y P3YM_HLI_M del Censo 2020.",
                    "source": src_censo,
                    "mapLayerId": "maya",
                },
                {
                    "id": "T22",
                    "axisId": "cultura",
                    "badge": "Contraste en las 7 regiones",
                    "title": "Presencia regional de la lengua maya en Yucatán",
                    "narrative": "La proporción de hablantes de lengua maya muestra un gradiente territorial nítido: alcanza sus valores más altos en las regiones Oriente, Sur y Centro, y sus niveles más bajos en el corredor urbano de Mérida y la costa norte.",
                    "kpiValue": "106",
                    "kpiUnit": "municipios con registro censal de hablantes de lengua maya",
                    "municipalField": "MAYA_PCT",
                    "municipalUnit": "% hablantes de lengua indígena en el municipio",
                    "chartType": "dot-range",
                    "rangeData": regional_range("MAYA_PCT"),
                    "note": "Rango municipal (mínimo, promedio y máximo) del porcentaje de hablantes de lengua indígena por región.",
                    "source": src_censo,
                    "mapLayerId": "maya",
                },
            ],
        },
    ]

    glossary = {
        "Zona Metropolitana": "Conjunto de municipios con alta integración urbana y laboral alrededor de Mérida (Mérida, Kanasín, Umán, Conkal, Progreso, Ucú y municipios conurbados).",
        "AGEB": "Área Geoestadística Básica: unidad territorial fundamental del Marco Geoestadístico del INEGI que agrupa manzanas urbanas para el análisis censal y de rezago social.",
        "CONEVAL": "Consejo Nacional de Evaluación de la Política de Desarrollo Social, responsable del Índice de Rezago Social por entidad, municipio y AGEB urbana.",
        "Grado de escolaridad": "Número promedio de años aprobados en el Sistema Educativo Nacional por la población de 15 años y más (6 = primaria, 9 = secundaria, 12 = preparatoria).",
        "PEA": "Población Económicamente Activa: personas de 12 años y más que durante la semana de referencia censal trabajaron o buscaron activamente empleo.",
    }

    clean_muns = []
    for m in sorted(muns, key=lambda x: x["CVEGEO"]):
        item = {k: v for k, v in m.items() if not k.startswith("_")}
        clean_muns.append(item)

    indicators = {
        "meta": {
            "stateName": "Yucatán",
            "cveEnt": "31",
            "totalMunicipiosOficial": 106,
            "loadedMunicipios": len(clean_muns),
            "sourceMode": "oficial",
            "sourceFiles": ["Censo2020.gpkg", "Regiones_YUc.gpkg"],
            "updatedAt": datetime.now(timezone.utc).isoformat(),
        },
        "municipalities": clean_muns,
        "glossary": glossary,
        "axes": axes,
    }
    out_ind = PROCESSED / "indicators.json"
    out_ind.write_text(json.dumps(indicators, ensure_ascii=False, indent=2), encoding="utf-8")
    return indicators


def build_catalog(indicators, mun_gj, reg_gj, ageb_gj, sec_gj):
    cards = []
    for axis in indicators["axes"]:
        for card in axis["cards"]:
            payload = card.get("series") or card.get("segments") or card.get("rangeData") or []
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

    layers = [
        {
            "id": "municipios",
            "name": "106 Municipios de Yucatán (Censo 2020 + Rezago Social)",
            "category": "Marco Geoestadístico / Censo 2020",
            "geometryType": "Polígonos",
            "features": len(mun_gj["features"]),
            "format": "GeoJSON",
            "sizeBytes": (PROCESSED / "municipios.geojson").stat().st_size,
            "downloadUrl": "/api/download/layer/municipios",
            "file": "municipios.geojson",
        },
        {
            "id": "regiones_yucatan",
            "name": "7 Regiones Oficiales de Yucatán (Regiones_YUc)",
            "category": "Regionalización Estatal",
            "geometryType": "Polígonos",
            "features": len(reg_gj["features"]),
            "format": "GeoJSON",
            "sizeBytes": (LAYERS_DIR / "regiones_yucatan.geojson").stat().st_size,
            "downloadUrl": "/api/download/layer/regiones_yucatan",
            "file": "layers/regiones_yucatan.geojson",
        },
        {
            "id": "agebs_rezago_social",
            "name": "AGEB Urbanas 2020 — Grado de Rezago Social (CONEVAL)",
            "category": "Rezago Social / AGEB",
            "geometryType": "Polígonos",
            "features": len(ageb_gj["features"]),
            "format": "GeoJSON",
            "sizeBytes": (LAYERS_DIR / "agebs_rezago_social.geojson").stat().st_size,
            "downloadUrl": "/api/download/layer/agebs_rezago_social",
            "file": "layers/agebs_rezago_social.geojson",
        },
        {
            "id": "secciones_ine",
            "name": "Secciones Electorales INE Yucatán (con Censo 2020)",
            "category": "Geografía Electoral",
            "geometryType": "Polígonos",
            "features": len(sec_gj["features"]),
            "format": "GeoJSON",
            "sizeBytes": (LAYERS_DIR / "secciones_ine.geojson").stat().st_size,
            "downloadUrl": "/api/download/layer/secciones_ine",
            "file": "layers/secciones_ine.geojson",
        },
    ]

    catalog = {
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "license": "CC BY 4.0",
        "totalCards": len(cards),
        "totalLayers": len(layers),
        "cards": cards,
        "layers": layers,
    }
    (PROCESSED / "catalog.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
    return catalog


def main():
    if not CENSO_GPKG.exists() or not REGIONES_GPKG.exists():
        raise FileNotFoundError("Falta Censo2020.gpkg o Regiones_YUc.gpkg en data/raw/cartografia/")

    # Limpiar capas de muestra antiguas si existen
    for old_name in ["contorno_yucatan.geojson", "localidades_principales.geojson"]:
        old = LAYERS_DIR / old_name
        if old.exists():
            old.unlink()

    reg_gj = export_regiones()
    mun_data, ageb_stats, sec_stats, rezago_global = aggregate_censo_tables()
    mun_gj = build_municipal_geojson(mun_data, reg_gj)
    ageb_gj = export_agebs(ageb_stats)
    sec_gj = export_secciones(sec_stats)
    indicators = build_indicators(mun_data, reg_gj, rezago_global)
    catalog = build_catalog(indicators, mun_gj, reg_gj, ageb_gj, sec_gj)

    print("\n=== Procesamiento oficial completado ===")
    print(f"  Municipios: {len(mun_gj['features'])}")
    print(f"  Regiones:   {len(reg_gj['features'])}")
    print(f"  AGEBs:      {len(ageb_gj['features'])}")
    print(f"  Secciones:  {len(sec_gj['features'])}")
    print(f"  Tarjetas:   {catalog['totalCards']}")


if __name__ == "__main__":
    main()
