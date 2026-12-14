"""Baixa população residente do Censo 2022 para os municípios paulistas via SIDRA.

Fonte: IBGE/SIDRA, tabela 4714, variável 93 (população residente), período 2022.
O script preserva os códigos IBGE e valida a cobertura contra a matriz CIB 84/2025.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
URL = "https://apisidra.ibge.gov.br/values/t/4714/n6/in%20n3%2035/v/93/p/2022"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--saida",
        type=Path,
        default=ROOT / "data/raw/populacao_municipal_SP_censo2022.csv",
    )
    args = parser.parse_args()

    resposta = requests.get(URL, timeout=120)
    resposta.raise_for_status()
    payload = resposta.json()
    if not isinstance(payload, list) or len(payload) < 2:
        raise SystemExit("Resposta SIDRA vazia ou em formato inesperado.")

    dados = pd.DataFrame(payload[1:])
    obrigatorias = {"D1C", "D1N", "V"}
    if not obrigatorias.issubset(dados.columns):
        raise SystemExit(
            f"Resposta SIDRA sem colunas esperadas {sorted(obrigatorias)}; "
            f"recebidas={list(dados.columns)}"
        )

    dados = dados.rename(
        columns={"D1C": "codigo_ibge_7", "D1N": "municipio", "V": "populacao_2022"}
    )
    dados["codigo_ibge_7"] = dados["codigo_ibge_7"].astype(str).str.zfill(7)
    dados["populacao_2022"] = pd.to_numeric(dados["populacao_2022"], errors="coerce")
    dados = dados[["codigo_ibge_7", "municipio", "populacao_2022"]].copy()

    if dados["codigo_ibge_7"].duplicated().any():
        duplicados = dados.loc[
            dados["codigo_ibge_7"].duplicated(keep=False), "codigo_ibge_7"
        ].tolist()
        raise SystemExit(f"Códigos municipais duplicados na resposta SIDRA: {duplicados[:10]}")
    if dados["populacao_2022"].isna().any() or (dados["populacao_2022"] <= 0).any():
        raise SystemExit("Há população ausente, não numérica ou não positiva na resposta SIDRA.")

    referencia = pd.read_csv(
        ROOT / "data/raw/cib84_2025_municipios.csv", dtype={"codigo_ibge_7": str}
    )
    codigos_ref = set(referencia["codigo_ibge_7"].str.zfill(7))
    codigos_sidra = set(dados["codigo_ibge_7"])
    if len(dados) != 645 or codigos_sidra != codigos_ref:
        raise SystemExit(
            "A resposta SIDRA não corresponde exatamente aos 645 municípios da CIB 84/2025. "
            f"Linhas={len(dados)}; faltantes={sorted(codigos_ref-codigos_sidra)[:10]}; "
            f"extras={sorted(codigos_sidra-codigos_ref)[:10]}."
        )

    dados = dados.sort_values("codigo_ibge_7")
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    dados.to_csv(args.saida, index=False, encoding="utf-8-sig")
    print(
        f"Arquivo: {args.saida}\n"
        f"Municípios: {len(dados)}\n"
        f"População residente total (Censo 2022): {int(dados['populacao_2022'].sum()):,}\n"
        "Cobertura: 645/645 municípios da CIB 84/2025."
    )


if __name__ == "__main__":
    main()
