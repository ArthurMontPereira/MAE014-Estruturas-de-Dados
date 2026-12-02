"""Deduplicação de datasets CSV com Tabela Hash.

Para usar o seu próprio CSV:
    deduplicar_csv("meu.csv", "meu_limpo.csv", "NOME_DA_COLUNA_CHAVE",
                   funcao_hash=hash_divisao, delimitador=";", encoding="latin-1")
"""
import csv
import os
import random
import time

from tabela_hash import TabelaHash
from funcoes_hash import (
    hash_divisao,
    hash_multiplicacao,
    hash_meio_quadrado,
    hash_dobra,
    hash_extracao,
    hash_raiz,
    hash_universal,
)

FUNCOES = [
    ("Divisão", hash_divisao),
    ("Multiplicação", hash_multiplicacao),
    ("Meio-Quadrado", hash_meio_quadrado),
    ("Dobra", hash_dobra),
    ("Extração", hash_extracao),
    ("Raiz", hash_raiz),
    ("Universal", hash_universal),
]


# ---------------------------------------------------------------------- dados de teste
def gerar_csv_exemplo(caminho: str):
    """Cria um dataset .CSV de exemplo com registros duplicados para testes."""
    cabecalho = ["DRE", "Nome", "Curso", "Ano_Ingresso"]
    linhas = [
        ["123045678", "Ana Silva", "Matematica Aplicada", "2024"],
        ["123098765", "Bruno Costa", "Ciencia da Computacao", "2023"],
        ["123045678", "Ana Silva", "Matematica Aplicada", "2024"],  # Duplicata
        ["124011223", "Carla Mendes", "Estatistica", "2024"],
        ["122055443", "Diego Rocha", "Matematica Aplicada", "2022"],
        ["123098765", "Bruno Costa", "Ciencia da Computacao", "2023"],  # Duplicata
        ["125077889", "Elena Martins", "Engenharia de Producao", "2025"],
        ["121033221", "Felipe Alves", "Fisica", "2021"],
        ["124011223", "Carla Mendes", "Estatistica", "2024"],  # Duplicata
        ["126099001", "Gabriela Lima", "Matematica Aplicada", "2026"],
    ]
    with open(caminho, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(cabecalho)
        writer.writerows(linhas)


def gerar_linhas_sinteticas(n_unicos: int, n_duplicatas: int, semente: int = 7):
    """Gera, em memória, linhas [DRE, Nome, Curso, Ano]: n_unicos registros distintos
    (DRE aleatório de 9 dígitos) mais n_duplicatas cópias de registros já existentes."""
    rng = random.Random(semente)
    cursos = ["Matematica Aplicada", "Ciencia da Computacao", "Estatistica",
              "Fisica", "Engenharia de Producao"]
    dres = rng.sample(range(100_000_000, 1_000_000_000), n_unicos)
    linhas = [[str(dre), f"Aluno {i}", rng.choice(cursos), str(rng.randint(2015, 2026))]
              for i, dre in enumerate(dres)]
    linhas += [list(linha) for linha in rng.sample(linhas, n_duplicatas)]
    rng.shuffle(linhas)
    return linhas


# ---------------------------------------------------------------------- leitura e deduplicação
def ler_csv(arquivo: str, coluna_chave: str, delimitador: str = ",", encoding: str = "utf-8-sig"):
    """Lê o CSV e devolve (cabecalho, indice_da_chave, linhas).

    encoding="utf-8-sig" lê UTF-8 com ou sem BOM (o Excel costuma gravar com BOM).
    Para arquivos antigos, tente encoding="latin-1"; para ';' como separador, delimitador=";".
    """
    with open(arquivo, mode="r", newline="", encoding=encoding) as f:
        leitor = csv.reader(f, delimiter=delimitador)
        cabecalho = next(leitor, None)
        if cabecalho is None:
            raise ValueError(f"O arquivo '{arquivo}' está vazio.")

        nomes = [nome.strip() for nome in cabecalho]
        if coluna_chave not in nomes:
            raise ValueError(
                f"Coluna '{coluna_chave}' não encontrada. Colunas lidas: {nomes}. "
                f"Confira o delimitador (usado: {delimitador!r}) e o encoding."
            )
        indice_chave = nomes.index(coluna_chave)

        linhas = []
        for linha in leitor:
            if not linha:
                continue
            if len(linha) <= indice_chave:
                raise ValueError(f"Linha {leitor.line_num}: menos colunas que o cabeçalho.")
            linhas.append(linha)
    return cabecalho, indice_chave, linhas


def deduplicar_csv(
    arquivo_entrada: str,
    arquivo_saida,
    coluna_chave: str,
    funcao_hash=hash_divisao,
    capacidade: int = 101,
    metodo_colisao: str = "encadeamento",
    deduplicar_por: str = "chave",
    limite_carga=0.7,
    delimitador: str = ",",
    encoding: str = "utf-8-sig",
    preservar_ordem: bool = False,
) -> TabelaHash:
    """Lê o CSV, insere cada linha na Tabela Hash (deduplicando) e salva o CSV limpo.

    - A chave é o valor da coluna `coluna_chave`, sem espaços nas pontas.
    - Por padrão o arquivo de saída é o conteúdo da própria tabela (fica na ordem dos índices).
      Com preservar_ordem=True, cada linha é gravada na ordem original, quando inserir()
      devolve True (sem sort: continua O(n)); a tabela segue decidindo quem é duplicata.
    - arquivo_saida=None não grava nada (útil para medir). A saída é sempre UTF-8.
    """
    cabecalho, indice_chave, linhas = ler_csv(arquivo_entrada, coluna_chave, delimitador, encoding)

    tabela = TabelaHash(
        capacidade=capacidade,
        funcao_hash=funcao_hash,
        metodo_colisao=metodo_colisao,
        deduplicar_por=deduplicar_por,
        limite_carga=limite_carga,
    )

    unicas_na_ordem = []
    for linha in linhas:
        if tabela.inserir(linha[indice_chave].strip(), linha) and preservar_ordem:
            unicas_na_ordem.append(linha)

    registros_unicos = unicas_na_ordem if preservar_ordem else tabela.obter_todos_registros()

    if arquivo_saida:
        with open(arquivo_saida, mode="w", newline="", encoding="utf-8") as f:
            escritor = csv.writer(f, delimiter=delimitador)
            escritor.writerow(cabecalho)
            escritor.writerows(registros_unicos)

    return tabela


# ---------------------------------------------------------------------- comparativos
def comparar_funcoes(linhas, indice_chave: int, metodo: str, capacidade: int, limite_carga):
    """Insere as mesmas linhas com cada função de hash e imprime colisões, distribuição e tempo."""
    rotulo = "Maior cadeia" if metodo == "encadeamento" else "Maior cluster"
    print(f"{'Função':<14} | {'Únicos':>7} | {'Duplicatas':>10} | {'Colisões':>8} | "
          f"{rotulo:>12} | {'Carga':>5} | {'Tempo':>7}")
    for nome, funcao in FUNCOES:
        inicio = time.perf_counter()
        tabela = TabelaHash(
            capacidade=capacidade,
            funcao_hash=funcao,
            metodo_colisao=metodo,
            limite_carga=limite_carga,
        )
        for linha in linhas:
            tabela.inserir(linha[indice_chave].strip(), linha)
        tempo = time.perf_counter() - inicio
        _, maior = tabela.distribuicao()
        print(f"{nome:<14} | {tabela.num_elementos:>7} | {tabela.duplicatas_ignoradas:>10} | "
              f"{tabela.colisoes:>8} | {maior:>12} | {tabela.fator_carga():>5.2f} | {tempo:>6.3f}s")


if __name__ == "__main__":
    arquivo_bruto = "dataset_bruto.csv"
    arquivo_limpo = "dataset_deduplicado.csv"
    coluna_chave = "DRE"

    if not os.path.exists(arquivo_bruto):
        gerar_csv_exemplo(arquivo_bruto)

    # 1) Exemplo pequeno, capacidade fixa e pequena (sem redimensionar) para observar colisões
    _, idx, linhas = ler_csv(arquivo_bruto, coluna_chave)
    for metodo in ("encadeamento", "aberto"):
        print(f"\n=== EXEMPLO PEQUENO | {metodo} | capacidade fixa = 17 ===")
        comparar_funcoes(linhas, idx, metodo, capacidade=17, limite_carga=None)

    # 2) Dataset grande (sintético): comparativo de funções com redimensionamento automático
    linhas = gerar_linhas_sinteticas(n_unicos=50000, n_duplicatas=10000)
    for metodo in ("encadeamento", "aberto"):
        print(f"\n=== DATASET GRANDE | {len(linhas)} linhas | {metodo} | "
              f"capacidade inicial 101, limite de carga 0.7 ===")
        comparar_funcoes(linhas, 0, metodo, capacidade=101, limite_carga=0.7)

    # 3) Por que redimensionar? Capacidade fixa x redimensionamento (encadeamento, Divisão)
    print(f"\n=== POR QUE REDIMENSIONAR? | {len(linhas)} linhas | encadeamento | Divisão ===")
    for descricao, limite in (("capacidade fixa em 101", None), ("com redimensionamento", 0.7)):
        inicio = time.perf_counter()
        tabela = TabelaHash(capacidade=101, funcao_hash=hash_divisao, limite_carga=limite)
        for linha in linhas:
            tabela.inserir(linha[0], linha)
        tempo = time.perf_counter() - inicio
        print(f"{descricao:<24} | fator de carga {tabela.fator_carga():>7.2f} | {tempo:.3f}s")

    # 4) Resultado final no CSV de exemplo e teste rápido de busca e remoção
    th = deduplicar_csv(arquivo_bruto, arquivo_limpo, coluna_chave,
                        funcao_hash=hash_divisao, capacidade=17)
    print(f"\n=== RESULTADO: {arquivo_limpo} ===")
    print(f"Únicos: {th.num_elementos} | Duplicatas removidas: {th.duplicatas_ignoradas} | "
          f"Conflitos (mesma chave, dado diferente): {th.conflitos}")

    print("\n=== TESTE DE OPERAÇÕES BÁSICAS ===")
    print("Busca DRE 123045678:", th.buscar("123045678"))
    print("Removendo DRE 123045678:", th.remover("123045678"))
    print("Busca após remoção:", th.buscar("123045678"))
