"""Calcula e0 municipal de São Paulo para homens e mulheres.

Execute na raiz do projeto:
    py -3.12 scripts/03_calcular_e0_sp_ambos.py --anos 2008-2024

Os resultados são gravados em data/processed, um CSV por sexo, com seus
respectivos metadados JSON. O cálculo usa a API do Mosaico-SUS instalado
no mesmo ambiente Python; os dados públicos são baixados/cacheados pela
biblioteca. A auditoria é feita depois, com scripts/05_auditar_e0_municipal.py.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--anos", default="2008-2024")
    parser.add_argument("--simulacoes", type=int, default=1000)
    parser.add_argument("--cache", default=None)
    parser.add_argument("--periodos-incompletos", choices=("incluir", "excluir"), default="incluir")
    args = parser.parse_args()

    raiz = Path(__file__).resolve().parents[1]
    calculador = raiz / "scripts" / "03_calcular_e0_sp.py"
    if not calculador.is_file():
        raise SystemExit(f"Script de cálculo não encontrado: {calculador}")

    for sexo, rotulo in (("1", "homens"), ("2", "mulheres")):
        comando = [
            sys.executable, str(calculador),
            "--anos", args.anos,
            "--sexo", sexo,
            "--simulacoes", str(args.simulacoes),
            "--periodos-incompletos", args.periodos_incompletos,
        ]
        if args.cache:
            comando.extend(["--cache", args.cache])
        print(f"\n=== Calculando e0: {rotulo} (sexo={sexo}) ===", flush=True)
        resultado = subprocess.run(comando, cwd=raiz)
        if resultado.returncode:
            print(f"Cálculo interrompido em {rotulo}; código de saída {resultado.returncode}.", file=sys.stderr)
            return resultado.returncode

    print("\nCálculos concluídos. Arquivos esperados em data/processed:")
    print(f"- e0_municipal_SP_{args.anos}_sexo1.csv")
    print(f"- e0_municipal_SP_{args.anos}_sexo2.csv")
    print("- metadados_e0_SP_" + args.anos + "_sexo1.json")
    print("- metadados_e0_SP_" + args.anos + "_sexo2.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
