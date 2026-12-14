"""Auditoria de cobertura, supressão e incerteza dos e0 municipais."""
from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd


def auditar_e0_municipal(dados: pd.DataFrame, municipios_csv: str | Path) -> dict:
    obrigatorias = {
        "codigo_ibge_7", "periodo", "sexo", "e0", "e0_ic_inf", "e0_ic_sup",
        "obitos", "pessoas_ano", "suprimido_por", "instavel",
        "anos_periodo", "periodo_completo", "periodo_efetivo",
    }
    faltantes = sorted(obrigatorias - set(dados.columns))
    if faltantes:
        raise ValueError(f"Colunas ausentes na saída municipal do Mosaico-SUS: {faltantes}")
    ref = pd.read_csv(municipios_csv, dtype=str, encoding="utf-8-sig")
    ref.columns = [str(c).strip().replace("\ufeff", "") for c in ref.columns]
    if "codigo_ibge_7" not in ref.columns:
        raise ValueError("Referência municipal sem codigo_ibge_7")
    codigos_ref = set(ref["codigo_ibge_7"].str.replace(r"\.0+$", "", regex=True).str.zfill(7))

    d = dados.copy()
    chave = ["codigo_ibge_7", "periodo", "sexo"]
    if d[chave].isna().any().any() or d[chave].astype(str).apply(lambda c: c.str.strip().eq("")).any().any():
        raise ValueError("Chaves municipais, período ou sexo ausentes")
    d["codigo_ibge_7"] = d["codigo_ibge_7"].astype(str).str.replace(r"\.0+$", "", regex=True).str.zfill(7)
    # suprimido_por vazio significa "não suprimido" (o CSV relê o vazio como NaN).
    d["suprimido_por"] = d["suprimido_por"].astype(object).fillna("")
    if d["instavel"].isna().any():
        raise ValueError("O campo instavel deve estar preenchido")
    if d[["anos_periodo", "periodo_completo", "periodo_efetivo"]].isna().any().any():
        raise ValueError("Metadados da janela temporal devem estar preenchidos")
    d["periodo_completo_bool"] = d["periodo_completo"].astype(str).str.strip().str.lower().map(
        {"true": True, "1": True, "sim": True, "false": False, "0": False, "nao": False, "não": False}
    )
    if d["periodo_completo_bool"].isna().any():
        raise ValueError("periodo_completo deve ser booleano")
    if d.duplicated(chave).any():
        raise ValueError("Há duplicidade de município, período e sexo na saída do Mosaico-SUS")

    codigos_saida = set(d["codigo_ibge_7"])
    ausentes = sorted(codigos_ref - codigos_saida)
    extras = sorted(codigos_saida - codigos_ref)
    e0 = pd.to_numeric(d["e0"], errors="coerce")
    ic_inf = pd.to_numeric(d["e0_ic_inf"], errors="coerce")
    ic_sup = pd.to_numeric(d["e0_ic_sup"], errors="coerce")
    obitos = pd.to_numeric(d["obitos"], errors="coerce")
    pessoas = pd.to_numeric(d["pessoas_ano"], errors="coerce")
    for nome, serie in (("e0", e0), ("e0_ic_inf", ic_inf), ("e0_ic_sup", ic_sup),
                        ("obitos", obitos), ("pessoas_ano", pessoas)):
        bruto_nao_nulo = d[nome].notna()
        if (bruto_nao_nulo & serie.isna()).any() or (serie.notna() & ~np.isfinite(serie)).any():
            raise ValueError(f"A coluna {nome} contém valores não numéricos ou não finitos")
    if obitos.isna().any() or pessoas.isna().any() or (obitos < 0).any() or (pessoas < 0).any():
        raise ValueError("Óbitos e pessoas-ano devem estar presentes e ser não negativos")
    calculaveis = e0.notna() & np.isfinite(e0)
    ic_invalido = calculaveis & ic_inf.notna() & ic_sup.notna() & (ic_inf > ic_sup)
    if ic_invalido.any():
        raise ValueError("Há intervalos de confiança com limite inferior maior que o superior")
    if (calculaveis & (e0 <= 0)).any():
        raise ValueError("Há estimativas de e0 não positivas")

    por_chave = []
    for (periodo, sexo), g in d.groupby(["periodo", "sexo"], dropna=False):
        codigos = set(g["codigo_ibge_7"])
        e = pd.to_numeric(g["e0"], errors="coerce")
        p = pd.to_numeric(g["pessoas_ano"], errors="coerce")
        o = pd.to_numeric(g["obitos"], errors="coerce")
        por_chave.append({
            "periodo": str(periodo),
            "periodo_efetivo": str(g["periodo_efetivo"].iloc[0]),
            "anos_periodo": str(g["anos_periodo"].iloc[0]),
            "periodo_completo": bool(g["periodo_completo_bool"].iloc[0]),
            "sexo": str(sexo),
            "municipios_com_linha": int(g["codigo_ibge_7"].nunique()),
            "municipios_sem_linha": int(len(codigos_ref - codigos)),
            "e0_calculavel": int(e.notna().sum()),
            "e0_suprimido_ou_ausente": int(e.isna().sum()),
            "instaveis": int(g["instavel"].astype(str).str.lower().isin(["true", "1", "sim"]).sum()),
            "obitos_total": int(o.fillna(0).sum()),
            "pessoas_ano_total": float(p.fillna(0).sum()),
            "e0_min": float(e.min()) if e.notna().any() else None,
            "e0_max": float(e.max()) if e.notna().any() else None,
        })

    return {
        "linhas": int(len(d)),
        "municipios_referencia": int(len(codigos_ref)),
        "municipios_com_resultado": int(len(codigos_saida & codigos_ref)),
        "codigos_ausentes": ausentes,
        "codigos_extras": extras,
        "cobertura_completa": not ausentes and not extras,
        "e0_calculavel_total": int(calculaveis.sum()),
        "e0_suprimido_ou_ausente_total": int((~calculaveis).sum()),
        "intervalos_invertidos": int(ic_invalido.sum()),
        "intervalos_ausentes_em_e0_calculavel": int((calculaveis & (ic_inf.isna() | ic_sup.isna())).sum()),
        "por_periodo_sexo": por_chave,
        "periodos_parciais": [
            {"periodo_efetivo": item["periodo_efetivo"], "periodo_mosaico": item["periodo"],
             "anos_periodo": item["anos_periodo"], "sexo": item["sexo"]}
            for item in por_chave if not item["periodo_completo"]
        ],
    }
