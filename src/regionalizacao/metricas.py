"""Métricas de separação territorial para indicadores municipais.

A estatística mede a fração da variância municipal observada entre grupos.
Ela não representa desempenho assistencial nem qualidade administrativa.
"""
from __future__ import annotations

from collections.abc import Iterable, Sequence
import math

import numpy as np
import pandas as pd


def decompor_variancia(
    dados: pd.DataFrame,
    coluna_valor: str = "e0",
    coluna_grupo: str = "regiao",
    ponderacao: str = "municipio",
    coluna_peso: str = "pessoas_ano",
) -> dict:
    """Decompõe a variância municipal em componentes entre e dentro dos grupos.

    ``ponderacao='municipio'`` atribui peso 1 a cada município.
    ``ponderacao='populacao'`` pondera cada município por pessoas-ano (ou
    pela coluna indicada em ``coluna_peso``).

    Linhas com desfecho/grupo/peso ausentes são rejeitadas: a função não faz
    exclusão silenciosa, pois isso mudaria a composição territorial analisada.
    """
    if ponderacao not in {"municipio", "populacao"}:
        raise ValueError("ponderacao deve ser 'municipio' ou 'populacao'")
    obrigatorias = [coluna_valor, coluna_grupo]
    if ponderacao == "populacao":
        obrigatorias.append(coluna_peso)
    ausentes = [c for c in obrigatorias if c not in dados.columns]
    if ausentes:
        raise ValueError(f"Colunas ausentes: {ausentes}")
    if dados.empty:
        raise ValueError("A base não pode estar vazia")
    if dados[obrigatorias].isna().any().any():
        raise ValueError("Há valores ausentes nas colunas necessárias; audite antes de calcular")

    y = pd.to_numeric(dados[coluna_valor], errors="coerce").to_numpy(dtype=float)
    if not np.isfinite(y).all():
        raise ValueError("O desfecho contém valores não numéricos ou não finitos")
    if ponderacao == "municipio":
        w = np.ones(len(dados), dtype=float)
    else:
        w = pd.to_numeric(dados[coluna_peso], errors="coerce").to_numpy(dtype=float)
        if not np.isfinite(w).all() or (w <= 0).any():
            raise ValueError("Os pesos populacionais devem ser finitos e positivos")

    grupos = dados[coluna_grupo].to_numpy()
    peso_total = float(w.sum())
    media_total = float(np.dot(w, y) / peso_total)
    var_total = float(np.dot(w, (y - media_total) ** 2) / peso_total)
    if var_total <= 0:
        raise ValueError("A variância total deve ser positiva")

    linhas_grupos = []
    soma_entre = 0.0
    soma_dentro = 0.0
    for grupo in pd.unique(grupos):
        mascara = grupos == grupo
        yg, wg = y[mascara], w[mascara]
        peso_grupo = float(wg.sum())
        media_grupo = float(np.dot(wg, yg) / peso_grupo)
        entre = peso_grupo * (media_grupo - media_total) ** 2
        dentro = float(np.dot(wg, (yg - media_grupo) ** 2))
        soma_entre += entre
        soma_dentro += dentro
        linhas_grupos.append({
            "grupo": str(grupo),
            "municipios": int(mascara.sum()),
            "peso": peso_grupo,
            "media_e0_municipal": media_grupo,
        })

    var_entre = soma_entre / peso_total
    var_dentro = soma_dentro / peso_total
    # A identidade é verificada numericamente para detectar erros de implementação.
    if not math.isclose(var_total, var_entre + var_dentro, rel_tol=1e-10, abs_tol=1e-10):
        raise ArithmeticError("A decomposição não recompõe a variância total")

    return {
        "ponderacao": ponderacao,
        "municipios": int(len(dados)),
        "grupos": int(pd.Series(grupos).nunique()),
        "media_municipal_ponderada": media_total,
        "variancia_total": var_total,
        "variancia_entre": var_entre,
        "variancia_dentro": var_dentro,
        "proporcao_entre": var_entre / var_total,
        "proporcao_dentro": var_dentro / var_total,
        "grupos_detalhe": linhas_grupos,
    }


def comparar_monte_carlo(
    valor_oficial: float,
    valores_alternativos: Sequence[float] | Iterable[float],
) -> dict:
    """Compara valor oficial à cauda superior da distribuição alternativa.

    O p-valor Monte Carlo usa a correção +1 no numerador e denominador.
    A interpretação é condicional ao mecanismo que gerou as partições.
    """
    alternativas = np.asarray(list(valores_alternativos), dtype=float)
    if not math.isfinite(float(valor_oficial)):
        raise ValueError("valor_oficial deve ser finito")
    if alternativas.ndim != 1 or len(alternativas) == 0:
        raise ValueError("Informe ao menos uma estatística alternativa")
    if not np.isfinite(alternativas).all():
        raise ValueError("As estatísticas alternativas devem ser finitas")
    excedencias = int(np.count_nonzero(alternativas >= float(valor_oficial)))
    return {
        "valor_oficial": float(valor_oficial),
        "n_alternativas": int(len(alternativas)),
        "mediana_alternativas": float(np.median(alternativas)),
        "percentil_oficial": float(100 * np.mean(alternativas <= float(valor_oficial))),
        "excedencias_cauda_superior": excedencias,
        "p_monte_carlo_cauda_superior": (excedencias + 1) / (len(alternativas) + 1),
        "minimo_alternativas": float(np.min(alternativas)),
        "maximo_alternativas": float(np.max(alternativas)),
    }
