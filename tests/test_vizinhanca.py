import struct
import zipfile

from regionalizacao.vizinhanca import componentes, vizinhanca_da_malha


def _malha(tmp_path, quadrados):
    """ZIP mínimo com um DBF (CD_MUN) e um SHP de quadrados unitários."""
    registros = b""
    for x, y in quadrados.values():
        anel = [(x, y), (x, y + 1), (x + 1, y + 1), (x + 1, y), (x, y)]
        corpo = struct.pack("<I4dII I", 5, x, y, x + 1, y + 1, 1, 5, 0)
        corpo += b"".join(struct.pack("<2d", *p) for p in anel)
        registros += struct.pack(">II", 1, len(corpo) // 2) + corpo
    campo = b"CD_MUN".ljust(11, b"\0") + b"C" + b"\0" * 4 + bytes([7]) + b"\0" * 15
    dbf = bytes(4) + struct.pack("<IHH", len(quadrados), 65, 8) + bytes(20) + campo + b"\r"
    dbf += b"".join(b" " + c.encode() for c in quadrados)
    caminho = tmp_path / "malha.zip"
    with zipfile.ZipFile(caminho, "w") as z:
        z.writestr("m.dbf", dbf)
        z.writestr("m.shp", bytes(100) + registros)
    return caminho


def test_vizinho_exige_divisa_compartilhada_nao_so_um_ponto(tmp_path):
    quadrados = {"3500001": (0, 0), "3500002": (1, 0), "3500003": (2, 1), "3500004": (9, 9)}
    codigos, pares = vizinhanca_da_malha(_malha(tmp_path, quadrados))
    assert pares == {("3500001", "3500002")}
    assert [len(g) for g in componentes(codigos, pares)] == [2, 1, 1]
