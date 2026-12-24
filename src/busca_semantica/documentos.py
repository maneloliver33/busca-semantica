"""Leitura dos artigos e das perguntas de avaliação."""

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Artigo:
    id: str
    area: str
    titulo: str
    texto: str

    @property
    def conteudo(self) -> str:
        return f"{self.titulo}. {self.texto}"


@dataclass(frozen=True)
class Pergunta:
    tipo: str
    pergunta: str
    esperado: str


@dataclass(frozen=True)
class Resultado:
    id: str
    pontos: float


def _ler(caminho: Path, classe):
    itens = []
    for numero, linha in enumerate(caminho.read_text(encoding="utf-8").splitlines(), 1):
        if not linha.strip():
            continue
        try:
            itens.append(classe(**json.loads(linha)))
        except (json.JSONDecodeError, TypeError) as erro:
            raise ValueError(f"{caminho.name}, linha {numero}: {erro}") from erro
    return itens


def ler_artigos(caminho: Path) -> list[Artigo]:
    artigos = _ler(caminho, Artigo)
    if len({a.id for a in artigos}) != len(artigos):
        raise ValueError(f"{caminho.name}: há artigos com o mesmo id")
    return artigos


def ler_perguntas(caminho: Path) -> list[Pergunta]:
    return _ler(caminho, Pergunta)
