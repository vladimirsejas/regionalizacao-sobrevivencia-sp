"""Audita cobertura e supressão da saída municipal do Mosaico-SUS."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from regionalizacao.auditoria import auditar_e0_municipal

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--entrada", required=True, help="CSV gerado por 03_calcular_e0_sp.py")
    parser.add_argument("--municipios", default="data/raw/municipios_SP_recortes_IBGE.csv")
    parser.add_argument("--saida", default="outputs/auditoria_e0_municipal.json")
    args = parser.parse_args()
    dados = pd.read_csv(args.entrada, sep=";", dtype={"codigo_ibge_7": str}, encoding="utf-8-sig")
    resumo = auditar_e0_municipal(dados, args.municipios)
    destino = Path(args.saida)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(resumo, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(resumo, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
