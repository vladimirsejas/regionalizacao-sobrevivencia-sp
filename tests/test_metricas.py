import numpy as np
import pandas as pd
import pytest

from regionalizacao.metricas import comparar_monte_carlo, decompor_variancia


def base_teste():
    return pd.DataFrame({
        "municipio": ["A", "B", "C", "D"],
        "regiao": [1, 1, 2, 2],
        "e0": [70.0, 72.0, 78.0, 80.0],
        "pessoas_ano": [100.0, 300.0, 200.0, 400.0],
    })


def test_decomposicao_recompoe_variancia_sem_ponderacao():
    r = decompor_variancia(base_teste())
    assert r["municipios"] == 4
    assert r["grupos"] == 2
    assert r["variancia_total"] == pytest.approx(r["variancia_entre"] + r["variancia_dentro"])
    assert r["proporcao_entre"] + r["proporcao_dentro"] == pytest.approx(1.0)


def test_decomposicao_ponderada_usa_pessoas_ano():
    d = base_teste()
    r = decompor_variancia(d, ponderacao="populacao")
    media_esperada = np.average(d.e0, weights=d.pessoas_ano)
    assert r["media_municipal_ponderada"] == pytest.approx(media_esperada)
    assert r["proporcao_entre"] > 0


def test_rejeita_e0_ausente_sem_exclusao_silenciosa():
    d = base_teste()
    d.loc[0, "e0"] = np.nan
    with pytest.raises(ValueError, match="ausentes"):
        decompor_variancia(d)


def test_rejeita_peso_populacional_nao_positivo():
    d = base_teste()
    d.loc[0, "pessoas_ano"] = 0
    with pytest.raises(ValueError, match="positivos"):
        decompor_variancia(d, ponderacao="populacao")


def test_monte_carlo_aplica_correcao_de_um():
    r = comparar_monte_carlo(0.8, [0.1, 0.2, 0.3, 0.4])
    assert r["excedencias_cauda_superior"] == 0
    assert r["p_monte_carlo_cauda_superior"] == pytest.approx(1 / 5)


def test_monte_carlo_rejeita_distribuicao_vazia():
    with pytest.raises(ValueError):
        comparar_monte_carlo(0.5, [])
