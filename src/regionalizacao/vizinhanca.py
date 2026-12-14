"""Construção e auditoria de vizinhança municipal a partir de polígonos.

A função não baixa geometrias: recebe uma malha oficial já carregada.
"""
from __future__ import annotations

from collections import Counter
import math

import networkx as nx


def construir_grafo_vizinhanca(
    municipios,
    coluna_codigo: str = "codigo_ibge_7",
    tipo: str = "rook",
    tolerancia: float = 0.0,
):
    """Retorna (grafo, diagnostico) para vizinhança *rook* ou *queen*.

    Rook: polígonos compartilham segmento de fronteira com comprimento
    superior a tolerancia. Queen: polígonos compartilham ao menos um ponto.
    Para rook, a unidade de tolerancia é a unidade linear do CRS da malha.
    Geometrias inválidas/vazias e códigos duplicados são rejeitados.
    """
    if tipo not in {"rook", "queen"}:
        raise ValueError("tipo deve ser 'rook' ou 'queen'")
    if not math.isfinite(float(tolerancia)) or tolerancia < 0:
        raise ValueError("tolerancia deve ser finita e não negativa")
    if coluna_codigo not in municipios.columns:
        raise ValueError(f"Coluna de código ausente: {coluna_codigo}")
    if municipios.crs is None:
        raise ValueError("A malha precisa declarar seu CRS")
    if municipios[coluna_codigo].isna().any():
        raise ValueError("Há códigos municipais ausentes")
    codigos = municipios[coluna_codigo].astype(str).str.strip()
    if codigos.eq("").any() or codigos.duplicated().any():
        raise ValueError("Códigos municipais vazios ou duplicados")
    geometrias = municipios.geometry
    if geometrias.isna().any() or geometrias.is_empty.any():
        raise ValueError("Há geometrias ausentes ou vazias")
    if not geometrias.is_valid.all():
        raise ValueError("Há geometrias inválidas; corrija a malha antes da vizinhança")
    if tipo == "rook" and getattr(municipios.crs, "is_geographic", False):
        raise ValueError("Rook exige CRS projetado para medir fronteiras em unidade linear")

    grafo = nx.Graph()
    grafo.add_nodes_from(codigos.tolist())
    indice = municipios.sindex
    pares = set()
    for pos, geom in enumerate(geometrias):
        candidatos = indice.query(geom, predicate="intersects")
        for outro in candidatos:
            outro = int(outro)
            if outro <= pos:
                continue
            outra_geom = geometrias.iloc[outro]
            if tipo == "queen":
                adjacente = geom.touches(outra_geom)
            else:
                comprimento = geom.boundary.intersection(outra_geom.boundary).length
                adjacente = comprimento > tolerancia
            if adjacente:
                pares.add((codigos.iloc[pos], codigos.iloc[outro]))
    grafo.add_edges_from(sorted(pares))

    componentes = sorted((len(c) for c in nx.connected_components(grafo)), reverse=True)
    graus = [grau for _, grau in grafo.degree()]
    diagnostico = {
        "tipo_vizinhanca": tipo,
        "municipios": grafo.number_of_nodes(),
        "arestas": grafo.number_of_edges(),
        "componentes_conexas": len(componentes),
        "tamanhos_componentes": componentes,
        "municipios_isolados": sum(grau == 0 for grau in graus),
        "grau_minimo": min(graus, default=0),
        "grau_mediano": sorted(graus)[len(graus) // 2] if graus else 0,
        "grau_maximo": max(graus, default=0),
        "grafo_conexo": nx.is_connected(grafo) if grafo.number_of_nodes() else False,
    }
    return grafo, diagnostico
