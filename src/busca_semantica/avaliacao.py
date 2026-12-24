"""Mede cada busca com perguntas que têm resposta conhecida."""

from dataclasses import dataclass

from .documentos import Pergunta

PROFUNDIDADE = 10


@dataclass(frozen=True)
class Medida:
    perguntas: int
    acerto_1: float
    acerto_3: float
    mrr: float


def posicao(busca, pergunta: Pergunta) -> int | None:
    ids = [r.id for r in busca.buscar(pergunta.pergunta, PROFUNDIDADE)]
    return ids.index(pergunta.esperado) + 1 if pergunta.esperado in ids else None


def medir(posicoes: list[int | None]) -> Medida:
    if not posicoes:
        raise ValueError("Não há perguntas para medir")
    n = len(posicoes)
    return Medida(
        perguntas=n,
        acerto_1=sum(p == 1 for p in posicoes) / n,
        acerto_3=sum(p is not None and p <= 3 for p in posicoes) / n,
        mrr=sum(1 / p for p in posicoes if p) / n,
    )


def avaliar(buscas: dict, perguntas: list[Pergunta]) -> dict[str, dict[str, Medida]]:
    """Devolve as medidas por tipo de pergunta e, em "todas", o conjunto inteiro."""
    tipos = list(dict.fromkeys(p.tipo for p in perguntas))
    tabela: dict[str, dict[str, Medida]] = {}
    for nome, busca in buscas.items():
        achadas = [(p.tipo, posicao(busca, p)) for p in perguntas]
        tabela[nome] = {"todas": medir([x for _, x in achadas])}
        for tipo in tipos:
            tabela[nome][tipo] = medir([x for t, x in achadas if t == tipo])
    return tabela
