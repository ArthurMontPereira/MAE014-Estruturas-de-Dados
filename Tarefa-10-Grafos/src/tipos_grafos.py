"""Módulo de tipos de grafos utilizando o padrão Strategy para armazenamento.

Implementa ``GrafoBase`` e as especializações ``Grafo``, ``Digrafo``,
``Multigrafo`` e ``Hipergrafo``, desacoplando a semântica de cada tipo de grafo
da estrutura de dados subjacente (``ArmazenamentoBase``).
"""

from __future__ import annotations

from collections.abc import Hashable, Sequence
from typing import Any, Optional

from armazenamentos import (
    ListaAdjacencia,
    ListaArestas,
    MatrizIncidencia,
)
from estruturas_base import Aresta, ArmazenamentoBase, Vertice


class GrafoBase:
    """Classe base para grafos com estratégia de armazenamento injetável.

    Gerencia o catálogo de vértices (``Vertice``) e delega as operações
    estruturais ao objeto ``ArmazenamentoBase`` recebido no construtor.
    """

    def __init__(self, armazenamento: Optional[ArmazenamentoBase] = None) -> None:
        if armazenamento is None:
            armazenamento = ListaAdjacencia()
        if not isinstance(armazenamento, ArmazenamentoBase):
            raise TypeError(
                "O parâmetro 'armazenamento' deve ser uma instância de ArmazenamentoBase."
            )
        self._armazenamento: ArmazenamentoBase = armazenamento
        self._vertices: dict[Hashable, Vertice] = {}

    @property
    def armazenamento(self) -> ArmazenamentoBase:
        """Estratégia de armazenamento associada ao grafo."""
        return self._armazenamento

    @staticmethod
    def _extrair_chave(vertice: Vertice | Hashable) -> Hashable:
        return vertice.chave if isinstance(vertice, Vertice) else vertice

    def _resolver_ou_criar_vertice(self, vertice: Vertice | Hashable) -> Vertice:
        chave = self._extrair_chave(vertice)
        if chave in self._vertices:
            return self._vertices[chave]
        novo = vertice if isinstance(vertice, Vertice) else Vertice(chave=chave)
        return self.adicionar_vertice(novo)

    def _validar_aresta(self, aresta: Aresta) -> Aresta:
        """Hook para validação e normalização de arestas nas subclasses."""
        return aresta

    def adicionar_vertice(
        self,
        vertice: Vertice | Hashable,
        dado: Any = None,
        eh_final: bool = False,
    ) -> Vertice:
        """Adiciona um vértice ao grafo e ao armazenamento subjacente.

        Aceita tanto uma instância de ``Vertice`` quanto uma chave hashable
        direta (caso em que um novo ``Vertice`` é criado).
        """
        if isinstance(vertice, Vertice):
            obj_vertice = vertice
        else:
            obj_vertice = Vertice(chave=vertice, dado=dado, eh_final=eh_final)

        self._vertices[obj_vertice.chave] = obj_vertice
        self._armazenamento.adicionar_vertice(obj_vertice)
        return obj_vertice

    def obter_vertice(self, vertice: Vertice | Hashable) -> Vertice:
        """Retorna o objeto ``Vertice`` registrado correspondente à chave."""
        chave = self._extrair_chave(vertice)
        if chave not in self._vertices:
            raise KeyError(f"Vértice '{chave}' não encontrado no grafo.")
        return self._vertices[chave]

    def obter_todos_vertices(self) -> list[Vertice]:
        """Retorna todos os vértices registrados no grafo."""
        return list(self._vertices.values())

    def remover_vertice(self, vertice: Vertice | Hashable) -> None:
        """Remove um vértice e suas arestas incidentes do grafo."""
        chave = self._extrair_chave(vertice)
        if chave not in self._vertices:
            raise KeyError(f"Vértice '{chave}' não encontrado no grafo.")
        self._armazenamento.remover_vertice(chave)
        del self._vertices[chave]

    def adicionar_aresta(
        self,
        origem_ou_aresta: Aresta | Vertice | Hashable,
        destino: Optional[Vertice | Hashable] = None,
        peso: float = 1.0,
        rotulo: Optional[str] = None,
        direcionada: bool = False,
    ) -> Aresta:
        """Adiciona uma aresta ao grafo após validação das regras do tipo.

        Aceita um objeto ``Aresta`` diretamente ou ``(origem, destino)`` como
        instâncias de ``Vertice`` ou chaves hashables.
        """
        if isinstance(origem_ou_aresta, Aresta):
            if destino is not None:
                raise ValueError(
                    "Ao informar um objeto Aresta, não informe 'destino' separadamente."
                )
            aresta = origem_ou_aresta
        else:
            if destino is None:
                raise ValueError("Informe 'destino' ao adicionar aresta por vértices.")
            u = self._resolver_ou_criar_vertice(origem_ou_aresta)
            v = self._resolver_ou_criar_vertice(destino)
            aresta = Aresta(
                origem=u,
                destino=v,
                peso=peso,
                rotulo=rotulo,
                direcionada=direcionada,
            )

        for v in aresta.vertices or []:
            self._resolver_ou_criar_vertice(v)

        aresta_validada = self._validar_aresta(aresta)
        self._armazenamento.adicionar_aresta(aresta_validada)
        return aresta_validada

    def remover_aresta(self, aresta: Aresta) -> None:
        """Remove uma aresta do armazenamento subjacente."""
        self._armazenamento.remover_aresta(aresta)

    def obter_vizinhos(self, vertice: Vertice | Hashable) -> list[Vertice]:
        """Retorna os vértices vizinhos ao vértice informado."""
        return self._armazenamento.obter_vizinhos(vertice)

    def obter_arestas_saida(self, vertice: Vertice | Hashable) -> list[Aresta]:
        """Retorna as arestas de saída/incidentes do vértice informado."""
        return self._armazenamento.obter_arestas_saida(vertice)

    def obter_todas_arestas(self) -> list[Aresta]:
        """Retorna todas as arestas presentes no grafo."""
        return self._armazenamento.obter_todas_arestas()

    def __contains__(self, vertice: object) -> bool:
        if isinstance(vertice, Vertice):
            return vertice.chave in self._vertices
        try:
            return vertice in self._vertices
        except TypeError:
            return False

    def __len__(self) -> int:
        return len(self._vertices)


class Grafo(GrafoBase):
    """Grafo simples não direcionado.

    Garante bidirecionalidade (``direcionada=False``) e bloqueia laços e
    arestas paralelas/duplicadas entre o mesmo par de vértices.
    """

    def __init__(self, armazenamento: Optional[ArmazenamentoBase] = None) -> None:
        super().__init__(armazenamento)
        self._pares_arestas: set[frozenset[Hashable]] = set()

    def adicionar_aresta(
        self,
        origem_ou_aresta: Aresta | Vertice | Hashable,
        destino: Optional[Vertice | Hashable] = None,
        peso: float = 1.0,
        rotulo: Optional[str] = None,
        direcionada: bool = False,
    ) -> Aresta:
        if direcionada:
            raise ValueError("Grafo simples não aceita arestas direcionadas.")
        aresta = super().adicionar_aresta(
            origem_ou_aresta,
            destino=destino,
            peso=peso,
            rotulo=rotulo,
            direcionada=False,
        )
        assert aresta.origem is not None and aresta.destino is not None
        self._pares_arestas.add(frozenset((aresta.origem.chave, aresta.destino.chave)))
        return aresta

    def remover_aresta(self, aresta: Aresta) -> None:
        super().remover_aresta(aresta)
        if aresta.origem is not None and aresta.destino is not None:
            self._pares_arestas.discard(
                frozenset((aresta.origem.chave, aresta.destino.chave))
            )

    def remover_vertice(self, vertice: Vertice | Hashable) -> None:
        chave = self._extrair_chave(vertice)
        super().remover_vertice(chave)
        self._pares_arestas = {p for p in self._pares_arestas if chave not in p}

    def _validar_aresta(self, aresta: Aresta) -> Aresta:
        if aresta.eh_hiperaresta:
            raise ValueError("Grafo simples aceita apenas arestas binárias.")
        if aresta.direcionada:
            raise ValueError("Grafo simples não aceita arestas direcionadas.")

        assert aresta.origem is not None and aresta.destino is not None
        if aresta.origem == aresta.destino:
            raise ValueError("Grafo simples não permite laços.")

        par = frozenset((aresta.origem.chave, aresta.destino.chave))
        if par in self._pares_arestas:
            raise ValueError(
                f"Aresta duplicada entre '{aresta.origem.chave}' e '{aresta.destino.chave}'."
            )

        return aresta


class Digrafo(GrafoBase):
    """Grafo direcionado (dígrafo).

    Insere apenas arcos orientados ``u -> v`` (``direcionada=True``) e bloqueia
    duplicatas exatas.
    """

    def __init__(self, armazenamento: Optional[ArmazenamentoBase] = None) -> None:
        super().__init__(armazenamento)
        self._arestas_exatas: set[tuple[Hashable, Hashable, float, Optional[str]]] = set()

    def adicionar_aresta(
        self,
        origem_ou_aresta: Aresta | Vertice | Hashable,
        destino: Optional[Vertice | Hashable] = None,
        peso: float = 1.0,
        rotulo: Optional[str] = None,
        direcionada: bool = True,
    ) -> Aresta:
        if not direcionada:
            raise ValueError("Digrafo exige arestas direcionadas.")
        aresta = super().adicionar_aresta(
            origem_ou_aresta,
            destino=destino,
            peso=peso,
            rotulo=rotulo,
            direcionada=True,
        )
        assert aresta.origem is not None and aresta.destino is not None
        self._arestas_exatas.add(
            (aresta.origem.chave, aresta.destino.chave, aresta.peso, aresta.rotulo)
        )
        return aresta

    def remover_aresta(self, aresta: Aresta) -> None:
        super().remover_aresta(aresta)
        if aresta.origem is not None and aresta.destino is not None:
            self._arestas_exatas.discard(
                (aresta.origem.chave, aresta.destino.chave, aresta.peso, aresta.rotulo)
            )

    def remover_vertice(self, vertice: Vertice | Hashable) -> None:
        chave = self._extrair_chave(vertice)
        super().remover_vertice(chave)
        self._arestas_exatas = {
            item for item in self._arestas_exatas if item[0] != chave and item[1] != chave
        }

    def _validar_aresta(self, aresta: Aresta) -> Aresta:
        if aresta.eh_hiperaresta:
            raise ValueError("Digrafo aceita apenas arestas binárias.")

        aresta_dir = (
            aresta
            if aresta.direcionada
            else Aresta(
                origem=aresta.origem,
                destino=aresta.destino,
                peso=aresta.peso,
                rotulo=aresta.rotulo,
                direcionada=True,
            )
        )

        assert aresta_dir.origem is not None and aresta_dir.destino is not None
        chave_aresta = (
            aresta_dir.origem.chave,
            aresta_dir.destino.chave,
            aresta_dir.peso,
            aresta_dir.rotulo,
        )
        if chave_aresta in self._arestas_exatas:
            raise ValueError(
                f"Aresta duplicada exata de '{aresta_dir.origem.chave}' para "
                f"'{aresta_dir.destino.chave}'."
            )

        return aresta_dir


class Multigrafo(GrafoBase):
    """Multigrafo direcionado ou não direcionado.

    Permite laços (``u == v``) e múltiplas arestas paralelas entre o mesmo par
    de vértices com rótulos ou pesos distintos.
    """

    def __init__(
        self,
        armazenamento: Optional[ArmazenamentoBase] = None,
        direcionado: bool = False,
    ) -> None:
        super().__init__(armazenamento)
        self._direcionado: bool = bool(direcionado)

    @property
    def direcionado(self) -> bool:
        """Indica se as arestas deste multigrafo são direcionadas."""
        return self._direcionado

    def adicionar_aresta(
        self,
        origem_ou_aresta: Aresta | Vertice | Hashable,
        destino: Optional[Vertice | Hashable] = None,
        peso: float = 1.0,
        rotulo: Optional[str] = None,
        direcionada: Optional[bool] = None,
    ) -> Aresta:
        dir_efetivo = self._direcionado if direcionada is None else bool(direcionada)
        if dir_efetivo != self._direcionado and not isinstance(origem_ou_aresta, Aresta):
            raise ValueError(
                f"Multigrafo configurado com direcionado={self._direcionado}."
            )
        return super().adicionar_aresta(
            origem_ou_aresta,
            destino=destino,
            peso=peso,
            rotulo=rotulo,
            direcionada=dir_efetivo,
        )

    def _validar_aresta(self, aresta: Aresta) -> Aresta:
        if aresta.eh_hiperaresta:
            raise ValueError("Multigrafo aceita apenas arestas binárias e laços.")
        if not self._direcionado and aresta.direcionada:
            raise ValueError(
                "Multigrafo não direcionado não aceita arestas direcionadas."
            )
        if self._direcionado and not aresta.direcionada:
            return Aresta(
                origem=aresta.origem,
                destino=aresta.destino,
                peso=aresta.peso,
                rotulo=aresta.rotulo,
                direcionada=True,
            )
        return aresta


class Hipergrafo(GrafoBase):
    """Hipergrafo permitindo hiperarestas com ``k >= 1`` vértices simultâneos.

    Aceita apenas ``ListaArestas`` ou ``MatrizIncidencia`` como estratégia de
    armazenamento.
    """

    def __init__(self, armazenamento: Optional[ArmazenamentoBase] = None) -> None:
        if armazenamento is None:
            armazenamento = ListaArestas()
        if not isinstance(armazenamento, ArmazenamentoBase):
            raise TypeError(
                "O parâmetro 'armazenamento' deve ser uma instância de ArmazenamentoBase."
            )
        if not isinstance(armazenamento, (ListaArestas, MatrizIncidencia)):
            raise ValueError(
                "Hipergrafo aceita apenas ListaArestas ou MatrizIncidencia como armazenamento."
            )
        super().__init__(armazenamento)

    def adicionar_aresta(
        self,
        aresta_ou_vertices: Optional[
            Aresta | Sequence[Vertice | Hashable] | Vertice | Hashable
        ] = None,
        destino: Optional[Vertice | Hashable] = None,
        peso: float = 1.0,
        rotulo: Optional[str] = None,
        direcionada: bool = False,
        *,
        vertices: Optional[Sequence[Vertice | Hashable]] = None,
    ) -> Aresta:
        """Adiciona uma hiperaresta conectando ``k >= 1`` vértices.

        Aceita um objeto ``Aresta``, uma sequência de vértices/chaves (ex.:
        ``[v1, v2, v3]``), ``vertices=[...]`` nomeado, ou um par ``(u, v)``.
        """
        if isinstance(aresta_ou_vertices, Aresta):
            if destino is not None or vertices is not None:
                raise ValueError(
                    "Ao informar um objeto Aresta, não passe 'destino' ou 'vertices'."
                )
            aresta = aresta_ou_vertices
        elif vertices is not None:
            if aresta_ou_vertices is not None or destino is not None:
                raise ValueError(
                    "Não combine 'vertices' nomeado com argumentos posicionais de vértices."
                )
            resolvidos = [self._resolver_ou_criar_vertice(v) for v in vertices]
            aresta = Aresta(
                vertices=resolvidos,
                peso=peso,
                rotulo=rotulo,
                direcionada=direcionada,
            )
        elif isinstance(aresta_ou_vertices, Sequence) and not isinstance(
            aresta_ou_vertices, (str, bytes)
        ):
            if destino is not None:
                raise ValueError(
                    "Não informe 'destino' ao passar uma sequência de vértices."
                )
            resolvidos = [self._resolver_ou_criar_vertice(v) for v in aresta_ou_vertices]
            aresta = Aresta(
                vertices=resolvidos,
                peso=peso,
                rotulo=rotulo,
                direcionada=direcionada,
            )
        elif aresta_ou_vertices is not None and destino is not None:
            u = self._resolver_ou_criar_vertice(aresta_ou_vertices)
            v = self._resolver_ou_criar_vertice(destino)
            aresta = Aresta(
                origem=u,
                destino=v,
                peso=peso,
                rotulo=rotulo,
                direcionada=direcionada,
            )
        elif aresta_ou_vertices is not None:
            u = self._resolver_ou_criar_vertice(aresta_ou_vertices)
            aresta = Aresta(
                vertices=[u],
                peso=peso,
                rotulo=rotulo,
                direcionada=direcionada,
            )
        else:
            raise ValueError(
                "Informe um objeto Aresta ou ao menos um vértice para a hiperaresta."
            )

        for v in aresta.vertices or []:
            self._resolver_ou_criar_vertice(v)

        aresta_validada = self._validar_aresta(aresta)
        self._armazenamento.adicionar_aresta(aresta_validada)
        return aresta_validada

    def _validar_aresta(self, aresta: Aresta) -> Aresta:
        if not aresta.vertices:
            raise ValueError("Uma hiperaresta deve conectar ao menos 1 vértice (k >= 1).")
        return aresta
