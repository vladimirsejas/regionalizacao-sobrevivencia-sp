import pandas as pd

from regionalizacao.auditoria import auditar_e0_municipal


def test_aceita_csv_com_suprimido_por_vazio(tmp_path):
    referencia = tmp_path / "municipios.csv"
    referencia.write_text("codigo_ibge_7\n3500105\n", encoding="utf-8")
    saida = tmp_path / "e0.csv"
    pd.DataFrame([{
        "codigo_ibge_7": "3500105", "periodo": "2010-2014", "sexo": "1", "e0": 74.0,
        "e0_ic_inf": 73.0, "e0_ic_sup": 75.0, "obitos": 500, "pessoas_ano": 20000,
        "suprimido_por": "", "instavel": False, "anos_periodo": "2010,2011,2012,2013,2014",
        "periodo_completo": True, "periodo_efetivo": "2010-2014",
    }]).to_csv(saida, index=False, sep=";")
    dados = pd.read_csv(saida, sep=";", dtype={"codigo_ibge_7": str})

    resumo = auditar_e0_municipal(dados, referencia)

    assert resumo["cobertura_completa"] and resumo["e0_calculavel_total"] == 1
