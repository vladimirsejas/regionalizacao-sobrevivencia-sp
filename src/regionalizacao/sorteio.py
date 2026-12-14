"""Geração reproduzível de partições territoriais contíguas.

O algoritmo usa apenas grafo e população; não recebe nem consulta desfechos.
Cada tentativa faz crescimento multi-origem conectado e só aceita partições
que atendam ao limite populacional explicitado pelo pesquisador.
"""
from __future__ import annotations

import math
import random
from collections import deque
from collections.abc import Mapping, Sequence

import networkx as nx


def validar_particao_contigua(grafo: nx.Graph, atribuicao: Mapping, n_grupos: int | None = None) -> dict:
    """Valida cobertura exata, grupos não vazios e conectividade interna."""
    nos = set(grafo.nodes)
    if set(atribuicao) != nos:
        raise ValueError("A atribuição deve cobrir cada nó do grafo exatamente uma vez")
    grupos = {}
    for no, grupo in atribuicao.items():
        grupos.setdefault(grupo, set()).add(no)
    if any(not membros for membros in grupos.values()):
        raise ValueError("Há grupo vazio")
    if n_grupos is not None and len(grupos) != n_grupos:
        raise ValueError(f"Esperados {n_grupos} grupos; encontrados {len(grupos)}")
    desconexos = []
    for grupo, membros in grupos.items():
        if len(membros) > 1 and not nx.is_connected(grafo.subgraph(membros)):
            desconexos.append(grupo)
    if desconexos:
        raise ValueError(f"Grupos desconexos: {desconexos[:10]}")
    return {
        "municipios": len(nos),
        "grupos": len(grupos),
        "todos_contiguos": True,
        "cobertura_completa": True,
        "tamanhos_grupos": {str(g): len(m) for g, m in grupos.items()},
    }


def _crescer_uma_particao(grafo, populacao, alvos, rng):
    nos = list(grafo.nodes)
    sementes = rng.sample(nos, len(alvos))
    atribuicao = {no: i for i, no in enumerate(sementes)}
    totais = [float(populacao[no]) for no in sementes]
    fronteiras = [set(grafo.neighbors(no)) - set(sementes) for no in sementes]
    nao_alocados = set(nos) - set(sementes)

    while nao_alocados:
        grupos_ativos = [i for i, fronteira in enumerate(fronteiras)
                         if fronteira & nao_alocados]
        if not grupos_ativos:
            return None
        # Prioriza grupos mais distantes de sua população-alvo, mas adiciona
        # aleatoriedade controlada para explorar configurações alternativas.
        deficits = {
            i: (alvos[i] - totais[i]) / alvos[i]
            for i in grupos_ativos
        }
        grupo = max(grupos_ativos, key=lambda i: (deficits[i] + rng.random() * 0.08))
        candidatos = list(fronteiras[grupo] & nao_alocados)
        rng.shuffle(candidatos)
        escolhido = min(
            candidatos,
            key=lambda no: abs((totais[grupo] + populacao[no]) - alvos[grupo]) / alvos[grupo],
        )
        atribuicao[escolhido] = grupo
        totais[grupo] += float(populacao[escolhido])
        nao_alocados.remove(escolhido)
        fronteiras[grupo].discard(escolhido)
        fronteiras[grupo].update(set(grafo.neighbors(escolhido)) & nao_alocados)
    return atribuicao, totais


def gerar_particoes_contiguas(
    grafo: nx.Graph,
    populacoes: Mapping,
    populacoes_alvo: Sequence[float],
    quantidade: int = 1000,
    tolerancia_relativa_maxima: float = 0.25,
    semente: int = 20261214,
    max_tentativas: int = 100000,
) -> tuple[list[dict], dict]:
    """Gera partições contíguas com população semelhante aos alvos oficiais.

    As populações-alvo são os totais dos grupos oficiais, sem exigir que os
    rótulos alternativos correspondam às regiões oficiais. A comparação usa
    pareamento por ordem crescente e desvio relativo máximo.

    A tolerância é obrigatória no desenho científico: não há um limiar
    universalmente correto. O valor escolhido deve ser justificado e relatado.
    """
    if not isinstance(grafo, nx.Graph) or grafo.is_directed():
        raise TypeError("grafo deve ser um networkx.Graph não direcionado")
    if grafo.number_of_nodes() == 0 or not nx.is_connected(grafo):
        raise ValueError("O grafo municipal precisa ser não vazio e conexo")
    if set(populacoes) != set(grafo.nodes):
        raise ValueError("Populações devem corresponder exatamente aos nós do grafo")
    valores = {no: float(v) for no, v in populacoes.items()}
    if any(not math.isfinite(v) or v <= 0 for v in valores.values()):
        raise ValueError("Populações municipais devem ser finitas e positivas")
    alvos = sorted(float(v) for v in populacoes_alvo)
    if not alvos or any(not math.isfinite(v) or v <= 0 for v in alvos):
        raise ValueError("Populações-alvo devem ser finitas e positivas")
    if len(alvos) >= grafo.number_of_nodes():
        raise ValueError("Número de grupos deve ser menor que o número de municípios")
    if not math.isclose(sum(alvos), sum(valores.values()), rel_tol=1e-6):
        raise ValueError("População-alvo e população municipal total não coincidem")
    if not 0 < tolerancia_relativa_maxima < 1:
        raise ValueError("tolerancia_relativa_maxima deve estar entre 0 e 1")
    if quantidade < 1 or max_tentativas < quantidade:
        raise ValueError("quantidade deve ser positiva e max_tentativas >= quantidade")

    rng = random.Random(semente)
    aceitas = []
    assinaturas = set()
    tentativas = 0
    rejeitadas_populacao = 0
    rejeitadas_duplicadas = 0
    while len(aceitas) < quantidade and tentativas < max_tentativas:
        tentativas += 1
        resultado = _crescer_uma_particao(grafo, valores, alvos, rng)
        if resultado is None:
            continue
        atribuicao, totais = resultado
        desvios = [
            abs(real - alvo) / alvo
            for real, alvo in zip(sorted(totais), alvos)
        ]
        if max(desvios, default=0) > tolerancia_relativa_maxima:
            rejeitadas_populacao += 1
            continue
        # Assinatura independente dos rótulos arbitrários dos grupos.
        membros = {}
        for no, grupo in atribuicao.items():
            membros.setdefault(grupo, []).append(str(no))
        assinatura = tuple(sorted(tuple(sorted(v)) for v in membros.values()))
        if assinatura in assinaturas:
            rejeitadas_duplicadas += 1
            continue
        assinaturas.add(assinatura)
        validar_particao_contigua(grafo, atribuicao, n_grupos=len(alvos))
        aceitas.append({
            "atribuicao": atribuicao,
            "populacao_grupos": sorted(totais),
            "desvio_relativo_maximo": max(desvios, default=0),
        })

    diagnostico = {
        "solicitadas": quantidade,
        "aceitas": len(aceitas),
        "tentativas": tentativas,
        "rejeitadas_por_populacao": rejeitadas_populacao,
        "rejeitadas_duplicadas": rejeitadas_duplicadas,
        "semente": semente,
        "tolerancia_relativa_maxima": tolerancia_relativa_maxima,
        "criterio_populacional": "desvio relativo máximo após pareamento ordenado dos totais dos grupos",
        "taxa_aceitacao": len(aceitas) / tentativas if tentativas else 0.0,
        "concluido": len(aceitas) == quantidade,
    }
    if len(aceitas) != quantidade:
        raise RuntimeError(
            f"Geradas {len(aceitas)} de {quantidade} partições em {tentativas} tentativas; "
            "revise tolerância, algoritmo ou limite de tentativas. Diagnóstico: "
            f"{diagnostico}"
        )
    return aceitas, diagnostico
