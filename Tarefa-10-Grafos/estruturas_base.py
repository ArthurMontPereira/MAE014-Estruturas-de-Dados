"""Módulo base para representação de vértices, arestas e armazenamentos de grafos.

Fornece as abstrações fundamentais (`Vertice`, `Aresta` e `ArmazenamentoBase`)
para construção de grafos, hipergrafos e autômatos utilizando apenas a
biblioteca padrão do Python.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Hashable, Sequence
from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class Vertice:
    """Representa um vértice (ou estado, em autômatos) de uma estrutura de grafo.

    Dois vértices são considerados iguais se possuírem a mesma ``chave``,
    permitindo que instâncias de ``Vertice`` sejam usadas em conjuntos e como
    chaves de dicionários mesmo quando ``dado`` não é hashable.

    Attributes:
        chave: Identificador único e hashable do vértice.
        dado: Registro, payload ou rótulo arbitrário associado ao vértice.
        eh_final: Indica se o vértice representa um estado final/de aceitação
            (útil em autômatos). Padrão ``False``.
    """

    chave: Hashable
    dado: Any = None
    eh_final: bool = False

    def __post_init__(self) -> None:
        try:
            hash(self.chave)
        except TypeError as exc:
            raise TypeError(
                f"A chave do vértice deve ser hashable; recebido {type(self.chave).__name__}."
            ) from exc

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Vertice):
            return NotImplemented
        return self.chave == other.chave

    def __hash__(self) -> int:
        return hash(self.chave)


@dataclass
class Aresta:
    """Representa uma aresta binária ou uma hiperaresta.

    Suporta duas formas principais de inicialização:
    - Aresta binária: informando ``origem`` e ``destino``.
    - Hiperaresta: informando ``vertices`` como uma sequência/lista de vértices.

    Quando inicializada com ``origem`` e ``destino``, ``vertices`` é preenchido
    automaticamente como ``[origem, destino]``. Quando inicializada apenas com
    ``vertices`` contendo exatamente 2 elementos, ``origem`` e ``destino`` são
    preenchidos automaticamente com o primeiro e o segundo vértice.

    Attributes:
        origem: Vértice de origem (para arestas binárias).
        destino: Vértice de destino (para arestas binárias).
        vertices: Lista de vértices participantes da aresta ou hiperaresta.
        peso: Peso numérico associado à aresta. Padrão ``1.0``.
        rotulo: Rótulo ou símbolo opcional (ex.: símbolo de transição em autômatos).
        direcionada: Indica se a aresta possui direção. Padrão ``False``.
    """

    origem: Optional[Vertice] = None
    destino: Optional[Vertice] = None
    vertices: Optional[list[Vertice]] = None
    peso: float = 1.0
    rotulo: Optional[str] = None
    direcionada: bool = False

    def __post_init__(self) -> None:
        tem_origem = self.origem is not None
        tem_destino = self.destino is not None
        tem_vertices = self.vertices is not None

        if tem_origem != tem_destino:
            raise ValueError(
                "Para aresta binária, 'origem' e 'destino' devem ser informados juntos."
            )

        if tem_origem and tem_destino:
            if not isinstance(self.origem, Vertice) or not isinstance(
                self.destino, Vertice
            ):
                raise TypeError("'origem' e 'destino' devem ser instâncias de Vertice.")

            if tem_vertices:
                lista_vertices = self._normalizar_vertices(self.vertices)
                if lista_vertices != [self.origem, self.destino]:
                    raise ValueError(
                        "Conflito entre ('origem', 'destino') e 'vertices' informados."
                    )
                self.vertices = lista_vertices
            else:
                self.vertices = [self.origem, self.destino]
        elif tem_vertices:
            lista_vertices = self._normalizar_vertices(self.vertices)
            if not lista_vertices:
                raise ValueError(
                    "Uma hiperaresta deve conter ao menos um vértice em 'vertices'."
                )
            self.vertices = lista_vertices
            if len(lista_vertices) == 2:
                self.origem = lista_vertices[0]
                self.destino = lista_vertices[1]
        else:
            raise ValueError(
                "Informe ('origem' e 'destino') para aresta binária ou 'vertices' para hiperaresta."
            )

        self.peso = float(self.peso)

    @staticmethod
    def _normalizar_vertices(vertices: Optional[Sequence[Vertice]]) -> list[Vertice]:
        if vertices is None or isinstance(vertices, (str, bytes)):
            raise TypeError("'vertices' deve ser uma sequência de instâncias de Vertice.")
        lista = list(vertices)
        if not all(isinstance(v, Vertice) for v in lista):
            raise TypeError("Todos os elementos de 'vertices' devem ser instâncias de Vertice.")
        return lista

    @property
    def eh_hiperaresta(self) -> bool:
        """Retorna ``True`` se a instância representar uma hiperaresta (não binária)."""
        assert self.vertices is not None
        return len(self.vertices) != 2 or self.origem is None or self.destino is None


class ArmazenamentoBase(ABC):
    """Classe base abstrata para estratégias de armazenamento de grafos e hipergrafos.

    Define a interface mínima que representações concretas (como lista de
    adjacência, matriz de adjacência ou matriz de incidência) devem implementar.
    """

    @staticmethod
    def _extrair_chave(vertice: Vertice | Hashable) -> Hashable:
        """Extrai a chave identificadora a partir de um ``Vertice`` ou chave direta."""
        return vertice.chave if isinstance(vertice, Vertice) else vertice

    @abstractmethod
    def adicionar_vertice(self, vertice: Vertice) -> None:
        """Adiciona um vértice ao armazenamento.

        Args:
            vertice: Instância de ``Vertice`` a ser inserida.
        """

    @abstractmethod
    def adicionar_aresta(self, aresta: Aresta) -> None:
        """Adiciona uma aresta (binária ou hiperaresta) ao armazenamento.

        Args:
            aresta: Instância de ``Aresta`` a ser inserida.
        """

    @abstractmethod
    def remover_vertice(self, vertice: Vertice | Hashable) -> None:
        """Remove um vértice e suas arestas associadas do armazenamento.

        Args:
            vertice: Instância de ``Vertice`` ou sua ``chave`` única.
        """

    @abstractmethod
    def remover_aresta(self, aresta: Aresta) -> None:
        """Remove uma aresta do armazenamento.

        Args:
            aresta: Instância de ``Aresta`` a ser removida.
        """

    @abstractmethod
    def obter_vizinhos(self, vertice: Vertice | Hashable) -> list[Vertice]:
        """Retorna os vértices adjacentes (vizinhos) ao vértice informado.

        Args:
            vertice: Instância de ``Vertice`` ou sua ``chave`` única.

        Returns:
            Lista de vértices vizinhos.
        """

    @abstractmethod
    def obter_arestas_saida(self, vertice: Vertice | Hashable) -> list[Aresta]:
        """Retorna as arestas que partem de (ou incidem sobre) o vértice informado.

        Args:
            vertice: Instância de ``Vertice`` ou sua ``chave`` única.

        Returns:
            Lista de instâncias de ``Aresta`` associadas à saída do vértice.
        """

    @abstractmethod
    def obter_todas_arestas(self) -> list[Aresta]:
        """Retorna todas as arestas armazenadas na estrutura.

        Returns:
            Lista contendo todas as instâncias de ``Aresta`` presentes.
        """
