"""Harmonização dos códigos municipais do Mosaico-SUS com o IBGE.

Registros territoriais especiais conhecidos são excluídos da base municipal,
mas preservados no resumo de auditoria. Códigos desconhecidos continuam sendo
erros: não há correspondência presumida nem atribuição artificial de código.
"""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import re

import pandas as pd

# Código DATASUS documentado como "Município ignorado" para São Paulo.
# Não é município e, portanto, não recebe código IBGE de sete dígitos.
CODIGOS_NAO_MUNICIPAIS = {"350000": "municipio_ignorado"}


def _numero_somavel(valor):
    try:
        return float(valor) if valor not in (None, "") else 0.0
    except (TypeError, ValueError):
        return 0.0


def harmonizar_codigos_mosaico(linhas: list[dict], referencia_csv: str | Path) -> tuple[list[dict], dict]:
    """Converte CADMUN-6 em IBGE-7 e audita linhas territoriais não municipais.

    A tabela de referência contém somente os municípios paulistas. O código
    350000 é tratado como registro especial "Município ignorado": excluído da
    base analítica municipal, mas contabilizado por código, período e sexo.
    Qualquer outro código sem correspondência continua interrompendo o fluxo.
    """
    if not linhas:
        raise ValueError("O Mosaico-SUS não retornou linhas")
    ref = pd.read_csv(referencia_csv, dtype=str, encoding="utf-8-sig")
    ref.columns = [str(c).strip().replace("\ufeff", "") for c in ref.columns]
    necessarias = {"codigo_ibge_6", "codigo_ibge_7", "municipio"}
    if not necessarias.issubset(ref.columns):
        raise ValueError(f"Referência IBGE precisa conter {sorted(necessarias)}")

    ref = ref[list(necessarias)].copy()
    ref["codigo_ibge_6"] = ref["codigo_ibge_6"].str.replace(r"\.0+$", "", regex=True).str.zfill(6)
    ref["codigo_ibge_7"] = ref["codigo_ibge_7"].str.replace(r"\.0+$", "", regex=True).str.zfill(7)
    if ref["codigo_ibge_6"].duplicated().any() or ref["codigo_ibge_7"].duplicated().any():
        raise ValueError("A tabela de referência IBGE contém códigos duplicados")
    mapa = ref.set_index("codigo_ibge_6")["codigo_ibge_7"].to_dict()

    saida = []
    nao_encontrados = []
    codigos_vistos = set()
    excluidos = defaultdict(lambda: {"codigo": None, "classificacao": None,
                                      "linhas": 0, "periodos": set(), "sexos": set(),
                                      "obitos": 0.0, "pessoas_ano": 0.0})
    for original in linhas:
        if "codigo" not in original:
            raise ValueError("Linha do Mosaico-SUS sem o campo codigo")
        bruto = str(original["codigo"]).strip()
        if re.fullmatch(r"\d+\.0+", bruto):
            bruto = bruto.split(".", 1)[0]
        codigo = re.sub(r"\D", "", bruto)
        if len(codigo) > 6:
            raise ValueError(f"Esperado código CADMUN de 6 dígitos; recebido {original['codigo']}")
        codigo = codigo.zfill(6)
        if codigo not in mapa:
            classificacao = CODIGOS_NAO_MUNICIPAIS.get(codigo)
            if classificacao:
                item = excluidos[codigo]
                item["codigo"] = codigo
                item["classificacao"] = classificacao
                item["linhas"] += 1
                if original.get("periodo") is not None:
                    item["periodos"].add(str(original["periodo"]))
                if original.get("sexo") is not None:
                    item["sexos"].add(str(original["sexo"]))
                item["obitos"] += _numero_somavel(original.get("obitos"))
                item["pessoas_ano"] += _numero_somavel(original.get("pessoas_ano"))
                continue
            nao_encontrados.append(codigo)
            continue
        linha = dict(original)
        linha["codigo_cadmun_6"] = codigo
        linha["codigo_ibge_7"] = mapa[codigo]
        saida.append(linha)
        codigos_vistos.add(codigo)

    if nao_encontrados:
        raise ValueError(f"Códigos CADMUN sem correspondência IBGE ou classificação: {sorted(set(nao_encontrados))[:20]}")

    excluidos_auditaveis = []
    for codigo in sorted(excluidos):
        item = excluidos[codigo]
        excluidos_auditaveis.append({
            "codigo_cadmun_6": item["codigo"],
            "classificacao": item["classificacao"],
            "linhas_excluidas": item["linhas"],
            "periodos": sorted(item["periodos"]),
            "sexos": sorted(item["sexos"]),
            "obitos": int(item["obitos"]) if item["obitos"].is_integer() else item["obitos"],
            "pessoas_ano": item["pessoas_ano"],
        })

    return saida, {
        "linhas_recebidas": len(linhas),
        "linhas_harmonizadas": len(saida),
        "codigos_municipais_distintos": len(codigos_vistos),
        "linhas_excluidas_nao_municipais": sum(x["linhas_excluidas"] for x in excluidos_auditaveis),
        "registros_nao_municipais_excluidos": excluidos_auditaveis,
        "metodo": "correspondência explícita codigo_ibge_6 -> codigo_ibge_7; registros especiais conhecidos excluídos e auditados",
    }
