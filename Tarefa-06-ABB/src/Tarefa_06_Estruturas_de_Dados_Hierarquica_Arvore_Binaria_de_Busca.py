from collections import deque
from typing import Iterable, Optional, Tuple
import os


# 1. CLASSE REGISTRO

class Registro:

    def __init__(self, cpf, nome, nascimento, chave_ordenacao="cpf"):
        self.cpf = cpf
        self.nome = nome
        self.nascimento = nascimento
        self.chave_ordenacao = chave_ordenacao

    def _valor_chave(self):
        return getattr(self, self.chave_ordenacao, self.cpf)

    def __lt__(self, outro):
        if not isinstance(outro, Registro):
            return NotImplemented
        return self._valor_chave() < outro._valor_chave()

    def __str__(self):
        return (
            f"CPF: {self.cpf} | "
            f"Nome: {self.nome} | "
            f"Nascimento: {self.nascimento}"
        )


# 2. CLASSE NO DO INDICE

class NoIndice:

    def __init__(self, chave, linha):
        self.chave = chave

        # Uma chave pode apontar para varias linhas
        self.linhas = [linha]

        self.esquerda = None
        self.direita = None


# 3. CLASSE ABB DE INDICE

class ABBIndice:

    def __init__(self, itens: Optional[Iterable[Tuple]] = None):
        self.raiz = None

        if itens is not None:
            for item in itens:
                if isinstance(item, tuple) and len(item) == 2:
                    chave, linha = item
                else:
                    chave, linha = item, 0
                self.inserir(chave, linha)

    # INSERCAO

    def inserir(self, chave, linha):

        if self.raiz is None:
            self.raiz = NoIndice(chave, linha)
            return

        atual = self.raiz

        while True:

            if chave < atual.chave:

                if atual.esquerda is None:
                    atual.esquerda = NoIndice(chave, linha)
                    return

                atual = atual.esquerda

            elif chave > atual.chave:

                if atual.direita is None:
                    atual.direita = NoIndice(chave, linha)
                    return

                atual = atual.direita

            else:
                # Chave repetida: adiciona outra linha
                if linha not in atual.linhas:
                    atual.linhas.append(linha)
                return

    # BUSCA

    def buscar(self, chave):

        atual = self.raiz

        while atual is not None:

            if chave == atual.chave:
                return atual.linhas

            elif chave < atual.chave:
                atual = atual.esquerda

            else:
                atual = atual.direita

        return None

    # REMOVER POR CHAVE

    def remover(self, chave):
        antes = self.buscar(chave)
        if antes is None:
            return False

        self.raiz = self._remover_no(self.raiz, chave)
        return True

    # REMOVER UMA REFERENCIA

    def remover_referencia(self, chave, linha):

        self.raiz, removido = self._remover_referencia(
            self.raiz, chave, linha
        )

        return removido

    def _remover_referencia(self, no, chave, linha):

        if no is None:
            return None, False

        if chave < no.chave:

            no.esquerda, removido = self._remover_referencia(
                no.esquerda, chave, linha
            )

            return no, removido

        elif chave > no.chave:

            no.direita, removido = self._remover_referencia(
                no.direita, chave, linha
            )

            return no, removido

        else:

            if linha not in no.linhas:
                return no, False

            no.linhas.remove(linha)

            # Ainda existem registros com essa chave
            if no.linhas:
                return no, True

            # O no ficou sem referencias: remove o no
            if no.esquerda is None:
                return no.direita, True

            if no.direita is None:
                return no.esquerda, True

            return self._substituir_por_sucessor(no), True

    # REMOVER NO COMPLETO

    def _remover_no(self, no, chave):

        if no is None:
            return None

        if chave < no.chave:
            no.esquerda = self._remover_no(
                no.esquerda, chave
            )

        elif chave > no.chave:
            no.direita = self._remover_no(
                no.direita, chave
            )

        else:

            if no.esquerda is None:
                return no.direita

            if no.direita is None:
                return no.esquerda

            no = self._substituir_por_sucessor(no)

        return no

    def _substituir_por_sucessor(self, no):
        sucessor = self._menor(no.direita)
        no.chave = sucessor.chave
        no.linhas = sucessor.linhas.copy()
        no.direita = self._remover_no(
            no.direita, sucessor.chave
        )
        return no

    # ENCONTRAR MENOR NO

    def _menor(self, no):

        while no.esquerda is not None:
            no = no.esquerda

        return no

    # PERCURSOS

    def pre_ordem(self):
        resultado = []

        def percorrer(no):
            if no is not None:
                resultado.append((no.chave, no.linhas.copy()))
                percorrer(no.esquerda)
                percorrer(no.direita)

        percorrer(self.raiz)
        return resultado

    def em_ordem(self):
        resultado = []

        def percorrer(no):
            if no is not None:
                percorrer(no.esquerda)
                resultado.append((no.chave, no.linhas.copy()))
                percorrer(no.direita)

        percorrer(self.raiz)
        return resultado

    def pos_ordem(self):
        resultado = []

        def percorrer(no):
            if no is not None:
                percorrer(no.esquerda)
                percorrer(no.direita)
                resultado.append((no.chave, no.linhas.copy()))

        percorrer(self.raiz)
        return resultado

    def em_largura(self):
        if self.raiz is None:
            return []

        resultado = []
        fila = deque([self.raiz])

        while fila:
            no = fila.popleft()
            resultado.append((no.chave, no.linhas.copy()))

            if no.esquerda is not None:
                fila.append(no.esquerda)
            if no.direita is not None:
                fila.append(no.direita)

        return resultado

    def em_profundidade(self, ordem="pre"):
        if ordem == "pre":
            return self.pre_ordem()
        elif ordem == "em":
            return self.em_ordem()
        elif ordem == "pos":
            return self.pos_ordem()
        else:
            raise ValueError("Ordem invalida. Use 'pre', 'em' ou 'pos'.")

    # LIMPAR ARVORE

    def limpar(self):

        def liberar(no):

            if no is not None:
                liberar(no.esquerda)
                liberar(no.direita)

                no.esquerda = None
                no.direita = None
                no.linhas.clear()

        liberar(self.raiz)
        self.raiz = None


# 4. CLASSE ARQUIVO INDEXADO

class ArquivoIndexado:

    # Largura fixa de cada campo em bytes
    LARGURAS = {
        "cpf": 11,
        "nome": 40,
        "nascimento": 10
    }

    CAMPOS = ["cpf", "nome", "nascimento"]

    def __init__(self, nome_arquivo="dados.txt"):

        self.nome_arquivo = nome_arquivo

        # Cada campo pode possuir sua propria ABB
        self.indices = {}

        # Tamanho fixo de cada registro
        self.tamanho_registro = (
            1 + 1 + 11 + 1 + 40 + 1 + 10 + 1
        )

        # Cria o arquivo caso nao exista
        if not os.path.exists(nome_arquivo):
            open(nome_arquivo, "wb").close()

    # CONVERTER REGISTRO PARA BYTES

    def _codificar(self, registro, ativo="1"):

        campos = [
            registro.cpf,
            registro.nome,
            registro.nascimento
        ]

        partes = [ativo.encode("ascii")]

        for campo, valor in zip(self.CAMPOS, campos):

            valor_bytes = str(valor).encode("utf-8")

            largura = self.LARGURAS[campo]

            if len(valor_bytes) > largura:
                raise ValueError(
                    f"Campo {campo} excedeu "
                    f"{largura} bytes."
                )

            partes.append(b"|")
            partes.append(
                valor_bytes.ljust(largura, b" ")
            )

        partes.append(b"\n")

        return b"".join(partes)

    # CONVERTER BYTES PARA REGISTRO

    def _decodificar(self, dados):

        if len(dados) != self.tamanho_registro:
            raise ValueError("Registro com tamanho invalido.")

        if dados[0:1] != b"1":
            return None

        partes = dados[:-1].split(b"|")

        cpf = partes[1].decode("utf-8").strip()
        nome = partes[2].decode("utf-8").strip()
        nascimento = partes[3].decode("utf-8").strip()

        return Registro(cpf, nome, nascimento)

    # RECUPERAR REGISTRO PELA LINHA

    def _ler_linha(self, linha):

        with open(self.nome_arquivo, "rb") as arquivo:

            posicao = linha * self.tamanho_registro

            arquivo.seek(posicao)

            dados = arquivo.read(self.tamanho_registro)

        if not dados:
            return None

        return self._decodificar(dados)

    # CRIAR INDICE PARA UM CAMPO

    def criar_indice(self, campo):

        if campo not in self.CAMPOS:
            raise ValueError("Campo inexistente.")

        indice = ABBIndice()

        with open(self.nome_arquivo, "rb") as arquivo:

            linha = 0

            while True:

                dados = arquivo.read(self.tamanho_registro)

                if not dados:
                    break

                if len(dados) != self.tamanho_registro:
                    raise ValueError("Arquivo com registro incompleto.")

                registro = self._decodificar(dados)

                if registro is not None:

                    chave = getattr(registro, campo)

                    indice.inserir(chave, linha)

                linha += 1

        self.indices[campo] = indice

    # INSERIR REGISTRO NO ARQUIVO

    def inserir(self, registro):

        # Verifica se o CPF ja existe
        if "cpf" in self.indices:

            if self.indices["cpf"].buscar(registro.cpf) is not None:
                print("CPF ja cadastrado.")
                return False

        dados = self._codificar(registro)

        with open(self.nome_arquivo, "ab") as arquivo:

            # Numero da linha antes de inserir
            linha = (
                arquivo.tell() // self.tamanho_registro
            )

            arquivo.write(dados)

        # Atualiza todos os indices existentes
        for campo, indice in self.indices.items():

            chave = getattr(registro, campo)

            indice.inserir(chave, linha)

        return True

    # BUSCAR REGISTRO

    def buscar(self, campo, chave):

        if campo not in self.indices:
            print("Indice nao foi criado para esse campo.")
            return []

        # Primeiro consulta a ABB
        linhas = self.indices[campo].buscar(chave)

        if linhas is None:
            print("Registro nao encontrado.")
            return []

        registros = []

        # Depois acessa o arquivo diretamente
        for linha in linhas:

            registro = self._ler_linha(linha)

            if registro is not None:
                registros.append(registro)
                print(registro)

        return registros

    # EXCLUIR REGISTRO PELO CPF

    def excluir(self, cpf):

        if "cpf" not in self.indices:
            print("Crie o indice de CPF primeiro.")
            return False

        linhas = self.indices["cpf"].buscar(cpf)

        if not linhas:
            print("Registro nao encontrado.")
            return False

        # CPF deve ser unico
        linha = linhas[0]

        registro = self._ler_linha(linha)

        if registro is None:
            return False

        # Marca a linha como excluida
        dados = b"0" + b" " * (
            self.tamanho_registro - 2
        ) + b"\n"

        with open(self.nome_arquivo, "r+b") as arquivo:

            posicao = linha * self.tamanho_registro

            arquivo.seek(posicao)
            arquivo.write(dados)

        # Remove a referencia de todos os indices
        for campo, indice in self.indices.items():

            chave = getattr(registro, campo)

            indice.remover_referencia(chave, linha)

        return True

    # GERAR ARQUIVO ORDENADO

    def gerar_ordenado(self, campo, nome_saida=None):

        if campo not in self.indices:
            print("Indice nao encontrado.")
            return False

        if nome_saida is None:
            nome_saida = f"ordenado_{campo}.txt"

        indice = self.indices[campo]

        with open(nome_saida, "wb") as saida:

            # Percurso em ordem da ABB
            for chave, linhas in indice.em_ordem():

                for linha in linhas:

                    registro = self._ler_linha(linha)

                    if registro is not None:

                        dados = self._codificar(registro)

                        saida.write(dados)

        print("Arquivo ordenado criado:", nome_saida)

        return True

    # MOSTRAR INDICES

    def mostrar_indices(self):

        for campo, indice in self.indices.items():

            print(f"\nIndice por {campo}:")

            for chave, linhas in indice.em_ordem():

                print(f"Chave: {chave} | Linhas: {linhas}")

    # ENCERRAR / LIMPAR INDICES

    def limpar_indices(self):

        for indice in self.indices.values():
            indice.limpar()

        self.indices.clear()
