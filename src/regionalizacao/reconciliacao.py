"""Confere os óbitos do estado contra a soma dos municípios."""
from __future__ import annotations


def reconciliar_obitos(linhas_uf: list[dict], linhas_municipais: list[dict]) -> list[dict]:
    """Conta, por período e sexo, os óbitos sem município informado.

    O total da UF inclui os óbitos de "município ignorado"; as linhas
    municipais não. A diferença é o que ficou fora da análise municipal.
    """
    soma: dict[tuple, int] = {}
    for linha in linhas_municipais:
        chave = (linha["periodo"], linha["sexo"])
        soma[chave] = soma.get(chave, 0) + int(linha["obitos"])

    saida = []
    for linha in linhas_uf:
        chave = (linha["periodo"], linha["sexo"])
        total = int(linha["obitos"])
        municipios = soma.pop(chave, 0)
        fora = total - municipios
        if fora < 0:
            raise ValueError(f"Municípios somam mais óbitos que o estado em {chave}")
        saida.append({
            "periodo": linha["periodo"], "sexo": linha["sexo"],
            "obitos_estado": total, "obitos_municipios": municipios,
            "obitos_sem_municipio": fora,
            "percentual_sem_municipio": round(100 * fora / total, 3) if total else 0.0,
        })
    if soma:
        raise ValueError(f"Períodos ou sexos sem total estadual: {sorted(soma)}")
    return saida
