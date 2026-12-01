"""Interface interativa no terminal para explorar grafos, buscas e armazenamentos.

Casos de uso demonstrados:
1. Rede de Relacionamento (Grafo simples não direcionado)
2. Mapa de Ruas de Botafogo (Digrafo ponderado em metros)
3. Autômato de Ponto Flutuante / Notação Científica (Multigrafo direcionado)
4. Diagrama MER de Logística (Hipergrafo)
"""

from __future__ import annotations

import math
from typing import Callable, Optional

from armazenamentos import (
    ListaAdjacencia,
    ListaArestas,
    MatrizAdjacencia,
    MatrizIncidencia,
)
from estruturas_base import ArmazenamentoBase
from seletor import (
    comparar_armazenamentos,
    executar_busca,
    obter_resumo_custo_estrutura,
    recomendar_armazenamento,
)
from tipos_grafos import Digrafo, Grafo, GrafoBase, Hipergrafo, Multigrafo


def _ler_opcao(prompt: str, opcoes_validas: set[str]) -> str:
    """Lê uma opção válida do usuário no terminal."""
    while True:
        escolha = input(prompt).strip()
        if escolha in opcoes_validas:
            return escolha
        print(f"Opção inválida. Escolha entre: {', '.join(sorted(opcoes_validas))}.")


def _escolher_vertice(
    prompt: str, validos: list[str], padrao: str
) -> str:
    """Solicita uma chave de vértice válida, aceitando Enter para o valor padrão."""
    mapa_lower = {v.lower(): v for v in validos}
    while True:
        entrada = input(f"{prompt} [padrão: {padrao}]: ").strip()
        if not entrada:
            return padrao
        if entrada in validos:
            return entrada
        if entrada.lower() in mapa_lower:
            return mapa_lower[entrada.lower()]
        print(f"Vértice inválido. Opções: {', '.join(validos)}")


def _escolher_algoritmo_e_alertar(ponderado: bool) -> str:
    """Pergunta o algoritmo desejado e alerta caso a escolha seja subótima."""
    print("\nQual algoritmo deseja usar?")
    print("[0] Auto (Recomendado)")
    print("[1] BFS")
    print("[2] DFS")
    print("[3] Dijkstra")
    opcao = _ler_opcao("Algoritmo: ", {"0", "1", "2", "3"})

    mapa = {"0": "auto", "1": "bfs", "2": "dfs", "3": "dijkstra"}
    algoritmo = mapa[opcao]

    if not ponderado:
        if algoritmo == "dfs":
            print(
                "\n[ALERTA] Algoritmo subótimo: em grafos sem pesos variados, a DFS "
                "não garante o caminho com menor número de saltos (a BFS é ótima)."
            )
        elif algoritmo == "dijkstra":
            print(
                "\n[ALERTA] Algoritmo subótimo em eficiência: todas as arestas têm peso "
                "igual; Dijkstra encontra o menor caminho, mas adiciona o custo logarítmico "
                "do heap (log V) em comparação à BFS."
            )
    else:
        if algoritmo == "bfs":
            print(
                "\n[ALERTA] Algoritmo subótimo: a BFS minimiza apenas a quantidade de "
                "cruzamentos e ignora as distâncias em metros (Dijkstra é o ideal)."
            )
        elif algoritmo == "dfs":
            print(
                "\n[ALERTA] Algoritmo subótimo: a DFS não considera as distâncias em "
                "metros nem garante o menor trajeto."
            )

    return algoritmo


def _escolher_estrategia_armazenamento(
    tipo_grafo: type[GrafoBase],
    num_vertices: int,
    num_arestas: int,
) -> Optional[type[ArmazenamentoBase]]:
    """Pergunta a estratégia de armazenamento (ou ``None`` para comparar todas)."""
    rec_cls, rec_just = recomendar_armazenamento(tipo_grafo, num_vertices, num_arestas)
    print("\nQual armazenamento deseja usar?")
    print(f"[0] Auto (Recomendado: {rec_cls.__name__})")
    print("[1] Lista de Adjacência")
    print("[2] Lista de Arestas")
    print("[3] Matriz de Adjacência")
    print("[4] Matriz de Incidência")
    print("[5] Comparar todas as 4 estruturas lado a lado")

    opcao = _ler_opcao("Armazenamento: ", {"0", "1", "2", "3", "4", "5"})
    if opcao == "0":
        print(f"Recomendação automática: {rec_just}")
        return rec_cls
    if opcao == "5":
        return None

    mapa: dict[str, type[ArmazenamentoBase]] = {
        "1": ListaAdjacencia,
        "2": ListaArestas,
        "3": MatrizAdjacencia,
        "4": MatrizIncidencia,
    }
    return mapa[opcao]


def _exibir_resultado_busca(resultado: dict[str, object], unidade: str) -> None:
    """Imprime de forma legível o resultado retornado por ``executar_busca``."""
    caminho = resultado["caminho"]
    custo = resultado["custo_total"]
    print("\n--- Resultado da Busca ---")
    print(f"Algoritmo usado : {str(resultado['algoritmo']).upper()}")
    print(f"Complexidade    : {resultado['complexidade']}")
    print(f"Justificativa   : {resultado['justificativa']}")
    if caminho:
        print(f"Caminho         : {' -> '.join(str(c) for c in caminho)}")
        print(f"Custo total     : {custo:.4g} {unidade}")
    else:
        print("Caminho         : Destino inalcançável")
        print(f"Custo total     : {math.inf}")
    print(f"Tempo execução  : {resultado['tempo_ms']:.4f} ms")


def _exibir_estrutura_caso(
    vertices: list[str],
    arestas: list[tuple[object, ...]],
    ponderado: bool,
) -> None:
    """Apresenta de forma visual no terminal a rede ou mapa de ruas antes da busca."""
    if not ponderado:
        adjacencias: dict[str, list[str]] = {v: [] for v in vertices}
        for u, v in arestas:
            adjacencias[str(u)].append(str(v))
            adjacencias[str(v)].append(str(u))
        print("\n--- Mapa da Rede de Relacionamento ---")
        for v in vertices:
            amigos = ", ".join(adjacencias[v]) if adjacencias[v] else "(sem conexões)"
            print(f"  {v:<10} <-> {amigos}")
        return

    print("\n--- Mapa Viário de Botafogo (Mão Única -> / Mão Dupla <->) ---")
    pares_dir = {(str(a[0]), str(a[1])) for a in arestas}
    exibidos: set[tuple[str, str]] = set()
    for aresta in arestas:
        u, v, dist = str(aresta[0]), str(aresta[1]), float(aresta[2])
        if (u, v) in exibidos:
            continue
        if (v, u) in pares_dir:
            seta = "<->"
            exibidos.add((u, v))
            exibidos.add((v, u))
        else:
            seta = " ->"
            exibidos.add((u, v))
        print(f"  {u:<30} {seta} {v:<30} ({dist:.0f} m)")


def _executar_caso_busca(
    titulo: str,
    classe_grafo: Callable[[ArmazenamentoBase], GrafoBase],
    tipo_para_recomendacao: type[GrafoBase],
    vertices: list[str],
    arestas: list[tuple[object, ...]],
    inicio_padrao: str,
    objetivo_padrao: str,
    ponderado: bool,
    unidade_custo: str,
) -> None:
    """Fluxo compartilhado de seleção dinâmica para os Casos 1 e 2."""
    print(f"\n=== {titulo} ===")
    _exibir_estrutura_caso(vertices, arestas, ponderado=ponderado)
    print("\nVértices disponíveis:", ", ".join(vertices))
    inicio = _escolher_vertice("Origem", vertices, inicio_padrao)
    objetivo = _escolher_vertice("Destino", vertices, objetivo_padrao)

    algoritmo = _escolher_algoritmo_e_alertar(ponderado=ponderado)
    arm_cls = _escolher_estrategia_armazenamento(
        tipo_para_recomendacao, len(vertices), len(arestas)
    )

    if arm_cls is None:
        print("\nComparando todas as 4 estruturas lado a lado...")
        comparar_armazenamentos(
            classe_grafo, vertices, arestas, inicio, objetivo, algoritmo=algoritmo
        )
        return

    grafo = classe_grafo(arm_cls())
    for v in vertices:
        grafo.adicionar_vertice(v)
    for aresta in arestas:
        if len(aresta) == 2:
            grafo.adicionar_aresta(aresta[0], aresta[1])
        else:
            grafo.adicionar_aresta(aresta[0], aresta[1], peso=float(aresta[2]))

    print(f"\nArmazenamento selecionado: {arm_cls.__name__}")
    resultado = executar_busca(grafo, inicio, objetivo, algoritmo=algoritmo)
    _exibir_resultado_busca(resultado, unidade=unidade_custo)


def caso_1_rede_relacionamento() -> None:
    """Caso 1: Rede de Relacionamento universitária com 10 participantes (Grafo)."""
    participantes = [
        "Ana",
        "Bruno",
        "Carla",
        "Diego",
        "Elena",
        "Fabio",
        "Giovana",
        "Henrique",
        "Igor",
        "Julia",
    ]
    conexoes: list[tuple[object, ...]] = [
        ("Ana", "Bruno"),
        ("Ana", "Carla"),
        ("Bruno", "Diego"),
        ("Carla", "Elena"),
        ("Diego", "Fabio"),
        ("Elena", "Fabio"),
        ("Elena", "Giovana"),
        ("Fabio", "Henrique"),
        ("Giovana", "Igor"),
        ("Henrique", "Julia"),
        ("Igor", "Julia"),
    ]
    _executar_caso_busca(
        titulo="Caso 1: Rede de Relacionamento (Liga Universitária)",
        classe_grafo=Grafo,
        tipo_para_recomendacao=Grafo,
        vertices=participantes,
        arestas=conexoes,
        inicio_padrao="Ana",
        objetivo_padrao="Julia",
        ponderado=False,
        unidade_custo="apresentação(ões)",
    )


def caso_2_mapa_botafogo() -> None:
    """Caso 2: Mapa viário simplificado de Botafogo (RJ) com 8 cruzamentos (Digrafo)."""
    cruzamentos = [
        "Metro_Botafogo",
        "Voluntarios_x_Nelson_Mandela",
        "Sao_Clemente_x_Mena_Barreto",
        "Praia_Botafogo_x_Voluntarios",
        "Real_Grandeza_x_Mena_Barreto",
        "Bambina_x_Marques_Abrantes",
        "Praia_Botafogo_x_Farani",
        "Praca_Nicarágua",
    ]
    ruas: list[tuple[object, ...]] = [
        ("Metro_Botafogo", "Voluntarios_x_Nelson_Mandela", 180.0),
        ("Voluntarios_x_Nelson_Mandela", "Metro_Botafogo", 180.0),
        ("Metro_Botafogo", "Sao_Clemente_x_Mena_Barreto", 320.0),
        ("Voluntarios_x_Nelson_Mandela", "Praia_Botafogo_x_Voluntarios", 450.0),
        ("Voluntarios_x_Nelson_Mandela", "Real_Grandeza_x_Mena_Barreto", 260.0),
        ("Sao_Clemente_x_Mena_Barreto", "Real_Grandeza_x_Mena_Barreto", 210.0),
        ("Real_Grandeza_x_Mena_Barreto", "Sao_Clemente_x_Mena_Barreto", 210.0),
        ("Sao_Clemente_x_Mena_Barreto", "Bambina_x_Marques_Abrantes", 290.0),
        ("Real_Grandeza_x_Mena_Barreto", "Bambina_x_Marques_Abrantes", 240.0),
        ("Praia_Botafogo_x_Voluntarios", "Praia_Botafogo_x_Farani", 600.0),
        ("Bambina_x_Marques_Abrantes", "Praia_Botafogo_x_Farani", 220.0),
        ("Praia_Botafogo_x_Farani", "Praca_Nicarágua", 350.0),
        ("Praca_Nicarágua", "Praia_Botafogo_x_Farani", 350.0),
        ("Praia_Botafogo_x_Voluntarios", "Praca_Nicarágua", 1100.0),
    ]
    _executar_caso_busca(
        titulo="Caso 2: Mapa de Ruas de Botafogo (Rio de Janeiro)",
        classe_grafo=Digrafo,
        tipo_para_recomendacao=Digrafo,
        vertices=cruzamentos,
        arestas=ruas,
        inicio_padrao="Metro_Botafogo",
        objetivo_padrao="Praca_Nicarágua",
        ponderado=True,
        unidade_custo="metros",
    )


def construir_automato_ponto_flutuante(
    armazenamento: Optional[ArmazenamentoBase] = None,
) -> Multigrafo:
    """Constrói o autômato (Multigrafo direcionado) de notação científica (q0..q8)."""
    if armazenamento is None:
        armazenamento = ListaAdjacencia()

    automato = Multigrafo(armazenamento, direcionado=True)
    for i in range(9):
        automato.adicionar_vertice(f"q{i}", eh_final=(i == 8))

    digitos = [str(d) for d in range(10)]
    sinais = ["+", "-"]
    expoentes = ["e", "E"]

    transicoes: list[tuple[str, str, list[str]]] = [
        ("q0", "q1", sinais),
        ("q0", "q2", digitos),
        ("q0", "q3", ["."]),
        ("q1", "q2", digitos),
        ("q1", "q3", ["."]),
        ("q2", "q2", digitos),
        ("q2", "q4", ["."]),
        ("q2", "q6", expoentes),
        ("q3", "q5", digitos),
        ("q4", "q5", digitos),
        ("q4", "q6", expoentes),
        ("q5", "q5", digitos),
        ("q5", "q6", expoentes),
        ("q6", "q7", sinais),
        ("q6", "q8", digitos),
        ("q7", "q8", digitos),
        ("q8", "q8", digitos),
    ]

    for origem, destino, simbolos in transicoes:
        for simbolo in simbolos:
            automato.adicionar_aresta(origem, destino, rotulo=simbolo)

    return automato


def validar_notacao_cientifica(automato: Multigrafo, texto: str) -> bool:
    """Percorre o autômato caractere a caractere a partir de ``q0``."""
    if not texto:
        return False

    estado_atual = automato.obter_vertice("q0")
    for caractere in texto:
        proximo = None
        for aresta in automato.obter_arestas_saida(estado_atual):
            if aresta.rotulo == caractere:
                proximo = aresta.destino
                break
        if proximo is None:
            return False
        estado_atual = proximo

    return estado_atual.eh_final


def caso_3_automato_ponto_flutuante() -> None:
    """Caso 3: Autômato de Ponto Flutuante (Notação Científica)."""
    print("\n=== Caso 3: Autômato de Ponto Flutuante (Multigrafo Direcionado) ===")
    rec_cls, rec_just = recomendar_armazenamento("automato", 9, 103)
    print(f"Recomendação: {rec_just}")
    print("[0] Auto (Lista de Adjacência)")
    print("[1] Matriz de Adjacência")
    print("[2] Lista de Arestas")
    print("[3] Matriz de Incidência")
    opcao_arm = _ler_opcao("Armazenamento: ", {"0", "1", "2", "3"})

    mapa_arm: dict[str, type[ArmazenamentoBase]] = {
        "0": rec_cls,
        "1": MatrizAdjacencia,
        "2": ListaArestas,
        "3": MatrizIncidencia,
    }
    arm_cls = mapa_arm[opcao_arm]
    arm_inst = arm_cls()
    automato = construir_automato_ponto_flutuante(arm_inst)
    custos = obter_resumo_custo_estrutura(arm_inst, "automato")
    print(f"\nAutômato instanciado com {arm_cls.__name__} ({len(automato.obter_todas_arestas())} transições).")
    print(f"Custo de espaço : {custos['espaco']}")
    print(f"Custo validação : {custos['operacao']}")

    exemplos = [
        ("1e5", True),
        ("-2.5E+10", True),
        (".5e-3", True),
        ("+0.0e0", True),
        ("3.e2", True),
        ("123", False),
        ("1.23", False),
        ("1e", False),
        ("1e+", False),
        (".e5", False),
        ("+-1e2", False),
        ("", False),
    ]

    while True:
        print("\n[1] Rodar bateria de exemplos válidos/inválidos")
        print("[2] Digitar string personalizada")
        print("[0] Voltar ao Menu Principal")
        sub = _ler_opcao("Escolha: ", {"0", "1", "2"})

        if sub == "0":
            break
        if sub == "1":
            print("\n--- Bateria de Testes ---")
            for texto, esperado in exemplos:
                obtido = validar_notacao_cientifica(automato, texto)
                status = "ACEITA" if obtido else "REJEITADA"
                ok = "OK" if obtido == esperado else "FALHA"
                print(f"{texto!r:<12} -> {status:<10} (esperado: {'ACEITA' if esperado else 'REJEITADA'}) [{ok}]")
        else:
            entrada = input("Digite o literal para validar: ")
            aceita = validar_notacao_cientifica(automato, entrada)
            print(f"Resultado para {entrada!r}: {'ACEITA (válido)' if aceita else 'REJEITADA (inválido)'}")


def caso_4_diagrama_mer() -> None:
    """Caso 4: Diagrama MER de Logística usando Hipergrafo."""
    print("\n=== Caso 4: Diagrama MER de Logística (Hipergrafo) ===")
    entidades = ["Motorista", "Veiculo", "Rota", "CentroDistribuicao", "Carga"]
    rec_cls, rec_just = recomendar_armazenamento(Hipergrafo, len(entidades), 2)
    print(f"Recomendação: {rec_just}")
    print("[0] Auto (Matriz de Incidência)")
    print("[1] Lista de Arestas")
    opcao = _ler_opcao("Armazenamento: ", {"0", "1"})

    arm: ArmazenamentoBase = rec_cls() if opcao == "0" else ListaArestas()
    hipergrafo = Hipergrafo(arm)

    for entidade in entidades:
        hipergrafo.adicionar_vertice(entidade)

    hipergrafo.adicionar_aresta(
        vertices=["Motorista", "Veiculo", "Rota", "Carga"],
        rotulo="Despacho",
    )
    hipergrafo.adicionar_aresta(
        vertices=["Veiculo", "CentroDistribuicao", "Rota"],
        rotulo="AlocacaoFrota",
    )

    custos = obter_resumo_custo_estrutura(arm, "hipergrafo")
    print(f"\nArmazenamento usado: {type(arm).__name__}")
    print(f"Custo de espaço   : {custos['espaco']}")
    print(f"Custo de consulta : {custos['operacao']}")
    arestas = hipergrafo.obter_todas_arestas()

    if isinstance(arm, MatrizIncidencia):
        rotulos_col = [a.rotulo or f"H{i}" for i, a in enumerate(arestas)]
        cabecalho = f"{'Entidade':<20} | " + " | ".join(f"{r:^14}" for r in rotulos_col)
        print("-" * len(cabecalho))
        print(cabecalho)
        print("-" * len(cabecalho))
        for entidade, linha in zip(arm.vertices_ordenados, arm.matriz):
            celulas = " | ".join(f"{val:^14}" for val in linha)
            print(f"{str(entidade.chave):<20} | {celulas}")
        print("-" * len(cabecalho))
    else:
        print("\n--- Hiperarestas Registradas (ListaArestas) ---")
        for aresta in arestas:
            nomes = ", ".join(str(v.chave) for v in (aresta.vertices or []))
            print(f"- {aresta.rotulo} (aridade {len(aresta.vertices or [])}): [{nomes}]")

    print("\n--- Vizinhança por Entidade ---")
    for entidade in entidades:
        viz = [str(v.chave) for v in hipergrafo.obter_vizinhos(entidade)]
        print(f"{entidade:<20}: {', '.join(viz)}")


def main() -> None:
    """Loop principal do menu interativo no terminal."""
    while True:
        print("\n" + "=" * 54)
        print(" SISTEMA DE GRAFOS, AUTÔMATOS E HIPERGRAFOS ")
        print("=" * 54)
        print("[1] Rede de Relacionamento (Grafo)")
        print("[2] Mapa de Ruas de Botafogo (Digrafo)")
        print("[3] Autômato de Ponto Flutuante (Multigrafo direcionado)")
        print("[4] Diagrama MER de Logística (Hipergrafo)")
        print("[0] Sair")

        try:
            opcao = _ler_opcao("Escolha uma opção: ", {"0", "1", "2", "3", "4"})
        except (EOFError, KeyboardInterrupt):
            print("\nEncerrando...")
            break

        if opcao == "0":
            print("Encerrando. Até mais!")
            break
        elif opcao == "1":
            caso_1_rede_relacionamento()
        elif opcao == "2":
            caso_2_mapa_botafogo()
        elif opcao == "3":
            caso_3_automato_ponto_flutuante()
        elif opcao == "4":
            caso_4_diagrama_mer()


if __name__ == "__main__":
    main()