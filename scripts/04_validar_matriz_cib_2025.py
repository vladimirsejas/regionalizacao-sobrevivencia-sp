"""Valida a matriz oficial município–Região de Saúde da CIB nº 84/2025.

Entrada esperada: data/raw/cib84_2025_municipios.csv
Colunas: codigo_ibge_7, municipio, regiao_saude_codigo,
         regiao_saude_nome, rras
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from regionalizacao.particao import validar_particao_cib

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
OUTPUTS = ROOT / "outputs"


def main() -> None:
    argparse.ArgumentParser(description="Valida a matriz oficial da CIB nº 84/2025.").parse_args()
    origem = RAW / "cib84_2025_municipios.csv"
    referencia = RAW / "municipios_SP_recortes_IBGE.csv"
    if not origem.exists():
        raise SystemExit(
            "Arquivo oficial ainda não disponível. Prepare data/raw/cib84_2025_municipios.csv "
            "a partir do Anexo I da Deliberação CIB nº 84/2025; não use o vetor SAD-REG como substituto."
        )
    PROCESSED.mkdir(parents=True, exist_ok=True)
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    matriz, resumo = validar_particao_cib(origem, referencia)
    matriz.to_csv(PROCESSED / "municipios_regiao_saude_2025.csv", index=False, encoding="utf-8-sig")
    (OUTPUTS / "validacao_cib84_2025.json").write_text(
        json.dumps(resumo, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(resumo, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
