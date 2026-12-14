from __future__ import annotations
import json
from pathlib import Path
import pandas as pd


def codigos_na_ordem_topojson(path: str | Path) -> list[str]:
    """Recupera CD_MUN na ordem exata percorrida pelo SAD-REG em geometries."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    geometries = data["objects"]["SP_Municipios_2022"]["geometries"]
    codes = [str(g["properties"]["CD_MUN"]).zfill(7) for g in geometries]
    if len(codes) != len(set(codes)):
        raise ValueError("TopoJSON contém códigos municipais duplicados.")
    return codes


def carregar_atribuicao(path: str | Path) -> list[int]:
    labels = json.loads(Path(path).read_text(encoding="utf-8"))["atribuicao"]
    if not isinstance(labels, list) or not all(isinstance(x, int) for x in labels):
        raise ValueError("Atribuição SAD-REG inválida: esperado vetor de inteiros.")
    return labels


def validar_e_exportar(topojson_path, atribuicao_path, municipios_xlsx, output_csv) -> dict:
    topo_codes = codigos_na_ordem_topojson(topojson_path)
    labels = carregar_atribuicao(atribuicao_path)
    if len(topo_codes) != len(labels):
        raise ValueError(f"Comprimentos diferentes: {len(topo_codes)} códigos vs {len(labels)} rótulos.")
    frame = pd.read_excel(municipios_xlsx, header=0, skiprows=2)
    code_col = next((c for c in frame.columns if "Código" in str(c)), None)
    name_col = next((c for c in frame.columns if "Município" in str(c)), None)
    if code_col is None or name_col is None:
        raise ValueError(f"Colunas de código/nome não identificadas: {list(frame.columns)}")
    frame = frame[[code_col, name_col]].dropna(subset=[code_col]).copy()
    frame["codigo_ibge_7"] = frame[code_col].map(lambda x: str(int(float(x))).zfill(7))
    if frame["codigo_ibge_7"].duplicated().any():
        raise ValueError("Planilha municipal contém códigos IBGE duplicados.")
    topo_set, sheet_set = set(topo_codes), set(frame["codigo_ibge_7"])
    if topo_set != sheet_set:
        raise ValueError(f"Cobertura incompatível. Ausentes na planilha: {sorted(topo_set-sheet_set)[:10]}; ausentes no TopoJSON: {sorted(sheet_set-topo_set)[:10]}")
    names = frame.set_index("codigo_ibge_7")[name_col].astype(str).to_dict()
    out = pd.DataFrame({"codigo_ibge_7": topo_codes, "municipio": [names[c] for c in topo_codes], "grupo_sadreg": labels})
    out.to_csv(output_csv, index=False, encoding="utf-8-sig")
    sizes = out.groupby("grupo_oficial_sadreg").size()
    return {"municipios": len(out), "grupos": int(out["grupo_oficial_sadreg"].nunique()), "menor_grupo_municipios": int(sizes.min()), "maior_grupo_municipios": int(sizes.max()), "ordem_validada": True, "arquivo": str(output_csv)}
