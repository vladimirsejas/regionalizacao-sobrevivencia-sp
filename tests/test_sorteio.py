import networkx as nx
import pytest

from regionalizacao.sorteio import gerar_particoes_contiguas, validar_particao_contigua


def grafo_caminho():
    return nx.path_graph([str(i) for i in range(8)])


def test_valida_particao_contigua():
    g = grafo_caminho()
    atribuicao = {str(i): 0 if i < 4 else 1 for i in range(8)}
    r = validar_particao_contigua(g, atribuicao, 2)
    assert r["todos_contiguos"] is True
    assert r["municipios"] == 8


def test_rejeita_grupo_desconexo():
    g = grafo_caminho()
    atribuicao = {str(i): (0 if i in {0, 2, 3, 4} else 1) for i in range(8)}
    with pytest.raises(ValueError, match="desconexos"):
        validar_particao_contigua(g, atribuicao, 2)


def test_gera_particoes_reprodutiveis_e_contiguas():
    g = grafo_caminho()
    pop = {str(i): 100.0 for i in range(8)}
    a, da = gerar_particoes_contiguas(
        g, pop, [400.0, 400.0], quantidade=3,
        tolerancia_relativa_maxima=0.25, semente=17, max_tentativas=1000,
    )
    b, db = gerar_particoes_contiguas(
        g, pop, [400.0, 400.0], quantidade=3,
        tolerancia_relativa_maxima=0.25, semente=17, max_tentativas=1000,
    )
    assert da == db
    assert [x["atribuicao"] for x in a] == [x["atribuicao"] for x in b]
    assert len(a) == 3
    for item in a:
        validar_particao_contigua(g, item["atribuicao"], 2)


def test_rejeita_populacao_incompativel():
    g = grafo_caminho()
    pop = {str(i): 100.0 for i in range(8)}
    with pytest.raises(ValueError, match="não coincidem"):
        gerar_particoes_contiguas(g, pop, [300.0, 300.0], quantidade=1)


def test_rejeita_grafo_desconexo():
    g = nx.Graph()
    g.add_nodes_from(["a", "b", "c"])
    g.add_edge("a", "b")
    with pytest.raises(ValueError, match="conexo"):
        gerar_particoes_contiguas(g, {"a": 1, "b": 1, "c": 1}, [1, 2], quantidade=1)
