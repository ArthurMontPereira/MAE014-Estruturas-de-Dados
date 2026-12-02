"""Tabela Hash (tabela de escrutínio / dispersão) para deduplicação de datasets.

Estrutura linear: uma lista Python indexada por colchetes (self.tabela[i]).
Cada entrada é um objeto Registro (chave + dado) ou None.

Resolução de colisões (metodo_colisao):
  - "encadeamento": encadeamento exterior; cada posição aponta para uma lista ligada de Registros.
  - "aberto": endereçamento aberto com sondagem linear (posições removidas ficam marcadas).

Deduplicação: a verificação de duplicata acontece na resolução de colisão. Se já existe um
Registro igual (mesma chave, ou mesma chave e mesmo dado, conforme deduplicar_por),
o novo é descartado; senão ele é guardado.

Redimensionamento: se o fator de carga passar de limite_carga, a tabela dobra de tamanho
(próximo primo) e os registros são reinseridos. Assim cada inserção custa O(1) amortizado
e deduplicar n registros custa O(n).
"""
from math import isqrt

from funcoes_hash import hash_divisao


def proximo_primo(n: int) -> int:
    """Menor número primo maior ou igual a n."""
    while n < 2 or any(n % d == 0 for d in range(2, isqrt(n) + 1)):
        n += 1
    return n


class Registro:
    """Entrada da tabela: chave de busca + dado armazenado (ex.: a linha do CSV).

    `proximo` só é usado no encadeamento exterior (lista ligada de colisões).
    """
    __slots__ = ("chave", "dado", "proximo")

    def __init__(self, chave, dado):
        self.chave = chave
        self.dado = dado
        self.proximo = None

    def __repr__(self):
        return f"Registro(chave={self.chave!r}, dado={self.dado!r})"


class TabelaHash:
    # Sentinela usada para marcar posições removidas no endereçamento aberto
    _REMOVIDO = object()

    def __init__(
        self,
        capacidade: int = 101,
        funcao_hash=hash_divisao,
        metodo_colisao: str = "encadeamento",
        deduplicar_por: str = "chave",
        limite_carga=0.7,
    ):
        """
        Parâmetros:
        - capacidade: tamanho inicial do vetor base (preferencialmente número primo).
        - funcao_hash: função f(chave, m) -> índice em [0, m).
        - metodo_colisao: 'encadeamento' (exterior) ou 'aberto' (sondagem linear).
        - deduplicar_por: 'chave' (ignora se a chave já existe) ou
                          'registro' (ignora apenas se chave e dado forem idênticos).
        - limite_carga: fator de carga máximo. Ao ultrapassá-lo a tabela dobra de tamanho
                        e reinsere tudo. None mantém a capacidade fixa (no endereçamento
                        aberto, a tabela pode então encher e levantar OverflowError).
        """
        if metodo_colisao not in ("encadeamento", "aberto"):
            raise ValueError("metodo_colisao deve ser 'encadeamento' ou 'aberto'.")
        if deduplicar_por not in ("chave", "registro"):
            raise ValueError("deduplicar_por deve ser 'chave' ou 'registro'.")
        if capacidade < 1:
            raise ValueError("capacidade deve ser >= 1.")
        if limite_carga is not None:
            if limite_carga <= 0:
                raise ValueError("limite_carga deve ser > 0 (ou None).")
            if metodo_colisao == "aberto" and limite_carga >= 1:
                raise ValueError("No endereçamento aberto, limite_carga deve ser < 1.")

        self.capacidade = capacidade
        self.funcao_hash = funcao_hash
        self.metodo_colisao = metodo_colisao
        self.deduplicar_por = deduplicar_por
        self.limite_carga = limite_carga

        # Estrutura linear indexável por colchetes
        self.tabela = [None] * self.capacidade

        # Métricas para análise de desempenho
        self.num_elementos = 0
        self.colisoes = 0
        self.duplicatas_ignoradas = 0
        self.conflitos = 0              # duplicatas por chave cujo dado era DIFERENTE
        self.redimensionamentos = 0

    # ------------------------------------------------------------------ utilitários
    def _calcular_indice(self, chave) -> int:
        indice = self.funcao_hash(chave, self.capacidade)
        if not 0 <= indice < self.capacidade:
            raise ValueError(
                f"funcao_hash devolveu {indice}, fora do intervalo [0, {self.capacidade})."
            )
        return indice

    def _posicao(self, indice_inicial: int, passo: int) -> int:
        """Posição visitada no passo `passo` da sondagem linear (endereçamento aberto)."""
        return (indice_inicial + passo) % self.capacidade

    def _eh_duplicata(self, existente: Registro, chave, dado) -> bool:
        if existente.chave != chave:
            return False
        if self.deduplicar_por == "chave":
            return True
        return existente.dado == dado

    def _registrar_duplicata(self, existente: Registro, dado) -> None:
        self.duplicatas_ignoradas += 1
        if existente.dado != dado:      # mesma chave, mas dados diferentes
            self.conflitos += 1

    def _registros(self):
        """Percorre todos os Registros guardados (nos dois métodos de colisão)."""
        for entrada in self.tabela:
            if entrada is None or entrada is self._REMOVIDO:
                continue
            no = entrada
            while no is not None:       # no endereçamento aberto, `proximo` é sempre None
                yield no
                no = no.proximo

    # ------------------------------------------------------------------ colisões
    def _resolver_colisao_encadeamento(self, indice: int, chave, dado) -> bool:
        """Percorre a lista ligada do índice: se achar duplicata descarta; senão insere no fim."""
        no = self.tabela[indice]
        ultimo = None
        while no is not None:
            if self._eh_duplicata(no, chave, dado):
                self._registrar_duplicata(no, dado)
                return False
            ultimo = no
            no = no.proximo

        # Chaves distintas no mesmo índice -> colisão legítima
        self.colisoes += 1
        ultimo.proximo = Registro(chave, dado)
        self.num_elementos += 1
        return True

    def _resolver_colisao_aberto(self, indice_inicial: int, chave, dado) -> bool:
        """Sondagem linear com verificação de duplicatas ao longo do cluster."""
        primeiro_slot_removido = None

        for passo in range(self.capacidade):
            pos = self._posicao(indice_inicial, passo)
            entrada = self.tabela[pos]

            if entrada is None:
                destino = primeiro_slot_removido if primeiro_slot_removido is not None else pos
                self.tabela[destino] = Registro(chave, dado)
                self.num_elementos += 1
                if passo > 0:
                    self.colisoes += 1
                return True

            if entrada is self._REMOVIDO:
                if primeiro_slot_removido is None:
                    primeiro_slot_removido = pos
                continue

            if self._eh_duplicata(entrada, chave, dado):
                self._registrar_duplicata(entrada, dado)
                return False

        # Caso a tabela esteja cheia, tenta reaproveitar uma posição removida
        if primeiro_slot_removido is not None:
            self.tabela[primeiro_slot_removido] = Registro(chave, dado)
            self.num_elementos += 1
            self.colisoes += 1
            return True

        raise OverflowError("Tabela Hash cheia! Aumente a capacidade ou use limite_carga.")

    # ------------------------------------------------------------------ redimensionamento
    def _redimensionar(self) -> None:
        """Dobra a capacidade (próximo primo) e reinsere todos os registros."""
        antigos = list(self._registros())
        colisoes = self.colisoes

        self.capacidade = proximo_primo(2 * self.capacidade)
        self.tabela = [None] * self.capacidade
        self.num_elementos = 0
        for registro in antigos:
            self._inserir(registro.chave, registro.dado)

        self.colisoes = colisoes        # reinserir não conta como colisão nova
        self.redimensionamentos += 1

    # ------------------------------------------------------------------ operações públicas
    def _inserir(self, chave, dado) -> bool:
        """Inserção sem checar o limite de carga (usada por inserir e _redimensionar)."""
        indice = self._calcular_indice(chave)

        if self.metodo_colisao == "encadeamento":
            if self.tabela[indice] is None:
                self.tabela[indice] = Registro(chave, dado)
                self.num_elementos += 1
                return True
            return self._resolver_colisao_encadeamento(indice, chave, dado)

        # Método aberto
        if self.tabela[indice] is None:
            self.tabela[indice] = Registro(chave, dado)
            self.num_elementos += 1
            return True
        return self._resolver_colisao_aberto(indice, chave, dado)

    def inserir(self, chave, dado) -> bool:
        """
        Insere (chave, dado) na tabela.
        Retorna True se inserido, ou False se descartado por ser duplicata.
        """
        inserido = self._inserir(chave, dado)
        if (
            inserido
            and self.limite_carga is not None
            and self.fator_carga() > self.limite_carga
        ):
            self._redimensionar()
        return inserido

    def buscar(self, chave):
        """Busca e retorna o dado associado à chave, ou None se não existir."""
        indice = self._calcular_indice(chave)

        if self.metodo_colisao == "encadeamento":
            no = self.tabela[indice]
            while no is not None:
                if no.chave == chave:
                    return no.dado
                no = no.proximo
            return None

        # Método aberto
        for passo in range(self.capacidade):
            entrada = self.tabela[self._posicao(indice, passo)]
            if entrada is None:
                return None
            if entrada is not self._REMOVIDO and entrada.chave == chave:
                return entrada.dado
        return None

    def remover(self, chave) -> bool:
        """Remove o registro correspondente à chave. Retorna True se removido."""
        indice = self._calcular_indice(chave)

        if self.metodo_colisao == "encadeamento":
            anterior = None
            no = self.tabela[indice]
            while no is not None:
                if no.chave == chave:
                    if anterior is None:
                        self.tabela[indice] = no.proximo    # era a cabeça da lista
                    else:
                        anterior.proximo = no.proximo
                    self.num_elementos -= 1
                    return True
                anterior = no
                no = no.proximo
            return False

        # Método aberto
        for passo in range(self.capacidade):
            pos = self._posicao(indice, passo)
            entrada = self.tabela[pos]
            if entrada is None:
                return False
            if entrada is not self._REMOVIDO and entrada.chave == chave:
                self.tabela[pos] = self._REMOVIDO
                self.num_elementos -= 1
                return True
        return False

    def fator_carga(self) -> float:
        return self.num_elementos / self.capacidade

    def obter_todos_registros(self) -> list:
        """Retorna uma lista com todos os registros únicos armazenados na tabela."""
        return [registro.dado for registro in self._registros()]

    def distribuicao(self):
        """Retorna (posicoes_ocupadas, maior_sequencia), para avaliar a função de hash.

        - encadeamento: posições com ao menos 1 registro e o tamanho da maior cadeia;
        - aberto: posições ocupadas e o maior bloco contíguo de posições não vazias (cluster).
        """
        ocupadas = 0
        maior = 0
        if self.metodo_colisao == "encadeamento":
            for entrada in self.tabela:
                if entrada is None:
                    continue
                ocupadas += 1
                tamanho = 0
                no = entrada
                while no is not None:
                    tamanho += 1
                    no = no.proximo
                maior = max(maior, tamanho)
        else:
            corrente = 0
            for entrada in self.tabela:
                if entrada is None:
                    corrente = 0
                    continue
                corrente += 1
                maior = max(maior, corrente)
                if entrada is not self._REMOVIDO:
                    ocupadas += 1
        return ocupadas, maior
