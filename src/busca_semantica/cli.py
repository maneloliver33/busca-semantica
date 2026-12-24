"""Linha de comando: indexar, perguntar e avaliar."""

import argparse
import sys
from pathlib import Path

from .avaliacao import avaliar, posicao
from .combinada import BuscaCombinada
from .documentos import ler_artigos, ler_perguntas
from .palavras import BuscaPorPalavras
from .significado import BuscaPorSignificado, IndiceInvalido, carregar_modelo

METODOS = ("combinada", "significado", "palavras")


def _numero(valor: float) -> str:
    return f"{valor:.2f}".replace(".", ",")


def _positivo(texto: str) -> int:
    valor = int(texto)
    if valor < 1:
        raise argparse.ArgumentTypeError("use um número a partir de 1")
    return valor


def _argumentos(argv):
    parser = argparse.ArgumentParser(prog="busca", description=__doc__)
    parser.add_argument("--dados", type=Path, default=Path("dados"))
    parser.add_argument("--indice", type=Path, default=Path(".indice"))
    comandos = parser.add_subparsers(dest="comando", required=True)
    comandos.add_parser("indexar", help="cria o índice de significado")
    perguntar = comandos.add_parser("perguntar", help="busca os artigos mais próximos")
    perguntar.add_argument("pergunta")
    perguntar.add_argument("--metodo", choices=METODOS, default="combinada")
    perguntar.add_argument("--area")
    perguntar.add_argument("--quantidade", type=_positivo, default=3)
    medir = comandos.add_parser("avaliar", help="compara os três métodos")
    medir.add_argument("--erros", action="store_true", help="lista o que não ficou em primeiro")
    return parser.parse_args(argv)


def _montar(args, artigos, metodos):
    buscas = {"palavras": BuscaPorPalavras(artigos)}
    if set(metodos) - {"palavras"}:
        buscas["significado"] = BuscaPorSignificado.em_disco(args.indice, carregar_modelo())
        buscas["combinada"] = BuscaCombinada(buscas["palavras"], buscas["significado"])
    return buscas


def _executar(args) -> None:
    artigos = ler_artigos(args.dados / "artigos.jsonl")
    if args.comando == "indexar":
        total = BuscaPorSignificado.em_disco(args.indice, carregar_modelo()).indexar(artigos)
        print(f"{total} artigos indexados em {args.indice}")
    elif args.comando == "perguntar":
        areas = sorted({a.area for a in artigos})
        if args.area and args.area not in areas:
            raise ValueError(f"Área desconhecida. Use uma destas: {', '.join(areas)}")
        busca = _montar(args, artigos, [args.metodo])[args.metodo]
        por_id = {a.id: a for a in artigos}
        resultados = busca.buscar(args.pergunta, args.quantidade, args.area)
        if not resultados:
            print("Nenhum artigo encontrado.")
        for numero, resultado in enumerate(resultados, 1):
            artigo = por_id[resultado.id]
            print(f"{numero}. {artigo.titulo} ({artigo.area})\n   {artigo.texto}")
    else:
        perguntas = ler_perguntas(args.dados / "perguntas.jsonl")
        buscas = _montar(args, artigos, METODOS)
        print("| Método | Perguntas | Quantas | Acerto em 1º | Entre os 3 primeiros | MRR |")
        print("|---|---|---:|---:|---:|---:|")
        for nome, medidas in avaliar(buscas, perguntas).items():
            for tipo, m in medidas.items():
                print(
                    f"| {nome} | {tipo} | {m.perguntas} | {m.acerto_1:.0%} | {m.acerto_3:.0%}"
                    f" | {_numero(m.mrr)} |"
                )
        if args.erros:
            for nome, busca in buscas.items():
                print(f"\n{nome}:")
                for p in perguntas:
                    onde = posicao(busca, p)
                    if onde != 1:
                        print(f"  {p.pergunta} -> {f'{onde}º' if onde else 'não achou'}")


def main(argv=None) -> int:
    for saida in (sys.stdout, sys.stderr):
        if hasattr(saida, "reconfigure"):
            saida.reconfigure(encoding="utf-8")
    try:
        _executar(_argumentos(argv))
    except (IndiceInvalido, RuntimeError, ValueError, FileNotFoundError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
