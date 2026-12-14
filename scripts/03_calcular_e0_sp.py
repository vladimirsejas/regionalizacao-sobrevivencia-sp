"""Calcula e0 municipal de SP com o Mosaico-SUS instalado no ambiente.

Uso principal da pesquisa:
  python scripts/03_calcular_e0_sp.py --anos 2008-2024 --sexo 1 --periodos-incompletos incluir
  python scripts/03_calcular_e0_sp.py --anos 2008-2024 --sexo 2 --periodos-incompletos incluir

O período inicial 2008-2009 pertence à janela 2005-2009 do Mosaico-SUS e
será identificado como parcial. Os demais períodos seguem a periodização
publicada pelo Mosaico-SUS. 2025 não é incluído.

O script não baixa nem altera o repositório Mosaico-SUS. Os dados do SIM e
POPSVS são obtidos pela própria biblioteca, com cache fora deste projeto.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from regionalizacao.codigos import harmonizar_codigos_mosaico
from regionalizacao.reconciliacao import reconciliar_obitos

VERSAO_MINIMA_MOSAICO = (0, 12, 2)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--anos", default="2008-2024",
                        help="Faixa histórica; padrão da pesquisa: 2008-2024")
    parser.add_argument("--sexo", choices=("0", "1", "2"), default="1",
                        help="0=ambos somados; 1=homens; 2=mulheres")
    parser.add_argument("--simulacoes", type=int, default=1000)
    parser.add_argument("--periodos-incompletos", choices=("excluir", "incluir"),
                        default="incluir",
                        help="incluir mantém 2008-2009 e marca a janela como parcial")
    parser.add_argument("--cache", default=None)
    parser.add_argument("--municipios", default="data/raw/municipios_SP_recortes_IBGE.csv",
                        help="Tabela IBGE com codigo_ibge_6 e codigo_ibge_7")
    args = parser.parse_args()

    try:
        from mosaico_sus import __version__ as versao_mosaico
        from mosaico_sus.expectativa import expectativa_de_vida, procedencia
    except ImportError as exc:
        raise SystemExit(
            "Mosaico-SUS não está instalado neste ambiente. Instale a versão "
            "do repositório mosaico-sus e execute novamente."
        ) from exc

    if tuple(int(x) for x in versao_mosaico.split(".")[:3]) < VERSAO_MINIMA_MOSAICO:
        raise SystemExit(
            f"Mosaico-SUS {versao_mosaico} é antigo; instale a versão 0.12.2 ou mais nova "
            "(veja o README)."
        )

    out = Path("data/processed")
    out.mkdir(parents=True, exist_ok=True)
    kwargs = {
        "simulacoes": args.simulacoes,
        "retornar_metadados": True,
        "periodos_incompletos": args.periodos_incompletos,
    }
    if args.cache:
        kwargs["pasta_cache"] = args.cache

    print("Calculando por município (pode demorar)...", flush=True)
    linhas, metadados = expectativa_de_vida(
        ufs="SP", anos=args.anos, nivel="municipio", sexo=args.sexo, **kwargs
    )
    linhas, auditoria_codigos = harmonizar_codigos_mosaico(linhas, args.municipios)

    if not linhas:
        raise SystemExit("O Mosaico-SUS não retornou linhas para os filtros informados.")

    # Total do estado, só para contar os óbitos sem município informado.
    print("Conferindo o total do estado...", flush=True)
    kwargs_uf = dict(kwargs, simulacoes=20, retornar_metadados=False)
    linhas_uf = expectativa_de_vida(ufs="SP", anos=args.anos, nivel="uf", sexo=args.sexo, **kwargs_uf)
    reconciliacao = reconciliar_obitos(linhas_uf, linhas)

    # Preserva o rótulo original do Mosaico e explicita os anos realmente usados.
    # Isso evita chamar 2008-2009 de uma janela completa de cinco anos.
    for linha in linhas:
        linha["periodo_mosaico"] = linha.get("periodo")
        anos_usados = [int(a) for a in str(linha.get("anos_periodo", "")).split(",") if a.strip()]
        if anos_usados:
            linha["periodo_efetivo"] = f"{min(anos_usados)}-{max(anos_usados)}"
        else:
            linha["periodo_efetivo"] = linha.get("periodo")

    csv_path = out / f"e0_municipal_SP_{args.anos}_sexo{args.sexo}.csv"
    json_path = out / f"metadados_e0_SP_{args.anos}_sexo{args.sexo}.json"

    campos = list(dict.fromkeys(k for linha in linhas for k in linha))
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=campos, delimiter=";", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(linhas)

    metadados["harmonizacao_codigos_ibge"] = auditoria_codigos
    metadados["reconciliacao_obitos"] = reconciliacao
    metadados["procedencia_mosaico"] = procedencia(
        ufs="SP", anos=args.anos, nivel="municipio", sexo=args.sexo,
        periodos_incompletos=args.periodos_incompletos,
        simulacoes=args.simulacoes,
    )
    try:
        metadados["versao_mosaico_sus"] = version("mosaico-sus")
    except PackageNotFoundError:
        metadados["versao_mosaico_sus"] = "não identificada pela instalação local"
    metadados["periodo_da_pesquisa"] = args.anos
    metadados["periodo_2025_incluido"] = False
    metadados["nota_periodizacao"] = (
        "A janela Mosaico 2005-2009 usa somente 2008 e 2009 nesta extração; "
        "periodo_completo=False e periodo_efetivo=2008-2009 identificam a janela parcial. "
        "As janelas seguintes seguem a periodização nativa do Mosaico-SUS."
    )
    json_path.write_text(json.dumps(metadados, ensure_ascii=False, indent=2), encoding="utf-8")

    calculaveis = [x for x in linhas if x.get("e0") is not None]
    suprimidos = [x for x in linhas if x.get("e0") is None]
    parciais = sorted({x.get("periodo_efetivo") for x in linhas if x.get("periodo_completo") is False})
    resumo = {
        "periodo_solicitado": args.anos,
        "periodo_2025_incluido": False,
        "sexo": args.sexo,
        "simulacoes_intervalo_95": args.simulacoes,
        "periodos_parciais": parciais,
        "linhas_retornadas_e_harmonizadas": len(linhas),
        "codigos_ibge_7": auditoria_codigos["codigos_municipais_distintos"],
        "e0_calculavel": len(calculaveis),
        "e0_suprimido_ou_indisponivel": len(suprimidos),
        "obitos_sem_municipio": sum(r["obitos_sem_municipio"] for r in reconciliacao),
        "csv": str(csv_path),
        "metadados": str(json_path),
    }
    print(json.dumps(resumo, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
