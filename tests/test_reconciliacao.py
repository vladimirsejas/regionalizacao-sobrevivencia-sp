import pytest

from regionalizacao.reconciliacao import reconciliar_obitos


def linha(obitos, periodo="2010-2014", sexo="1"):
    return {"periodo": periodo, "sexo": sexo, "obitos": obitos}


def test_conta_obitos_sem_municipio():
    r = reconciliar_obitos([linha(200)], [linha(150), linha(48)])
    assert r[0]["obitos_sem_municipio"] == 2
    assert r[0]["percentual_sem_municipio"] == 1.0


def test_recusa_municipios_maiores_que_o_estado():
    with pytest.raises(ValueError, match="mais óbitos"):
        reconciliar_obitos([linha(10)], [linha(11)])


def test_recusa_periodo_sem_total_estadual():
    with pytest.raises(ValueError, match="sem total estadual"):
        reconciliar_obitos([linha(10)], [linha(1), linha(1, periodo="2015-2019")])
