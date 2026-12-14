import pandas as pd
import pytest

from regionalizacao.particao import validar_particao_cib


def arquivos(tmp_path):
    rows = []
    for i in range(645):
        regiao = i % 62
        rows.append({
            "codigo_ibge_7": str(3500000 + i),
            "municipio": f"Município {i}",
            "regiao_saude_codigo": f"{35001 + regiao:05d}",
            "regiao_saude_nome": f"Região {regiao}",
            "rras": f"RRAS {(regiao % 19) + 1}",
        })
    cib = pd.DataFrame(rows)
    ref_path = tmp_path / "ref.csv"
    cib_path = tmp_path / "cib.csv"
    cib[["codigo_ibge_7", "municipio"]].to_csv(ref_path, index=False)
    cib.to_csv(cib_path, index=False)
    return cib_path, ref_path


def test_valida_particao_completa_cib(tmp_path):
    cib_path, ref_path = arquivos(tmp_path)
    _, resumo = validar_particao_cib(cib_path, ref_path)
    assert resumo["municipios"] == 645
    assert resumo["regioes_saude"] == 62
    assert resumo["rras"] == 19


def test_rejeita_municipio_duplicado(tmp_path):
    cib_path, ref_path = arquivos(tmp_path)
    d = pd.read_csv(cib_path, dtype=str)
    d.loc[1, "codigo_ibge_7"] = d.loc[0, "codigo_ibge_7"]
    d.to_csv(cib_path, index=False)
    with pytest.raises(ValueError, match="repetidos"):
        validar_particao_cib(cib_path, ref_path)


def test_rejeita_cobertura_incompleta(tmp_path):
    cib_path, ref_path = arquivos(tmp_path)
    d = pd.read_csv(cib_path, dtype=str).iloc[:-1]
    d.to_csv(cib_path, index=False)
    with pytest.raises(ValueError, match="Cobertura municipal divergente"):
        validar_particao_cib(cib_path, ref_path)


def test_rejeita_nome_incompativel_com_codigo_ibge(tmp_path):
    cib_path, ref_path = arquivos(tmp_path)
    d = pd.read_csv(cib_path, dtype=str)
    d.loc[0, "municipio"] = "Nome incorreto"
    d.to_csv(cib_path, index=False)
    with pytest.raises(ValueError, match="Nome municipal incompatível"):
        validar_particao_cib(cib_path, ref_path)
