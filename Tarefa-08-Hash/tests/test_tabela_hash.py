import csv
import sys
import tempfile
import unittest
from pathlib import Path

# Adiciona a pasta src/ ao sys.path para permitir execução de qualquer diretório
RAIZ_TAREFA = Path(__file__).resolve().parent.parent
PASTA_SRC = RAIZ_TAREFA / "src"
if str(PASTA_SRC) not in sys.path:
    sys.path.insert(0, str(PASTA_SRC))

from funcoes_hash import (
    chave_para_inteiro,
    hash_divisao,
    hash_multiplicacao,
    hash_meio_quadrado,
    hash_dobra,
    hash_universal,
)
from tabela_hash import TabelaHash
from main import deduplicar_csv


class TestFuncoesHash(unittest.TestCase):
    def test_chave_para_inteiro_tipos(self):
        self.assertEqual(chave_para_inteiro(12345), 12345)
        self.assertEqual(chave_para_inteiro(-987), 987)
        self.assertEqual(chave_para_inteiro("  123045678  "), 123045678)
        self.assertIsInstance(chave_para_inteiro("aluno@ufrj.br"), int)
        self.assertGreaterEqual(chave_para_inteiro("aluno@ufrj.br"), 0)

    def test_intervalo_e_determinismo_funcoes(self):
        m = 37
        chaves = [0, 1, 42, "123045678", "999888777", "Matematica_UFRJ"]
        funcoes = [
            hash_divisao,
            hash_multiplicacao,
            hash_meio_quadrado,
            hash_dobra,
            hash_universal,
        ]
        for fn in funcoes:
            for k in chaves:
                idx1 = fn(k, m)
                idx2 = fn(k, m)
                self.assertEqual(idx1, idx2, f"Não determinística para {fn.__name__}")
                self.assertGreaterEqual(idx1, 0)
                self.assertLess(idx1, m)

    def test_diagnostico_limitacoes_codigo_inicial(self):
        """
        Documenta comportamentos relevantes para o Code Review / Post-Mortem:
        1) hash_meio_quadrado com chaves grandes mantém dispersão válida, mas fatia 3 dígitos
           mesmo calculando o deslocamento central para 2 dígitos.
        2) hash_multiplicacao com float pode sofrer perda de precisão para inteiros > 2^53.
        """
        m = 101
        chave_longa = "texto_muito_longo_para_rolling_hash_polinomial_ufrj_2026"
        k_int = chave_para_inteiro(chave_longa)
        self.assertGreater(k_int, 2**53)
        idx = hash_multiplicacao(chave_longa, m)
        self.assertTrue(0 <= idx < m)


class TestTabelaHashEncadeamento(unittest.TestCase):
    def test_insercao_busca_e_inexistente(self):
        th = TabelaHash(capacidade=11, metodo_colisao="encadeamento")
        self.assertTrue(th.inserir("123001", ["123001", "Ana"]))
        self.assertTrue(th.inserir("123002", ["123002", "Bruno"]))

        self.assertEqual(th.num_elementos, 2)
        self.assertEqual(th.buscar("123001"), ["123001", "Ana"])
        self.assertEqual(th.buscar("123002"), ["123002", "Bruno"])
        self.assertIsNone(th.buscar("999999"))

    def test_deduplicacao_por_chave(self):
        th = TabelaHash(capacidade=11, metodo_colisao="encadeamento", deduplicar_por="chave")
        self.assertTrue(th.inserir("123001", ["123001", "Ana", "2024.1"]))
        # Mesma chave deve ser ignorada
        self.assertFalse(th.inserir("123001", ["123001", "Ana", "2024.2"]))

        self.assertEqual(th.num_elementos, 1)
        self.assertEqual(th.duplicatas_ignoradas, 1)
        self.assertEqual(th.colisoes, 0)
        self.assertEqual(th.buscar("123001"), ["123001", "Ana", "2024.1"])

    def test_deduplicacao_por_registro_completo(self):
        th = TabelaHash(capacidade=11, metodo_colisao="encadeamento", deduplicar_por="registro")
        self.assertTrue(th.inserir("123001", ["123001", "Calculo 1"]))
        # Registro idêntico -> ignorado
        self.assertFalse(th.inserir("123001", ["123001", "Calculo 1"]))
        # Mesma chave, dado diferente -> inserido via resolução de colisão
        self.assertTrue(th.inserir("123001", ["123001", "Algebra 1"]))

        self.assertEqual(th.num_elementos, 2)
        self.assertEqual(th.duplicatas_ignoradas, 1)
        self.assertEqual(th.colisoes, 1)

    def test_resolucao_colisao_encadeamento(self):
        # Capacidade 3 força colisões entre chaves distintas
        th = TabelaHash(capacidade=3, funcao_hash=hash_divisao, metodo_colisao="encadeamento")
        self.assertTrue(th.inserir(3, "reg_3"))   # 3 % 3 = 0
        self.assertTrue(th.inserir(6, "reg_6"))   # 6 % 3 = 0 (colisão)
        self.assertTrue(th.inserir(9, "reg_9"))   # 9 % 3 = 0 (colisão)
        self.assertFalse(th.inserir(6, "reg_6"))  # duplicata

        self.assertEqual(th.num_elementos, 3)
        self.assertEqual(th.colisoes, 2)
        self.assertEqual(th.duplicatas_ignoradas, 1)
        self.assertEqual(th.buscar(3), "reg_3")
        self.assertEqual(th.buscar(6), "reg_6")
        self.assertEqual(th.buscar(9), "reg_9")

    def test_remocao_encadeamento(self):
        th = TabelaHash(capacidade=3, funcao_hash=hash_divisao, metodo_colisao="encadeamento")
        th.inserir(3, "reg_3")
        th.inserir(6, "reg_6")

        self.assertTrue(th.remover(3))
        self.assertIsNone(th.buscar(3))
        self.assertEqual(th.buscar(6), "reg_6")
        self.assertEqual(th.num_elementos, 1)

        # Remover o último elemento do bucket deve limpar a posição para None
        self.assertTrue(th.remover(6))
        self.assertIsNone(th.tabela[0])
        self.assertFalse(th.remover(6))


class TestTabelaHashEnderecamentoAberto(unittest.TestCase):
    def test_sondagem_linear_e_deduplicacao_no_cluster(self):
        th = TabelaHash(capacidade=5, funcao_hash=hash_divisao, metodo_colisao="aberto")
        self.assertTrue(th.inserir(5, "A"))   # idx 0
        self.assertTrue(th.inserir(10, "B"))  # idx 0 -> sondagem para idx 1
        self.assertTrue(th.inserir(15, "C"))  # idx 0 -> sondagem para idx 2

        # Duplicata de chave que está deslocada no cluster (idx 2)
        self.assertFalse(th.inserir(15, "C_dup"))

        self.assertEqual(th.num_elementos, 3)
        self.assertEqual(th.colisoes, 2)
        self.assertEqual(th.duplicatas_ignoradas, 1)
        self.assertEqual(th.buscar(15), "C")

    def test_remocao_com_sentinela_preserva_busca_posterior(self):
        th = TabelaHash(capacidade=5, funcao_hash=hash_divisao, metodo_colisao="aberto")
        th.inserir(5, "A")   # idx 0
        th.inserir(10, "B")  # idx 1
        th.inserir(15, "C")  # idx 2

        # Remove o elemento do meio do cluster (idx 1)
        self.assertTrue(th.remover(10))
        self.assertIsNone(th.buscar(10))
        # A busca por 15 (idx 2) não pode parar na posição removida
        self.assertEqual(th.buscar(15), "C")

        # Nova inserção colidindo em 0 deve reaproveitar o slot removido (idx 1)
        self.assertTrue(th.inserir(20, "D"))
        self.assertEqual(th.tabela[1], [20, "D"])
        self.assertEqual(th.buscar(15), "C")
        self.assertEqual(th.buscar(20), "D")

    def test_overflow_tabela_cheia(self):
        th = TabelaHash(capacidade=2, metodo_colisao="aberto")
        th.inserir(1, "A")
        th.inserir(2, "B")
        with self.assertRaises(OverflowError):
            th.inserir(3, "C")


class TestIntegracaoCSV(unittest.TestCase):
    def test_pipeline_deduplicacao_csv(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            entrada = tmp_path / "bruto.csv"
            saida = tmp_path / "limpo.csv"

            linhas = [
                ["DRE", "Nome", "Curso"],
                ["123001", "Ana", "Matematica Aplicada"],
                ["123002", "Bruno", "Computacao"],
                ["123001", "Ana", "Matematica Aplicada"],
                ["123003", "Carla", "Estatistica"],
                ["123002", "Bruno", "Computacao"],
            ]
            with open(entrada, mode="w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerows(linhas)

            th, cabecalho, brutos = deduplicar_csv(
                arquivo_entrada=entrada,
                arquivo_saida=saida,
                coluna_chave="DRE",
                funcao_hash=hash_universal,
                capacidade=17,
                metodo_colisao="encadeamento",
                salvar_saida=True,
            )

            self.assertEqual(len(brutos), 5)
            self.assertEqual(th.num_elementos, 3)
            self.assertEqual(th.duplicatas_ignoradas, 2)

            with open(saida, mode="r", encoding="utf-8") as f:
                linhas_saida = list(csv.reader(f))

            self.assertEqual(linhas_saida[0], ["DRE", "Nome", "Curso"])
            self.assertEqual(len(linhas_saida), 4)  # cabeçalho + 3 únicos


if __name__ == "__main__":
    unittest.main(verbosity=2)
