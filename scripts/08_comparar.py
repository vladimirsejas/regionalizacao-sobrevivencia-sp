"""Compara a partição oficial com os mapas sorteados.

    py -3.12 scripts/08_comparar.py

Para cada sexo e período usa somente os municípios com e0 calculada, os mesmos
no mapa oficial e em todos os sorteados, sem imputar. "Sem a capital" retira o
município de São Paulo, que é uma região própria em todos os mapas.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from regionalizacao.metricas import comparar_monte_carlo, decompor_variancia

CAPITAL = "3550308"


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
            for capital in ("com", "sem"):
                d = bloco[bloco["e0"].notna()]
                if capital == "sem":
                    d = d[d["codigo_ibge_7"] != CAPITAL]
                d = d[["codigo_ibge_7", "e0", "pessoas_ano"]].copy()
                for ponderacao in ("populacao", "municipio"):
                    def medir(regioes):
                        d["regiao"] = regioes.reindex(d["codigo_ibge_7"]).to_numpy()
                        return decompor_variancia(d, ponderacao=ponderacao)

                    obs = medir(oficial)
                    alternativas = [medir(mapas.iloc[i]) for i in range(len(mapas))]
                    valores = [a["proporcao_entre"] for a in alternativas]
                    r = comparar_monte_carlo(obs["proporcao_entre"], valores)
                    por_cadeia = [
                        comparar_monte_carlo(obs["proporcao_entre"],
                                             [v for v, c in zip(valores, cadeias) if c == k])["percentil_oficial"]
                        for k in sorted(set(cadeias))
                    ]
                    linhas.append({
                        "sexo": sexo, "periodo": periodo, "capital": capital, "ponderacao": ponderacao,
                        "municipios": obs["municipios"], "regioes_com_dado_oficial": obs["grupos"],
                        "regioes_com_dado_mediana_sorteados": float(pd.Series([a["grupos"] for a in alternativas]).median()),
                        "proporcao_entre_oficial": r["valor_oficial"],
                        "mediana_sorteados": r["mediana_alternativas"],
                        "p2_5_sorteados": float(pd.Series(valores).quantile(0.025)),
                        "p97_5_sorteados": float(pd.Series(valores).quantile(0.975)),
                        "percentil_oficial": r["percentil_oficial"],
                        "p_cauda_superior": r["p_monte_carlo_cauda_superior"],
                        "percentil_min_cadeia": min(por_cadeia), "percentil_max_cadeia": max(por_cadeia),
                        "n_mapas": r["n_alternativas"],
                    })
                    print(sexo, periodo, capital, ponderacao, flush=True)
    with open(RAIZ / "outputs/comparacao_SP.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)


if __name__ == "__main__":
    main()
