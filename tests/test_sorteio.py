from regionalizacao.sorteio import Cadeia, dentro_dos_limites, limites_por_posicao
from regionalizacao.vizinhanca import componentes


def _grade(n=6):
    nos = [(x, y) for x in range(n) for y in range(n)]
    pares = [(a, b) for a in nos for b in nos if a < b and abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1]
    return nos, pares


def test_mapas_sorteados_sao_contiguos_completos_e_dentro_dos_limites():
    nos, pares = _grade()
    inicial = {n: n[0] // 2 for n in nos}
    cadeia = Cadeia(inicial, pares, {n: 10 for n in nos}, 0.25, semente=1)
    cadeia.avancar(50)
    assert set(cadeia.regiao) == set(nos) and set(cadeia.regiao.values()) == {0, 1, 2}
    for r in (0, 1, 2):
        membros = [n for n in nos if cadeia.regiao[n] == r]
        assert len(componentes(membros, pares)) == 1
        assert 90 <= 10 * len(membros) <= 150
    assert cadeia.regiao != inicial


def test_mesma_semente_gera_o_mesmo_mapa():
    nos, pares = _grade()
    mapas = []
    for _ in range(2):
        c = Cadeia({n: n[0] // 2 for n in nos}, pares, {n: 10 for n in nos}, 0.25, semente=7)
        c.avancar(20)
        mapas.append(c.regiao)
    assert mapas[0] == mapas[1]


def test_limites_sao_por_posicao():
    limites = limites_por_posicao([100, 10], 0.25)
    assert dentro_dos_limites([12, 80], limites)
    assert not dentro_dos_limites([20, 80], limites)
