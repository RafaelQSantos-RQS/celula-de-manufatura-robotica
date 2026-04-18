"""
Dashboard para visualização de resultados dos algoritmos de busca.
Lê CSV e exibe tabela + gráficos.
"""
import csv
import sys
from pathlib import Path
from typing import List, Dict

try:
    import matplotlib.pyplot as plt
    MATPLOTLIB_DISPONIVEL = True
except ImportError:
    MATPLOTLIB_DISPONIVEL = False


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


def gerar_graficos(resultados: List[Dict]):
    """Gera gráficos comparativos."""
    if not MATPLOTLIB_DISPONIVEL:
        print("\n[matplotlib não disponível, pulando gráficos]")
        return

    algoritmos = sorted(set(r['algoritmo'] for r in resultados))
    instancias = sorted(set(r['instancia'] for r in resultados))

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))

    makespans = {inst: [] for inst in instancias}
    tempos = {inst: [] for inst in instancias}

    for inst in instancias:
        for alg in algoritmos:
            r = next((x for x in resultados if x['instancia'] == inst and x['algoritmo'] == alg), None)
            if r and r['sucesso']:
                makespans[inst].append(r['makespan'] or 0)
                tempos[inst].append(r['tempo_cpu'])
            else:
                makespans[inst].append(0)
                tempos[inst].append(0)

    x = range(len(algoritmos))
    width = 0.25

    ax1 = axes[0]
    for i, inst in enumerate(instancias):
        ax1.bar([xi + i*width for xi in x], makespans[inst], width, label=inst)
    ax1.set_xlabel('Algoritmo')
    ax1.set_ylabel('Makespan')
    ax1.set_title('Makespan por Algoritmo')
    ax1.set_xticks([xi + width for xi in x])
    ax1.set_xticklabels(algoritmos)
    ax1.legend()

    ax2 = axes[1]
    for i, inst in enumerate(instancias):
        ax2.bar([xi + i*width for xi in x], tempos[inst], width, label=inst)
    ax2.set_xlabel('Algoritmo')
    ax2.set_ylabel('Tempo (s)')
    ax2.set_title('Tempo de Execução por Algoritmo')
    ax2.set_xticks([xi + width for xi in x])
    ax2.set_xticklabels(algoritmos)
    ax2.legend()

    plt.tight_layout()
    plt.savefig('../output/graficos.png', dpi=150)
    print("\n[Gráficos salvos em: output/graficos.png]")


def main():
    caminho_csv = "resultados.csv"

    if len(sys.argv) > 1:
        caminho_csv = sys.argv[1]

    if not Path(caminho_csv).exists():
        print(f"Arquivo não encontrado: {caminho_csv}")
        print("Execute exportar.py primeiro ou passe o caminho do CSV.")
        sys.exit(1)

    resultados = ler_resultados(caminho_csv)
    mostrar_tabela(resultados)
    mostrar_estatisticas(resultados)

    if len(sys.argv) > 1 or Path("../output/graficos.png").exists():
        gerar_graficos(resultados)


if __name__ == "__main__":
    main()