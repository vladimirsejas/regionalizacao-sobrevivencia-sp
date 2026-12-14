import geopandas as gpd
from shapely.geometry import Polygon
import pytest

from regionalizacao.vizinhanca import construir_grafo_vizinhanca


def malha():
    return gpd.GeoDataFrame(
        {"codigo_ibge_7": ["a", "b", "c"]},
        geometry=[
            Polygon([(0, 0), (1, 0), (1, 1), (0, 1)]),
            Polygon([(1, 0), (2, 0), (2, 1), (1, 1)]),
            Polygon([(2, 1), (3, 1), (3, 2), (2, 2)]),
        ],
        crs="EPSG:3857",
    )


def test_vizinhanca_rook():
    g, d = construir_grafo_vizinhanca(malha(), tipo="rook")
    assert set(g.edges) == {("a", "b")}
    assert d["municipios"] == 3
    assert d["municipios_isolados"] == 1


def test_vizinhanca_queen_inclui_contato_por_vertice():
    g, _ = construir_grafo_vizinhanca(malha(), tipo="queen")
    assert g.has_edge("b", "c")


def test_rejeita_crs_geografico_para_rook():
    m = malha().to_crs("EPSG:4326")
    with pytest.raises(ValueError, match="CRS projetado"):
        construir_grafo_vizinhanca(m, tipo="rook")
