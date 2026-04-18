"""
Comparador de algoritmos de busca para o problema de manufatura.
Executa múltiplos algoritmos e coleta métricas.
"""
import csv
import time
import tracemalloc
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field

from simpleai.search import (
    breadth_first,
    depth_first,
    uniform_cost,
    greedy,
    astar,
)
from simpleai.search.viewers import BaseViewer

from problema import ProblemaManufatura, Instancia, Estado


def ler_resultados(caminho_csv: str) -> List[Dict]:
    """Lê resultados do arquivo CSV."""
    resultados = []

    with open(caminho_csv, 'r') as f:
        reader = csv.DictReader(f)
        for linha in reader:
            linha['makespan'] = float(linha['makespan']) if linha['makespan'] else None
            linha['tempo_cpu'] = float(linha['tempo_cpu'])
            linha['nos_expandidos'] = int(linha['nos_expandidos'])
            linha['profundidade'] = int(linha['profundidade'])
            linha['nos_gerados'] = int(linha['nos_gerados'])
            resultados.append(linha)

    return resultados


@dataclass
class Resultado:
    """Resultado de uma execução de algoritmo."""
    algoritmo: str
    instancia: str
    sucesso: bool
    makespan: Optional[float] = None
    tempo_cpu: float = 0.0
    nos_expandidos: int = 0
    profundidade: int = 0
    nos_gerados: int = 0
    mensagem_erro: str = ""


ALGORITMOS = {
    "BFS": breadth_first,
    "DFS": depth_first,
    "UCS": uniform_cost,
    "Gulosa": greedy,
    "A*": astar,
}


def executar_algoritmo(
    problema: ProblemaManufatura,
    nome_algoritmo: str,
    nome_instancia: str,
    verbose: bool = False
) -> Resultado:
    """Executa um algoritmo de busca e retorna o resultado."""
    
    if nome_algoritmo not in ALGORITMOS:
        return Resultado(
            algoritmo=nome_algoritmo,
            instancia=nome_instancia,
            sucesso=False,
            mensagem_erro=f"Algoritmo '{nome_algoritmo}' não encontrado"
        )

    algoritmo = ALGORITMOS[nome_algoritmo]

    viewer = BaseViewer()

    inicio_cpu = time.process_time()
    tracemalloc.start()

    try:
        resultado = algoritmo(problema, graph_search=True, viewer=viewer)
        sucesso = True
        makespan = resultado.state.makespan if resultado else None
        profundidade = len(resultado.path()) if resultado else 0

    except Exception as e:
        sucesso = False
        makespan = None
        profundidade = 0
        erro_msg = str(e)
        print(f"  ERRO em {nome_algoritmo}: {erro_msg}")

    tempo_cpu = time.process_time() - inicio_cpu
    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    nos_expandidos = viewer.stats.get('expanded_nodes', 0)
    nos_gerados = viewer.stats.get('generated_nodes', 0)

    if verbose:
        print(f"  {nome_algoritmo}: makespan={makespan}, nós={nos_expandidos}, tempo={tempo_cpu:.3f}s")

    return Resultado(
        algoritmo=nome_algoritmo,
        instancia=nome_instancia,
        sucesso=sucesso,
        makespan=makespan,
        tempo_cpu=tempo_cpu,
        nos_expandidos=nos_expandidos,
        profundidade=profundidade,
        nos_gerados=nos_gerados,
    )


def executar_comparacao(
    instancia: Instancia,
    algoritmos: List[str] = None,
    verbose: bool = False
) -> List[Resultado]:
    """Executa comparação de algoritmos em uma instância."""

    if algoritmos is None:
        algoritmos = list(ALGORITMOS.keys())

    problema = ProblemaManufatura(instancia)
    nome_instancia = instancia.nome

    resultados = []

    for alg in algoritmos:
        if verbose:
            print(f"  Executando {alg}...")

        problema = ProblemaManufatura(instancia)
        resultado = executar_algoritmo(problema, alg, nome_instancia, verbose)
        resultados.append(resultado)

    return resultados


def formatar_tabela(resultados: List[Resultado]) -> str:
    """Formata resultados em uma tabela."""
    
    linhas = ["\n| Algoritmo | Instância | Sucesso | Makespan | Tempo (s) | Nós Expand. | Prof. |"]
    linhas.append("|---------|----------|--------|--------|-----------|-----------|------|")

    for r in resultados:
        makespan_str = f"{r.makespan:.2f}" if r.makespan else "N/A"
        linhas.append(
            f"| {r.algoritmo:^7} | {r.instancia[:8]:^8} | "
            f"{'✓' if r.sucesso else '✗':^6} | {makespan_str:^6} | "
            f"{r.tempo_cpu:>9.3f} | {r.nos_expandidos:>9} | {r.profundidade:>4} |"
        )

    return "\n".join(linhas)


def salvar_resultados(resultados: List[Resultado], caminho: str):
    """Salva resultados em arquivo CSV."""
    
    with open(caminho, 'w') as f:
        f.write("algoritmo,instancia,sucesso,makespan,tempo_cpu,nos_expandidos,profundidade,nos_gerados\n")
        for r in resultados:
            f.write(f"{r.algoritmo},{r.instancia},{r.sucesso},"
                   f"{r.makespan or ''},{r.tempo_cpu},{r.nos_expandidos},"
                   f"{r.profundidade},{r.nos_gerados}\n")


def imprimir_resultados(resultados: List[Resultado]):
    """Imprime os resultados de forma formatada."""
    print("\n" + "="*70)
    print("RESULTADOS")
    print("="*70)
    print(formatar_tabela(resultados))

    sucesso = [r for r in resultados if r.sucesso]
    if sucesso:
        melhor = min(sucesso, key=lambda r: r.makespan)
        print(f"\nMelhor makespan: {melhor.makespan:.2f} ({melhor.algoritmo})")
        print(f"Mais rápido: {min(sucesso, key=lambda r: r.tempo_cpu).algoritmo}")
        print(f"Menos nós: {min(sucesso, key=lambda r: r.nos_expandidos).algoritmo}")


def mostrar_tabela(resultados: List[Dict]):
    """Exibe tabela formatada."""
    print("\n" + "="*80)
    print("RESULTADOS DOS ALGORITMOS DE BUSCA")
    print("="*80)

    print("\n| Algoritmo | Instância  | Sucesso | Makespan | Tempo (s) | Nós Exp. | Prof. |")
    print("|---------|----------|--------|---------|----------|---------|-------|------|")

    for r in resultados:
        makespan_str = f"{r['makespan']:.1f}" if r['makespan'] else "N/A"
        print(f"| {r['algoritmo']:^7} | {r['instancia']:^8} | "
              f"{'✓' if r['sucesso'] else '✗':^6} | {makespan_str:^7} | "
              f"{r['tempo_cpu']:9.3f} | {r['nos_expandidos']:6} | {r['profundidade']:4} |")


def mostrar_estatisticas(resultados: List[Dict]):
    """Exibe estatísticas resumidas."""
    sucessos = [r for r in resultados if r['sucesso']]

    if not sucessos:
        print("\nNenhum algoritmo obteve sucesso!")
        return

    print("\n" + "-"*40)
    print("ESTATÍSTICAS")
    print("-"*40)

    by_alg = {}
    for r in sucessos:
        alg = r['algoritmo']
        if alg not in by_alg:
            by_alg[alg] = []
        by_alg[alg].append(r)

    print("\nPor Algoritmo:")
    for alg, regs in by_alg.items():
        makespans = [r['makespan'] for r in regs if r['makespan']]
        tempos = [r['tempo_cpu'] for r in regs]

        if makespans:
            print(f"  {alg}: makespan médio={sum(makespans)/len(makespans):.1f}, "
                  f"tempo total={sum(tempos):.2f}s")

    melhor_makespan = min(sucessos, key=lambda r: r['makespan'] or float('inf'))
    mais_rapido = min(sucessos, key=lambda r: r['tempo_cpu'])

    print(f"\nMelhor makespan: {melhor_makespan['makespan']} ({melhor_makespan['algoritmo']})")
    print(f"Mais rápido: {mais_rapido['tempo_cpu']:.3f}s ({mais_rapido['algoritmo']})")