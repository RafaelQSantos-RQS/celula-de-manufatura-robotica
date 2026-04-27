"""
Comparador de algoritmos de busca para o problema de manufatura.
Executa múltiplos algoritmos e coleta métricas.

Visualização (tabela/estatísticas/gráficos) vive em `dashboard.py` e é
reexportada aqui para compatibilidade com chamadas históricas a
`from comparador import ler_resultados, mostrar_tabela, mostrar_estatisticas`.
"""
import math
import signal
import time
import tracemalloc
from typing import Dict, List, Optional
from dataclasses import dataclass

from simpleai.search import (
    breadth_first,
    depth_first,
    uniform_cost,
    greedy,
    astar,
)
from simpleai.search.viewers import BaseViewer

from problema import ProblemaManufatura, Instancia
from dashboard import ler_resultados, mostrar_tabela, mostrar_estatisticas  # noqa: F401


class _ContadorViewer(BaseViewer):
    """BaseViewer com contagem de nós expandidos e gerados.

    O BaseViewer padrão do simpleai 0.8.3 só expõe max_fringe_size,
    visited_nodes e iterations em stats. Esta subclasse intercepta
    handle_expanded para alimentar duas métricas adicionais, alinhadas
    com a contagem usada no exemplo da aula
    (Exemplos-Aula-IA/Busca/exemplo_oito_rainhas.py).
    """

    def __init__(self):
        super().__init__()
        self.stats["expanded_nodes"] = 0
        self.stats["generated_nodes"] = 0

    def handle_expanded(self, nodes, successors):
        super().handle_expanded(nodes, successors)
        self.stats["expanded_nodes"] += len(nodes)
        self.stats["generated_nodes"] += sum(len(s) for s in successors)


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


def _armar_alarme(timeout_segundos: Optional[float]):
    """
    Arma um SIGALRM para interromper a busca em `timeout_segundos`.
    Retorna o handler antigo (ou None quando sem timeout). Unix-only.
    """
    if timeout_segundos is None or timeout_segundos <= 0:
        return None

    def _handler(signum, frame):
        raise TimeoutError(f"timeout {timeout_segundos:g}s")

    handler_antigo = signal.signal(signal.SIGALRM, _handler)
    signal.alarm(max(1, int(math.ceil(timeout_segundos))))
    return handler_antigo


def _desarmar_alarme(handler_antigo) -> None:
    if handler_antigo is None:
        return
    signal.alarm(0)
    signal.signal(signal.SIGALRM, handler_antigo)


def executar_algoritmo(
    problema: ProblemaManufatura,
    nome_algoritmo: str,
    nome_instancia: str,
    verbose: bool = False,
    timeout_segundos: Optional[float] = None,
) -> Resultado:
    """Executa um algoritmo de busca e retorna o resultado."""

    if nome_algoritmo not in ALGORITMOS:
        return Resultado(
            algoritmo=nome_algoritmo,
            instancia=nome_instancia,
            sucesso=False,
            mensagem_erro=f"Algoritmo '{nome_algoritmo}' não encontrado",
        )

    algoritmo = ALGORITMOS[nome_algoritmo]
    viewer = _ContadorViewer()

    sucesso = False
    makespan: Optional[float] = None
    profundidade = 0
    mensagem_erro = ""

    handler_antigo = _armar_alarme(timeout_segundos)
    inicio_cpu = time.process_time()
    tracemalloc.start()
    try:
        resultado = algoritmo(problema, graph_search=True, viewer=viewer)
        if resultado is not None:
            sucesso = True
            makespan = resultado.state.makespan
            profundidade = len(resultado.path())
    except TimeoutError as e:
        mensagem_erro = str(e)
    except Exception as e:
        mensagem_erro = str(e)
        print(f"  ERRO em {nome_algoritmo}: {mensagem_erro}")
    finally:
        tracemalloc.stop()
        tempo_cpu = time.process_time() - inicio_cpu
        _desarmar_alarme(handler_antigo)

    nos_expandidos = viewer.stats.get("expanded_nodes", 0)
    nos_gerados = viewer.stats.get("generated_nodes", 0)

    if verbose:
        status = f"makespan={makespan}" if sucesso else f"falhou ({mensagem_erro or 'sem solução'})"
        print(f"  {nome_algoritmo}: {status}, nós={nos_expandidos}, tempo={tempo_cpu:.3f}s")

    return Resultado(
        algoritmo=nome_algoritmo,
        instancia=nome_instancia,
        sucesso=sucesso,
        makespan=makespan,
        tempo_cpu=tempo_cpu,
        nos_expandidos=nos_expandidos,
        profundidade=profundidade,
        nos_gerados=nos_gerados,
        mensagem_erro=mensagem_erro,
    )


def executar_comparacao(
    instancia: Instancia,
    algoritmos: Optional[List[str]] = None,
    verbose: bool = False,
    timeout_segundos: Optional[float] = None,
) -> List[Resultado]:
    """Executa comparação de algoritmos em uma instância."""

    if algoritmos is None:
        algoritmos = list(ALGORITMOS.keys())

    nome_instancia = instancia.nome
    resultados = []

    for alg in algoritmos:
        if verbose:
            print(f"  Executando {alg}...")
        problema = ProblemaManufatura(instancia)
        resultado = executar_algoritmo(
            problema, alg, nome_instancia, verbose, timeout_segundos=timeout_segundos
        )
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