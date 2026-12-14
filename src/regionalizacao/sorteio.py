"""Sorteio de regionalizações contíguas por recombinação (ReCom).

Cada passo une duas regiões vizinhas, sorteia uma árvore geradora do conjunto
e corta um ramo, formando duas novas regiões contíguas. O corte só é aceito se
a distribuição de tamanhos continuar dentro dos limites. A esperança de vida
não entra em nenhum momento.
"""
from __future__ import annotations

import random
from bisect import insort


def limites_por_posicao(populacoes, tolerancia: float) -> list[tuple[float, float]]:
    """Faixa admissível para a k-ésima menor região."""
    return [(p * (1 - tolerancia), p * (1 + tolerancia)) for p in sorted(populacoes)]


def dentro_dos_limites(populacoes_ordenadas, limites) -> bool:
    return all(a <= p <= b for p, (a, b) in zip(populacoes_ordenadas, limites))


class Cadeia:
    def __init__(self, regiao: dict, pares, populacao: dict, tolerancia: float, semente: int):
        self.rng = random.Random(semente)
        self.regiao = dict(regiao)
        self.pop = populacao
        self.pares = sorted((a, b) for a, b in pares if a in self.regiao and b in self.regiao)
        self.membros: dict = {}
        for no in sorted(self.regiao):
            self.membros.setdefault(self.regiao[no], []).append(no)
        self.total = {r: sum(populacao[n] for n in m) for r, m in self.membros.items()}
        self.limites = limites_por_posicao(self.total.values(), tolerancia)
        self.vizinhos = {n: [] for n in self.regiao}
        for a, b in self.pares:
            self.vizinhos[a].append(b)
            self.vizinhos[b].append(a)

    def passo(self) -> bool:
        """Tenta uma recombinação. Retorna True se o mapa mudou."""
        reg = self.regiao
        fronteira = [(a, b) for a, b in self.pares if reg[a] != reg[b]]
        a, b = self.rng.choice(fronteira)
        ra, rb = reg[a], reg[b]
        nos = self.membros[ra] + self.membros[rb]
        uniao = set(nos)
        arestas = [(u, v) for u in nos for v in self.vizinhos[u] if v in uniao and u < v]
        self.rng.shuffle(arestas)

        chefe = {n: n for n in nos}

        def raiz_de(n):
            while chefe[n] != n:
                chefe[n] = chefe[chefe[n]]
                n = chefe[n]
            return n

        arvore = {n: [] for n in nos}
        for u, v in arestas:
            x, y = raiz_de(u), raiz_de(v)
            if x != y:
                chefe[x] = y
                arvore[u].append(v)
                arvore[v].append(u)

        raiz = nos[0]
        pai, ordem = {raiz: None}, [raiz]
        for n in ordem:
            for v in arvore[n]:
                if v != pai[n]:
                    pai[v] = n
                    ordem.append(v)
        soma = {n: self.pop[n] for n in nos}
        for n in reversed(ordem[1:]):
            soma[pai[n]] += soma[n]

        total = soma[raiz]
        outras = sorted(p for r, p in self.total.items() if r not in (ra, rb))
        validos = []
        for n in ordem[1:]:
            novas = outras.copy()
            insort(novas, soma[n])
            insort(novas, total - soma[n])
            if dentro_dos_limites(novas, self.limites):
                validos.append(n)
        if not validos:
            return False

        corte = self.rng.choice(validos)
        lado = {corte}
        for n in ordem:
            if pai[n] in lado:
                lado.add(n)
        novo_a = [n for n in nos if n in lado]
        novo_b = [n for n in nos if n not in lado]
        if {frozenset(novo_a), frozenset(novo_b)} == {frozenset(self.membros[ra]), frozenset(self.membros[rb])}:
            return False
        for r, membros in ((ra, novo_a), (rb, novo_b)):
            self.membros[r] = membros
            self.total[r] = sum(self.pop[n] for n in membros)
            for n in membros:
                reg[n] = r
        return True

    def avancar(self, mudancas: int, maximo: int = 10_000_000) -> int:
        """Avança até ocorrerem ``mudancas`` recombinações; retorna as tentativas."""
        feitas = tentativas = 0
        while feitas < mudancas:
            if tentativas >= maximo:
                raise RuntimeError("Cadeia sem mudanças suficientes dentro do limite de tentativas")
            tentativas += 1
            feitas += self.passo()
        return tentativas
