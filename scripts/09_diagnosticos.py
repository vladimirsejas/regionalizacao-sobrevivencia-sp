"""Diagnosticos das cadeias ReCom: autocorrelacao, ESS, R-hat e erro Monte Carlo.

    py -3.12 -m pip install "arviz==1.3.0"
    py -3.12 scripts/09_diagnosticos.py

Usa os mesmos municipios e a mesma estatistica de scripts/08_comparar.py
(com a capital). Grava outputs/diagnosticos_cadeias.csv.
"""
from __future__ import annotations

import sys
from pathlib import Path

import arviz_stats as azs
import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from regionalizacao.metricas import decompor_variancia


def main() -> None:
    oficial = pd.read_csv(RAIZ / "data/raw/cib84_2025_municipios.csv", dtype=str, encoding="utf-8-sig")
    oficial = oficial.set_index("codigo_ibge_7")["regiao_saude_codigo"]
    mapas = pd.read_csv(RAIZ / "data/processed/mapas_sorteados.csv", dtype=str)
    cadeias = mapas.pop("cadeia").astype(int).to_numpy()
    mapas = mapas.drop(columns="ordem")

    linhas = []
    for sexo in ("1", "2"):
        e0 = pd.read_csv(RAIZ / f"data/processed/e0_municipal_SP_2008-2024_sexo{sexo}.csv",
                         sep=";", dtype={"codigo_ibge_7": str}, encoding="utf-8-sig")
        for periodo, bloco in e0.groupby("periodo_efetivo"):
            d = bloco[bloco["e0"].notna()][["codigo_ibge_7", "e0", "pessoas_ano"]].copy()
            for ponderacao in ("populacao", "municipio"):
                def medir(regioes):
                    d["regiao"] = regioes.reindex(d["codigo_ibge_7"]).to_numpy()
                    return decompor_variancia(d, ponderacao=ponderacao)["proporcao_entre"]

                obs = medir(oficial)
                v = np.array([medir(mapas.iloc[i]) for i in range(len(mapas))])
                x = np.stack([v[cadeias == k] for k in np.unique(cadeias)])
                abaixo = (x <= obs).astype(float)
                p = abaixo.mean()
                mcse = np.nan
                if 0 < p < 1:
                    ess_ind = float(azs.ess(abaixo, method="mean", chain_axis=0, draw_axis=1))
                    mcse = 100 * np.sqrt(p * (1 - p) / ess_ind)
                linhas.append({
                    "sexo": sexo, "periodo": periodo, "ponderacao": ponderacao,
                    "autocorrelacao_lag1": np.mean([np.corrcoef(c[1:], c[:-1])[0, 1] for c in x]),
                    "ess_bulk": float(azs.ess(x, method="bulk", chain_axis=0, draw_axis=1)),
                    "rhat": float(azs.rhat(x, method="rank", chain_axis=0, draw_axis=1)),
                    "erro_mc_percentil_pp": mcse,
                })
                print(sexo, periodo, ponderacao, flush=True)
    pd.DataFrame(linhas).to_csv(RAIZ / "outputs/diagnosticos_cadeias.csv", index=False)


if __name__ == "__main__":
    main()
