"""Funções de hashing (escrutínio) para a TabelaHash.

Todas seguem a mesma assinatura  f(chave, m) -> índice em [0, m),
então qualquer uma pode ser passada em TabelaHash(funcao_hash=...).

Primeiro a chave vira um inteiro (chave_para_inteiro); depois cada método
mapeia esse inteiro para uma posição da tabela.
"""
import random

# Primo de Mersenne 2^61 - 1: as chaves convertidas ficam sempre em [0, MODULO).
MODULO = (1 << 61) - 1
MASCARA_64 = (1 << 64) - 1


def chave_para_inteiro(chave) -> int:
    """Converte chaves inteiras ou strings (ex.: CPF, DRE, e-mail, ID) em inteiro em [0, MODULO).

    - int -> valor absoluto;
    - string só de dígitos ASCII (ex.: "123045678") -> o número correspondente;
    - qualquer outro texto -> hash polinomial (base 31), reduzido módulo 2^61 - 1 a cada passo,
      para o valor nunca crescer sem limite (strings longas).

    Chaves diferentes podem gerar o mesmo inteiro; isso é apenas uma colisão, resolvida
    na tabela comparando as chaves originais.
    """
    if isinstance(chave, int):
        return abs(chave) % MODULO

    texto = str(chave).strip()
    if texto.isascii() and texto.isdigit():
        return int(texto) % MODULO

    valor = 0
    for caractere in texto:
        valor = (valor * 31 + ord(caractere)) % MODULO
    return valor


def hash_divisao(chave, m: int) -> int:
    """Método da Divisão: h(k) = k mod m.  Use m primo (longe de potências de 2 e de 10)."""
    return chave_para_inteiro(chave) % m


def hash_multiplicacao(chave, m: int, a: float = 0.6180339887498949) -> int:
    """Método da Multiplicação de Knuth: h(k) = floor(m * frac(k * A)),  A = (raiz(5) - 1) / 2.

    Não depende de m ser primo. A parte fracionária é calculada em ponto fixo de 64 bits,
    com inteiros (exato). Em float ela se perde quando k*A passa de 2^53 (strings com ~9 ou
    mais letras, ids com 13+ dígitos) e o hash degenera para poucos índices, ou sempre 0.
    """
    k = chave_para_inteiro(chave)
    a_fixo = int(a * (1 << 64))               # A * 2^64 (multiplicar por potência de 2 é exato)
    fracao = (k * a_fixo) & MASCARA_64        # frac(k*A) * 2^64
    return (fracao * m) >> 64                 # floor(m * frac(k*A))


def hash_meio_quadrado(chave, m: int) -> int:
    """Método do Meio-Quadrado: eleva k ao quadrado e extrai os dígitos centrais.

    Extrai r dígitos, com r = nº de dígitos de (m - 1), para poder alcançar todos os índices.
    """
    k = chave_para_inteiro(chave)
    quadrado = str(k * k)
    r = len(str(m - 1))
    inicio = max(0, (len(quadrado) - r) // 2)
    return int(quadrado[inicio:inicio + r]) % m


def hash_dobra(chave, m: int, tamanho_bloco: int = None) -> int:
    """Método da Dobra (enlaçamento): fatia os dígitos da chave em blocos e soma os blocos.

    Por padrão o bloco tem r dígitos, com r = nº de dígitos de (m - 1), para a soma
    poder alcançar todos os índices.
    """
    digitos = str(chave_para_inteiro(chave))
    if tamanho_bloco is None:
        tamanho_bloco = len(str(m - 1))
    soma = 0
    for i in range(0, len(digitos), tamanho_bloco):
        soma += int(digitos[i:i + tamanho_bloco])
    return soma % m


def hash_extracao(chave, m: int, posicoes=None) -> int:
    """Método da Extração: usa só alguns dígitos da chave e descarta os pouco variáveis
    (ex.: prefixo constante de um DRE ou CPF).

    `posicoes`: índices dos dígitos a usar (negativos contam a partir do fim).
    Padrão: os r últimos dígitos, com r = nº de dígitos de (m - 1).
    """
    digitos = str(chave_para_inteiro(chave))
    if posicoes is None:
        posicoes = range(-len(str(m - 1)), 0)
    escolhidos = "".join(digitos[p] for p in posicoes if -len(digitos) <= p < len(digitos))
    return int(escolhidos) % m if escolhidos else 0


def hash_raiz(chave, m: int, base: int = 11) -> int:
    """Transformação de raiz: lê os dígitos decimais da chave como se fossem de outra base
    (por padrão, base 11) e aplica o resto da divisão por m."""
    valor = 0
    for digito in str(chave_para_inteiro(chave)):
        valor = (valor * base + int(digito)) % m
    return valor


def criar_hash_universal(p: int = MODULO, semente=None):
    """Cria uma função do Hashing Universal (Carter-Wegman): h(k) = ((a*k + b) mod p) mod m.

    A universalidade vem de sortear a em [1, p-1] e b em [0, p-1] UMA vez, ao criar a função;
    depois ela é determinística (a mesma h precisa ser usada para inserir e para buscar).
    p deve ser primo e maior que qualquer chave (as chaves são reduzidas módulo p).
    Passe `semente` para reproduzir o mesmo sorteio.
    """
    gerador = random.Random(semente)
    a = gerador.randrange(1, p)
    b = gerador.randrange(0, p)

    def hash_universal(chave, m: int) -> int:
        k = chave_para_inteiro(chave) % p
        return ((a * k + b) % p) % m

    return hash_universal


# Função universal pronta para uso (semente fixa => resultados reproduzíveis).
hash_universal = criar_hash_universal(semente=42)
