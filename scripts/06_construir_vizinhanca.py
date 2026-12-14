"""Constrói e salva a vizinhança municipal a partir da malha SAD-REG/IBGE."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd

from regionalizacao.vizinhanca import construir_grafo_vizinhanca

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--malha", type=Path, default=ROOT / "data/raw/SP_Municipios_2022.shp")
    parser.add_argument("--codigo", default="CD_MUN")
    parser.add_argument("--tipo", choices=["rook", "queen"], default="rook")
    parser.add_argument("--crs-vizinhanca", default="EPSG:5880")
    parser.add_argument("--tolerancia", type=float, default=0.0)
    parser.add_argument("--saida", type=Path, default=ROOT / "outputs/vizinhanca_municipal.json")
    args = parser.parse_args()

    if not args.malha.exists():
        raise SystemExit(
            f"Malha não encontrada: {args.malha}. Execute primeiro scripts/01_baixar_insumos.py."
        )
    malha = gpd.read_file(args.malha)
    malha["codigo_ibge_7"] = (
        malha[args.codigo].astype(str).str.replace(r"\.0+$", "", regex=True).str.zfill(7)
    )
    referencia = pd.read_csv(ROOT / "data/raw/cib84_2025_municipios.csv", dtype=str)
    codigos_malha = set(malha["codigo_ibge_7"])
    codigos_cib = set(referencia["codigo_ibge_7"].astype(str).str.zfill(7))
    if codigos_malha != codigos_cib or len(malha) != 645:
        raise SystemExit(
            "A malha não coincide exatamente com os 645 municípios da matriz CIB 84/2025. "
            f"Faltantes={sorted(codigos_cib-codigos_malha)[:10]}; "
            f"extras={sorted(codigos_malha-codigos_cib)[:10]}."
        )
    malha_projetada = malha.to_crs(args.crs_vizinhanca)
    grafo, diagnostico = construir_grafo_vizinhanca(
        malha_projetada, coluna_codigo="codigo_ibge_7", tipo=args.tipo, tolerancia=args.tolerancia
    )
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "metodo": diagnostico,
        "arestas": [list(edge) for edge in sorted(tuple(sorted(e)) for e in grafo.edges)],
        "nos": sorted(grafo.nodes),
        "fonte_malha": str(args.malha),
        "crs_origem": str(malha.crs),
        "crs_vizinhanca": str(malha_projetada.crs),
    }
    args.saida.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(diagnostico, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
