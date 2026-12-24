"""Busca por palavras com BM25."""

import math
import re
import unicodedata
from collections import Counter

from .documentos import Artigo, Resultado

COMUNS = frozenset(
    "a ao aos as com como da das de do dos e em entre essa esse esta este eu foi ha isso ja mais"
    " mas me meu minha na nas no nos o os ou para pela pelo por qual quando que quem se sem ser"
    " seu sua tem ter um uma".split()
)


def separar(texto: str) -> list[str]:
    """Minúsculas, sem acento e sem palavras comuns. Códigos como E-204 ficam inteiros."""
    sem_acento = unicodedata.normalize("NFKD", texto.lower()).encode("ascii", "ignore").decode()
    return [p for p in re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", sem_acento) if p not in COMUNS]


class BuscaPorPalavras:
    def __init__(self, artigos: list[Artigo], k1: float = 1.5, b: float = 0.75):
        self._k1, self._b = k1, b
        self._areas = {a.id: a.area for a in artigos}
        self._termos = {a.id: Counter(separar(a.conteudo)) for a in artigos}
        self._tamanhos = {i: sum(t.values()) for i, t in self._termos.items()}
        self._media = sum(self._tamanhos.values()) / len(artigos) if artigos else 0.0
        self._presenca = Counter(p for termos in self._termos.values() for p in termos)

    def _peso(self, termo: str) -> float:
        n = self._presenca[termo]
        return math.log(1 + (len(self._termos) - n + 0.5) / (n + 0.5))

    def buscar(self, pergunta: str, quantidade: int = 5, area: str | None = None):
        procurados = set(separar(pergunta))
        resultados = []
        for id_, termos in self._termos.items():
            if area and self._areas[id_] != area:
                continue
            ajuste = self._k1 * (1 - self._b + self._b * self._tamanhos[id_] / self._media)
            pontos = sum(
                self._peso(p) * termos[p] * (self._k1 + 1) / (termos[p] + ajuste)
                for p in procurados
                if termos[p]
            )
            if pontos > 0:
                resultados.append(Resultado(id_, pontos))
        return sorted(resultados, key=lambda r: (-r.pontos, r.id))[:quantidade]
