"""Monta a vizinhança municipal e confere a contiguidade da partição oficial.

    py -3.12 scripts/06_vizinhanca.py

Entrada: data/raw/SP_Municipios_2025.zip (malha municipal do IBGE, 2025).
Não usa a esperança de vida.
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from regionalizacao.vizinhanca import componentes, vizinhanca_da_malha


def main() -> None:
    malha = RAIZ / "data/raw/SP_Municipios_2025.zip"
    codigos, pares = vizinhanca_da_malha(malha)
    with open(RAIZ / "data/raw/cib84_2025_municipios.csv", encoding="utf-8-sig") as f:
        oficial = {r["codigo_ibge_7"]: r for r in csv.DictReader(f)}
    if set(codigos) != set(oficial):
        raise SystemExit("Os códigos da malha não coincidem com os da matriz oficial")

    with open(RAIZ / "data/raw/vizinhanca_municipal_SP.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["codigo_ibge_7_a", "codigo_ibge_7_b"])
        w.writerows(sorted(pares))

    nome = lambda c: oficial[c]["municipio"]
    regioes: dict[str, list[str]] = {}
    for codigo, linha in oficial.items():
        regioes.setdefault(linha["regiao_saude_nome"], []).append(codigo)
    descontiguas = {
        r: [sorted(map(nome, g)) for g in partes[1:]]
        for r, m in sorted(regioes.items())
        if len(partes := componentes(m, pares)) > 1
    }
    estado = componentes(codigos, pares)
    relatorio = {
        "malha_sha256": hashlib.sha256(malha.read_bytes()).hexdigest(),
        "criterio": "segmento de divisa compartilhado",
        "municipios": len(codigos),
        "pares_vizinhos": len(pares),
        "componentes_no_estado": len(estado),
        "fora_do_componente_principal": [sorted(map(nome, g)) for g in estado[1:]],
        "regioes_oficiais_descontiguas": descontiguas,
    }
    texto = json.dumps(relatorio, ensure_ascii=False, indent=2)
    (RAIZ / "outputs/vizinhanca_SP.json").write_text(texto + "\n", encoding="utf-8")
    print(texto)


if __name__ == "__main__":
    main()
