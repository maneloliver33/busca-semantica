"""Busca por significado: vetores de um modelo multilíngue guardados no ChromaDB."""

from collections.abc import Callable, Sequence
from pathlib import Path

import chromadb
from chromadb.errors import NotFoundError

from .documentos import Artigo, Resultado

MODELO = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
COLECAO = "artigos"

Vetorizador = Callable[[Sequence[str]], list[list[float]]]


class IndiceInvalido(RuntimeError):
    """O índice não existe ou foi criado com outro modelo."""


def carregar_modelo(nome: str = MODELO) -> Vetorizador:
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as erro:
        raise RuntimeError('Instale o modelo com: pip install -e ".[modelo]"') from erro
    modelo = SentenceTransformer(nome)
    return lambda textos: modelo.encode(list(textos), normalize_embeddings=True).tolist()


class BuscaPorSignificado:
    def __init__(self, cliente, vetorizar: Vetorizador, modelo: str = MODELO):
        self._cliente, self._vetorizar, self._modelo = cliente, vetorizar, modelo

    @classmethod
    def em_disco(cls, pasta: Path, vetorizar: Vetorizador, modelo: str = MODELO):
        return cls(chromadb.PersistentClient(str(pasta)), vetorizar, modelo)

    def indexar(self, artigos: list[Artigo]) -> int:
        """Refaz o índice do zero, para artigos removidos não continuarem na busca."""
        vetores = self._vetorizar([a.conteudo for a in artigos])
        try:
            self._cliente.delete_collection(COLECAO)
        except NotFoundError:
            pass
        colecao = self._cliente.create_collection(
            COLECAO,
            configuration={"hnsw": {"space": "cosine"}},
            metadata={"modelo": self._modelo},
            embedding_function=None,
        )
        colecao.add(
            ids=[a.id for a in artigos],
            embeddings=vetores,
            metadatas=[{"area": a.area} for a in artigos],
        )
        return colecao.count()

    def _colecao(self):
        try:
            colecao = self._cliente.get_collection(COLECAO, embedding_function=None)
        except NotFoundError as erro:
            raise IndiceInvalido("Índice não encontrado. Rode primeiro: busca indexar") from erro
        usado = (colecao.metadata or {}).get("modelo")
        if usado != self._modelo:
            raise IndiceInvalido(f"O índice usa o modelo {usado}. Rode de novo: busca indexar")
        return colecao

    def buscar(self, pergunta: str, quantidade: int = 5, area: str | None = None):
        resposta = self._colecao().query(
            query_embeddings=self._vetorizar([pergunta]),
            n_results=quantidade,
            where={"area": area} if area else None,
            include=["distances"],
        )
        pares = zip(resposta["ids"][0], resposta["distances"][0], strict=True)
        return [Resultado(id_, 1 - distancia) for id_, distancia in pares]
