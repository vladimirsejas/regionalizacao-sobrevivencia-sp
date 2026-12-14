"""Validação da partição institucional publicada pela CIB nº 84/2025."""
from __future__ import annotations

from pathlib import Path
import re
import unicodedata

import pandas as pd

CAMPOS_CIB = {
    "codigo_ibge_7", "municipio", "regiao_saude_codigo",
    "regiao_saude_nome", "rras",
}


def _nome_normalizado(valor) -> str:
    texto = unicodedata.normalize("NFKD", str(valor))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"[^A-Z0-9]", "", texto.upper())


def _codigo7(valor) -> str:
    bruto = str(valor).strip()
    if re.fullmatch(r"\d+\.0+", bruto):
        bruto = bruto.split(".", 1)[0]
    texto = re.sub(r"\D", "", bruto)
    if not texto:
        raise ValueError("Código IBGE vazio ou inválido")
    if len(texto) > 7:
        raise ValueError(f"Código IBGE com mais de 7 dígitos: {valor}")
    return texto.zfill(7)


def validar_particao_cib(
    caminho_csv: str | Path,
    caminho_municipios: str | Path,
    exigir_645: bool = True,
) -> tuple[pd.DataFrame, dict]:
    """Valida cobertura e integridade da matriz município–Região de Saúde 2025.

    O CSV de entrada deve conter os campos listados em ``CAMPOS_CIB``.
    O arquivo municipal de referência deve conter ``codigo_ibge_7``.
    """
    cib = pd.read_csv(caminho_csv, dtype=str, encoding="utf-8-sig")
    cib.columns = [str(c).strip().replace("\ufeff", "") for c in cib.columns]
    faltantes = sorted(CAMPOS_CIB - set(cib.columns))
    if faltantes:
        raise ValueError(f"Colunas ausentes no arquivo CIB: {faltantes}")
    ref = pd.read_csv(caminho_municipios, dtype=str, encoding="utf-8-sig")
    ref.columns = [str(c).strip().replace("\ufeff", "") for c in ref.columns]
    if not {"codigo_ibge_7", "municipio"}.issubset(ref.columns):
        raise ValueError("Arquivo de referência precisa conter codigo_ibge_7 e municipio")

    cib = cib[list(CAMPOS_CIB)].copy()
    cib["codigo_ibge_7"] = cib["codigo_ibge_7"].map(_codigo7)
    ref_codes = ref["codigo_ibge_7"].map(_codigo7)
    if cib["codigo_ibge_7"].duplicated().any():
        duplicados = cib.loc[cib["codigo_ibge_7"].duplicated(False), "codigo_ibge_7"].tolist()
        raise ValueError(f"Municípios repetidos na matriz CIB: {duplicados[:10]}")
    if cib[list(CAMPOS_CIB)].isna().any().any() or (cib[list(CAMPOS_CIB)].apply(lambda s: s.str.strip()).eq("")).any().any():
        raise ValueError("A matriz CIB contém campos vazios")

    codigos_cib, codigos_ref = set(cib["codigo_ibge_7"]), set(ref_codes)
    ausentes = sorted(codigos_ref - codigos_cib)
    extras = sorted(codigos_cib - codigos_ref)
    if ausentes or extras:
        raise ValueError(
            f"Cobertura municipal divergente: ausentes={ausentes[:10]}, extras={extras[:10]}"
        )
    nomes_ref = ref.assign(codigo_ibge_7=ref_codes).set_index("codigo_ibge_7")["municipio"].to_dict()
    nomes_cib = cib.set_index("codigo_ibge_7")["municipio"].to_dict()
    divergencias_nome = [
        codigo for codigo in sorted(codigos_ref)
        if _nome_normalizado(nomes_ref[codigo]) != _nome_normalizado(nomes_cib[codigo])
    ]
    if divergencias_nome:
        amostra = [
            {"codigo_ibge_7": c, "nome_referencia": nomes_ref[c], "nome_cib": nomes_cib[c]}
            for c in divergencias_nome[:10]
        ]
        raise ValueError(f"Nome municipal incompatível com o código IBGE: {amostra}")
    if exigir_645 and len(cib) != 645:
        raise ValueError(f"Esperados 645 municípios; encontrados {len(cib)}")

    cib["regiao_saude_codigo"] = cib["regiao_saude_codigo"].str.extract(r"(\d{5})", expand=False)
    cib["rras"] = cib["rras"].str.extract(r"(\d{1,2})", expand=False).astype(int)
    if cib["regiao_saude_codigo"].isna().any():
        raise ValueError("Há códigos de Região de Saúde inválidos")
    if cib.groupby("codigo_ibge_7")["regiao_saude_codigo"].nunique().max() != 1:
        raise ValueError("Município associado a mais de uma Região de Saúde")

    n_regioes = int(cib["regiao_saude_codigo"].nunique())
    n_rras = int(cib["rras"].nunique())
    if n_regioes != 62:
        raise ValueError(f"Esperadas 62 Regiões de Saúde; encontradas {n_regioes}")
    if n_rras != 19:
        raise ValueError(f"Esperadas 19 RRAS; encontradas {n_rras}")

    resumo_regioes = cib.groupby(
        ["rras", "regiao_saude_codigo", "regiao_saude_nome"], as_index=False
    ).agg(municipios=("codigo_ibge_7", "nunique"))
    if resumo_regioes["regiao_saude_codigo"].duplicated().any():
        raise ValueError("Um código de Região de Saúde aparece com nomes ou RRAS divergentes")
    resumo = {
        "municipios": int(len(cib)),
        "regioes_saude": n_regioes,
        "rras": n_rras,
        "cobertura_ibge_completa": True,
        "codigos_municipais_unicos": True,
        "municipios_por_regiao_min": int(resumo_regioes["municipios"].min()),
        "municipios_por_regiao_max": int(resumo_regioes["municipios"].max()),
    }
    return cib.sort_values("codigo_ibge_7").reset_index(drop=True), resumo
