"""Vizinhança municipal a partir da malha do IBGE (shapefile dentro de um ZIP).

Dois municípios são vizinhos quando compartilham ao menos um segmento de
divisa (os mesmos dois vértices consecutivos). Encostar em um único ponto não
conta. Ligações por mar ou balsa não são inferidas.
"""
from __future__ import annotations

import struct
import zipfile
from collections import defaultdict
from itertools import combinations
from pathlib import Path


def _codigos_dbf(dados: bytes, campo: str) -> list[str]:
    total, cabecalho, registro = struct.unpack("<IHH", dados[4:12])
    inicio, tamanho = 1, None
    for i in range(32, cabecalho - 1, 32):
        nome = dados[i:i + 11].split(b"\0")[0].decode("ascii")
        if nome == campo:
            tamanho = dados[i + 16]
            break
        inicio += dados[i + 16]
    if tamanho is None:
        raise ValueError(f"Campo {campo} ausente no DBF")
    return [dados[cabecalho + k * registro + inicio:][:tamanho].decode("ascii").strip() for k in range(total)]


def _aneis_shp(dados: bytes):
    """Gera, para cada registro, a lista de anéis (listas de vértices)."""
    pos = 100
    while pos < len(dados):
        tamanho = struct.unpack(">I", dados[pos + 4:pos + 8])[0] * 2
        corpo = dados[pos + 8:pos + 8 + tamanho]
        pos += 8 + tamanho
        if struct.unpack("<I", corpo[:4])[0] not in (5, 15, 25):
            raise ValueError("A malha deve conter apenas polígonos")
        n_partes, n_pontos = struct.unpack("<II", corpo[36:44])
        partes = list(struct.unpack(f"<{n_partes}I", corpo[44:44 + 4 * n_partes])) + [n_pontos]
        base = 44 + 4 * n_partes
        pontos = [corpo[base + 16 * i:base + 16 * i + 16] for i in range(n_pontos)]
        yield [pontos[a:b] for a, b in zip(partes, partes[1:])]


def vizinhanca_da_malha(zip_path: str | Path, campo: str = "CD_MUN") -> tuple[list[str], set[tuple[str, str]]]:
    """Retorna os códigos municipais e os pares vizinhos (menor, maior)."""
    with zipfile.ZipFile(zip_path) as z:
        nomes = {Path(n).suffix.lower(): n for n in z.namelist()}
        codigos = _codigos_dbf(z.read(nomes[".dbf"]), campo)
        formas = list(_aneis_shp(z.read(nomes[".shp"])))
    if len(codigos) != len(formas) or len(set(codigos)) != len(codigos):
        raise ValueError("Malha inconsistente: códigos repetidos ou contagem diferente")
    donos = defaultdict(set)
    for codigo, aneis in zip(codigos, formas):
        for anel in aneis:
            for a, b in zip(anel, anel[1:]):
                if a != b:
                    donos[(a, b) if a < b else (b, a)].add(codigo)
    pares = {par for grupo in donos.values() for par in combinations(sorted(grupo), 2)}
    return codigos, pares


def componentes(nos, pares) -> list[set]:
    """Componentes conexos do subgrafo formado pelos nós informados."""
    vizinhos = defaultdict(set)
    for a, b in pares:
        vizinhos[a].add(b)
        vizinhos[b].add(a)
    restantes, saida = set(nos), []
    while restantes:
        pilha = [restantes.pop()]
        grupo = set(pilha)
        while pilha:
            for v in vizinhos[pilha.pop()] & restantes:
                restantes.remove(v)
                grupo.add(v)
                pilha.append(v)
        saida.append(grupo)
    return sorted(saida, key=len, reverse=True)
