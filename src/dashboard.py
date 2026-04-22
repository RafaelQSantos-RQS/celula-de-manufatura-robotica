"""
Dashboard de visualização dos resultados dos algoritmos de busca.
Lê o CSV produzido por `exportar.executar_batch`, imprime tabela/estatísticas
e gera um PNG com quatro painéis comparativos.
"""
import csv
import sys
from pathlib import Path
from typing import Dict, List, Optional

try:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    MATPLOTLIB_DISPONIVEL = True
except ImportError:
    MATPLOTLIB_DISPONIVEL = False


def ler_resultados(caminho_csv: str) -> List[Dict]:
    """Lê resultados do CSV. Colunas opcionais (tamanhos) são convertidas se existirem."""
    opcionais_int = ("n_robos", "n_estacoes", "n_itens", "tarefas_por_item", "n_tarefas_total")
    resultados: List[Dict] = []

    with open(caminho_csv, "r") as f:
        reader = csv.DictReader(f)
        for linha in reader:
            linha["makespan"] = float(linha["makespan"]) if linha.get("makespan") else None
            linha["tempo_cpu"] = float(linha.get("tempo_cpu") or 0.0)
            linha["nos_expandidos"] = int(linha.get("nos_expandidos") or 0)
            linha["profundidade"] = int(linha.get("profundidade") or 0)
            linha["nos_gerados"] = int(linha.get("nos_gerados") or 0)
            sucesso = str(linha.get("sucesso", "")).strip().lower()
            linha["sucesso"] = sucesso in ("true", "1", "sim", "yes")
            for k in opcionais_int:
                if k in linha and linha[k] not in ("", None):
                    try:
                        linha[k] = int(linha[k])
                    except ValueError:
                        linha[k] = None
                else:
                    linha[k] = None
            resultados.append(linha)

    return resultados


def mostrar_tabela(resultados: List[Dict]) -> None:
    """Exibe tabela formatada (trunca em 30 linhas para batchs grandes)."""
    print("\n" + "=" * 80)
    print("RESULTADOS DOS ALGORITMOS DE BUSCA")
    print("=" * 80)

    print("\n| Algoritmo | Instância      | Sucesso | Makespan | Tempo (s) | Nós Exp. | Prof. |")
    print("|-----------|----------------|---------|----------|-----------|----------|-------|")

    exibir = resultados if len(resultados) <= 30 else resultados[:30]
    for r in exibir:
        makespan_str = f"{r['makespan']:.1f}" if r["makespan"] is not None else "N/A"
        print(
            f"| {r['algoritmo']:^9} | {str(r['instancia'])[:14]:^14} | "
            f"{'OK' if r['sucesso'] else '--':^7} | {makespan_str:^8} | "
            f"{r['tempo_cpu']:9.3f} | {r['nos_expandidos']:8} | {r['profundidade']:5} |"
        )
    if len(resultados) > len(exibir):
        print(f"... ({len(resultados) - len(exibir)} linhas ocultas)")


def mostrar_estatisticas(resultados: List[Dict]) -> None:
    """Exibe estatísticas resumidas por algoritmo."""
    sucessos = [r for r in resultados if r["sucesso"]]

    print("\n" + "-" * 60)
    print("ESTATÍSTICAS")
    print("-" * 60)

    algoritmos = sorted({r["algoritmo"] for r in resultados})

    print("\nPor Algoritmo (taxa de sucesso, makespan médio, tempo médio):")
    for alg in algoritmos:
        regs = [r for r in resultados if r["algoritmo"] == alg]
        ok = [r for r in regs if r["sucesso"]]
        taxa = len(ok) / len(regs) if regs else 0.0
        makespans = [r["makespan"] for r in ok if r["makespan"] is not None]
        tempos = [r["tempo_cpu"] for r in ok]
        ms_txt = f"{sum(makespans)/len(makespans):.2f}" if makespans else "N/A"
        tm_txt = f"{sum(tempos)/len(tempos):.3f}s" if tempos else "N/A"
        print(
            f"  {alg:8s}: sucesso={taxa*100:5.1f}% "
            f"({len(ok)}/{len(regs)}), makespan médio={ms_txt}, tempo médio={tm_txt}"
        )

    if sucessos:
        melhor = min(sucessos, key=lambda r: r["makespan"] or float("inf"))
        rapido = min(sucessos, key=lambda r: r["tempo_cpu"])
        print(
            f"\nMelhor makespan global: {melhor['makespan']} "
            f"({melhor['algoritmo']} em {melhor['instancia']})"
        )
        print(f"Mais rápido: {rapido['tempo_cpu']:.3f}s ({rapido['algoritmo']} em {rapido['instancia']})")


_CORES_PADRAO = {
    "BFS": "#1f77b4",
    "DFS": "#ff7f0e",
    "UCS": "#2ca02c",
    "Gulosa": "#d62728",
    "A*": "#9467bd",
}


def _faixa_tamanho(n: Optional[int]) -> str:
    if n is None:
        return "?"
    if n <= 6:
        return "pequeno"
    if n <= 12:
        return "médio"
    return "grande"


def gerar_graficos(resultados: List[Dict], caminho_saida: Path) -> Optional[Path]:
    """
    Gera 4 painéis em um único PNG:
      1. tempo de CPU × nº de tarefas totais (scatter, y log)
      2. nós expandidos × nº de tarefas totais (scatter, y log)
      3. boxplot de makespan por algoritmo (sucessos)
      4. taxa de sucesso por algoritmo × faixa de tamanho
    """
    if not MATPLOTLIB_DISPONIVEL:
        print("[matplotlib indisponível, pulando gráficos]")
        return None

    algoritmos = sorted({r["algoritmo"] for r in resultados})
    if not algoritmos:
        print("[sem dados para plotar]")
        return None

    fig, axes = plt.subplots(2, 2, figsize=(13, 9))
    ax1, ax2, ax3, ax4 = axes[0, 0], axes[0, 1], axes[1, 0], axes[1, 1]

    # 1) tempo × n_tarefas_total (sucessos)
    for alg in algoritmos:
        pontos = [
            (r["n_tarefas_total"], r["tempo_cpu"])
            for r in resultados
            if r["algoritmo"] == alg and r["sucesso"] and r.get("n_tarefas_total")
        ]
        if pontos:
            xs, ys = zip(*pontos)
            ax1.scatter(xs, ys, label=alg, color=_CORES_PADRAO.get(alg), alpha=0.75)
    ax1.set_xlabel("Tarefas totais (n_itens × tarefas_por_item)")
    ax1.set_ylabel("Tempo de CPU (s)")
    ax1.set_yscale("log")
    ax1.set_title("Tempo vs tamanho")
    ax1.legend(fontsize=8)
    ax1.grid(True, which="both", alpha=0.3)

    # 2) nós expandidos × n_tarefas_total
    for alg in algoritmos:
        pontos = [
            (r["n_tarefas_total"], max(1, r["nos_expandidos"]))
            for r in resultados
            if r["algoritmo"] == alg and r["sucesso"] and r.get("n_tarefas_total")
        ]
        if pontos:
            xs, ys = zip(*pontos)
            ax2.scatter(xs, ys, label=alg, color=_CORES_PADRAO.get(alg), alpha=0.75)
    ax2.set_xlabel("Tarefas totais")
    ax2.set_ylabel("Nós expandidos")
    ax2.set_yscale("log")
    ax2.set_title("Nós expandidos vs tamanho")
    ax2.legend(fontsize=8)
    ax2.grid(True, which="both", alpha=0.3)

    # 3) boxplot makespan por algoritmo
    dados_box = []
    labels_box = []
    for alg in algoritmos:
        vals = [
            r["makespan"]
            for r in resultados
            if r["algoritmo"] == alg and r["sucesso"] and r["makespan"] is not None
        ]
        if vals:
            dados_box.append(vals)
            labels_box.append(alg)
    if dados_box:
        ax3.boxplot(dados_box, labels=labels_box, showmeans=True)
    ax3.set_ylabel("Makespan")
    ax3.set_title("Distribuição de makespan (só sucessos)")
    ax3.grid(True, axis="y", alpha=0.3)

    # 4) taxa de sucesso por faixa de tamanho
    faixas = ["pequeno", "médio", "grande"]
    por_alg_faixa: Dict[str, Dict[str, List[bool]]] = {
        alg: {f: [] for f in faixas} for alg in algoritmos
    }
    for r in resultados:
        faixa = _faixa_tamanho(r.get("n_tarefas_total"))
        if faixa in faixas:
            por_alg_faixa[r["algoritmo"]][faixa].append(r["sucesso"])
    x = range(len(faixas))
    width = 0.8 / max(1, len(algoritmos))
    for i, alg in enumerate(algoritmos):
        taxas = []
        for f in faixas:
            regs = por_alg_faixa[alg][f]
            taxas.append(sum(regs) / len(regs) if regs else 0.0)
        posicoes = [xi + i * width for xi in x]
        ax4.bar(posicoes, taxas, width, label=alg, color=_CORES_PADRAO.get(alg))
    ax4.set_xticks([xi + width * (len(algoritmos) - 1) / 2 for xi in x])
    ax4.set_xticklabels(faixas)
    ax4.set_ylabel("Taxa de sucesso")
    ax4.set_ylim(0, 1.05)
    ax4.set_title("Sucesso por faixa de tamanho")
    ax4.legend(fontsize=8)
    ax4.grid(True, axis="y", alpha=0.3)

    fig.suptitle("Comparação de algoritmos de busca — célula de manufatura")
    fig.tight_layout()

    caminho_saida = Path(caminho_saida)
    caminho_saida.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(caminho_saida, dpi=150)
    plt.close(fig)
    print(f"[Gráficos salvos em: {caminho_saida}]")
    return caminho_saida


def main():
    caminho_csv = sys.argv[1] if len(sys.argv) > 1 else "output/resultados.csv"
    if not Path(caminho_csv).exists():
        print(f"Arquivo não encontrado: {caminho_csv}")
        sys.exit(1)

    resultados = ler_resultados(caminho_csv)
    mostrar_tabela(resultados)
    mostrar_estatisticas(resultados)

    csv_path = Path(caminho_csv)
    png_path = csv_path.with_name(csv_path.stem + "_graficos.png")
    gerar_graficos(resultados, png_path)


if __name__ == "__main__":
    main()
