"""Algoritmos clássicos de busca e menor caminho sobre ``GrafoBase``.

Todas as funções deste módulo são puras (não modificam o grafo recebido) e
operam exclusivamente por meio dos métodos públicos de ``GrafoBase``
(``obter_vizinhos`` e ``obter_arestas_saida``).
"""

from __future__ import annotations

import heapq
import itertools
import math
from collections import deque
from collections.abc import Hashable
from typing import Optional

from estruturas_base import Aresta, Vertice
from tipos_grafos import GrafoBase


def _extrair_chave(vertice: Vertice | Hashable) -> Hashable:
    """Normaliza uma instância de ``Vertice`` ou chave direta para sua chave."""
    return vertice.chave if isinstance(vertice, Vertice) else vertice


def _destinos_da_aresta(aresta: Aresta, chave_origem: Hashable) -> list[Hashable]:
    """Extrai as chaves de destino alcançáveis por ``aresta`` a partir de ``chave_origem``."""
    if not aresta.eh_hiperaresta:
        return [aresta.destino.chave] if aresta.destino is not None else []
    return [
        v.chave
        for v in (aresta.vertices or [])
        if v.chave != chave_origem
    ]


def reconstruir_caminho(
    predecessores: dict[Hashable, Optional[Hashable]],
    inicio: Vertice | Hashable,
    objetivo: Vertice | Hashable,
) -> list[Hashable]:
    """Reconstrói o caminho de ``inicio`` até ``objetivo`` a partir de ``predecessores``.

    Args:
        predecessores: Mapa ``chave -> chave_predecessora`` gerado por buscas.
        inicio: Chave (ou ``Vertice``) de origem.
        objetivo: Chave (ou ``Vertice``) de destino.

    Returns:
        Lista ordenada de chaves formando o caminho ``[inicio, ..., objetivo]``,
        ou lista vazia ``[]`` caso ``objetivo`` não seja alcançável.
    """
    chave_inicio = _extrair_chave(inicio)
    chave_objetivo = _extrair_chave(objetivo)

    if chave_objetivo not in predecessores or chave_inicio not in predecessores:
        return []

    caminho: list[Hashable] = []
    atual: Optional[Hashable] = chave_objetivo
    visitados: set[Hashable] = set()

    while atual is not None:
        if atual in visitados:
            return []
        visitados.add(atual)
        caminho.append(atual)
        if atual == chave_inicio:
            caminho.reverse()
            return caminho
        atual = predecessores.get(atual)

    return []


def bfs(
    grafo: GrafoBase,
    chave_inicio: Vertice | Hashable,
    chave_objetivo: Optional[Vertice | Hashable] = None,
) -> tuple[list[Hashable], dict[Hashable, Optional[Hashable]]]:
    """Executa Busca em Largura (BFS) utilizando ``collections.deque``.

    Args:
        grafo: Instância de ``GrafoBase`` (ou qualquer subclasse).
        chave_inicio: Chave (ou ``Vertice``) inicial da busca.
        chave_objetivo: Chave (ou ``Vertice``) opcional para parada antecipada.

    Returns:
        Tupla ``(ordem_visitacao, predecessores)``, onde ``ordem_visitacao`` é
        a lista de chaves na ordem de visitação e ``predecessores`` mapeia cada
        chave alcançada à sua chave predecessora (``None`` para o início).
    """
    inicio = _extrair_chave(chave_inicio)
    objetivo = _extrair_chave(chave_objetivo) if chave_objetivo is not None else None

    fila: deque[Hashable] = deque([inicio])
    visitados: set[Hashable] = {inicio}
    predecessores: dict[Hashable, Optional[Hashable]] = {inicio: None}
    ordem_visitacao: list[Hashable] = []

    while fila:
        atual = fila.popleft()
        vizinhos = grafo.obter_vizinhos(atual)
        ordem_visitacao.append(atual)

        if objetivo is not None and atual == objetivo:
            break

        for vizinho in vizinhos:
            chave_viz = vizinho.chave
            if chave_viz not in visitados:
                visitados.add(chave_viz)
                predecessores[chave_viz] = atual
                fila.append(chave_viz)

    return ordem_visitacao, predecessores


def dfs(
    grafo: GrafoBase,
    chave_inicio: Vertice | Hashable,
    chave_objetivo: Optional[Vertice | Hashable] = None,
) -> tuple[list[Hashable], Optional[list[Hashable]]]:
    """Executa Busca em Profundidade (DFS) iterativa com pilha explícita.

    Args:
        grafo: Instância de ``GrafoBase`` (ou qualquer subclasse).
        chave_inicio: Chave (ou ``Vertice``) inicial da busca.
        chave_objetivo: Chave (ou ``Vertice``) opcional para buscar caminho.

    Returns:
        Tupla ``(ordem_visitacao, caminho)``. Caso ``chave_objetivo`` seja
        informado, ``caminho`` traz a lista de chaves até o objetivo (ou ``[]``
        se inalcançável). Caso contrário, ``caminho`` é ``None``.
    """
    inicio = _extrair_chave(chave_inicio)
    objetivo = _extrair_chave(chave_objetivo) if chave_objetivo is not None else None

    pilha: list[tuple[Hashable, Optional[Hashable]]] = [(inicio, None)]
    visitados: set[Hashable] = set()
    predecessores: dict[Hashable, Optional[Hashable]] = {}
    ordem_visitacao: list[Hashable] = []

    while pilha:
        atual, pai = pilha.pop()
        if atual in visitados:
            continue

        vizinhos = grafo.obter_vizinhos(atual)
        visitados.add(atual)
        predecessores[atual] = pai
        ordem_visitacao.append(atual)

        if objetivo is not None and atual == objetivo:
            break

        for vizinho in reversed(vizinhos):
            if vizinho.chave not in visitados:
                pilha.append((vizinho.chave, atual))

    if objetivo is None:
        return ordem_visitacao, None

    return ordem_visitacao, reconstruir_caminho(predecessores, inicio, objetivo)


def dijkstra(
    grafo: GrafoBase,
    chave_inicio: Vertice | Hashable,
    chave_objetivo: Vertice | Hashable,
) -> tuple[float, list[Hashable]]:
    """Calcula o menor caminho ponderado usando o algoritmo de Dijkstra com ``heapq``.

    Args:
        grafo: Instância de ``GrafoBase`` (ou qualquer subclasse).
        chave_inicio: Chave (ou ``Vertice``) de origem.
        chave_objetivo: Chave (ou ``Vertice``) de destino.

    Returns:
        Tupla ``(distancia_total, lista_caminho)``. Quando o destino é
        inalcançável, retorna ``(math.inf, [])``.

    Raises:
        ValueError: Se alguma aresta percorrida possuir peso negativo.
    """
    inicio = _extrair_chave(chave_inicio)
    objetivo = _extrair_chave(chave_objetivo)

    distancias: dict[Hashable, float] = {inicio: 0.0}
    predecessores: dict[Hashable, Optional[Hashable]] = {inicio: None}
    contador = itertools.count()
    heap: list[tuple[float, int, Hashable]] = [(0.0, next(contador), inicio)]

    while heap:
        dist_atual, _, atual = heapq.heappop(heap)
        if dist_atual > distancias.get(atual, math.inf):
            continue

        arestas_saida = grafo.obter_arestas_saida(atual)
        if atual == objetivo:
            break

        for aresta in arestas_saida:
            if aresta.peso < 0:
                raise ValueError(
                    "O algoritmo de Dijkstra não suporta arestas com peso negativo."
                )

            nova_dist = dist_atual + aresta.peso
            for chave_dest in _destinos_da_aresta(aresta, atual):
                if nova_dist < distancias.get(chave_dest, math.inf):
                    distancias[chave_dest] = nova_dist
                    predecessores[chave_dest] = atual
                    heapq.heappush(heap, (nova_dist, next(contador), chave_dest))

    if objetivo not in distancias:
        return math.inf, []

    return distancias[objetivo], reconstruir_caminho(predecessores, inicio, objetivo)
