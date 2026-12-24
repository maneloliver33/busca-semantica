from pathlib import Path

import chromadb
import pytest

from busca_semantica.avaliacao import avaliar, medir
from busca_semantica.cli import main
from busca_semantica.combinada import BuscaCombinada
from busca_semantica.documentos import Artigo, Pergunta, Resultado, ler_artigos, ler_perguntas
from busca_semantica.palavras import BuscaPorPalavras, separar
from busca_semantica.significado import BuscaPorSignificado, IndiceInvalido

DADOS = Path(__file__).parents[1] / "dados"
ARTIGOS = [
    Artigo("a", "pessoas", "Atestado médico", "Entregue o atestado ao RH."),
    Artigo("b", "equipamentos", "Falha E-204", "Pressão baixa no compressor."),
    Artigo("c", "equipamentos", "Falha E-310", "Temperatura alta no compressor."),
]
TEMAS = (("atestado", "doente"), ("e-204", "pressao"), ("e-310", "temperatura"))


def vetorizar(textos):
    """Modelo de mentira: uma dimensão por tema, para o teste não baixar nada."""
    return [[0.01 + sum(p in separar(t) for p in tema) for tema in TEMAS] for t in textos]


@pytest.fixture
def significado(tmp_path):
    busca = BuscaPorSignificado(chromadb.PersistentClient(str(tmp_path)), vetorizar, "teste")
    busca.indexar(ARTIGOS)
    return busca


def ids(resultados):
    return [r.id for r in resultados]


def test_separar_tira_acento_e_preserva_codigo():
    assert separar("A Pressão do E-204!") == ["pressao", "e-204"]


def test_palavras_acha_codigo_e_ignora_o_que_nao_aparece():
    busca = BuscaPorPalavras(ARTIGOS)
    assert ids(busca.buscar("código E-204")) == ["b"]
    assert busca.buscar("doente") == []


def test_palavras_da_mais_peso_ao_termo_raro():
    assert ids(BuscaPorPalavras(ARTIGOS).buscar("compressor E-310"))[0] == "c"


def test_filtro_por_area(significado):
    for busca in (BuscaPorPalavras(ARTIGOS), significado):
        assert "a" not in ids(busca.buscar("atestado compressor", area="equipamentos"))


def test_significado_acha_sem_palavra_em_comum(significado):
    primeiro = significado.buscar("doente")[0]
    assert primeiro.id == "a"
    assert primeiro.pontos == pytest.approx(1, abs=0.01)


def test_reindexar_remove_artigo_antigo(significado):
    assert significado.indexar(ARTIGOS[1:]) == 2
    assert "a" not in ids(significado.buscar("doente"))


def test_sem_indice(tmp_path):
    busca = BuscaPorSignificado(chromadb.PersistentClient(str(tmp_path)), vetorizar, "teste")
    with pytest.raises(IndiceInvalido, match="indexar"):
        busca.buscar("doente")


def test_recusa_indice_de_outro_modelo(tmp_path):
    cliente = chromadb.PersistentClient(str(tmp_path))
    BuscaPorSignificado(cliente, vetorizar, "antigo").indexar(ARTIGOS)
    with pytest.raises(IndiceInvalido, match="antigo"):
        BuscaPorSignificado(cliente, vetorizar, "novo").buscar("doente")


class Fixa:
    def __init__(self, *ordem):
        self.ordem = ordem

    def buscar(self, pergunta, quantidade=5, area=None):
        return [Resultado(i, 0) for i in self.ordem[:quantidade]]


def test_combinada_favorece_quem_aparece_nas_duas_listas():
    resultado = BuscaCombinada(Fixa("x", "z"), Fixa("y", "z")).buscar("")
    assert ids(resultado) == ["z", "x", "y"]
    assert resultado[0].pontos == pytest.approx(2 / 62)


def test_medidas():
    medida = medir([1, 2, None, 4])
    assert (medida.acerto_1, medida.acerto_3) == (0.25, 0.5)
    assert medida.mrr == pytest.approx((1 + 1 / 2 + 1 / 4) / 4)
    with pytest.raises(ValueError):
        medir([])


def test_avaliar_separa_por_tipo():
    perguntas = [Pergunta("um", "", "x"), Pergunta("dois", "", "z")]
    medidas = avaliar({"fixa": Fixa("x", "z")}, perguntas)["fixa"]
    assert medidas["um"].acerto_1 == 1
    assert medidas["dois"].acerto_1 == 0
    assert medidas["todas"].perguntas == 2


def test_dados_do_repositorio_sao_coerentes():
    existentes = {a.id for a in ler_artigos(DADOS / "artigos.jsonl")}
    assert {p.esperado for p in ler_perguntas(DADOS / "perguntas.jsonl")} <= existentes


def test_leitura_aponta_a_linha_com_erro(tmp_path):
    arquivo = tmp_path / "artigos.jsonl"
    arquivo.write_text('{"id": "a"}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="linha 1"):
        ler_artigos(arquivo)


def test_linha_de_comando(capsys):
    base = ["--dados", str(DADOS), "perguntar", "--metodo", "palavras"]
    assert main([*base, "E-204", "--quantidade", "1"]) == 0
    assert "Código de falha E-204" in capsys.readouterr().out
    assert main([*base, "E-204", "--area", "cozinha"]) == 1
    assert "Área desconhecida" in capsys.readouterr().err
