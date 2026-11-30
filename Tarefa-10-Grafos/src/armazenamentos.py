"""Implementações concretas das representações clássicas de armazenamento de grafos.

Contém as classes ``ListaArestas``, ``ListaAdjacencia``, ``MatrizAdjacencia`` e
``MatrizIncidencia``, todas herdando de ``ArmazenamentoBase`` e utilizando apenas
a biblioteca padrão do Python.
"""

from __future__ import annotations

from collections.abc import Hashable
from typing import Optional

from estruturas_base import Aresta, ArmazenamentoBase, Vertice


def _orientar_aresta_saida(aresta: Aresta, origem: Vertice) -> Aresta:
    """Retorna a aresta orientada a partir de ``origem`` quando for não direcionada."""
    if aresta.eh_hiperaresta or aresta.direcionada or aresta.origem == origem:
        return aresta
    return Aresta(
        origem=origem,
        destino=aresta.origem,
        peso=aresta.peso,
        rotulo=aresta.rotulo,
        direcionada=False,
    )


def _arestas_equivalentes(a1: Aresta, a2: Aresta) -> bool:
    """Compara duas arestas considerando simetria em arestas binárias não direcionadas."""
    if a1 == a2:
        return True
    if (
        not a1.direcionada
        and not a2.direcionada
        and not a1.eh_hiperaresta
        and not a2.eh_hiperaresta
    ):
        return (
            a1.origem == a2.destino
            and a1.destino == a2.origem
            and a1.peso == a2.peso
            and a1.rotulo == a2.rotulo
        )
    return False


def _contem_vertice(aresta: Aresta, chave: Hashable) -> bool:
    """Verifica se o vértice identificado por ``chave`` participa de ``aresta``."""
    return any(v.chave == chave for v in (aresta.vertices or []))


def _vizinhos_das_arestas_saida(
    arestas_saida: list[Aresta], origem: Vertice
) -> list[Vertice]:
    """Extrai a lista ordenada e sem duplicatas de vizinhos a partir das arestas de saída."""
    vizinhos: list[Vertice] = []
    vistos: set[Hashable] = set()

    for aresta in arestas_saida:
        if not aresta.eh_hiperaresta:
            candidatos = [aresta.destino] if aresta.destino is not None else []
        else:
            assert aresta.vertices is not None
            ocorrencias_origem = sum(1 for v in aresta.vertices if v == origem)
            candidatos = [
                v
                for v in aresta.vertices
                if v != origem or ocorrencias_origem > 1
            ]

        for candidato in candidatos:
            if candidato.chave not in vistos:
                vistos.add(candidato.chave)
                vizinhos.append(candidato)

    return vizinhos


def _encontrar_indice_aresta(arestas: list[Aresta], alvo: Aresta) -> int:
    """Retorna o índice da primeira aresta equivalente a ``alvo`` ou lança ValueError."""
    for idx, existente in enumerate(arestas):
        if _arestas_equivalentes(existente, alvo):
            return idx
    raise ValueError("Aresta não encontrada no armazenamento.")


class ListaArestas(ArmazenamentoBase):
    """Armazenamento baseado em uma lista simples de objetos ``Aresta``.

    Em grafos não direcionados, ``obter_arestas_saida(v)`` garante que cada
    aresta binária retornada esteja orientada com ``origem == v``.
    """

    def __init__(self) -> None:
        self._vertices: dict[Hashable, Vertice] = {}
        self._arestas: list[Aresta] = []

    def _obter_vertice(self, vertice: Vertice | Hashable) -> Vertice:
        chave = self._extrair_chave(vertice)
        if chave not in self._vertices:
            raise KeyError(f"Vértice '{chave}' não encontrado.")
        return self._vertices[chave]

    def _garantir_vertices_aresta(self, aresta: Aresta) -> None:
        for v in aresta.vertices or []:
            if v.chave not in self._vertices:
                self.adicionar_vertice(v)

    def adicionar_vertice(self, vertice: Vertice) -> None:
        self._vertices[vertice.chave] = vertice

    def adicionar_aresta(self, aresta: Aresta) -> None:
        self._garantir_vertices_aresta(aresta)
        self._arestas.append(aresta)

    def remover_vertice(self, vertice: Vertice | Hashable) -> None:
        chave = self._extrair_chave(vertice)
        if chave not in self._vertices:
            raise KeyError(f"Vértice '{chave}' não encontrado.")
        del self._vertices[chave]
        self._arestas = [a for a in self._arestas if not _contem_vertice(a, chave)]

    def remover_aresta(self, aresta: Aresta) -> None:
        idx = _encontrar_indice_aresta(self._arestas, aresta)
        self._arestas.pop(idx)

    def obter_arestas_saida(self, vertice: Vertice | Hashable) -> list[Aresta]:
        v_origem = self._obter_vertice(vertice)
        saida: list[Aresta] = []

        for aresta in self._arestas:
            if not aresta.eh_hiperaresta:
                if aresta.origem == v_origem:
                    saida.append(aresta)
                elif not aresta.direcionada and aresta.destino == v_origem:
                    saida.append(_orientar_aresta_saida(aresta, v_origem))
            elif aresta.vertices:
                if (not aresta.direcionada and v_origem in aresta.vertices) or (
                    aresta.direcionada and aresta.vertices[0] == v_origem
                ):
                    saida.append(aresta)

        return saida

    def obter_vizinhos(self, vertice: Vertice | Hashable) -> list[Vertice]:
        v_origem = self._obter_vertice(vertice)
        return _vizinhos_das_arestas_saida(self.obter_arestas_saida(v_origem), v_origem)

    def obter_todas_arestas(self) -> list[Aresta]:
        return list(self._arestas)


class ListaAdjacencia(ArmazenamentoBase):
    """Armazenamento por lista de adjacência usando dicionário chave -> lista de ``Aresta``."""

    def __init__(self) -> None:
        self._vertices: dict[Hashable, Vertice] = {}
        self._adjacencias: dict[Hashable, list[Aresta]] = {}

    def _obter_vertice(self, vertice: Vertice | Hashable) -> Vertice:
        chave = self._extrair_chave(vertice)
        if chave not in self._vertices:
            raise KeyError(f"Vértice '{chave}' não encontrado.")
        return self._vertices[chave]

    def adicionar_vertice(self, vertice: Vertice) -> None:
        self._vertices[vertice.chave] = vertice
        self._adjacencias.setdefault(vertice.chave, [])

    def adicionar_aresta(self, aresta: Aresta) -> None:
        for v in aresta.vertices or []:
            if v.chave not in self._vertices:
                self.adicionar_vertice(v)

        if not aresta.eh_hiperaresta:
            assert aresta.origem is not None and aresta.destino is not None
            self._adjacencias[aresta.origem.chave].append(aresta)
            if not aresta.direcionada and aresta.destino != aresta.origem:
                self._adjacencias[aresta.destino.chave].append(aresta)
        else:
            assert aresta.vertices is not None
            if aresta.direcionada:
                self._adjacencias[aresta.vertices[0].chave].append(aresta)
            else:
                chaves_vistas: set[Hashable] = set()
                for v in aresta.vertices:
                    if v.chave not in chaves_vistas:
                        chaves_vistas.add(v.chave)
                        self._adjacencias[v.chave].append(aresta)

    def remover_vertice(self, vertice: Vertice | Hashable) -> None:
        chave = self._extrair_chave(vertice)
        if chave not in self._vertices:
            raise KeyError(f"Vértice '{chave}' não encontrado.")

        del self._vertices[chave]
        del self._adjacencias[chave]
        for lista in self._adjacencias.values():
            lista[:] = [a for a in lista if not _contem_vertice(a, chave)]

    def remover_aresta(self, aresta: Aresta) -> None:
        chaves_busca = list(
            dict.fromkeys(v.chave for v in (aresta.vertices or []) if v.chave in self._adjacencias)
        )
        alvo: Optional[Aresta] = None

        for chave in chaves_busca:
            lista = self._adjacencias[chave]
            for idx, existente in enumerate(lista):
                if _arestas_equivalentes(existente, aresta):
                    alvo = lista.pop(idx)
                    break
            if alvo is not None:
                break

        if alvo is None:
            raise ValueError("Aresta não encontrada no armazenamento.")

        # Remove a mesma instância das demais listas de adjacência (caso não direcionada/hiperaresta).
        for chave in chaves_busca:
            lista = self._adjacencias[chave]
            for idx, existente in enumerate(lista):
                if existente is alvo:
                    lista.pop(idx)
                    break

    def obter_arestas_saida(self, vertice: Vertice | Hashable) -> list[Aresta]:
        v_origem = self._obter_vertice(vertice)
        return [
            _orientar_aresta_saida(aresta, v_origem)
            for aresta in self._adjacencias[v_origem.chave]
        ]

    def obter_vizinhos(self, vertice: Vertice | Hashable) -> list[Vertice]:
        v_origem = self._obter_vertice(vertice)
        return _vizinhos_das_arestas_saida(self.obter_arestas_saida(v_origem), v_origem)

    def obter_todas_arestas(self) -> list[Aresta]:
        todas: list[Aresta] = []
        ids_vistos: set[int] = set()
        for lista in self._adjacencias.values():
            for aresta in lista:
                if id(aresta) not in ids_vistos:
                    ids_vistos.add(id(aresta))
                    todas.append(aresta)
        return todas


class MatrizAdjacencia(ArmazenamentoBase):
    """Armazenamento por matriz de adjacência ``N x N`` redimensionável dinamicamente.

    Cada célula ``[i][j]`` armazena uma ``list[Aresta]`` para suportar multigrafos
    com arestas paralelas e laços.
    """

    def __init__(self) -> None:
        self._vertices: dict[Hashable, Vertice] = {}
        self._ordem_vertices: list[Hashable] = []
        self._indices: dict[Hashable, int] = {}
        self._matriz: list[list[list[Aresta]]] = []
        self._num_hiperarestas: int = 0

    @property
    def matriz(self) -> list[list[list[Aresta]]]:
        """Cópia estrutural da matriz ``N x N`` de listas de arestas."""
        return [[list(celula) for celula in linha] for linha in self._matriz]

    @property
    def vertices_ordenados(self) -> list[Vertice]:
        """Lista dos vértices na mesma ordem das linhas e colunas da matriz."""
        return [self._vertices[chave] for chave in self._ordem_vertices]

    def _obter_vertice_e_indice(self, vertice: Vertice | Hashable) -> tuple[Vertice, int]:
        chave = self._extrair_chave(vertice)
        if chave not in self._indices:
            raise KeyError(f"Vértice '{chave}' não encontrado.")
        return self._vertices[chave], self._indices[chave]

    def adicionar_vertice(self, vertice: Vertice) -> None:
        if vertice.chave in self._indices:
            self._vertices[vertice.chave] = vertice
            return

        novo_idx = len(self._ordem_vertices)
        self._vertices[vertice.chave] = vertice
        self._ordem_vertices.append(vertice.chave)
        self._indices[vertice.chave] = novo_idx

        for linha in self._matriz:
            linha.append([])
        self._matriz.append([[] for _ in range(novo_idx + 1)])

    def adicionar_aresta(self, aresta: Aresta) -> None:
        for v in aresta.vertices or []:
            if v.chave not in self._indices:
                self.adicionar_vertice(v)

        if not aresta.eh_hiperaresta:
            assert aresta.origem is not None and aresta.destino is not None
            i = self._indices[aresta.origem.chave]
            j = self._indices[aresta.destino.chave]
            self._matriz[i][j].append(aresta)
            if not aresta.direcionada and i != j:
                self._matriz[j][i].append(aresta)
        else:
            assert aresta.vertices is not None
            self._num_hiperarestas += 1
            indices_unicos = list(dict.fromkeys(self._indices[v.chave] for v in aresta.vertices))
            if len(indices_unicos) == 1:
                idx = indices_unicos[0]
                self._matriz[idx][idx].append(aresta)
            elif aresta.direcionada:
                idx_origem = self._indices[aresta.vertices[0].chave]
                for idx_dest in indices_unicos:
                    if idx_dest != idx_origem or aresta.vertices.count(aresta.vertices[0]) > 1:
                        self._matriz[idx_origem][idx_dest].append(aresta)
            else:
                for i in indices_unicos:
                    for j in indices_unicos:
                        if i != j:
                            self._matriz[i][j].append(aresta)

    def remover_vertice(self, vertice: Vertice | Hashable) -> None:
        _, idx = self._obter_vertice_e_indice(vertice)
        chave = self._ordem_vertices[idx]

        self._matriz.pop(idx)
        for linha in self._matriz:
            linha.pop(idx)

        self._ordem_vertices.pop(idx)
        del self._vertices[chave]
        del self._indices[chave]

        for pos in range(idx, len(self._ordem_vertices)):
            self._indices[self._ordem_vertices[pos]] = pos

        # Remove eventuais hiperarestas residuais que referenciavam o vértice removido.
        if self._num_hiperarestas > 0:
            hiperarestas_removidas: set[int] = set()
            for linha in self._matriz:
                for celula in linha:
                    restantes: list[Aresta] = []
                    for a in celula:
                        if a.eh_hiperaresta and _contem_vertice(a, chave):
                            hiperarestas_removidas.add(id(a))
                        else:
                            restantes.append(a)
                    celula[:] = restantes
            self._num_hiperarestas = max(
                0, self._num_hiperarestas - len(hiperarestas_removidas)
            )

    def remover_aresta(self, aresta: Aresta) -> None:
        alvo: Optional[Aresta] = None

        if (
            not aresta.eh_hiperaresta
            and aresta.origem is not None
            and aresta.destino is not None
        ):
            idx_u = self._indices.get(aresta.origem.chave)
            idx_v = self._indices.get(aresta.destino.chave)
            if idx_u is None or idx_v is None:
                raise ValueError("Aresta não encontrada no armazenamento.")

            celula_uv = self._matriz[idx_u][idx_v]
            for pos, existente in enumerate(celula_uv):
                if _arestas_equivalentes(existente, aresta):
                    alvo = celula_uv.pop(pos)
                    break

            if alvo is None:
                raise ValueError("Aresta não encontrada no armazenamento.")

            if not alvo.direcionada and idx_u != idx_v:
                celula_vu = self._matriz[idx_v][idx_u]
                for pos, existente in enumerate(celula_vu):
                    if existente is alvo:
                        celula_vu.pop(pos)
                        break
            return

        indices_participantes = [
            self._indices[v.chave]
            for v in (aresta.vertices or [])
            if v.chave in self._indices
        ]
        for i in indices_participantes:
            for j in indices_participantes:
                celula = self._matriz[i][j]
                for pos, existente in enumerate(celula):
                    if _arestas_equivalentes(existente, aresta):
                        alvo = celula.pop(pos)
                        break
                if alvo is not None:
                    break
            if alvo is not None:
                break

        if alvo is None:
            raise ValueError("Aresta não encontrada no armazenamento.")

        if alvo.eh_hiperaresta:
            self._num_hiperarestas = max(0, self._num_hiperarestas - 1)

        for i in indices_participantes:
            for j in indices_participantes:
                celula = self._matriz[i][j]
                celula[:] = [existente for existente in celula if existente is not alvo]

    def obter_arestas_saida(self, vertice: Vertice | Hashable) -> list[Aresta]:
        v_origem, idx = self._obter_vertice_e_indice(vertice)
        saida: list[Aresta] = []
        ids_vistos: set[int] = set()

        for celula in self._matriz[idx]:
            for aresta in celula:
                if id(aresta) not in ids_vistos:
                    ids_vistos.add(id(aresta))
                    saida.append(_orientar_aresta_saida(aresta, v_origem))

        return saida

    def obter_vizinhos(self, vertice: Vertice | Hashable) -> list[Vertice]:
        v_origem, _ = self._obter_vertice_e_indice(vertice)
        return _vizinhos_das_arestas_saida(self.obter_arestas_saida(v_origem), v_origem)

    def obter_todas_arestas(self) -> list[Aresta]:
        todas: list[Aresta] = []
        ids_vistos: set[int] = set()
        for linha in self._matriz:
            for celula in linha:
                for aresta in celula:
                    if id(aresta) not in ids_vistos:
                        ids_vistos.add(id(aresta))
                        todas.append(aresta)
        return todas


class MatrizIncidencia(ArmazenamentoBase):
    """Armazenamento por matriz de incidência ``N x M`` (vértices por arestas).

    Convenção de valores nas células ``matriz[i][j]``:
    - ``-1`` na origem e ``+1`` no destino para arestas binárias direcionadas;
    - ``1`` nos extremos para arestas binárias não direcionadas;
    - ``2`` para laços (``origem == destino``);
    - ``1`` em todos os vértices participantes de hiperarestas;
    - ``0`` quando o vértice não participa da aresta.
    """

    def __init__(self) -> None:
        self._vertices: dict[Hashable, Vertice] = {}
        self._ordem_vertices: list[Hashable] = []
        self._indices_vertices: dict[Hashable, int] = {}
        self._arestas: list[Aresta] = []
        self._matriz: list[list[int]] = []

    @property
    def matriz(self) -> list[list[int]]:
        """Cópia da matriz de incidência ``N x M``."""
        return [list(linha) for linha in self._matriz]

    @property
    def vertices_ordenados(self) -> list[Vertice]:
        """Lista dos vértices na ordem das linhas da matriz."""
        return [self._vertices[chave] for chave in self._ordem_vertices]

    def _obter_vertice_e_indice(self, vertice: Vertice | Hashable) -> tuple[Vertice, int]:
        chave = self._extrair_chave(vertice)
        if chave not in self._indices_vertices:
            raise KeyError(f"Vértice '{chave}' não encontrado.")
        return self._vertices[chave], self._indices_vertices[chave]

    def adicionar_vertice(self, vertice: Vertice) -> None:
        if vertice.chave in self._indices_vertices:
            self._vertices[vertice.chave] = vertice
            return

        novo_idx = len(self._ordem_vertices)
        self._vertices[vertice.chave] = vertice
        self._ordem_vertices.append(vertice.chave)
        self._indices_vertices[vertice.chave] = novo_idx
        self._matriz.append([0] * len(self._arestas))

    def adicionar_aresta(self, aresta: Aresta) -> None:
        for v in aresta.vertices or []:
            if v.chave not in self._indices_vertices:
                self.adicionar_vertice(v)

        for linha in self._matriz:
            linha.append(0)

        col = len(self._arestas)
        self._arestas.append(aresta)

        if aresta.eh_hiperaresta:
            for v in aresta.vertices or []:
                self._matriz[self._indices_vertices[v.chave]][col] = 1
            return

        assert aresta.origem is not None and aresta.destino is not None
        idx_origem = self._indices_vertices[aresta.origem.chave]
        idx_destino = self._indices_vertices[aresta.destino.chave]

        if idx_origem == idx_destino:
            self._matriz[idx_origem][col] = 2
        elif aresta.direcionada:
            self._matriz[idx_origem][col] = -1
            self._matriz[idx_destino][col] = 1
        else:
            self._matriz[idx_origem][col] = 1
            self._matriz[idx_destino][col] = 1

    def _remover_coluna(self, col: int) -> None:
        self._arestas.pop(col)
        for linha in self._matriz:
            linha.pop(col)

    def remover_vertice(self, vertice: Vertice | Hashable) -> None:
        _, idx = self._obter_vertice_e_indice(vertice)
        chave = self._ordem_vertices[idx]

        # Remove de trás para frente todas as arestas/colunas incidentes ao vértice.
        for col in range(len(self._arestas) - 1, -1, -1):
            if self._matriz[idx][col] != 0 or _contem_vertice(self._arestas[col], chave):
                self._remover_coluna(col)

        self._matriz.pop(idx)
        self._ordem_vertices.pop(idx)
        del self._vertices[chave]
        del self._indices_vertices[chave]

        for pos in range(idx, len(self._ordem_vertices)):
            self._indices_vertices[self._ordem_vertices[pos]] = pos

    def remover_aresta(self, aresta: Aresta) -> None:
        col = _encontrar_indice_aresta(self._arestas, aresta)
        self._remover_coluna(col)

    def obter_arestas_saida(self, vertice: Vertice | Hashable) -> list[Aresta]:
        v_origem, idx = self._obter_vertice_e_indice(vertice)
        saida: list[Aresta] = []

        for col, aresta in enumerate(self._arestas):
            valor = self._matriz[idx][col]
            if valor == 0:
                continue

            if aresta.eh_hiperaresta:
                assert aresta.vertices is not None
                if not aresta.direcionada or aresta.vertices[0] == v_origem:
                    saida.append(aresta)
            elif aresta.direcionada:
                if valor in (-1, 2):
                    saida.append(aresta)
            else:
                saida.append(_orientar_aresta_saida(aresta, v_origem))

        return saida

    def obter_vizinhos(self, vertice: Vertice | Hashable) -> list[Vertice]:
        v_origem, _ = self._obter_vertice_e_indice(vertice)
        return _vizinhos_das_arestas_saida(self.obter_arestas_saida(v_origem), v_origem)

    def obter_todas_arestas(self) -> list[Aresta]:
        return list(self._arestas)
