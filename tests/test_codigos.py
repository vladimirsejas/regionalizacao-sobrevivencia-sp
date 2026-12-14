import pandas as pd
import pytest

from regionalizacao.codigos import harmonizar_codigos_mosaico


def referencia(tmp_path):
    p = tmp_path / "municipios.csv"
    pd.DataFrame({
        "codigo_ibge_6": ["350010", "350020"],
        "codigo_ibge_7": ["3500105", "3500204"],
        "municipio": ["Adamantina", "Adolfo"],
    }).to_csv(p, index=False)
    return p


def test_harmoniza_codigo_de_seis_para_sete_digitos(tmp_path):
    linhas = [{"codigo": "350010", "e0": 74.2}]
    resultado, resumo = harmonizar_codigos_mosaico(linhas, referencia(tmp_path))
    assert resultado[0]["codigo_ibge_7"] == "3500105"
    assert resumo["linhas_harmonizadas"] == 1


def test_rejeita_codigo_sem_correspondencia(tmp_path):
    with pytest.raises(ValueError, match="sem correspondência"):
        harmonizar_codigos_mosaico([{"codigo": "359999", "e0": 70}], referencia(tmp_path))


def test_rejeita_codigo_com_sete_digitos_do_mosaico(tmp_path):
    with pytest.raises(ValueError, match="6 dígitos"):
        harmonizar_codigos_mosaico([{"codigo": "3500105", "e0": 70}], referencia(tmp_path))


def test_exclui_municipio_ignorado_e_preserva_auditoria(tmp_path):
    linhas = [
        {"codigo": "350010", "e0": 74.2, "periodo": "2010-2014", "sexo": "1", "obitos": 120, "pessoas_ano": 5000},
        {"codigo": "350000", "e0": None, "periodo": "2010-2014", "sexo": "1", "obitos": 3, "pessoas_ano": 0},
    ]
    resultado, resumo = harmonizar_codigos_mosaico(linhas, referencia(tmp_path))
    assert len(resultado) == 1
    assert resultado[0]["codigo_ibge_7"] == "3500105"
    assert resumo["linhas_excluidas_nao_municipais"] == 1
    assert resumo["registros_nao_municipais_excluidos"] == [{
        "codigo_cadmun_6": "350000",
        "classificacao": "municipio_ignorado",
        "linhas_excluidas": 1,
        "periodos": ["2010-2014"],
        "sexos": ["1"],
        "obitos": 3,
        "pessoas_ano": 0.0,
    }]
