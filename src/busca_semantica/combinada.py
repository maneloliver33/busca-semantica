"""Combina as duas buscas pela posição de cada artigo nas listas (Reciprocal Rank Fusion)."""

from .documentos import Resultado

CONSTANTE = 60  # valor usual do método, sem ajuste para esta base
CANDIDATOS = 20


class BuscaCombinada:
    def __init__(self, *buscas):
        self._buscas = buscas

    def buscar(self, pergunta: str, quantidade: int = 5, area: str | None = None):
        pontos: dict[str, float] = {}
        for busca in self._buscas:
            lista = busca.buscar(pergunta, max(quantidade, CANDIDATOS), area)
            for posicao, resultado in enumerate(lista, 1):
                pontos[resultado.id] = pontos.get(resultado.id, 0) + 1 / (CONSTANTE + posicao)
        ordenados = sorted(pontos.items(), key=lambda item: (-item[1], item[0]))
        return [Resultado(id_, valor) for id_, valor in ordenados[:quantidade]]
