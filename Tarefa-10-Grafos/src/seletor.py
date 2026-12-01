"""Módulo seletor para recomendação, execução e comparação de grafos e buscas.

Fornece:
- ``recomendar_armazenamento``: seleciona a estratégia de armazenamento mais
  adequada com base no tipo de grafo e na densidade.
- ``executar_busca``: executa BFS, DFS ou Dijkstra (com seleção automática
  ``'auto'``) e retorna métricas e justificativa técnica.
- ``comparar_armazenamentos``: compara tempo e pico de memória nas quatro
  estruturas de armazenamento padrão.
"""

from __future__ import annotations

import math
import time
import tracemalloc
from collections.abc import Callable, Hashable, Iterable, Sequence
from typing import Any, Optional

from algoritmos import bfs, dfs, dijkstra, reconstruir_caminho
from armazenamentos import (
    ListaAdjacencia,
    ListaArestas,
    MatrizAdjacencia,
    MatrizIncidencia,
)
from estruturas_base import Aresta, ArmazenamentoBase, Vertice
from tipos_grafos import GrafoBase, Hipergrafo


def _normalizar_tipo_grafo(tipo_grafo: type[GrafoBase] | str) -> str:
    """Normaliza o identificador do tipo de grafo para comparação."""
    if isinstance(tipo_grafo, type):
        return tipo_grafo.__name__.strip().lower()
    if isinstance(tipo_grafo, str):
        texto = tipo_grafo.strip().lower()
        return texto.replace("ô", "o").replace("í", "i")
    raise TypeError(
        "O parâmetro 'tipo_grafo' deve ser uma classe de grafo ou uma string."
    )


def recomendar_armazenamento(
    tipo_grafo: type[GrafoBase] | str,
    num_vertices: int,
    num_arestas: int,
) -> tuple[type[ArmazenamentoBase], str]:
    """Recomenda a classe de armazenamento mais adequada e sua justificativa."""
    if num_vertices < 0 or num_arestas < 0:
        raise ValueError("'num_vertices' e 'num_arestas' devem ser não negativos.")

    tipo_norm = _normalizar_tipo_grafo(tipo_grafo)

    if tipo_norm == "hipergrafo":
        return (
            MatrizIncidencia,
            "MatrizIncidencia recomendada para Hipergrafo: representa relações n-árias "
            "diretamente em colunas da matriz N x M sem decomposição em cliques.",
        )

    if tipo_norm == "automato":
        return (
            ListaAdjacencia,
            f"ListaAdjacencia recomendada para autômatos (V={num_vertices}, "
            f"E={num_arestas}): consumo de espaço O(V + E) e acesso rápido às "
            "transições de saída por estado.",
        )

    if num_vertices > 0 and num_arestas > 0.5 * (num_vertices**2):
        return (
            MatrizAdjacencia,
            f"MatrizAdjacencia recomendada para grafo denso (E={num_arestas} > "
            f"0.5 * V^2 = {0.5 * (num_vertices ** 2):.1f}): checagem de adjacência "
            "em O(1) compensa a alocação O(V^2).",
        )

    return (
        ListaAdjacencia,
        f"ListaAdjacencia recomendada para grafos esparsos, dígrafos e autômatos "
        f"(V={num_vertices}, E={num_arestas}): consumo de espaço O(V + E) e acesso "
        "direto aos vizinhos de cada vértice.",
    )


def _calcular_custo_caminho(grafo: GrafoBase, caminho: list[Hashable]) -> float:
    """Soma os menores pesos das arestas ao longo de um caminho encontrado."""
    if not caminho:
        return math.inf
    if len(caminho) == 1:
        return 0.0

    custo = 0.0
    for idx in range(len(caminho) - 1):
        u = caminho[idx]
        v = caminho[idx + 1]
        pesos_passo: list[float] = []
        for aresta in grafo.obter_arestas_saida(u):
            if not aresta.eh_hiperaresta:
                if aresta.destino is not None and aresta.destino.chave == v:
                    pesos_passo.append(aresta.peso)
            elif any(vt.chave == v for vt in (aresta.vertices or [])):
                pesos_passo.append(aresta.peso)

        if not pesos_passo:
            return math.inf
        custo += min(pesos_passo)

    return custo


def obter_complexidade_busca(
    armazenamento: ArmazenamentoBase, algoritmo: str
) -> str:
    """Retorna a complexidade assintótica teórica da busca para a estratégia injetada."""
    alg = algoritmo.strip().lower()
    if alg in {"bfs", "dfs"}:
        if isinstance(armazenamento, ListaAdjacencia):
            return "O(V + E)"
        if isinstance(armazenamento, ListaArestas):
            return "O(V * E)"
        if isinstance(armazenamento, MatrizAdjacencia):
            return "O(V^2 + E)"
        if isinstance(armazenamento, MatrizIncidencia):
            return "O(V * M)"
        return "O(V + E)"
    if alg == "dijkstra":
        if isinstance(armazenamento, ListaAdjacencia):
            return "O((V + E) log V)"
        if isinstance(armazenamento, ListaArestas):
            return "O((V + E) log V + V * E)"
        if isinstance(armazenamento, MatrizAdjacencia):
            return "O(V^2 + E log V)"
        if isinstance(armazenamento, MatrizIncidencia):
            return "O(V * M + E log V)"
        return "O((V + E) log V)"
    return "N/A"


def obter_resumo_custo_estrutura(
    armazenamento: ArmazenamentoBase, contexto: str
) -> dict[str, str]:
    """Retorna o custo assintótico de espaço e operação para os Casos 3 e 4."""
    if contexto == "automato":
        if isinstance(armazenamento, ListaAdjacencia):
            return {
                "espaco": "O(V + E)",
                "operacao": "O(L * deg(q)) ~ O(L) (L = tamanho da string)",
            }
        if isinstance(armazenamento, ListaArestas):
            return {
                "espaco": "O(V + E)",
                "operacao": "O(L * E) (varre a lista de transições a cada caractere)",
            }
        if isinstance(armazenamento, MatrizAdjacencia):
            return {
                "espaco": "O(V^2 + E)",
                "operacao": "O(L * (V + deg(q))) (varre a linha do estado atual)",
            }
        if isinstance(armazenamento, MatrizIncidencia):
            return {
                "espaco": "O(V * M)",
                "operacao": "O(L * M) (varre todas as colunas de transição por caractere)",
            }
    elif contexto == "hipergrafo":
        if isinstance(armazenamento, MatrizIncidencia):
            return {
                "espaco": "O(V * M)",
                "operacao": "O(V * M) para consulta de vizinhança e incidência direta",
            }
        if isinstance(armazenamento, ListaArestas):
            return {
                "espaco": "O(V + E)",
                "operacao": "O(E * k) para consulta de vizinhança (k = aridade média)",
            }
    return {"espaco": "O(V + E)", "operacao": "O(V + E)"}


def _escolher_algoritmo_automatico(grafo: GrafoBase) -> tuple[str, str]:
    """Inspeciona os pesos das arestas e o armazenamento para decidir entre Dijkstra e BFS."""
    arestas = grafo.obter_todas_arestas()
    pesos_distintos = {aresta.peso for aresta in arestas}

    if len(pesos_distintos) > 1:
        return (
            "dijkstra",
            f"Seleção automática: Dijkstra escolhido porque o grafo possui pesos "
            f"variados ({len(pesos_distintos)} valores distintos), garantindo o menor custo.",
        )

    if len(pesos_distintos) == 1:
        peso_unico = next(iter(pesos_distintos))
        motivo_peso = f"todas as arestas têm peso igual ({peso_unico})"
    else:
        motivo_peso = "o grafo não possui arestas ponderadas"

    complexidade = obter_complexidade_busca(grafo.armazenamento, "bfs")
    nome_arm = type(grafo.armazenamento).__name__

    return (
        "bfs",
        f"Seleção automática: BFS escolhido porque {motivo_peso}, encontrando o "
        f"menor caminho em número de saltos em {complexidade} ({nome_arm}).",
    )


def executar_busca(
    grafo: GrafoBase,
    inicio: Vertice | Hashable,
    objetivo: Vertice | Hashable,
    algoritmo: str = "auto",
) -> dict[str, Any]:
    """Executa uma busca no grafo usando ``'bfs'``, ``'dfs'``, ``'dijkstra'`` ou ``'auto'``."""
    if not isinstance(algoritmo, str):
        raise TypeError("O parâmetro 'algoritmo' deve ser uma string.")

    escolha = algoritmo.strip().lower()
    if escolha not in {"auto", "bfs", "dfs", "dijkstra"}:
        raise ValueError(
            f"Algoritmo inválido: '{algoritmo}'. Use 'auto', 'bfs', 'dfs' ou 'dijkstra'."
        )

    if escolha == "auto":
        algoritmo_usado, justificativa = _escolher_algoritmo_automatico(grafo)
    else:
        algoritmo_usado = escolha
        justificativa = f"Algoritmo '{algoritmo_usado}' selecionado manualmente pelo usuário."

    t_inicio = time.perf_counter()

    if algoritmo_usado == "bfs":
        _, predecessores = bfs(grafo, inicio, objetivo)
        caminho = reconstruir_caminho(predecessores, inicio, objetivo)
        custo_total = _calcular_custo_caminho(grafo, caminho)
    elif algoritmo_usado == "dfs":
        _, caminho_dfs = dfs(grafo, inicio, objetivo)
        caminho = caminho_dfs if caminho_dfs is not None else []
        custo_total = _calcular_custo_caminho(grafo, caminho)
    else:
        custo_total, caminho = dijkstra(grafo, inicio, objetivo)

    t_fim = time.perf_counter()
    tempo_ms = (t_fim - t_inicio) * 1000.0
    complexidade = obter_complexidade_busca(grafo.armazenamento, algoritmo_usado)

    return {
        "algoritmo": algoritmo_usado,
        "justificativa": justificativa,
        "complexidade": complexidade,
        "caminho": caminho,
        "custo_total": custo_total,
        "tempo_ms": tempo_ms,
    }


def _adicionar_vertice_generico(grafo: GrafoBase, item: Any) -> None:
    if isinstance(item, Vertice):
        grafo.adicionar_vertice(
            Vertice(chave=item.chave, dado=item.dado, eh_final=item.eh_final)
        )
    else:
        grafo.adicionar_vertice(item)


def _adicionar_aresta_generica(grafo: GrafoBase, item: Any) -> None:
    if isinstance(item, Aresta):
        if item.eh_hiperaresta:
            vertices_copia = [
                Vertice(v.chave, v.dado, v.eh_final) for v in (item.vertices or [])
            ]
            grafo.adicionar_aresta(
                Aresta(
                    vertices=vertices_copia,
                    peso=item.peso,
                    rotulo=item.rotulo,
                    direcionada=item.direcionada,
                )
            )
            return

        if item.origem is not None and item.destino is not None:
            grafo.adicionar_aresta(
                Aresta(
                    origem=Vertice(
                        item.origem.chave, item.origem.dado, item.origem.eh_final
                    ),
                    destino=Vertice(
                        item.destino.chave, item.destino.dado, item.destino.eh_final
                    ),
                    peso=item.peso,
                    rotulo=item.rotulo,
                    direcionada=item.direcionada,
                )
            )
            return

    if isinstance(item, dict):
        if "vertices" in item and isinstance(grafo, Hipergrafo):
            grafo.adicionar_aresta(
                vertices=item["vertices"],
                peso=item.get("peso", 1.0),
                rotulo=item.get("rotulo"),
                direcionada=item.get("direcionada", False),
            )
            return
        grafo.adicionar_aresta(
            item["origem"],
            item["destino"],
            peso=item.get("peso", 1.0),
            rotulo=item.get("rotulo"),
        )
        return

    if isinstance(item, Sequence) and not isinstance(item, (str, bytes)):
        if isinstance(grafo, Hipergrafo) and (
            len(item) != 2 or isinstance(item, list)
        ):
            grafo.adicionar_aresta(list(item))
            return
        if len(item) == 2:
            grafo.adicionar_aresta(item[0], item[1])
            return
        if len(item) == 3:
            grafo.adicionar_aresta(item[0], item[1], peso=float(item[2]))
            return
        if len(item) == 4:
            grafo.adicionar_aresta(
                item[0], item[1], peso=float(item[2]), rotulo=item[3]
            )
            return

    raise ValueError(f"Formato de aresta não suportado para construção: {item!r}")


def _formatar_tabela_comparacao(resultados: list[dict[str, Any]]) -> str:
    """Formata uma tabela legível com os resultados do benchmark."""
    cabecalho = (
        f"{'Estrutura':<20} | {'Algoritmo':<10} | {'Complexidade':<24} | "
        f"{'Tempo (ms)':>12} | {'Pico Mem (KB)':>14} | {'Custo':>10} | {'Caminho'}"
    )
    separador = "-" * len(cabecalho)
    linhas = [separador, cabecalho, separador]

    for r in resultados:
        if not r["suportado"]:
            linhas.append(
                f"{r['estrutura']:<20} | {'N/A':<10} | {'-':<24} | {'-':>12} | "
                f"{'-':>14} | {'-':>10} | {r['erro']}"
            )
            continue

        custo_str = (
            "inf" if math.isinf(r["custo_total"]) else f"{r['custo_total']:.4g}"
        )
        caminho_str = " -> ".join(str(c) for c in r["caminho"]) if r["caminho"] else "[]"
        linhas.append(
            f"{r['estrutura']:<20} | {r['algoritmo']:<10} | "
            f"{r.get('complexidade', '-'):<24} | "
            f"{r['tempo_ms']:>12.4f} | {r['pico_memoria_kb']:>14.3f} | "
            f"{custo_str:>10} | {caminho_str}"
        )

    linhas.append(separador)
    return "\n".join(linhas)


def comparar_armazenamentos(
    classe_grafo: Callable[[ArmazenamentoBase], GrafoBase],
    vertices: Iterable[Any],
    arestas: Iterable[Any],
    inicio: Vertice | Hashable,
    objetivo: Vertice | Hashable,
    algoritmo: str = "auto",
) -> dict[str, Any]:
    """Instancia o grafo nas 4 estruturas, executa a busca e compara tempo e memória."""
    lista_vertices = list(vertices)
    lista_arestas = list(arestas)
    estruturas: list[type[ArmazenamentoBase]] = [
        ListaArestas,
        ListaAdjacencia,
        MatrizAdjacencia,
        MatrizIncidencia,
    ]

    estava_rastreando = tracemalloc.is_tracing()
    if not estava_rastreando:
        tracemalloc.start()

    resultados: list[dict[str, Any]] = []
    try:
        for arm_cls in estruturas:
            tracemalloc.reset_peak()
            t_inicio = time.perf_counter()
            try:
                grafo = classe_grafo(arm_cls())
                for v in lista_vertices:
                    _adicionar_vertice_generico(grafo, v)
                for a in lista_arestas:
                    _adicionar_aresta_generica(grafo, a)

                busca = executar_busca(grafo, inicio, objetivo, algoritmo=algoritmo)
                t_fim = time.perf_counter()
                _, pico_bytes = tracemalloc.get_traced_memory()

                resultados.append(
                    {
                        "estrutura": arm_cls.__name__,
                        "suportado": True,
                        "algoritmo": busca["algoritmo"],
                        "justificativa": busca["justificativa"],
                        "complexidade": busca["complexidade"],
                        "caminho": busca["caminho"],
                        "custo_total": busca["custo_total"],
                        "tempo_busca_ms": busca["tempo_ms"],
                        "tempo_ms": (t_fim - t_inicio) * 1000.0,
                        "pico_memoria_bytes": pico_bytes,
                        "pico_memoria_kb": pico_bytes / 1024.0,
                    }
                )
            except ValueError as exc:
                resultados.append(
                    {
                        "estrutura": arm_cls.__name__,
                        "suportado": False,
                        "erro": str(exc),
                    }
                )
    finally:
        if not estava_rastreando:
            tracemalloc.stop()

    print(_formatar_tabela_comparacao(resultados))

    validos = [r for r in resultados if r["suportado"]]
    mais_rapida: Optional[str] = None
    menor_memoria: Optional[str] = None

    if validos:
        vencedor_tempo = min(validos, key=lambda r: r["tempo_ms"])
        vencedor_memoria = min(validos, key=lambda r: r["pico_memoria_bytes"])
        mais_rapida = vencedor_tempo["estrutura"]
        menor_memoria = vencedor_memoria["estrutura"]
        print(
            f"Mais rápida: {mais_rapida} ({vencedor_tempo['tempo_ms']:.4f} ms)"
        )
        print(
            f"Menor memória: {menor_memoria} "
            f"({vencedor_memoria['pico_memoria_kb']:.3f} KB)"
        )

    return {
        "resultados": resultados,
        "mais_rapida": mais_rapida,
        "menor_memoria": menor_memoria,
    }