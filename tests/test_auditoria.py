import pandas as pd
import pytest

from regionalizacao.auditoria import auditar_e0_municipal


def criar_arquivos(tmp_path):
    ref = tmp_path / "ref.csv"
    pd.DataFrame({
        "codigo_ibge_7": ["3500105", "3500204"],
        "municipio": ["Adamantina", "Adolfo"],
    }).to_csv(ref, index=False)
    dados = pd.DataFrame({
        "codigo_ibge_7": ["3500105", "3500204"],
        "periodo": ["2015-2019", "2015-2019"],
        "sexo": ["1", "1"],
        "e0": [70.0, None],
        "e0_ic_inf": [69.0, None],
        "e0_ic_sup": [71.0, None],
        "obitos": [120, 50],
        "pessoas_ano": [50000, 10000],
        "suprimido_por": ["", "obitos"],
        "instavel": [False, True],
        "anos_periodo": ["2015,2016,2017,2018,2019"] * 2,
        "periodo_completo": [True, True],
        "periodo_efetivo": ["2015-2019"] * 2,
    })
    return ref, dados


def test_audita_cobertura_e_supressao(tmp_path):
    ref, dados = criar_arquivos(tmp_path)
    r = auditar_e0_municipal(dados, ref)
    assert r["cobertura_completa"] is True
    assert r["e0_calculavel_total"] == 1
    assert r["e0_suprimido_ou_ausente_total"] == 1


def test_rejeita_duplicidade_municipio_periodo_sexo(tmp_path):
    ref, dados = criar_arquivos(tmp_path)
    dados = pd.concat([dados, dados.iloc[[0]]], ignore_index=True)
    with pytest.raises(ValueError, match="duplicidade"):
        auditar_e0_municipal(dados, ref)


def test_rejeita_intervalo_invertido(tmp_path):
    ref, dados = criar_arquivos(tmp_path)
    dados.loc[0, "e0_ic_inf"] = 72
    with pytest.raises(ValueError, match="limite inferior"):
        auditar_e0_municipal(dados, ref)
