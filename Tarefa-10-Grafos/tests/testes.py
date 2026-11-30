"""Bateria completa de testes unitários, integração, escala e casos de uso.

Cobre todos os módulos do projeto:
- ``estruturas_base.py``
- ``armazenamentos.py``
- ``tipos_grafos.py``
- ``algoritmos.py``
- ``seletor.py``
- ``main.py``

Execute com:
    python -m unittest testes.py -v
"""

from __future__ import annotations

import contextlib
import io
import math
import subprocess
import sys
import time
import unittest
from pathlib import Path

from algoritmos import bfs, dfs, dijkstra, reconstruir_caminho
from armazenamentos import (
    ListaAdjacencia,
    ListaArestas,
    MatrizAdjacencia,
    MatrizIncidencia,
)
from estruturas_base import Aresta, ArmazenamentoBase, Vertice
from main import construir_automato_ponto_flutuante, validar_notacao_cientifica
from seletor import comparar_armazenamentos, executar_busca, recomendar_armazenamento
from tipos_grafos import Digrafo, Grafo, GrafoBase, Hipergrafo, Multigrafo

TODOS_ARMAZENAMENTOS = (
    ListaArestas,
    ListaAdjacencia,
    MatrizAdjacencia,
    MatrizIncidencia,
)


class TestEstruturasBase(unittest.TestCase):
    """Testes unitários de Vertice, Aresta e ArmazenamentoBase."""

    def test_vertice_hash_e_igualdade_por_chave(self) -> None:
        v1 = Vertice("q0", dado={"payload": [1, 2, 3]}, eh_final=False)
        v1_dup = Vertice("q0", dado="outro", eh_final=True)
        v2 = Vertice("q1", eh_final=True)

        self.assertEqual(v1, v1_dup)
        self.assertEqual(hash(v1), hash(v1_dup))
        self.assertNotEqual(v1, v2)
        self.assertEqual({v1, v2}, {v1_dup, v2})
        self.assertFalse(v1.eh_final)
        self.assertTrue(v2.eh_final)

    def test_vertice_rejeita_chave_nao_hashable(self) -> None:
        with self.assertRaises(TypeError):
            Vertice(["nao", "hashable"])  # type: ignore[arg-type]

    def test_aresta_binaria_e_hiperaresta_sincronizadas(self) -> None:
        v1, v2, v3 = Vertice("A"), Vertice("B"), Vertice("C")

        binaria = Aresta(v1, v2, peso=3, rotulo="r", direcionada=True)
        self.assertEqual(binaria.vertices, [v1, v2])
        self.assertIsInstance(binaria.peso, float)
        self.assertEqual(binaria.peso, 3.0)
        self.assertFalse(binaria.eh_hiperaresta)

        binaria_por_lista = Aresta(vertices=[v1, v2])
        self.assertEqual(binaria_por_lista.origem, v1)
        self.assertEqual(binaria_por_lista.destino, v2)
        self.assertFalse(binaria_por_lista.eh_hiperaresta)

        hiper = Aresta(vertices=[v1, v2, v3], rotulo="H")
        self.assertIsNone(hiper.origem)
        self.assertIsNone(hiper.destino)
        self.assertEqual(hiper.vertices, [v1, v2, v3])
        self.assertEqual(hiper.peso, 1.0)
        self.assertFalse(hiper.direcionada)
        self.assertTrue(hiper.eh_hiperaresta)

    def test_aresta_validacoes(self) -> None:
        v1, v2, v3 = Vertice("A"), Vertice("B"), Vertice("C")
        with self.assertRaises(ValueError):
            Aresta()
        with self.assertRaises(ValueError):
            Aresta(v1)
        with self.assertRaises(ValueError):
            Aresta(vertices=[])
        with self.assertRaises(ValueError):
            Aresta(v1, v2, vertices=[v1, v3])
        with self.assertRaises(TypeError):
            Aresta(vertices="AB")  # type: ignore[arg-type]

    def test_armazenamento_base_abstrato(self) -> None:
        esperados = {
            "adicionar_vertice",
            "adicionar_aresta",
            "remover_vertice",
            "remover_aresta",
            "obter_vizinhos",
            "obter_arestas_saida",
            "obter_todas_arestas",
        }
        self.assertEqual(ArmazenamentoBase.__abstractmethods__, esperados)
        with self.assertRaises(TypeError):
            ArmazenamentoBase()  # type: ignore[abstract]


class TestArmazenamentos(unittest.TestCase):
    """Testes equivalentes para todas as 4 estruturas e particularidades das matrizes."""

    def test_orientacao_saida_nao_direcionada_e_remocao_simetrica(self) -> None:
        for cls in TODOS_ARMAZENAMENTOS:
            with self.subTest(armazenamento=cls.__name__):
                arm = cls()
                a, b = Vertice("A"), Vertice("B")
                arm.adicionar_vertice(a)
                arm.adicionar_vertice(b)
                aresta = Aresta(a, b, peso=4.5, rotulo="ab", direcionada=False)
                arm.adicionar_aresta(aresta)

                saida_b = arm.obter_arestas_saida(b)
                self.assertEqual(len(saida_b), 1)
                self.assertEqual(saida_b[0].origem, b)
                self.assertEqual(saida_b[0].destino, a)
                self.assertEqual(saida_b[0].peso, 4.5)
                self.assertEqual(saida_b[0].rotulo, "ab")

                # Deve remover a aresta original usando a versão orientada de saída
                arm.remover_aresta(saida_b[0])
                self.assertEqual(arm.obter_todas_arestas(), [])
                self.assertEqual(arm.obter_vizinhos(a), [])
                self.assertEqual(arm.obter_vizinhos(b), [])

    def test_multigrafo_paralelas_lacos_e_contagem_exata(self) -> None:
        for cls in TODOS_ARMAZENAMENTOS:
            with self.subTest(armazenamento=cls.__name__):
                arm = cls()
                u, v = Vertice("U"), Vertice("V")
                arm.adicionar_vertice(u)
                arm.adicionar_vertice(v)

                e1 = Aresta(u, v, peso=1.0, rotulo="r", direcionada=False)
                e2 = Aresta(u, v, peso=1.0, rotulo="r", direcionada=False)
                laco = Aresta(u, u, peso=2.0, rotulo="l", direcionada=False)
                arm.adicionar_aresta(e1)
                arm.adicionar_aresta(e2)
                arm.adicionar_aresta(laco)

                self.assertEqual(len(arm.obter_todas_arestas()), 3)
                self.assertEqual(set(arm.obter_vizinhos(u)), {u, v})
                self.assertEqual(arm.obter_vizinhos(v), [u])

                # Remover uma paralela preserva a gêmea e o laço
                arm.remover_aresta(e1)
                self.assertEqual(len(arm.obter_todas_arestas()), 2)
                self.assertEqual(len(arm.obter_arestas_saida(v)), 1)

    def test_remocao_vertice_remove_arestas_incidentes_e_redimensiona(self) -> None:
        for cls in TODOS_ARMAZENAMENTOS:
            with self.subTest(armazenamento=cls.__name__):
                arm = cls()
                v0, v1, v2 = Vertice("V0"), Vertice("V1"), Vertice("V2")
                for v in (v0, v1, v2):
                    arm.adicionar_vertice(v)
                arm.adicionar_aresta(Aresta(v0, v1, direcionada=True))
                arm.adicionar_aresta(Aresta(v1, v2, direcionada=True))
                arm.adicionar_aresta(Aresta(v0, v2, direcionada=True))

                arm.remover_vertice(v1)
                self.assertEqual(arm.obter_vizinhos(v0), [v2])
                self.assertEqual(len(arm.obter_todas_arestas()), 1)

                with self.assertRaises(KeyError):
                    arm.obter_vizinhos(v1)
                with self.assertRaises(KeyError):
                    arm.remover_vertice(v1)

    def test_matriz_adjacencia_celulas_lista_e_remocao_indexada(self) -> None:
        ma = MatrizAdjacencia()
        u, v, w = Vertice("U"), Vertice("V"), Vertice("W")
        for vt in (u, v, w):
            ma.adicionar_vertice(vt)

        e1 = Aresta(u, v, rotulo="1", direcionada=True)
        e2 = Aresta(u, v, rotulo="2", direcionada=True)
        laco = Aresta(u, u, rotulo="L", direcionada=True)
        hiper = Aresta(vertices=[u, v, w], rotulo="H")
        ma.adicionar_aresta(e1)
        ma.adicionar_aresta(e2)
        ma.adicionar_aresta(laco)
        ma.adicionar_aresta(hiper)

        self.assertEqual(len(ma.matriz), 3)
        self.assertEqual(len(ma.matriz[0][1]), 3)  # e1, e2 e hiper
        self.assertEqual(len(ma.matriz[0][0]), 1)  # laco

        ma.remover_aresta(e1)
        self.assertEqual(len(ma.matriz[0][1]), 2)

        ma.remover_aresta(hiper)
        self.assertEqual(len(ma.matriz[0][1]), 1)
        self.assertEqual(ma._num_hiperarestas, 0)

        ma.remover_vertice(v)
        self.assertEqual(len(ma.matriz), 2)
        self.assertEqual(len(ma.obter_todas_arestas()), 1)

    def test_matriz_incidencia_convencoes_exatas(self) -> None:
        mi = MatrizIncidencia()
        x, y, z = Vertice("X"), Vertice("Y"), Vertice("Z")
        for vt in (x, y, z):
            mi.adicionar_vertice(vt)

        e_dir = Aresta(x, y, direcionada=True)
        e_ndir = Aresta(y, z, direcionada=False)
        e_laco = Aresta(x, x, direcionada=True)
        e_hiper = Aresta(vertices=[x, y, z], rotulo="H")

        mi.adicionar_aresta(e_dir)
        mi.adicionar_aresta(e_ndir)
        mi.adicionar_aresta(e_laco)
        mi.adicionar_aresta(e_hiper)

        self.assertEqual(
            mi.matriz,
            [
                [-1, 0, 2, 1],
                [1, 1, 0, 1],
                [0, 1, 0, 1],
            ],
        )
        self.assertEqual(mi.obter_vizinhos(x), [y, x, z])
        self.assertEqual(mi.obter_vizinhos(y), [z, x])

        mi.remover_aresta(e_ndir)
        self.assertEqual(len(mi.matriz[0]), 3)
        mi.remover_vertice(y)
        self.assertEqual(mi.matriz, [[2], [0]])


class TestTiposGrafos(unittest.TestCase):
    """Testes de contratos semânticos e sincronização de índices em tipos_grafos."""

    def test_grafo_simples_regras_e_reinsercao(self) -> None:
        for cls in TODOS_ARMAZENAMENTOS:
            with self.subTest(armazenamento=cls.__name__):
                g = Grafo(cls())
                aresta = g.adicionar_aresta("A", "B", peso=2.0)

                with self.assertRaises(ValueError):
                    g.adicionar_aresta("A", "A")
                with self.assertRaises(ValueError):
                    g.adicionar_aresta("A", "B")
                with self.assertRaises(ValueError):
                    g.adicionar_aresta("B", "A")
                with self.assertRaises(ValueError):
                    g.adicionar_aresta(Aresta(Vertice("A"), Vertice("C"), direcionada=True))

                # Remoção deve atualizar o índice interno permitindo reinserção
                g.remover_aresta(aresta)
                g.adicionar_aresta("B", "A")
                self.assertEqual(g.obter_vizinhos("A"), [Vertice("B")])

                g.remover_vertice("A")
                g.adicionar_aresta("A", "B")
                self.assertEqual(len(g.obter_todas_arestas()), 1)

    def test_digrafo_regras_e_reinsercao(self) -> None:
        for cls in TODOS_ARMAZENAMENTOS:
            with self.subTest(armazenamento=cls.__name__):
                d = Digrafo(cls())
                a1 = d.adicionar_aresta("A", "B", peso=1.0, rotulo="x")
                d.adicionar_aresta("B", "A", peso=1.0, rotulo="x")  # oposta permitida
                d.adicionar_aresta("A", "B", peso=2.0, rotulo="y")  # peso/rótulo distinto

                with self.assertRaises(ValueError):
                    d.adicionar_aresta("A", "B", peso=1.0, rotulo="x")

                d.remover_aresta(a1)
                d.adicionar_aresta("A", "B", peso=1.0, rotulo="x")
                self.assertEqual(len(d.obter_todas_arestas()), 3)

    def test_multigrafo_direcionado_e_nao_direcionado(self) -> None:
        mg = Multigrafo(ListaAdjacencia(), direcionado=True)
        mg.adicionar_aresta("q0", "q1", rotulo="0")
        mg.adicionar_aresta("q0", "q1", rotulo="1")
        mg.adicionar_aresta("q0", "q0", rotulo="eps")
        self.assertEqual(len(mg.obter_arestas_saida("q0")), 3)
        self.assertEqual(mg.obter_arestas_saida("q1"), [])

    def test_hipergrafo_validacao_armazenamento(self) -> None:
        for invalido in (ListaAdjacencia, MatrizAdjacencia):
            with self.assertRaises(ValueError):
                Hipergrafo(invalido())

        for valido in (ListaArestas, MatrizIncidencia):
            h = Hipergrafo(valido())
            h.adicionar_aresta(["E1"], rotulo="Unario")
            h.adicionar_aresta(["E1", "E2", "E3", "E4"], rotulo="Quaternario")
            self.assertEqual(len(h.obter_todas_arestas()), 2)
            self.assertEqual(set(h.obter_vizinhos("E1")), {Vertice("E2"), Vertice("E3"), Vertice("E4")})


class TestAlgoritmos(unittest.TestCase):
    """Testes de pureza, corretude e casos extremos para BFS, DFS e Dijkstra."""

    def test_equivalencia_entre_armazenamentos_e_pureza(self) -> None:
        for cls in TODOS_ARMAZENAMENTOS:
            with self.subTest(armazenamento=cls.__name__):
                g = Grafo(cls())
                arestas = [
                    ("A", "B", 1.0),
                    ("A", "C", 5.0),
                    ("B", "D", 2.0),
                    ("C", "D", 1.0),
                    ("D", "E", 3.0),
                ]
                for u, v, p in arestas:
                    g.adicionar_aresta(u, v, peso=p)
                g.adicionar_vertice("ISOLADO")

                qtd_v_antes = len(g.obter_todos_vertices())
                qtd_e_antes = len(g.obter_todas_arestas())

                ordem_bfs, pred = bfs(g, "A")
                self.assertEqual(ordem_bfs, ["A", "B", "C", "D", "E"])
                self.assertEqual(reconstruir_caminho(pred, "A", "E"), ["A", "B", "D", "E"])
                self.assertEqual(reconstruir_caminho(pred, "A", "ISOLADO"), [])

                ordem_dfs, cam_dfs = dfs(g, "A", "E")
                self.assertEqual(ordem_dfs[0], "A")
                self.assertIsNotNone(cam_dfs)
                assert cam_dfs is not None
                self.assertEqual((cam_dfs[0], cam_dfs[-1]), ("A", "E"))

                dist, cam_dijk = dijkstra(g, "A", "E")
                self.assertEqual(dist, 6.0)
                self.assertEqual(cam_dijk, ["A", "B", "D", "E"])
                self.assertEqual(dijkstra(g, "A", "ISOLADO"), (math.inf, []))
                self.assertEqual(dijkstra(g, "A", "A"), (0.0, ["A"]))

                # Pureza: grafo intacto
                self.assertEqual(len(g.obter_todos_vertices()), qtd_v_antes)
                self.assertEqual(len(g.obter_todas_arestas()), qtd_e_antes)

    def test_dfs_iterativa_sem_estouro_recursao(self) -> None:
        cadeia = Digrafo(ListaAdjacencia())
        for i in range(2500):
            cadeia.adicionar_aresta(i, i + 1)

        ordem, caminho = dfs(cadeia, 0, 2500)
        self.assertEqual(len(ordem), 2501)
        self.assertEqual(caminho, list(range(2501)))

    def test_dijkstra_chaves_mistas_peso_zero_e_negativo(self) -> None:
        d = Digrafo(ListaAdjacencia())
        d.adicionar_aresta(1, "B", peso=0.0)
        d.adicionar_aresta(1, "C", peso=0.0)
        d.adicionar_aresta("B", 99, peso=2.5)
        d.adicionar_aresta("C", 99, peso=5.0)

        dist, cam = dijkstra(d, 1, 99)
        self.assertEqual(dist, 2.5)
        self.assertEqual(cam, [1, "B", 99])

        d.adicionar_aresta(99, "NEG", peso=-0.5)
        with self.assertRaises(ValueError):
            dijkstra(d, 1, "NEG")

    def test_reconstruir_caminho_protege_contra_ciclo_em_predecessores(self) -> None:
        pred_ciclico = {"A": "B", "B": "A"}
        self.assertEqual(reconstruir_caminho(pred_ciclico, "X", "A"), [])


class TestSeletorEBenchmark(unittest.TestCase):
    """Testes de recomendação, execução automática, comparação e escalabilidade."""

    def test_recomendar_armazenamento(self) -> None:
        self.assertIs(recomendar_armazenamento(Hipergrafo, 5, 2)[0], MatrizIncidencia)
        self.assertIs(recomendar_armazenamento("automato", 9, 103)[0], ListaAdjacencia)
        self.assertIs(recomendar_armazenamento(Grafo, 10, 51)[0], MatrizAdjacencia)
        self.assertIs(recomendar_armazenamento(Digrafo, 100, 200)[0], ListaAdjacencia)

    def test_executar_busca_auto_e_manual(self) -> None:
        g_uniforme = Grafo(ListaAdjacencia())
        g_uniforme.adicionar_aresta("A", "B")
        g_uniforme.adicionar_aresta("B", "C")
        r1 = executar_busca(g_uniforme, "A", "C", algoritmo="auto")
        self.assertEqual(r1["algoritmo"], "bfs")
        self.assertEqual(r1["custo_total"], 2.0)

        g_variado = Digrafo(ListaAdjacencia())
        g_variado.adicionar_aresta("A", "B", peso=1.0)
        g_variado.adicionar_aresta("B", "C", peso=2.0)
        g_variado.adicionar_aresta("A", "C", peso=10.0)
        r2 = executar_busca(g_variado, "A", "C", algoritmo="auto")
        self.assertEqual(r2["algoritmo"], "dijkstra")
        self.assertEqual(r2["custo_total"], 3.0)
        self.assertEqual(r2["caminho"], ["A", "B", "C"])

    def test_comparar_armazenamentos_sem_ruido_no_stdout(self) -> None:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            comp = comparar_armazenamentos(
                Grafo,
                ["A", "B", "C"],
                [("A", "B", 1.0), ("B", "C", 2.0)],
                "A",
                "C",
            )
        self.assertEqual(len(comp["resultados"]), 4)
        self.assertIsNotNone(comp["mais_rapida"])
        self.assertIsNotNone(comp["menor_memoria"])
        self.assertIn("Mais rápida:", buf.getvalue())

    def test_escalabilidade_insercao_e_remocao_nao_naive(self) -> None:
        # 400 vértices em grafo esparso: garante que inserção em Grafo(ListaArestas)
        # e remoção em MatrizAdjacencia não degradam para O(E^2) / O(N^2) por operação.
        t0 = time.perf_counter()
        g_lista = Grafo(ListaArestas())
        for i in range(400):
            g_lista.adicionar_aresta(i, i + 1)
        tempo_lista = time.perf_counter() - t0
        self.assertLess(tempo_lista, 1.0)

        ma = MatrizAdjacencia()
        for i in range(150):
            ma.adicionar_vertice(Vertice(i))
        arestas = [Aresta(Vertice(i), Vertice(i + 1), direcionada=True) for i in range(149)]
        for a in arestas:
            ma.adicionar_aresta(a)

        t1 = time.perf_counter()
        for a in arestas:
            ma.remover_aresta(a)
        tempo_rem = time.perf_counter() - t1
        self.assertEqual(ma.obter_todas_arestas(), [])
        self.assertLess(tempo_rem, 0.5)


class TestCasosDeUsoMain(unittest.TestCase):
    """Testes exaustivos do autômato de ponto flutuante e fluxo CLI do main.py."""

    def test_automato_ponto_flutuante_bateria_completa(self) -> None:
        casos = [
            ("1e5", True),
            ("0e0", True),
            ("+1e0", True),
            ("-2.5E+10", True),
            (".5e-3", True),
            ("+.5e3", True),
            ("-.0E-0", True),
            ("3.e2", True),
            ("123.456E789", True),
            ("", False),
            ("+", False),
            ("-", False),
            (".", False),
            ("+.", False),
            ("123", False),
            ("-123", False),
            ("1.23", False),
            (".5", False),
            ("1e", False),
            ("1E+", False),
            ("1e-", False),
            (".e5", False),
            ("e5", False),
            ("+-1e2", False),
            ("1e2.5", False),
            ("1..2e3", False),
            ("1e2e3", False),
            ("1a2", False),
        ]
        for cls in TODOS_ARMAZENAMENTOS:
            with self.subTest(armazenamento=cls.__name__):
                automato = construir_automato_ponto_flutuante(cls())
                self.assertEqual(len(automato.obter_todas_arestas()), 103)
                for texto, esperado in casos:
                    self.assertEqual(
                        validar_notacao_cientifica(automato, texto),
                        esperado,
                        msg=f"Falha para {texto!r} em {cls.__name__}",
                    )

    def test_main_cli_ponta_a_ponta(self) -> None:
        script = str(Path(__file__).resolve().with_name("main.py"))
        inputs = "\n".join(
            [
                "1", "", "", "0", "0",
                "1", "", "", "2", "5",
                "2", "", "", "1", "0",
                "2", "", "", "0", "1",
                "3", "0", "1", "2", "-3.14e+2", "0",
                "3", "2", "1", "0",
                "4", "0",
                "4", "1",
                "0",
            ]
        ) + "\n"

        proc = subprocess.run(
            [sys.executable, script],
            input=inputs,
            text=True,
            capture_output=True,
            timeout=15,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertNotIn("[FALHA]", proc.stdout)
        self.assertIn("Mapa da Rede de Relacionamento", proc.stdout)
        self.assertIn("Mapa Viário de Botafogo", proc.stdout)
        self.assertIn("1180 metros", proc.stdout)
        self.assertIn("1730 metros", proc.stdout)
        self.assertIn("ACEITA (válido)", proc.stdout)
        self.assertIn("Despacho", proc.stdout)
        self.assertIn("AlocacaoFrota", proc.stdout)
        self.assertIn("Encerrando. Até mais!", proc.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
