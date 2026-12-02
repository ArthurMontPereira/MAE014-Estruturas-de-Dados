"""Testes da Tabela Hash (unittest).

Como rodar (de qualquer pasta):
    python -m unittest discover -s tests -v      # a partir da raiz da tarefa
    python tests/test_tabela_hash.py
"""
import csv
import random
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
    MODULO,
    chave_para_inteiro,
    criar_hash_universal,
    hash_divisao,
    hash_dobra,
    hash_extracao,
    hash_meio_quadrado,
    hash_multiplicacao,
    hash_raiz,
    hash_universal,
)
from tabela_hash import TabelaHash, proximo_primo
from main import deduplicar_csv, ler_csv

FUNCOES = {
    "divisao": hash_divisao,
    "multiplicacao": hash_multiplicacao,
    "meio_quadrado": hash_meio_quadrado,
    "dobra": hash_dobra,
    "extracao": hash_extracao,
    "raiz": hash_raiz,
    "universal": hash_universal,
}
METODOS = ("encadeamento", "aberto")
DOMINIOS = ("numerica_9", "sequencial", "email", "nome_longo")


def gerar_chaves(dominio, n, semente=2026):
    """Chaves reproduzíveis de vários domínios (mesma semente => mesmas chaves)."""
    rng = random.Random(semente)
    letras = "abcdefghijklmnopqrstuvwxyz"
    if dominio == "numerica_9":      # ex.: DRE de 9 dígitos
        return [str(rng.randrange(10**8, 10**9)) for _ in range(n)]
    if dominio == "sequencial":      # ex.: matrículas em sequência
        return [str(120000000 + i) for i in range(n)]
    if dominio == "email":
        return ["".join(rng.choice(letras) for _ in range(rng.randint(6, 14))) + "@ufrj.br"
                for _ in range(n)]
    if dominio == "nome_longo":
        return ["".join(rng.choice(letras + " ") for _ in range(rng.randint(30, 70)))
                for _ in range(n)]
    raise ValueError(dominio)


class TestFuncoesHash(unittest.TestCase):
    def test_chave_para_inteiro_tipos(self):
        self.assertEqual(chave_para_inteiro(12345), 12345)
        self.assertEqual(chave_para_inteiro(-987), 987)
        self.assertEqual(chave_para_inteiro("  123045678  "), 123045678)
        self.assertIsInstance(chave_para_inteiro("aluno@ufrj.br"), int)
        self.assertGreaterEqual(chave_para_inteiro("aluno@ufrj.br"), 0)

    def test_chave_para_inteiro_casos_de_borda(self):
        # '²' passa em str.isdigit() mas int('²') levanta ValueError: não pode quebrar
        self.assertIsInstance(chave_para_inteiro("²"), int)
        # strings muito longas continuam limitadas (nada de inteiros gigantes)
        self.assertLess(chave_para_inteiro("x" * 5000), MODULO)
        self.assertLess(chave_para_inteiro(10**30), MODULO)

    def test_intervalo_e_determinismo_funcoes(self):
        chaves = [0, 1, 42, -7, "123045678", "999888777", "Matematica_UFRJ", "²", "x" * 500, 10**30]
        for m in (2, 37, 101, 1009, 10007):
            for nome, fn in FUNCOES.items():
                for k in chaves:
                    with self.subTest(funcao=nome, m=m, chave=str(k)[:20]):
                        idx1, idx2 = fn(k, m), fn(k, m)
                        self.assertEqual(idx1, idx2, "função não determinística")
                        self.assertGreaterEqual(idx1, 0)
                        self.assertLess(idx1, m)

    def test_funcoes_dispersam_bem(self):
        """Nenhuma função pode degenerar (poucos índices distintos) em nenhum domínio de chave.
        Com 5000 chaves em m=10007 o ideal é ~3900 índices distintos; exigimos pelo menos 3000."""
        m = 10007
        for dominio in DOMINIOS:
            chaves = gerar_chaves(dominio, 5000)
            for nome, fn in FUNCOES.items():
                with self.subTest(dominio=dominio, funcao=nome):
                    distintos = len({fn(k, m) for k in chaves})
                    self.assertGreaterEqual(distintos, 3000)

    def test_pos_mortem_multiplicacao_em_float_degenera(self):
        """Código inicial: (k * A) % 1 em float perde a parte fracionária quando k*A passa de 2^53,
        e o hash de chaves de texto virava (quase) sempre 0. A versão atual usa inteiros de 64 bits."""
        def multiplicacao_float_inicial(chave, m, a=0.6180339887498949):
            return int(m * ((chave_para_inteiro(chave) * a) % 1))

        m = 10007
        chaves = gerar_chaves("email", 2000)
        zeros = [multiplicacao_float_inicial(k, m) for k in chaves].count(0)
        self.assertGreaterEqual(zeros, 0.9 * len(chaves))                       # defeito documentado
        self.assertGreaterEqual(len({hash_multiplicacao(k, m) for k in chaves}), 1500)   # corrigido

    def test_pos_mortem_meio_quadrado_e_dobra_cobrem_a_tabela_toda(self):
        """Código inicial: meio-quadrado só gerava 0..999 e a dobra (blocos de 3 dígitos) só ~0..3000,
        mesmo com m grande. Agora o nº de dígitos acompanha m."""
        m = 10007
        chaves = gerar_chaves("numerica_9", 5000)
        self.assertGreater(max(hash_meio_quadrado(k, m) for k in chaves), 5000)
        self.assertGreater(max(hash_dobra(k, m) for k in chaves), 5000)

    def test_extracao_e_raiz_valores_conhecidos(self):
        # Extração: por padrão usa os r últimos dígitos (r = nº de dígitos de m-1)
        self.assertEqual(hash_extracao("123045678", 10007), 45678 % 10007)
        # ... ou as posições escolhidas (aqui, os dois primeiros dígitos: "12")
        self.assertEqual(hash_extracao("123045678", 101, posicoes=(0, 1)), 12)
        # Raiz: os dígitos de "123" lidos na base 11 => 1*121 + 2*11 + 3 = 146
        self.assertEqual(hash_raiz("123", 1000, base=11), 146)

    def test_universal_fabrica_e_semente(self):
        m = 101
        chaves = gerar_chaves("numerica_9", 200)
        f1 = criar_hash_universal(semente=1)
        f1_igual = criar_hash_universal(semente=1)
        f2 = criar_hash_universal(semente=2)
        self.assertEqual([f1(k, m) for k in chaves], [f1_igual(k, m) for k in chaves])
        self.assertNotEqual([f1(k, m) for k in chaves], [f2(k, m) for k in chaves])
        self.assertTrue(all(0 <= f1(k, m) < m for k in chaves))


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
        self.assertEqual(th.conflitos, 0)

    def test_conflito_mesma_chave_com_dado_diferente(self):
        th = TabelaHash(capacidade=11, metodo_colisao="encadeamento", deduplicar_por="chave")
        th.inserir("A", ["A", 1])
        th.inserir("A", ["A", 1])      # duplicata idêntica
        th.inserir("A", ["A", 2])      # mesma chave, dado diferente: descartada e contada como conflito
        self.assertEqual((th.num_elementos, th.duplicatas_ignoradas, th.conflitos), (1, 2, 1))

    def test_resolucao_colisao_encadeamento(self):
        # Capacidade 3 força colisões; limite_carga=None mantém a capacidade fixa durante o teste
        th = TabelaHash(capacidade=3, funcao_hash=hash_divisao,
                        metodo_colisao="encadeamento", limite_carga=None)
        self.assertTrue(th.inserir(3, "reg_3"))   # 3 % 3 = 0
        self.assertTrue(th.inserir(6, "reg_6"))   # 6 % 3 = 0 (colisão)
        self.assertTrue(th.inserir(9, "reg_9"))   # 9 % 3 = 0 (colisão)
        self.assertFalse(th.inserir(6, "reg_6"))  # duplicata dentro da cadeia

        self.assertEqual(th.capacidade, 3)
        self.assertEqual(th.num_elementos, 3)
        self.assertEqual(th.colisoes, 2)
        self.assertEqual(th.duplicatas_ignoradas, 1)
        self.assertEqual(th.distribuicao(), (1, 3))   # 1 posição ocupada, cadeia de 3 registros
        self.assertEqual(th.buscar(3), "reg_3")
        self.assertEqual(th.buscar(6), "reg_6")
        self.assertEqual(th.buscar(9), "reg_9")

    def test_remocao_encadeamento(self):
        th = TabelaHash(capacidade=3, funcao_hash=hash_divisao,
                        metodo_colisao="encadeamento", limite_carga=None)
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

    def test_remocao_no_meio_e_no_fim_da_cadeia(self):
        th = TabelaHash(capacidade=3, funcao_hash=hash_divisao,
                        metodo_colisao="encadeamento", limite_carga=None)
        for k in (3, 6, 9, 12):                  # todas caem no índice 0
            th.inserir(k, f"reg_{k}")

        self.assertTrue(th.remover(6))           # meio da cadeia
        self.assertTrue(th.remover(12))          # fim da cadeia
        self.assertEqual(th.num_elementos, 2)
        self.assertEqual(th.buscar(3), "reg_3")
        self.assertEqual(th.buscar(9), "reg_9")
        self.assertIsNone(th.buscar(6))
        self.assertIsNone(th.buscar(12))
        self.assertEqual(th.distribuicao(), (1, 2))


class TestTabelaHashEnderecamentoAberto(unittest.TestCase):
    def test_sondagem_linear_e_deduplicacao_no_cluster(self):
        th = TabelaHash(capacidade=5, funcao_hash=hash_divisao,
                        metodo_colisao="aberto", limite_carga=None)
        self.assertTrue(th.inserir(5, "A"))   # idx 0
        self.assertTrue(th.inserir(10, "B"))  # idx 0 -> sondagem para idx 1
        self.assertTrue(th.inserir(15, "C"))  # idx 0 -> sondagem para idx 2

        # Duplicata de chave que está deslocada no cluster (idx 2)
        self.assertFalse(th.inserir(15, "C_dup"))

        self.assertEqual(th.num_elementos, 3)
        self.assertEqual(th.colisoes, 2)
        self.assertEqual(th.duplicatas_ignoradas, 1)
        self.assertEqual(th.buscar(15), "C")
        self.assertEqual(th.distribuicao(), (3, 3))   # 3 posições ocupadas, cluster de 3

    def test_remocao_com_sentinela_preserva_busca_posterior(self):
        th = TabelaHash(capacidade=5, funcao_hash=hash_divisao,
                        metodo_colisao="aberto", limite_carga=None)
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
        self.assertEqual((th.tabela[1].chave, th.tabela[1].dado), (20, "D"))
        self.assertEqual(th.buscar(15), "C")
        self.assertEqual(th.buscar(20), "D")

    def test_duplicata_alem_de_posicao_removida(self):
        # Hash constante: todas as chaves disputam o mesmo cluster
        th = TabelaHash(capacidade=7, funcao_hash=lambda k, m: 0,
                        metodo_colisao="aberto", limite_carga=None)
        for k in "ABCDE":
            th.inserir(k, k.lower())
        th.remover("B")                              # deixa uma posição removida no meio do cluster

        self.assertFalse(th.inserir("D", "x"))       # D está depois dela: continua sendo duplicata
        self.assertTrue(th.inserir("F", "f"))        # F reaproveita a posição de B
        self.assertEqual(th.tabela[1].chave, "F")
        self.assertEqual(th.num_elementos, 5)

    def test_overflow_so_sem_redimensionamento(self):
        th = TabelaHash(capacidade=2, metodo_colisao="aberto", limite_carga=None)
        th.inserir(1, "A")
        th.inserir(2, "B")
        with self.assertRaises(OverflowError):
            th.inserir(3, "C")

        # Com o padrão (redimensionamento automático) a tabela cresce em vez de estourar
        th = TabelaHash(capacidade=2, metodo_colisao="aberto")
        for k in range(1, 20):
            th.inserir(k, str(k))
        self.assertEqual(th.num_elementos, 19)


class TestRedimensionamentoEValidacoes(unittest.TestCase):
    def test_cresce_e_mantem_todos_os_registros(self):
        for metodo in METODOS:
            with self.subTest(metodo=metodo):
                th = TabelaHash(capacidade=5, metodo_colisao=metodo, limite_carga=0.7)
                for k in range(100):
                    self.assertTrue(th.inserir(str(k), [str(k), k]))
                    self.assertLessEqual(th.fator_carga(), 0.7)
                self.assertGreater(th.redimensionamentos, 0)
                self.assertEqual(th.num_elementos, 100)
                self.assertEqual(proximo_primo(th.capacidade), th.capacidade)   # segue prima
                for k in range(100):
                    self.assertEqual(th.buscar(str(k)), [str(k), k])

    def test_sem_limite_a_capacidade_fica_fixa(self):
        th = TabelaHash(capacidade=7, metodo_colisao="encadeamento", limite_carga=None)
        for k in range(100):
            th.inserir(str(k), k)
        self.assertEqual(th.capacidade, 7)
        self.assertEqual(th.redimensionamentos, 0)
        self.assertGreater(th.fator_carga(), 1)

    def test_duplicata_nao_dispara_redimensionamento(self):
        th = TabelaHash(capacidade=10, metodo_colisao="encadeamento", limite_carga=0.5)
        for k in range(5):                      # carga 0.5: no limite, ainda não passou
            th.inserir(str(k), k)
        for k in range(5):
            self.assertFalse(th.inserir(str(k), k))
        self.assertEqual(th.redimensionamentos, 0)
        self.assertEqual(th.capacidade, 10)

    def test_parametros_invalidos(self):
        with self.assertRaises(ValueError):
            TabelaHash(metodo_colisao="inexistente")
        with self.assertRaises(ValueError):
            TabelaHash(deduplicar_por="inexistente")
        with self.assertRaises(ValueError):
            TabelaHash(capacidade=0)
        with self.assertRaises(ValueError):
            TabelaHash(limite_carga=0)
        with self.assertRaises(ValueError):
            TabelaHash(metodo_colisao="aberto", limite_carga=1.0)

    def test_funcao_hash_fora_do_intervalo(self):
        th = TabelaHash(capacidade=5, funcao_hash=lambda k, m: m)   # índice m é inválido
        with self.assertRaises(ValueError):
            th.inserir("a", 1)

    def test_proximo_primo(self):
        self.assertEqual([proximo_primo(n) for n in (0, 1, 2, 4, 34, 202)],
                         [2, 2, 2, 5, 37, 211])


class TestComparacaoComDict(unittest.TestCase):
    def test_operacoes_aleatorias_equivalem_a_um_dict(self):
        """Mistura aleatória (semente fixa) de inserir/buscar/remover, comparada a um dict."""
        rng = random.Random(2026)
        universo = [str(rng.randrange(10**8, 10**9)) for _ in range(150)]
        for metodo in METODOS:
            for nome, fn in FUNCOES.items():
                with self.subTest(metodo=metodo, funcao=nome):
                    th = TabelaHash(capacidade=7, funcao_hash=fn,
                                    metodo_colisao=metodo, limite_carga=0.7)
                    ref = {}
                    for _ in range(1500):
                        k = rng.choice(universo)
                        op = rng.choice(("inserir", "inserir", "buscar", "remover"))
                        if op == "inserir":
                            self.assertEqual(th.inserir(k, [k]), k not in ref)
                            ref.setdefault(k, [k])
                        elif op == "buscar":
                            self.assertEqual(th.buscar(k), ref.get(k))
                        else:
                            self.assertEqual(th.remover(k), k in ref)
                            ref.pop(k, None)
                        self.assertEqual(th.num_elementos, len(ref))
                    self.assertCountEqual(th.obter_todos_registros(), list(ref.values()))


class TestIntegracaoCSV(unittest.TestCase):
    LINHAS = [
        ["DRE", "Nome", "Curso"],
        ["123001", "Ana", "Matematica Aplicada"],
        ["123002", "Bruno", "Computacao"],
        ["123001", "Ana", "Matematica Aplicada"],   # duplicata
        ["123003", "Carla", "Estatistica"],
        ["123002", "Bruno", "Computacao"],          # duplicata
    ]

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)

    def _csv(self, nome, conteudo, encoding="utf-8"):
        caminho = self.tmp / nome
        with open(caminho, mode="w", newline="", encoding=encoding) as f:
            f.write(conteudo)
        return caminho

    def _csv_padrao(self):
        caminho = self.tmp / "bruto.csv"
        with open(caminho, mode="w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows(self.LINHAS)
        return caminho

    def _ler(self, caminho):
        with open(caminho, mode="r", encoding="utf-8", newline="") as f:
            return list(csv.reader(f))

    def test_pipeline_deduplicacao_csv(self):
        entrada = self._csv_padrao()
        saida = self.tmp / "limpo.csv"

        th = deduplicar_csv(
            arquivo_entrada=entrada,
            arquivo_saida=saida,
            coluna_chave="DRE",
            funcao_hash=hash_universal,
            capacidade=17,
            metodo_colisao="encadeamento",
        )
        _, _, brutos = ler_csv(entrada, "DRE")

        self.assertEqual(len(brutos), 5)
        self.assertEqual(th.num_elementos, 3)
        self.assertEqual(th.duplicatas_ignoradas, 2)

        linhas_saida = self._ler(saida)
        self.assertEqual(linhas_saida[0], ["DRE", "Nome", "Curso"])
        self.assertEqual(len(linhas_saida), 4)  # cabeçalho + 3 únicos
        esperadas = [self.LINHAS[1], self.LINHAS[2], self.LINHAS[4]]
        self.assertCountEqual(linhas_saida[1:], esperadas)

    def test_todas_as_funcoes_e_metodos_geram_o_mesmo_conjunto(self):
        entrada = self._csv_padrao()
        esperadas = [self.LINHAS[1], self.LINHAS[2], self.LINHAS[4]]
        for metodo in METODOS:
            for nome, fn in FUNCOES.items():
                with self.subTest(metodo=metodo, funcao=nome):
                    th = deduplicar_csv(entrada, None, "DRE", funcao_hash=fn,
                                        capacidade=5, metodo_colisao=metodo)
                    self.assertCountEqual(th.obter_todos_registros(), esperadas)

    def test_separador_ponto_e_virgula(self):
        entrada = self._csv("pv.csv", "DRE;Nome\n1;Ana\n1;Ana\n2;Bia\n")
        th = deduplicar_csv(entrada, None, "DRE", delimitador=";")
        self.assertEqual(th.num_elementos, 2)

    def test_bom_do_excel_e_espacos_na_chave(self):
        entrada = self._csv("bom.csv", "DRE,Nome\n123,Ana\n123 ,Ana\n 123,Ana\n", encoding="utf-8-sig")
        th = deduplicar_csv(entrada, None, "DRE")
        self.assertEqual(th.num_elementos, 1)

    def test_encoding_latin1(self):
        entrada = self._csv("lat.csv", "DRE,Nome\n1,João\n1,João\n2,Conceição\n", encoding="latin-1")
        th = deduplicar_csv(entrada, None, "DRE", encoding="latin-1")
        self.assertEqual(th.num_elementos, 2)

    def test_erros_claros(self):
        entrada = self._csv("pv2.csv", "DRE;Nome\n1;Ana\n")        # separador padrão (',') não bate
        with self.assertRaisesRegex(ValueError, "não encontrada"):
            deduplicar_csv(entrada, None, "DRE")
        with self.assertRaisesRegex(ValueError, "vazio"):
            deduplicar_csv(self._csv("vazio.csv", ""), None, "DRE")
        with self.assertRaisesRegex(ValueError, "Linha 3"):
            deduplicar_csv(self._csv("curta.csv", "A,DRE\n1,2\n3\n"), None, "DRE")

    def test_preservar_ordem(self):
        entrada = self._csv("ord.csv", "DRE,Nome\n3,C\n1,A\n3,C\n2,B\n1,A\n4,D\n")
        saida = self.tmp / "ord_out.csv"
        deduplicar_csv(entrada, saida, "DRE", preservar_ordem=True)
        self.assertEqual([linha[0] for linha in self._ler(saida)[1:]], ["3", "1", "2", "4"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
