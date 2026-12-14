"""Sorteia os mapas alternativos conforme as regras das notas metodológicas.

    py -3.12 scripts/07_sortear_mapas.py

Não lê a esperança de vida. Usa apenas as pessoas-ano de 2022-2024 (soma dos
dois sexos, média anual) como medida de população.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from regionalizacao.sorteio import Cadeia
from regionalizacao.vizinhanca import componentes

CAPITAL, ILHABELA, SAO_SEBASTIAO = "3550308", "3520400", "3550704"


def _ler(caminho: str, separador: str = ","):
    with open(RAIZ / caminho, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f, delimiter=separador))


def carregar():
    matriz = _ler("data/raw/cib84_2025_municipios.csv")
    nomes = {r["codigo_ibge_7"]: r["municipio"] for r in matriz}
    if (nomes[CAPITAL], nomes[ILHABELA], nomes[SAO_SEBASTIAO]) != ("São Paulo", "Ilhabela", "São Sebastião"):
        raise SystemExit("Códigos fixos não correspondem aos municípios esperados")
    oficial = {r["codigo_ibge_7"]: r["regiao_saude_codigo"] for r in matriz}
    pares = [(r["codigo_ibge_7_a"], r["codigo_ibge_7_b"]) for r in _ler("data/raw/vizinhanca_municipal_SP.csv")]
    pares.append((ILHABELA, SAO_SEBASTIAO))
    populacao = dict.fromkeys(oficial, 0.0)
    for sexo in (1, 2):
        for r in _ler(f"data/processed/e0_municipal_SP_2008-2024_sexo{sexo}.csv", ";"):
            if r["periodo_efetivo"] == "2022-2024":
                populacao[r["codigo_ibge_7"]] += float(r["pessoas_ano"]) / 3
    return oficial, pares, populacao


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cadeias", type=int, default=10)
    parser.add_argument("--mapas-por-cadeia", type=int, default=100)
    parser.add_argument("--aquecimento", type=int, default=5000, help="recombinações descartadas no início")
    parser.add_argument("--intervalo", type=int, default=200, help="recombinações entre dois mapas guardados")
    parser.add_argument("--tolerancia", type=float, default=0.25)
    parser.add_argument("--semente", type=int, default=20261214)
    args = parser.parse_args()

    oficial, pares, populacao = carregar()
    sem_capital = {m: r for m, r in oficial.items() if m != CAPITAL}
    municipios = sorted(oficial)
    internos = [(a, b) for a, b in pares if a in sem_capital and b in sem_capital and oficial[a] == oficial[b]]

    mapas, diagnostico, vistos = [], [], set()
    for k in range(args.cadeias):
        cadeia = Cadeia(sem_capital, pares, populacao, args.tolerancia, args.semente + k)
        tentativas = cadeia.avancar(args.aquecimento)
        mantidos = []
        for i in range(args.mapas_por_cadeia):
            if i:
                tentativas += cadeia.avancar(args.intervalo)
            mapa = dict(cadeia.regiao)
            mapa[CAPITAL] = oficial[CAPITAL]
            grupos: dict = {}
            for m, r in mapa.items():
                grupos.setdefault(r, []).append(m)
            if len(grupos) != 62 or any(len(componentes(g, pares)) != 1 for g in grupos.values()):
                raise SystemExit("Mapa inválido: não são 62 regiões contíguas")
            vistos.add(frozenset(frozenset(g) for g in grupos.values()))
            mantidos.append(sum(mapa[a] == mapa[b] for a, b in internos) / len(internos))
            mapas.append([k, i] + [mapa[m] for m in municipios])
        diagnostico.append({
            "cadeia": k, "semente": args.semente + k, "tentativas": tentativas,
            "pares_oficiais_mantidos_media": sum(mantidos) / len(mantidos),
            "primeiro_mapa": mantidos[0], "ultimo_mapa": mantidos[-1],
        })
        print(diagnostico[-1], flush=True)

    with open(RAIZ / "data/processed/mapas_sorteados.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["cadeia", "ordem"] + municipios)
        w.writerows(mapas)
    relatorio = {
        "parametros": vars(args), "mapas": len(mapas), "mapas_distintos": len(vistos),
        "cadeias": diagnostico,
    }
    (RAIZ / "outputs/sorteio_SP.json").write_text(json.dumps(relatorio, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(mapas)} mapas, {len(vistos)} distintos")


if __name__ == "__main__":
    main()
