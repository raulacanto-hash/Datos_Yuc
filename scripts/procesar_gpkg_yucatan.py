#!/usr/bin/env python3
"""
Procesador Oficial de Cartografía e Insumos INEGI -> Portal Datos Yucatán
-------------------------------------------------------------------------
Combina los insumos oficiales (sin distritos ni secciones electorales):
  - data/raw/cartografia/31mun.shp         (106 municipios oficiales INEGI)
  - data/raw/cartografia/Regiones_YUc.gpkg (7 regiones oficiales de Yucatán)
  - data/raw/cartografia/ZMM26.gpkg        (Zona Metropolitana de Mérida 2026)
  - data/raw/cartografia/Censo2020.gpkg    (AGEB_20 y 31m_20 para Rezago Social CONEVAL)
  - data/raw/inegi/ITER_31CSV20.csv        (Censo 2020 completo urbano + rural)

Genera en data/processed/:
  - municipios.geojson
  - layers/regiones_yucatan.geojson
  - layers/zmm_2026.geojson
  - layers/agebs_rezago_social.geojson
  - indicators.json
  - catalog.json
"""

import csv
import json
import sqlite3
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_CARTO = ROOT / "data" / "raw" / "cartografia"
RAW_INEGI = ROOT / "data" / "raw" / "inegi"
PROCESSED = ROOT / "data" / "processed"
LAYERS_DIR = PROCESSED / "layers"
LAYERS_DIR.mkdir(parents=True, exist_ok=True)

MUN_SHP = RAW_CARTO / "31mun.shp"
REGIONES_GPKG = RAW_CARTO / "Regiones_YUc.gpkg"
ZMM_SHP = RAW_CARTO / "31ZMM.shp"
ZMM_GPKG = RAW_CARTO / "ZMM26.gpkg"
CENSO_GPKG = RAW_CARTO / "Censo2020.gpkg"
ITER_CSV = RAW_INEGI / "ITER_31CSV20.csv"


def to_num(val):
    if val is None:
        return 0.0
    s = str(val).strip().replace(",", "")
    if not s or s == "*" or s.upper() == "N/D":
        return 0.0
    try:
        return float(s)
    except ValueError:
        return 0.0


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


def export_regiones():
    print("→ Exportando Regiones_YUc.gpkg (7 regiones oficiales -> WGS84 exacto)...")
    out_path = LAYERS_DIR / "regiones_yucatan.geojson"
    if out_path.exists():
        out_path.unlink()
    run_ogr([
        "-f", "GeoJSON",
        "-t_srs", "EPSG:4326",
        "-makevalid",
        str(out_path),
        str(REGIONES_GPKG),
        "regiones_yuc_24",
    ])
    gj = clean_geojson(out_path, decimals=5)
    for f in gj["features"]:
        p = f["properties"]
        reg_raw = str(p.get("REGION", "")).strip()
        p["REGION_NOM"] = reg_raw.title()
        p["NOMGEO"] = f"Región {p.get('CVE_Reg', '')} · {p['REGION_NOM']}"
        p["POBTOT"] = int(p.get("POB") or 0)
        p["AREA_KM2"] = round(float(p.get("Km2_Area") or 0), 1)
    out_path.write_text(json.dumps(gj, ensure_ascii=False), encoding="utf-8")
    print(f"  ✓ {len(gj['features'])} regiones exactas ({out_path.stat().st_size // 1024} KB)")
    return gj


def export_zmm():
    out_path = LAYERS_DIR / "zmm_2026.geojson"
    if ZMM_SHP.exists():
        print("→ Exportando 31ZMM.shp (Zona Metropolitana de Mérida -> WGS84 exacto)...")
        if out_path.exists():
            out_path.unlink()
        run_ogr(["-f", "GeoJSON", "-t_srs", "EPSG:4326", "-makevalid", str(out_path), str(ZMM_SHP)])
        gj = clean_geojson(out_path, decimals=5)
    elif out_path.exists():
        print("→ Conservando capa existente de la Zona Metropolitana de Mérida (13 municipios)...")
        gj = json.loads(out_path.read_text(encoding="utf-8"))
    elif ZMM_GPKG.exists():
        print("→ Exportando ZMM26.gpkg (Zona Metropolitana de Mérida -> WGS84 exacto)...")
        run_ogr(["-f", "GeoJSON", "-t_srs", "EPSG:4326", "-makevalid", str(out_path), str(ZMM_GPKG)])
        gj = clean_geojson(out_path, decimals=5)
    else:
        return {"type": "FeatureCollection", "features": []}, set()

    zmm_cves = set()
    for f in gj["features"]:
        p = f["properties"]
        cve = str(p.get("CVEGEO", "")).zfill(5)
        p["CVEGEO"] = cve
        zmm_cves.add(cve)
    out_path.write_text(json.dumps(gj, ensure_ascii=False), encoding="utf-8")
    print(f"  ✓ {len(gj['features'])} municipios en ZMM exactos ({out_path.stat().st_size // 1024} KB)")
    return gj, zmm_cves


def load_iter_2020():
    print("→ Leyendo ITER_31CSV20.csv (Censo 2020 completo urbano + rural)...")
    state_row = None
    mun_rows = {}
    loc_counts = {}

    with open(ITER_CSV, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if str(row.get("ENTIDAD", "")).strip() != "31":
                continue
            mun = str(row.get("MUN", "")).strip().zfill(3)
            loc = str(row.get("LOC", "")).strip().zfill(4)
            if mun == "000" and loc == "0000":
                state_row = row
            elif mun != "000" and loc == "0000":
                mun_rows[mun] = row
            elif mun != "000" and loc not in ("0000", "9998", "9999"):
                loc_counts[mun] = loc_counts.get(mun, 0) + 1

    print(f"  ✓ Total estatal: {fmt_int(to_num(state_row['POBTOT']))} hab. en {len(mun_rows)} municipios y {sum(loc_counts.values()):,} localidades")
    return state_row, mun_rows, loc_counts


def load_ageb_rezago():
    print("→ Extrayendo 1,532 AGEBs urbanas con Grado de Rezago Social (CONEVAL)...")
    con = sqlite3.connect(str(CENSO_GPKG))
    con.row_factory = sqlite3.Row

    ageb_mun_rows = con.execute("""
        SELECT
            CVE_MUN,
            COUNT(*) AS AGEBS_TOT,
            SUM(CASE WHEN "Grado de Rezago Social" IN ('Alto', 'Muy alto') THEN 1 ELSE 0 END) AS AGEBS_ALTO_MUYALTO
        FROM AGEB_20
        GROUP BY CVE_MUN
    """).fetchall()
    ageb_by_mun = {str(r["CVE_MUN"]).zfill(3): dict(r) for r in ageb_mun_rows}

    ageb_stats_rows = con.execute("""
        SELECT
            CVE_ENT || CVE_MUN || CVE_LOC || CVE_AGEB AS AGEB_KEY,
            COALESCE(SUM(POBTOT), 0) AS POBTOT,
            COALESCE(SUM(P3YM_HLI), 0) AS P3YM_HLI,
            COALESCE(SUM(VIVPAR_HAB), 0) AS VIVPAR_HAB,
            COALESCE(SUM(VPH_INTER), 0) AS VPH_INTER,
            COALESCE(SUM(PDER_SS), 0) AS PDER_SS,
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
            "GRAPROES": round(r["ESC_NUM"] / r["ESC_DEN"], 1) if r["ESC_DEN"] else 0.0,
        }

    rezago_global = dict(con.execute("""
        SELECT COALESCE("Grado de Rezago Social", 'Sin dato'), COUNT(*)
        FROM AGEB_20
        GROUP BY COALESCE("Grado de Rezago Social", 'Sin dato')
    """).fetchall())
    con.close()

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
    return ageb_by_mun, ageb_stats, rezago_global, gj, out_path


def build_municipios(iter_muns, loc_counts, ageb_by_mun, regiones_gj, zmm_cves):
    print("→ Convirtiendo 31mun.shp (106 municipios oficiales INEGI -> WGS84 exacto)...")
    out_path = PROCESSED / "municipios.geojson"
    if out_path.exists():
        out_path.unlink()
    run_ogr([
        "-f", "GeoJSON",
        "-t_srs", "EPSG:4326",
        "-makevalid",
        str(out_path),
        str(MUN_SHP),
    ])
    gj = clean_geojson(out_path, decimals=5)

    reg_polys = [
        (rf["properties"].get("REGION_NOM", "Yucatán"), rf["geometry"], geom_centroid(rf["geometry"]))
        for rf in regiones_gj["features"]
    ]

    mun_list = []
    mun_names_map = {}

    for feat in gj["features"]:
        sp = feat["properties"]
        cve_mun = str(sp.get("CVE_MUN", "")).zfill(3)
        cvegeo = f"31{cve_mun}"
        nomgeo = str(sp.get("NOMGEO") or "").strip()
        area_km2 = round(to_num(sp.get("Area_ha")) / 100.0, 1)
        mun_names_map[cve_mun] = nomgeo

        # Asignar región oficial
        pt = geom_centroid(feat["geometry"])
        region_assigned = None
        for rname, rgeom, _rc in reg_polys:
            if point_in_geom(pt, rgeom):
                region_assigned = rname
                break
        if not region_assigned:
            region_assigned = min(
                reg_polys,
                key=lambda item: (pt[0] - item[2][0]) ** 2 + (pt[1] - item[2][1]) ** 2,
            )[0]

        r = iter_muns.get(cve_mun, {})
        pob = int(to_num(r.get("POBTOT")))
        pob_f = int(to_num(r.get("POBFEM")))
        pob_m = int(to_num(r.get("POBMAS")))
        p3 = to_num(r.get("P_3YMAS")) or pob
        p5 = to_num(r.get("P_5YMAS")) or pob
        p12 = to_num(r.get("P_12YMAS")) or pob
        viv = int(to_num(r.get("TVIVPARHAB")))
        hog = int(to_num(r.get("TOTHOG")))
        pea = int(to_num(r.get("PEA")))
        pea_f = int(to_num(r.get("PEA_F")))
        pea_m = int(to_num(r.get("PEA_M")))
        ocup = int(to_num(r.get("POCUPADA")))
        hli = int(to_num(r.get("P3YM_HLI")))
        pnacoe = int(to_num(r.get("PNACOE")))
        presoe15 = int(to_num(r.get("PRESOE15")))
        disc = int(to_num(r.get("PCON_DISC")))
        jef_f = int(to_num(r.get("HOGJEF_F")))
        ss = int(to_num(r.get("PDER_SS")))
        sinder = int(to_num(r.get("PSINDER")))
        ag = ageb_by_mun.get(cve_mun, {})
        agebs_tot = int(ag.get("AGEBS_TOT", 0))
        agebs_alto = int(ag.get("AGEBS_ALTO_MUYALTO", 0))

        props = {
            "CVEGEO": cvegeo,
            "CVE_ENT": "31",
            "CVE_MUN": cve_mun,
            "NOMGEO": nomgeo,
            "REGION": region_assigned,
            "EN_ZMM": cvegeo in zmm_cves,
            "AREA_KM2": area_km2,
            "LOCALIDADES": int(loc_counts.get(cve_mun, 0)),
            "POBTOT": pob,
            "POBFEM": pob_f,
            "POBMAS": pob_m,
            "DENSIDAD": round(pob / area_km2, 1) if area_km2 > 0 else 0.0,
            "P3YM_HLI": hli,
            "MAYA_PCT": pct(hli, p3),
            "PNACOE": pnacoe,
            "PNACOE_PCT": pct(pnacoe, pob),
            "PRESOE15": presoe15,
            "PRESOE15_PCT": pct(presoe15, p5),
            "PCON_DISC": disc,
            "DISC_PCT": pct(disc, pob),
            "GRAPROES": round(to_num(r.get("GRAPROES")), 1),
            "GRAPROES_F": round(to_num(r.get("GRAPROES_F")), 1),
            "GRAPROES_M": round(to_num(r.get("GRAPROES_M")), 1),
            "PEA": pea,
            "PEA_F": pea_f,
            "PEA_M": pea_m,
            "PEA_PCT": pct(pea, p12),
            "PEA_F_PCT": pct(pea_f, pea),
            "POCUPADA": ocup,
            "OCUP_PCT": pct(ocup, pea),
            "PDER_SS": ss,
            "PSINDER": sinder,
            "SALUD_PCT": pct(ss, pob),
            "TOTHOG": hog,
            "HOGJEF_F": jef_f,
            "JEF_FEM_PCT": pct(jef_f, hog),
            "TVIVPARHAB": viv,
            "PROM_OCUP": round(to_num(r.get("PROM_OCUP")), 2),
            "ELEC_PCT": pct(to_num(r.get("VPH_C_ELEC")), viv),
            "AGUA_PCT": pct(to_num(r.get("VPH_AGUADV")), viv),
            "DRENAJE_PCT": pct(to_num(r.get("VPH_DRENAJ")), viv),
            "SERV_COMP_PCT": pct(to_num(r.get("VPH_C_SERV")), viv),
            "PISOTI_PCT": pct(to_num(r.get("VPH_PISOTI")), viv),
            "INTERNET_PCT": pct(to_num(r.get("VPH_INTER")), viv),
            "AUTO_PCT": pct(to_num(r.get("VPH_AUTOM")), viv),
            "MOTO_PCT": pct(to_num(r.get("VPH_MOTO")), viv),
            "BICI_PCT": pct(to_num(r.get("VPH_BICI")), viv),
            "AGEBS_TOT": agebs_tot,
            "AGEBS_ALTO_MUYALTO": agebs_alto,
            "REZAGO_ALTO_PCT": pct(agebs_alto, agebs_tot),
        }
        feat["properties"] = props
        mun_list.append(props)

    gj["name"] = "municipios_yucatan_106"
    gj["metadata"] = {
        "sourceMode": "oficial",
        "sourceFiles": ["31mun.shp", "ITER_31CSV20.csv", "Regiones_YUc.gpkg", "ZMM26.gpkg", "Censo2020.gpkg"],
        "crs": "EPSG:4326",
        "updatedAt": datetime.now(timezone.utc).isoformat(),
    }
    out_path.write_text(json.dumps(gj, ensure_ascii=False), encoding="utf-8")
    print(f"  ✓ {len(gj['features'])} municipios oficiales guardados ({out_path.stat().st_size // 1024} KB)")
    return gj, mun_list, mun_names_map


def finalize_agebs(ageb_gj, ageb_out_path, ageb_stats, mun_names_map):
    for feat in ageb_gj["features"]:
        p = feat["properties"]
        key = str(p.get("CVEGEO", ""))
        cve_mun = str(p.get("CVE_MUN", "")).zfill(3)
        st = ageb_stats.get(key, {})
        feat["properties"] = {
            "CVEGEO": key,
            "CVE_MUN": cve_mun,
            "MUNICIPIO": mun_names_map.get(cve_mun, cve_mun),
            "CVE_AGEB": p.get("CVE_AGEB", ""),
            "REZAGO": p.get("Grado de Rezago Social") or "Sin dato",
            "POBTOT": st.get("POBTOT", 0),
            "MAYA_PCT": st.get("MAYA_PCT", 0.0),
            "GRAPROES": st.get("GRAPROES", 0.0),
            "INTERNET_PCT": st.get("INTERNET_PCT", 0.0),
            "SALUD_PCT": st.get("SALUD_PCT", 0.0),
            "VIVPAR_HAB": st.get("VIVPAR_HAB", 0),
        }
    ageb_out_path.write_text(json.dumps(ageb_gj, ensure_ascii=False), encoding="utf-8")
    print(f"  ✓ {len(ageb_gj['features'])} AGEBs urbanas guardadas ({ageb_out_path.stat().st_size // 1024} KB)")


def build_indicators(state_row, mun_list, regiones_gj, zmm_cves, rezago_global):
    print("→ Construyendo 7 ejes y 22 tarjetas con cifras oficiales completas (ITER 2020 + Cartografía)...")
    sr = state_row
    tot_pob = int(to_num(sr["POBTOT"]))
    tot_fem = int(to_num(sr["POBFEM"]))
    tot_mas = int(to_num(sr["POBMAS"]))
    tot_p3 = to_num(sr["P_3YMAS"])
    tot_p5 = to_num(sr["P_5YMAS"])
    tot_p12 = to_num(sr["P_12YMAS"])
    tot_viv = int(to_num(sr["TVIVPARHAB"]))
    tot_hog = int(to_num(sr["TOTHOG"]))
    tot_jef_f = int(to_num(sr["HOGJEF_F"]))
    tot_hli = int(to_num(sr["P3YM_HLI"]))
    tot_hli_f = int(to_num(sr["P3YM_HLI_F"]))
    tot_hli_m = int(to_num(sr["P3YM_HLI_M"]))
    tot_pnacoe = int(to_num(sr["PNACOE"]))
    tot_presoe15 = int(to_num(sr["PRESOE15"]))
    tot_disc = int(to_num(sr["PCON_DISC"]))
    tot_pea = int(to_num(sr["PEA"]))
    tot_pea_f = int(to_num(sr["PEA_F"]))
    tot_pea_m = int(to_num(sr["PEA_M"]))
    tot_ocup = int(to_num(sr["POCUPADA"]))
    tot_ss = int(to_num(sr["PDER_SS"]))
    tot_sinder = int(to_num(sr["PSINDER"]))
    tot_elec = int(to_num(sr["VPH_C_ELEC"]))
    tot_agua = int(to_num(sr["VPH_AGUADV"]))
    tot_dren = int(to_num(sr["VPH_DRENAJ"]))
    tot_serv = int(to_num(sr["VPH_C_SERV"]))
    tot_pisoti = int(to_num(sr["VPH_PISOTI"]))
    tot_inter = int(to_num(sr["VPH_INTER"]))
    tot_auto = int(to_num(sr["VPH_AUTOM"]))
    tot_moto = int(to_num(sr["VPH_MOTO"]))
    tot_bici = int(to_num(sr["VPH_BICI"]))
    esc_est = round(to_num(sr["GRAPROES"]), 1)
    esc_f_est = round(to_num(sr["GRAPROES_F"]), 1)
    esc_m_est = round(to_num(sr["GRAPROES_M"]), 1)
    prom_ocup = round(to_num(sr["PROM_OCUP"]), 2)

    # Pirámide real por grandes grupos desde el Censo 2020
    p0_14_m = to_num(sr["P_0A2_M"]) + to_num(sr["P_3A5_M"]) + to_num(sr["P_6A11_M"]) + to_num(sr["P_12A14_M"])
    p0_14_f = to_num(sr["P_0A2_F"]) + to_num(sr["P_3A5_F"]) + to_num(sr["P_6A11_F"]) + to_num(sr["P_12A14_F"])
    p15_24_m = to_num(sr["P_15A17_M"]) + to_num(sr["P_18A24_M"])
    p15_24_f = to_num(sr["P_15A17_F"]) + to_num(sr["P_18A24_F"])
    p60_m = to_num(sr["P_60YMAS_M"])
    p60_f = to_num(sr["P_60YMAS_F"])
    p25_59_m = max(0, tot_mas - p0_14_m - p15_24_m - p60_m)
    p25_59_f = max(0, tot_fem - p0_14_f - p15_24_f - p60_f)

    tot_area = round(sum(m["AREA_KM2"] for m in mun_list), 1)
    tot_locs = sum(m["LOCALIDADES"] for m in mun_list)
    tot_agebs = sum(m["AGEBS_TOT"] for m in mun_list)

    zmm_muns = sorted([m for m in mun_list if m["EN_ZMM"]], key=lambda x: x["POBTOT"], reverse=True)
    zmm_pob = sum(m["POBTOT"] for m in zmm_muns)

    top_pob = sorted(mun_list, key=lambda x: x["POBTOT"], reverse=True)[:6]
    top_dens = sorted(mun_list, key=lambda x: x["DENSIDAD"], reverse=True)[:6]
    top_maya = sorted([m for m in mun_list if m["POBTOT"] >= 2000], key=lambda x: x["MAYA_PCT"], reverse=True)[:6]
    top_mig = sorted([m for m in mun_list if m["POBTOT"] >= 5000], key=lambda x: x["PNACOE_PCT"], reverse=True)[:6]
    top_pea = sorted([m for m in mun_list if m["POBTOT"] >= 10000], key=lambda x: x["PEA_PCT"], reverse=True)[:6]
    top_jef = sorted([m for m in mun_list if m["TOTHOG"] >= 1500], key=lambda x: x["JEF_FEM_PCT"], reverse=True)[:6]
    top_disc = sorted([m for m in mun_list if m["POBTOT"] >= 5000], key=lambda x: x["DISC_PCT"], reverse=True)[:6]
    top_auto = sorted([m for m in mun_list if m["TVIVPARHAB"] >= 1500], key=lambda x: x["AUTO_PCT"], reverse=True)[:6]

    def regional_range(field):
        by_reg = {}
        for m in mun_list:
            by_reg.setdefault(m["REGION"], []).append(m[field])
        out = []
        for r, vals in sorted(by_reg.items(), key=lambda kv: sum(kv[1]) / max(1, len(kv[1])), reverse=True):
            out.append({
                "label": r,
                "min": round(min(vals), 1),
                "avg": round(sum(vals) / len(vals), 1),
                "max": round(max(vals), 1),
            })
        return out

    reg_list = sorted(
        [f["properties"] for f in regiones_gj["features"]],
        key=lambda x: x.get("POBTOT", 0),
        reverse=True,
    )
    reg_area_total = round(sum(r.get("AREA_KM2", 0) for r in reg_list), 1)

    rez_muy_alto = int(rezago_global.get("Muy alto", 0))
    rez_alto = int(rezago_global.get("Alto", 0))
    rez_medio = int(rezago_global.get("Medio", 0))
    rez_bajo = int(rezago_global.get("Bajo", 0))
    rez_muy_bajo = int(rezago_global.get("Muy bajo", 0))
    rez_valid = max(1, rez_muy_alto + rez_alto + rez_medio + rez_bajo + rez_muy_bajo)

    src_censo = "INEGI, Censo de Población y Vivienda 2020 (106 municipios)"
    src_reg = "Gobierno del Estado de Yucatán · Regionalización Estatal (7 regiones)"
    src_zmm = "Delimitación de la Zona Metropolitana de Mérida e INEGI, Censo de Población y Vivienda 2020"
    src_coneval = "CONEVAL e INEGI, Índice de Rezago Social Urbano por AGEB (2020)"

    axes = [
        {
            "id": "demografia",
            "number": "01",
            "title": {"es": "Demografía y Sociedad", "en": "Demographics & Society", "maya": "Máako’ob yéetel Kaaj"},
            "color": "#0E8A72",
            "tint": "#FFFFFF",
            "icon": "people",
            "cards": [
                {
                    "id": "T01",
                    "axisId": "demografia",
                    "badge": f"106 municipios · {fmt_int(tot_locs)} localidades",
                    "title": "Cuántos somos en el estado de Yucatán",
                    "narrative": f"El Censo de Población y Vivienda 2020 registró {fmt_int(tot_pob)} habitantes en los 106 municipios de Yucatán: {fmt_int(tot_fem)} mujeres ({pct(tot_fem, tot_pob)}%) y {fmt_int(tot_mas)} hombres ({pct(tot_mas, tot_pob)}%). Seis municipios concentran el {pct(sum(m['POBTOT'] for m in top_pob), tot_pob)}% de la población estatal.",
                    "kpiValue": fmt_int(tot_pob),
                    "kpiUnit": "habitantes en Yucatán (Censo 2020)",
                    "municipalField": "POBTOT",
                    "municipalUnit": "habitantes totales en el municipio (Censo 2020)",
                    "chartType": "bar-horizontal",
                    "series": [
                        {
                            "label": m["NOMGEO"],
                            "value": m["POBTOT"],
                            "display": f"{m['POBTOT']/1000:.1f}k",
                            "sub": f"{m['REGION']} · {pct(m['POBTOT'], tot_pob)}% del estado",
                            "highlight": idx == 0,
                        }
                        for idx, m in enumerate(top_pob)
                    ],
                    "note": f"Incluye la población urbana y rural completa de las {fmt_int(tot_locs)} localidades censadas en el estado.",
                    "source": src_censo,
                    "mapLayerId": "pob_total",
                },
                {
                    "id": "T02",
                    "axisId": "demografia",
                    "badge": f"{pct(tot_fem, tot_pob)}% mujeres · {pct(tot_mas, tot_pob)}% hombres",
                    "title": "Estructura por edad y sexo de la población",
                    "narrative": f"Yucatán mantiene una estructura predominantemente adulta joven: el grupo de 25 a 59 años concentra casi la mitad de la población, mientras las personas de 60 años y más alcanzan {fmt_int(p60_m + p60_f)} habitantes ({pct(p60_m + p60_f, tot_pob)}%).",
                    "kpiValue": f"{pct(p60_m + p60_f, tot_pob)}%",
                    "kpiUnit": f"tiene 60 años y más ({fmt_int(p60_m + p60_f)} personas)",
                    "chartType": "pyramid",
                    "pyramid": [
                        {"group": "60+", "men": pct(p60_m, tot_pob), "women": pct(p60_f, tot_pob)},
                        {"group": "25–59", "men": pct(p25_59_m, tot_pob), "women": pct(p25_59_f, tot_pob)},
                        {"group": "15–24", "men": pct(p15_24_m, tot_pob), "women": pct(p15_24_f, tot_pob)},
                        {"group": "0–14", "men": pct(p0_14_m, tot_pob), "women": pct(p0_14_f, tot_pob)},
                    ],
                    "note": "Porcentaje respecto a la población total estatal (2,320,898 habitantes).",
                    "source": src_censo,
                    "mapLayerId": "pob_total",
                },
                {
                    "id": "T03",
                    "axisId": "demografia",
                    "badge": f"{pct(tot_pnacoe, tot_pob)}% nació en otra entidad",
                    "title": "Atracción migratoria y población nacida fuera de Yucatán",
                    "narrative": f"En Yucatán viven {fmt_int(tot_pnacoe)} personas nacidas en otra entidad federativa ({pct(tot_pnacoe, tot_pob)}%) y {fmt_int(tot_presoe15)} personas de 5 años y más que residían en otro estado en 2015 ({pct(tot_presoe15, tot_p5)}%). La mayor proporción se concentra en la {{{{Zona Metropolitana*}}}} de Mérida y la franja costera.",
                    "kpiValue": fmt_int(tot_pnacoe),
                    "kpiUnit": f"habitantes nacidos en otra entidad federativa ({pct(tot_pnacoe, tot_pob)}%)",
                    "municipalField": "PNACOE_PCT",
                    "municipalUnit": "% de la población nacida en otra entidad",
                    "chartType": "bar-horizontal",
                    "series": [
                        {
                            "label": m["NOMGEO"],
                            "value": m["PNACOE_PCT"],
                            "display": f"{m['PNACOE_PCT']}%",
                            "sub": f"{fmt_int(m['PNACOE'])} personas · {m['REGION']}",
                            "highlight": idx < 2,
                        }
                        for idx, m in enumerate(top_mig)
                    ],
                    "note": "Municipios con más de 5,000 habitantes ordenados por proporción de residentes nacidos en otra entidad del país.",
                    "source": src_censo,
                    "mapLayerId": "migracion",
                },
                {
                    "id": "T04",
                    "axisId": "demografia",
                    "badge": f"{pct(tot_jef_f, tot_hog)}% jefatura femenina",
                    "title": "Hogares censales y jefatura femenina",
                    "narrative": f"En el estado existen {fmt_int(tot_hog)} hogares censales; de ellos, {fmt_int(tot_jef_f)} ({pct(tot_jef_f, tot_hog)}%) son encabezados por una mujer. En municipios urbanos y costeros esta proporción rebasa el 32%.",
                    "kpiValue": f"{pct(tot_jef_f, tot_hog)}%",
                    "kpiUnit": f"de {fmt_int(tot_hog)} hogares tienen jefatura femenina",
                    "municipalField": "JEF_FEM_PCT",
                    "municipalUnit": "% de hogares con jefatura femenina",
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
                    "note": "Porcentaje de hogares encabezados por una mujer respecto al total de hogares censales, en municipios con 1,500 o más hogares.",
                    "source": src_censo,
                    "mapLayerId": "jefatura_fem",
                },
            ],
        },
        {
            "id": "habitat",
            "number": "02",
            "title": {"es": "Vivienda y Hábitat", "en": "Housing & Habitat", "maya": "Otocho’ob yéetel Kajtalil"},
            "color": "#C96A2B",
            "tint": "#FFFFFF",
            "icon": "home",
            "cards": [
                {
                    "id": "T05",
                    "axisId": "habitat",
                    "badge": f"{prom_ocup} ocupantes por vivienda",
                    "title": "Parque de viviendas particulares habitadas",
                    "narrative": f"Yucatán contabiliza {fmt_int(tot_viv)} viviendas particulares habitadas en sus 106 municipios, con un promedio estatal de {prom_ocup} ocupantes por vivienda. Mérida concentra el {pct(top_pob[0]['TVIVPARHAB'], tot_viv)}% del total estatal.",
                    "kpiValue": fmt_int(tot_viv),
                    "kpiUnit": "viviendas particulares habitadas en Yucatán",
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
                        for idx, m in enumerate(sorted(mun_list, key=lambda x: x["TVIVPARHAB"], reverse=True)[:6])
                    ],
                    "note": "Total de viviendas particulares habitadas con moradores presentes al momento del levantamiento censal.",
                    "source": src_censo,
                    "mapLayerId": "viviendas",
                },
                {
                    "id": "T06",
                    "axisId": "habitat",
                    "badge": f"{pct(tot_serv, tot_viv)}% con todos los servicios",
                    "title": "Servicios básicos en las viviendas de Yucatán",
                    "narrative": f"El {pct(tot_elec, tot_viv)}% de las viviendas cuenta con electricidad y el {pct(tot_agua, tot_viv)}% con agua entubada, mientras que el drenaje alcanza {pct(tot_dren, tot_viv)}%. Las viviendas con piso de tierra representan el {pct(tot_pisoti, tot_viv)}% ({fmt_int(tot_pisoti)}).",
                    "kpiValue": f"{pct(tot_agua, tot_viv)}%",
                    "kpiUnit": "de viviendas con agua entubada",
                    "municipalField": "AGUA_PCT",
                    "municipalUnit": "% de viviendas con agua entubada",
                    "chartType": "stacked",
                    "segments": [
                        {"label": "Energía eléctrica", "value": pct(tot_elec, tot_viv), "color": "#0E8A72"},
                        {"label": "Agua entubada", "value": pct(tot_agua, tot_viv), "color": "#2176AE"},
                        {"label": "Drenaje sanitario", "value": pct(tot_dren, tot_viv), "color": "#C96A2B"},
                        {"label": "Agua, electricidad y drenaje completos", "value": pct(tot_serv, tot_viv), "color": "#34546B"},
                    ],
                    "note": f"Porcentajes calculados sobre el total estatal de {fmt_int(tot_viv)} viviendas particulares habitadas.",
                    "source": src_censo,
                    "mapLayerId": "agua",
                },
                {
                    "id": "T07",
                    "axisId": "habitat",
                    "badge": f"{fmt_int(tot_inter)} viviendas conectadas",
                    "title": "Conectividad a internet en hogares por región",
                    "narrative": f"A nivel estatal, el {pct(tot_inter, tot_viv)}% de las viviendas dispone de internet ({fmt_int(tot_inter)} viviendas). La brecha territorial entre los municipios metropolitanos del Noroeste y las regiones rurales del Oriente y Sur supera los 45 puntos porcentuales.",
                    "kpiValue": f"{pct(tot_inter, tot_viv)}%",
                    "kpiUnit": "de viviendas con acceso a internet en el hogar",
                    "municipalField": "INTERNET_PCT",
                    "municipalUnit": "% de viviendas con internet en el municipio",
                    "chartType": "dot-range",
                    "rangeData": regional_range("INTERNET_PCT"),
                    "note": "Rango municipal (mínimo, promedio regional y máximo) del porcentaje de viviendas con conexión a internet.",
                    "source": src_censo,
                    "mapLayerId": "internet",
                },
            ],
        },
        {
            "id": "territorio",
            "number": "03",
            "title": {"es": "Territorio y Regiones", "en": "Territory & Regions", "maya": "Lu’um yéetel Kúuchilo’ob"},
            "color": "#1E6F5C",
            "tint": "#FFFFFF",
            "icon": "leaf",
            "cards": [
                {
                    "id": "T08",
                    "axisId": "territorio",
                    "badge": f"7 regiones · {fmt_int(tot_area)} km²",
                    "title": "Las 7 regiones de planeación de Yucatán",
                    "narrative": f"Yucatán se organiza en 7 regiones estatales que agrupan a los 106 municipios en una superficie de {fmt_int(tot_area)} km². La región Noroeste concentra la mayor población, mientras Oriente, Sur y Noreste abarcan la mayor extensión territorial y rural.",
                    "kpiValue": "7",
                    "kpiUnit": f"regiones estatales · {fmt_int(tot_area)} km² de superficie total",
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
                    "note": "Distribución territorial y poblacional conforme a la regionalización oficial del Estado de Yucatán.",
                    "source": src_reg,
                    "mapLayerId": "densidad",
                },
                {
                    "id": "T09",
                    "axisId": "territorio",
                    "badge": f"{round(tot_pob/max(1,tot_area),1)} hab/km² estatal",
                    "title": "Densidad poblacional en los 106 municipios",
                    "narrative": f"La densidad promedio estatal es de {round(tot_pob/max(1,tot_area),1)} habitantes por km². Kanasín y Mérida superan los 1,100 hab/km², en contraste con municipios del litoral y del sur con menos de 15 hab/km².",
                    "kpiValue": f"{round(tot_pob/max(1,tot_area),1)}",
                    "kpiUnit": "habitantes por km² en el estado",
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
                    "note": "Densidad calculada a partir de la superficie oficial del Marco Geoestadístico Nacional y la población del Censo 2020.",
                    "source": src_censo,
                    "mapLayerId": "densidad",
                },
                {
                    "id": "T10",
                    "axisId": "territorio",
                    "badge": f"{len(zmm_muns)} municipios metropolitanos",
                    "title": "Zona Metropolitana de Mérida",
                    "narrative": f"La delimitación vigente de la {{{{Zona Metropolitana*}}}} de Mérida integra {len(zmm_muns)} municipios que en conjunto reúnen {fmt_int(zmm_pob)} habitantes, equivalente al {pct(zmm_pob, tot_pob)}% de la población total de Yucatán.",
                    "kpiValue": f"{pct(zmm_pob, tot_pob)}%",
                    "kpiUnit": f"vive en la Zona Metropolitana ({fmt_int(zmm_pob)} hab. en {len(zmm_muns)} municipios)",
                    "municipalField": "POBTOT",
                    "municipalUnit": "habitantes en el municipio seleccionado (Censo 2020)",
                    "chartType": "bar-horizontal",
                    "series": [
                        {
                            "label": m["NOMGEO"],
                            "value": m["POBTOT"],
                            "display": f"{m['POBTOT']/1000:.1f}k" if m["POBTOT"] >= 10000 else fmt_int(m["POBTOT"]),
                            "sub": f"{pct(m['POBTOT'], zmm_pob)}% de la ZMM · {m['LOCALIDADES']} localidades",
                            "highlight": idx == 0,
                        }
                        for idx, m in enumerate(zmm_muns[:6])
                    ],
                    "note": "Puedes activar el contorno de los 13 municipios de la Zona Metropolitana de Mérida directamente en el módulo El Territorio.",
                    "source": src_zmm,
                    "mapLayerId": "pob_total",
                },
            ],
        },
        {
            "id": "movilidad",
            "number": "04",
            "title": {"es": "Movilidad y Accesibilidad", "en": "Mobility & Accessibility", "maya": "Xíimbal yéetel Béejo’ob"},
            "color": "#2176AE",
            "tint": "#FFFFFF",
            "icon": "bike",
            "cards": [
                {
                    "id": "T11",
                    "axisId": "movilidad",
                    "badge": "Parque vehicular en hogares",
                    "title": "Medios de transporte disponibles en las viviendas",
                    "narrative": f"En Yucatán, {pct(tot_auto, tot_viv)}% de las viviendas cuenta con automóvil o camioneta ({fmt_int(tot_auto)}), {pct(tot_bici, tot_viv)}% utiliza bicicleta como medio de transporte ({fmt_int(tot_bici)}) y {pct(tot_moto, tot_viv)}% dispone de motocicleta ({fmt_int(tot_moto)}).",
                    "kpiValue": f"{pct(tot_auto, tot_viv)}%",
                    "kpiUnit": f"de viviendas cuenta con automóvil ({fmt_int(tot_auto)})",
                    "municipalField": "AUTO_PCT",
                    "municipalUnit": "% de viviendas con automóvil o camioneta",
                    "chartType": "stacked",
                    "segments": [
                        {"label": f"Automóvil o camioneta ({fmt_int(tot_auto)})", "value": pct(tot_auto, tot_viv), "color": "#2176AE"},
                        {"label": f"Bicicleta ({fmt_int(tot_bici)})", "value": pct(tot_bici, tot_viv), "color": "#0E8A72"},
                        {"label": f"Motocicleta o motoneta ({fmt_int(tot_moto)})", "value": pct(tot_moto, tot_viv), "color": "#D4831A"},
                    ],
                    "note": "Un mismo hogar puede contar con más de un medio de transporte (automóvil, bicicleta y/o motocicleta).",
                    "source": src_censo,
                    "mapLayerId": "auto",
                },
                {
                    "id": "T12",
                    "axisId": "movilidad",
                    "badge": "Contraste urbano-rural",
                    "title": "Municipios con mayor tenencia de automóvil",
                    "narrative": f"La motorización en automóvil se concentra fuertemente en la zona metropolitana de Mérida ({top_auto[0]['NOMGEO']} encabeza con {top_auto[0]['AUTO_PCT']}%), mientras que en cabeceras del interior predominan la motocicleta y la bicicleta.",
                    "kpiValue": f"{top_auto[0]['AUTO_PCT']}%",
                    "kpiUnit": f"máximo municipal de viviendas con automóvil ({top_auto[0]['NOMGEO']})",
                    "municipalField": "AUTO_PCT",
                    "municipalUnit": "% de viviendas con automóvil o camioneta en el municipio",
                    "chartType": "bar-horizontal",
                    "series": [
                        {
                            "label": m["NOMGEO"],
                            "value": m["AUTO_PCT"],
                            "display": f"{m['AUTO_PCT']}%",
                            "sub": f"Moto: {m['MOTO_PCT']}% · Bici: {m['BICI_PCT']}%",
                            "highlight": idx == 0,
                        }
                        for idx, m in enumerate(top_auto)
                    ],
                    "note": "Municipios con al menos 1,500 viviendas particulares habitadas, ordenados por tenencia de automóvil o camioneta.",
                    "source": src_censo,
                    "mapLayerId": "auto",
                },
                {
                    "id": "T13",
                    "axisId": "movilidad",
                    "badge": f"{pct(tot_disc, tot_pob)}% de la población",
                    "title": "Población con discapacidad y demanda de accesibilidad",
                    "narrative": f"En Yucatán residen {fmt_int(tot_disc)} personas con alguna discapacidad ({pct(tot_disc, tot_pob)}% de la población total). Su distribución territorial orienta la planeación de banquetas accesibles, transporte adaptado y servicios de rehabilitación.",
                    "kpiValue": fmt_int(tot_disc),
                    "kpiUnit": f"personas con alguna discapacidad ({pct(tot_disc, tot_pob)}% de la población)",
                    "municipalField": "DISC_PCT",
                    "municipalUnit": "% de población con alguna discapacidad",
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
                    "note": "Municipios con más de 5,000 habitantes ordenados por proporción de población con alguna limitación o discapacidad.",
                    "source": src_censo,
                    "mapLayerId": "discapacidad",
                },
            ],
        },
        {
            "id": "bienestar",
            "number": "05",
            "title": {"es": "Bienestar y Rezago Social", "en": "Wellbeing & Social Deprivation", "maya": "Toj Óolal yéetel Kaambal"},
            "color": "#3B5B8A",
            "tint": "#FFFFFF",
            "icon": "shield",
            "cards": [
                {
                    "id": "T14",
                    "axisId": "bienestar",
                    "badge": f"{fmt_int(tot_agebs)} AGEB evaluadas",
                    "title": "Grado de Rezago Social en AGEB urbanas",
                    "narrative": f"De las {fmt_int(tot_agebs)} {{{{AGEB*}}}} urbanas clasificadas por {{{{CONEVAL*}}}} en Yucatán, {fmt_int(rez_muy_alto)} presentan grado Muy alto ({pct(rez_muy_alto, rez_valid)}%) y {fmt_int(rez_alto)} grado Alto ({pct(rez_alto, rez_valid)}%). Activa la capa de AGEB en El Territorio para explorarlas colonia por colonia.",
                    "kpiValue": f"{pct(rez_alto + rez_muy_alto, rez_valid)}%",
                    "kpiUnit": f"de las AGEB urbanas en rezago Alto o Muy alto ({fmt_int(rez_alto + rez_muy_alto)})",
                    "municipalField": "REZAGO_ALTO_PCT",
                    "municipalUnit": "% de AGEB urbanas en rezago Alto o Muy alto",
                    "chartType": "stacked",
                    "segments": [
                        {"label": f"Muy alto ({rez_muy_alto} AGEB)", "value": pct(rez_muy_alto, rez_valid), "color": "#9E2A2B"},
                        {"label": f"Alto ({rez_alto} AGEB)", "value": pct(rez_alto, rez_valid), "color": "#D96B43"},
                        {"label": f"Medio ({rez_medio} AGEB)", "value": pct(rez_medio, rez_valid), "color": "#D4831A"},
                        {"label": f"Bajo ({rez_bajo} AGEB)", "value": pct(rez_bajo, rez_valid), "color": "#3A9D8F"},
                        {"label": f"Muy bajo ({rez_muy_bajo} AGEB)", "value": pct(rez_muy_bajo, rez_valid), "color": "#0E8A72"},
                    ],
                    "note": f"Clasificación oficial del Índice de Rezago Social Urbano (CONEVAL) aplicada a las {fmt_int(tot_agebs)} AGEB urbanas de Yucatán.",
                    "source": src_coneval,
                    "mapLayerId": "rezago_alto",
                },
                {
                    "id": "T15",
                    "axisId": "bienestar",
                    "badge": f"Mujeres {esc_f_est} · Hombres {esc_m_est} años",
                    "title": "Grado promedio de escolaridad por región",
                    "narrative": f"La población de 15 años y más en Yucatán tiene un {{{{Grado de escolaridad*}}}} de {esc_est} años ({esc_f_est} en mujeres y {esc_m_est} en hombres). Existe una diferencia de más de 4 años entre la capital y municipios rurales del Oriente y Sur.",
                    "kpiValue": f"{esc_est}",
                    "kpiUnit": "años promedio de escolaridad (población de 15 años y más)",
                    "municipalField": "GRAPROES",
                    "municipalUnit": "años promedio de escolaridad",
                    "chartType": "dot-range",
                    "rangeData": regional_range("GRAPROES"),
                    "note": "Rango municipal (mínimo, promedio regional y máximo) del grado promedio de escolaridad por región.",
                    "source": src_censo,
                    "mapLayerId": "escolaridad",
                },
                {
                    "id": "T16",
                    "axisId": "bienestar",
                    "badge": f"{pct(tot_sinder, tot_pob)}% sin afiliación",
                    "title": "Afiliación a servicios de salud en Yucatán",
                    "narrative": f"El {pct(tot_ss, tot_pob)}% de la población estatal ({fmt_int(tot_ss)} personas) reportó afiliación a alguna institución de salud pública o privada, mientras {fmt_int(tot_sinder)} personas ({pct(tot_sinder, tot_pob)}%) no cuentan con afiliación.",
                    "kpiValue": f"{pct(tot_ss, tot_pob)}%",
                    "kpiUnit": f"con afiliación a servicios de salud ({fmt_int(tot_ss)} personas)",
                    "municipalField": "SALUD_PCT",
                    "municipalUnit": "% de población afiliada a servicios de salud",
                    "chartType": "stacked",
                    "segments": [
                        {"label": f"Con afiliación a servicios de salud ({fmt_int(tot_ss)})", "value": pct(tot_ss, tot_pob), "color": "#3B5B8A"},
                        {"label": f"Sin afiliación ({fmt_int(tot_sinder)})", "value": pct(tot_sinder, tot_pob), "color": "#C96A2B"},
                    ],
                    "note": "Proporción de la población estatal afiliada a instituciones de salud públicas o privadas frente a la población sin derechohabiencia.",
                    "source": src_censo,
                    "mapLayerId": "salud",
                },
            ],
        },
        {
            "id": "economia",
            "number": "06",
            "title": {"es": "Economía y Empleo", "en": "Economy & Jobs", "maya": "Meyaj yéetel Taak’in"},
            "color": "#B87214",
            "tint": "#FFFFFF",
            "icon": "briefcase",
            "cards": [
                {
                    "id": "T17",
                    "axisId": "economia",
                    "badge": f"{pct(tot_ocup, tot_pea)}% tasa de ocupación",
                    "title": "Población Económicamente Activa (PEA)",
                    "narrative": f"La {{{{PEA*}}}} estatal suma {fmt_int(tot_pea)} personas ({pct(tot_pea, tot_p12)}% de la población de 12 años y más), con {fmt_int(tot_ocup)} personas ocupadas ({pct(tot_ocup, tot_pea)}%). Los municipios metropolitanos y costeros registran la mayor tasa de participación.",
                    "kpiValue": fmt_int(tot_pea),
                    "kpiUnit": f"personas económicamente activas ({pct(tot_ocup, tot_pea)}% ocupadas)",
                    "municipalField": "PEA_PCT",
                    "municipalUnit": "% de tasa de participación económica (12+ años)",
                    "chartType": "bar-horizontal",
                    "series": [
                        {
                            "label": m["NOMGEO"],
                            "value": m["PEA_PCT"],
                            "display": f"{m['PEA_PCT']}%",
                            "sub": f"{fmt_int(m['PEA'])} personas activas · {m['REGION']}",
                            "highlight": idx == 0,
                        }
                        for idx, m in enumerate(top_pea)
                    ],
                    "note": "Municipios con más de 10,000 habitantes ordenados por proporción de población de 12 años y más que trabaja o busca empleo.",
                    "source": src_censo,
                    "mapLayerId": "pea",
                },
                {
                    "id": "T18",
                    "axisId": "economia",
                    "badge": f"Mujeres {pct(tot_pea_f, tot_pea)}% · Hombres {pct(tot_pea_m, tot_pea)}%",
                    "title": "Participación laboral por sexo en el estado",
                    "narrative": f"Del total de la fuerza laboral estatal, {fmt_int(tot_pea_f)} son mujeres ({pct(tot_pea_f, tot_pea)}%) y {fmt_int(tot_pea_m)} son hombres ({pct(tot_pea_m, tot_pea)}%). Ampliar la participación económica femenina en el interior del estado es una prioridad clave de desarrollo.",
                    "kpiValue": f"{pct(tot_pea_f, tot_pea)}%",
                    "kpiUnit": f"mujeres dentro de la PEA estatal ({fmt_int(tot_pea_f)} mujeres)",
                    "municipalField": "PEA_F_PCT",
                    "municipalUnit": "% de mujeres dentro de la PEA municipal",
                    "chartType": "stacked",
                    "segments": [
                        {"label": f"Hombres en la PEA ({fmt_int(tot_pea_m)})", "value": pct(tot_pea_m, tot_pea), "color": "#0F292E"},
                        {"label": f"Mujeres en la PEA ({fmt_int(tot_pea_f)})", "value": pct(tot_pea_f, tot_pea), "color": "#D4831A"},
                    ],
                    "note": "Distribución porcentual estatal de mujeres y hombres dentro de la Población Económicamente Activa.",
                    "source": src_censo,
                    "mapLayerId": "pea",
                },
                {
                    "id": "T19",
                    "axisId": "economia",
                    "badge": "Brecha regional laboral",
                    "title": "Participación laboral femenina por región",
                    "narrative": "La participación de las mujeres en la PEA es más alta en el Noroeste y Litoral Centro, donde se concentra el comercio y los servicios, y desciende en municipios agrícolas del Oriente y Sur.",
                    "kpiValue": fmt_int(tot_ocup),
                    "kpiUnit": "personas ocupadas en los 106 municipios",
                    "municipalField": "POCUPADA",
                    "municipalUnit": "personas ocupadas en el municipio",
                    "chartType": "dot-range",
                    "rangeData": regional_range("PEA_F_PCT"),
                    "note": "Rango municipal (mínimo, promedio regional y máximo) del porcentaje de mujeres dentro de la fuerza laboral por región.",
                    "source": src_censo,
                    "mapLayerId": "pea",
                },
            ],
        },
        {
            "id": "cultura",
            "number": "07",
            "title": {"es": "Lengua Maya e Identidad", "en": "Maya Language & Identity", "maya": "Maaya T’aan yéetel Miatsil"},
            "color": "#9B365C",
            "tint": "#FFFFFF",
            "icon": "sun",
            "cards": [
                {
                    "id": "T20",
                    "axisId": "cultura",
                    "badge": "2º lugar nacional en lengua indígena",
                    "title": "Hablantes de lengua maya en los 106 municipios",
                    "narrative": f"En Yucatán se contabilizan {fmt_int(tot_hli)} personas de 3 años y más hablantes de lengua indígena ({pct(tot_hli, tot_p3)}% del estado), predominantemente maya yucateco (<em>Maaya t’aan</em>). En municipios del Oriente como Tahdziú, Chemax y Chankom supera el 80%.",
                    "kpiValue": f"{pct(tot_hli, tot_p3)}%",
                    "kpiUnit": f"habla lengua indígena ({fmt_int(tot_hli)} personas de 3 años y más)",
                    "municipalField": "MAYA_PCT",
                    "municipalUnit": "% de hablantes de lengua maya en el municipio",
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
                    "note": "Municipios con al menos 2,000 habitantes ordenados por proporción de población de 3 años y más hablante de lengua indígena.",
                    "source": src_censo,
                    "mapLayerId": "maya",
                },
                {
                    "id": "T21",
                    "axisId": "cultura",
                    "badge": "Equilibrio por sexo",
                    "title": "Mujeres y hombres hablantes de lengua indígena",
                    "narrative": f"La vitalidad del maya yucateco se distribuye de forma equilibrada entre hombres ({fmt_int(tot_hli_m)}, {pct(tot_hli_m, tot_hli)}%) y mujeres ({fmt_int(tot_hli_f)}, {pct(tot_hli_f, tot_hli)}%) a lo largo de las 7 regiones del estado.",
                    "kpiValue": fmt_int(tot_hli_f),
                    "kpiUnit": f"mujeres hablantes ({pct(tot_hli_f, tot_hli)}%) · {fmt_int(tot_hli_m)} hombres",
                    "municipalField": "P3YM_HLI",
                    "municipalUnit": "personas de 3 años y más hablantes de lengua indígena",
                    "chartType": "stacked",
                    "segments": [
                        {"label": f"Hombres hablantes ({fmt_int(tot_hli_m)})", "value": pct(tot_hli_m, tot_hli), "color": "#0F292E"},
                        {"label": f"Mujeres hablantes ({fmt_int(tot_hli_f)})", "value": pct(tot_hli_f, tot_hli), "color": "#9B365C"},
                    ],
                    "note": "Desglose estatal de mujeres y hombres de 3 años y más que hablan alguna lengua indígena.",
                    "source": src_censo,
                    "mapLayerId": "maya",
                },
                {
                    "id": "T22",
                    "axisId": "cultura",
                    "badge": "Gradiente territorial",
                    "title": "Presencia regional de la lengua maya en Yucatán",
                    "narrative": "La proporción de hablantes de lengua maya alcanza sus niveles más altos en Oriente, Sur y Centro —donde constituye la lengua cotidiana en decenas de comunidades— y disminuye en el corredor metropolitano y costero.",
                    "kpiValue": "106",
                    "kpiUnit": "municipios con presencia viva de lengua maya",
                    "municipalField": "MAYA_PCT",
                    "municipalUnit": "% de hablantes de lengua indígena",
                    "chartType": "dot-range",
                    "rangeData": regional_range("MAYA_PCT"),
                    "note": "Rango municipal (mínimo, promedio regional y máximo) del porcentaje de hablantes por región.",
                    "source": src_censo,
                    "mapLayerId": "maya",
                },
            ],
        },
    ]

    glossary = {
        "Zona Metropolitana": "Conjunto de 13 municipios integrados funcional y urbanamente alrededor de Mérida conforme a la delimitación vigente de la Zona Metropolitana de Mérida.",
        "AGEB": "Área Geoestadística Básica: unidad territorial del Marco Geoestadístico del INEGI que agrupa manzanas urbanas para el análisis censal y de rezago social.",
        "CONEVAL": "Consejo Nacional de Evaluación de la Política de Desarrollo Social, responsable del Índice de Rezago Social urbano por AGEB.",
        "Grado de escolaridad": "Número promedio de años aprobados en el Sistema Educativo Nacional por la población de 15 años y más (6 = primaria, 9 = secundaria, 12 = preparatoria).",
        "PEA": "Población Económicamente Activa: personas de 12 años y más que durante la semana de referencia trabajaron o buscaron empleo.",
    }

    indicators = {
        "meta": {
            "stateName": "Yucatán",
            "cveEnt": "31",
            "totalMunicipiosOficial": 106,
            "loadedMunicipios": len(mun_list),
            "totalPoblacion": tot_pob,
            "totalViviendas": tot_viv,
            "totalLocalidades": tot_locs,
            "totalAgebs": tot_agebs,
            "sourceMode": "oficial",
            "updatedAt": datetime.now(timezone.utc).isoformat(),
        },
        "municipalities": sorted(mun_list, key=lambda x: x["CVEGEO"]),
        "glossary": glossary,
        "axes": axes,
    }
    (PROCESSED / "indicators.json").write_text(json.dumps(indicators, ensure_ascii=False, indent=2), encoding="utf-8")
    return indicators


def build_catalog(indicators, mun_gj, reg_gj, zmm_gj, ageb_gj):
    cards = []
    for axis in indicators["axes"]:
        for card in axis["cards"]:
            payload = card.get("series") or card.get("pyramid") or card.get("segments") or card.get("rangeData") or []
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
            "name": "106 Municipios de Yucatán (Censo 2020 y Marco Geoestadístico)",
            "category": "División Municipal",
            "geometryType": "Polígonos",
            "features": len(mun_gj["features"]),
            "format": "GeoJSON",
            "sizeBytes": (PROCESSED / "municipios.geojson").stat().st_size,
            "downloadUrl": "/api/download/layer/municipios",
            "file": "municipios.geojson",
        },
        {
            "id": "regiones_yucatan",
            "name": "7 Regiones Oficiales de Yucatán",
            "category": "Regionalización Estatal",
            "geometryType": "Polígonos",
            "features": len(reg_gj["features"]),
            "format": "GeoJSON",
            "sizeBytes": (LAYERS_DIR / "regiones_yucatan.geojson").stat().st_size,
            "downloadUrl": "/api/download/layer/regiones_yucatan",
            "file": "layers/regiones_yucatan.geojson",
        },
        {
            "id": "zmm_2026",
            "name": "Zona Metropolitana de Mérida (13 municipios)",
            "category": "Delimitación Metropolitana",
            "geometryType": "Polígonos",
            "features": len(zmm_gj["features"]),
            "format": "GeoJSON",
            "sizeBytes": (LAYERS_DIR / "zmm_2026.geojson").stat().st_size,
            "downloadUrl": "/api/download/layer/zmm_2026",
            "file": "layers/zmm_2026.geojson",
        },
        {
            "id": "agebs_rezago_social",
            "name": "AGEB Urbanas — Grado de Rezago Social (CONEVAL)",
            "category": "Rezago Social Urbano",
            "geometryType": "Polígonos",
            "features": len(ageb_gj["features"]),
            "format": "GeoJSON",
            "sizeBytes": (LAYERS_DIR / "agebs_rezago_social.geojson").stat().st_size,
            "downloadUrl": "/api/download/layer/agebs_rezago_social",
            "file": "layers/agebs_rezago_social.geojson",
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
    # Eliminar cualquier capa electoral antigua
    for old_name in ["secciones_ine.geojson", "contorno_yucatan.geojson", "localidades_principales.geojson"]:
        old = LAYERS_DIR / old_name
        if old.exists():
            old.unlink()

    reg_gj = export_regiones()
    zmm_gj, zmm_cves = export_zmm()
    state_row, iter_muns, loc_counts = load_iter_2020()
    ageb_by_mun, ageb_stats, rezago_global, ageb_gj, ageb_out_path = load_ageb_rezago()
    mun_gj, mun_list, mun_names_map = build_municipios(iter_muns, loc_counts, ageb_by_mun, reg_gj, zmm_cves)
    finalize_agebs(ageb_gj, ageb_out_path, ageb_stats, mun_names_map)
    indicators = build_indicators(state_row, mun_list, reg_gj, zmm_cves, rezago_global)
    catalog = build_catalog(indicators, mun_gj, reg_gj, zmm_gj, ageb_gj)

    print("\n=== Procesamiento completo (sin distritos ni secciones electorales) ===")
    print(f"  Municipios (31mun + ITER 2020): {len(mun_gj['features'])}")
    print(f"  Regiones oficiales:             {len(reg_gj['features'])}")
    print(f"  ZMM 2026:                       {len(zmm_gj['features'])} municipios")
    print(f"  AGEBs Rezago Social:            {len(ageb_gj['features'])}")
    print(f"  Tarjetas:                       {catalog['totalCards']}")

    extra_script = ROOT / "scripts" / "integrar_indicadores_adicionales.py"
    if extra_script.exists() and (ROOT / "data" / "raw" / "indicadores" / "INC_Delictiva_Mun.xlsx").exists():
        print("\n→ Ejecutando integración de indicadores adicionales (SESNSP + ATUS)...")
        subprocess.run(["python3", str(extra_script)], check=True)


if __name__ == "__main__":
    main()
