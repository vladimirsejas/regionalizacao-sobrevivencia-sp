import json
from pathlib import Path
import pytest
from regionalizacao.validacao import codigos_na_ordem_topojson, carregar_atribuicao

def test_carrega_atribuicao_e_conta_grupos(tmp_path: Path):
    p = tmp_path / "reg.json"
    p.write_text(json.dumps({"atribuicao": [0, 1, 1, 2]}), encoding="utf-8")
    values = carregar_atribuicao(p)
    assert len(values) == 4
    assert len(set(values)) == 3

def test_rejeita_atribuicao_invalida(tmp_path: Path):
    p = tmp_path / "reg.json"
    p.write_text(json.dumps({"atribuicao": [0, "1"]}), encoding="utf-8")
    with pytest.raises(ValueError):
        carregar_atribuicao(p)

def test_extrai_ordem_topojson(tmp_path: Path):
    p = tmp_path / "map.json"
    obj = {"objects": {"SP_Municipios_2022": {"geometries": [{"properties": {"CD_MUN": "3500105"}}, {"properties": {"CD_MUN": "3500204"}}]}}}
    p.write_text(json.dumps(obj), encoding="utf-8")
    assert codigos_na_ordem_topojson(p) == ["3500105", "3500204"]
