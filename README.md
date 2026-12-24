# Busca semântica em português

Busca em uma base de artigos de ajuda que entende a pergunta mesmo quando ela usa outras palavras. Quem escreve "meu colega se machucou" encontra o artigo "Acidente de trabalho".

O projeto compara três formas de buscar:

- **Palavras:** BM25, escrito aqui sem biblioteca. Encontra termos exatos e códigos.
- **Significado:** vetores de um modelo multilíngue, guardados no ChromaDB.
- **Combinada:** junta as duas listas pela posição de cada artigo (Reciprocal Rank Fusion).

## Resultado

Artigos na primeira posição, em 30 perguntas com resposta conhecida:

| Tipo de pergunta | Quantas | Palavras | Significado | Combinada |
|---|---:|---:|---:|---:|
| Direta ("regras para hora extra") | 10 | **100%** | 80% | **100%** |
| Com outras palavras ("fiquei doente e faltei") | 14 | 7% | **43%** | **43%** |
| Com código ("erro E-310") | 6 | **100%** | **100%** | **100%** |
| **Todas** | 30 | 57% | 67% | **73%** |

A busca combinada ficou com o melhor dos dois lados nesta base. As perguntas com outras palavras ainda são o ponto fraco: "levaram a furadeira do canteiro" não chega ao artigo sobre roubo em nenhum dos métodos.

**Limites desta medição.** A base é pequena (36 artigos) e fictícia, e as perguntas foram escritas para este projeto, antes de medir. Os números servem para comparar os métodos aqui, não para prever o desempenho em outra base.

## Como usar

Precisa de Python 3.11 ou mais novo. Na primeira vez, o modelo é baixado do Hugging Face.

```bash
pip install -e ".[modelo]"
busca indexar
busca perguntar "meu colega se machucou"
busca perguntar "E-204" --metodo palavras --area equipamentos
busca avaliar --erros
```

Para usar seus próprios textos, troque `dados/artigos.jsonl` e rode `busca indexar` de novo.

## Decisões

- **O índice guarda o nome do modelo.** Vetores de modelos diferentes não podem ser comparados, então a busca recusa um índice criado com outro modelo.
- **Indexar refaz tudo.** Assim um artigo apagado não continua aparecendo.
- **A combinação usa posições, não notas.** As notas das duas buscas têm escalas diferentes. A constante do método é a usual (60), sem ajuste para esta base.

## Testes

```bash
pip install -e ".[dev]"
pytest
```

Os testes usam um modelo de mentira e não baixam nada. A integração contínua roda em Python 3.11 e 3.13.

## Origem

Projeto pessoal que nasceu do que estudei nos laboratórios de Inteligência Artificial II, na UFCI/MG (antigo CEFET-MG). O código e a base foram escritos do zero.
