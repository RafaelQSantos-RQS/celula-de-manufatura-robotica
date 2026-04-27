"""
Main entry point para o projeto de busca em célula de manufatura.
CLI unificada: gera instâncias, executa algoritmos, exporta resultados
em lote e apresenta o dashboard com gráficos.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, "src")

from problema import carregar_instancia  # noqa: E402
from comparador import (  # noqa: E402
    executar_comparacao,
    imprimir_resultados,
    salvar_resultados,
    ALGORITMOS,
)
from dashboard import (  # noqa: E402
    ler_resultados,
    mostrar_tabela,
    mostrar_estatisticas,
    gerar_graficos,
)
from exportar import executar_batch  # noqa: E402
from gerador import gerar_lote  # noqa: E402


def cmd_run(args):
    """Executa algoritmos de busca em uma instância."""
    instancia_path = args.instancia
    if not Path(instancia_path).exists():
        instancia_path = f"src/{args.instancia}"
    if not Path(instancia_path).exists():
        print(f"Instância não encontrada: {args.instancia}")
        sys.exit(1)

    print(f"Carregando instância: {instancia_path}")
    instancia = carregar_instancia(instancia_path)
    print(f"  Nome: {instancia.nome}")
    print(f"  Robôs: {instancia.n_robos}, Estações: {instancia.n_estacoes}")
    print(f"  Itens: {instancia.n_itens}, Tarefas/item: {instancia.tarefas_por_item}")

    algoritmos = list(ALGORITMOS.keys()) if args.todos_algoritmos else args.algoritmos
    if "todos" in algoritmos:
        algoritmos = list(ALGORITMOS.keys())

    print(f"\nExecutando algoritmos: {algoritmos}")
    resultados = executar_comparacao(
        instancia,
        algoritmos,
        args.verbose,
        timeout_segundos=args.timeout,
    )
    imprimir_resultados(resultados)

    if args.saida:
        salvar_resultados(resultados, args.saida)
        print(f"\nResultados salvos em: {args.saida}")


def cmd_exportar(args):
    """Executa algoritmos em lote sobre um conjunto de instâncias."""
    if args.dir:
        entradas = [Path(args.dir)]
    elif args.instancias:
        entradas = [Path(p) for p in args.instancias]
    else:
        entradas = [
            Path("src/instances/instancia1.json"),
            Path("src/instances/instancia2.json"),
            Path("src/instances/instancia3.json"),
        ]

    saida = Path(args.saida) if args.saida else None
    algoritmos = list(ALGORITMOS.keys()) if not args.algoritmos or "todos" in args.algoritmos else args.algoritmos

    executar_batch(
        entradas,
        algoritmos=algoritmos,
        timeout_segundos=args.timeout,
        csv_path=saida,
        verbose=True,
    )


def cmd_dashboard(args):
    """Tabela, estatísticas e gráficos a partir de um CSV de resultados."""
    caminho_csv = Path(args.arquivo_csv)
    if not caminho_csv.exists():
        print(f"Arquivo não encontrado: {caminho_csv}")
        sys.exit(1)

    resultados = ler_resultados(str(caminho_csv))
    mostrar_tabela(resultados)
    mostrar_estatisticas(resultados)

    png_path = caminho_csv.with_name(caminho_csv.stem + "_graficos.png")
    gerar_graficos(resultados, png_path)


def cmd_list(_args):
    """Lista instâncias disponíveis (inclui geradas, se existirem)."""
    for pasta in [Path("src/instances"), Path("src/instances/generated")]:
        if not pasta.exists():
            continue
        arquivos = sorted(pasta.glob("*.json"))
        if not arquivos:
            continue
        print(f"\n{pasta}:")
        for f in arquivos:
            print(f"  {f}")


def cmd_gerar(args):
    """Gera um lote de instâncias reprodutíveis a partir de um seed."""
    destino = Path(args.destino)
    caminhos = gerar_lote(
        seed_base=args.seed,
        destino=destino,
        quantidade=args.quantidade,
    )
    print(f"Geradas {len(caminhos)} instâncias em {destino}")
    for c in caminhos[:5]:
        print(f"  {c}")
    if len(caminhos) > 5:
        print(f"  ... (+{len(caminhos)-5} arquivos)")


def main():
    parser = argparse.ArgumentParser(
        description="Comparador de algoritmos de busca - Manufatura"
    )
    subparsers = parser.add_subparsers(dest="command", help="Comandos")

    run_parser = subparsers.add_parser("run", help="Executar algoritmos em uma instância")
    run_parser.add_argument("-i", "--instancia", default="src/instances/instancia1.json")
    run_parser.add_argument("-a", "--algoritmos", nargs="+", default=["todos"])
    run_parser.add_argument("-v", "--verbose", action="store_true")
    run_parser.add_argument("-s", "--saida")
    run_parser.add_argument("--todos-algoritmos", action="store_true")
    run_parser.add_argument(
        "-t", "--timeout", type=float, default=None,
        help="Timeout em segundos por algoritmo (Unix only)",
    )

    exp_parser = subparsers.add_parser(
        "exportar",
        help="Executar lote e exportar CSV com métricas",
    )
    exp_parser.add_argument(
        "--dir", default=None,
        help="Diretório com JSONs de instâncias (usa *.json)",
    )
    exp_parser.add_argument(
        "-i", "--instancias", nargs="+", default=None,
        help="Lista de instâncias (sobrepõe --dir se presente)",
    )
    exp_parser.add_argument(
        "-a", "--algoritmos", nargs="+", default=None,
        help="Subconjunto de algoritmos (padrão: todos)",
    )
    exp_parser.add_argument(
        "-t", "--timeout", type=float, default=30.0,
        help="Timeout em segundos por algoritmo (default: 30)",
    )
    exp_parser.add_argument(
        "-s", "--saida", default=None,
        help="Caminho do CSV de saída (default: output/resultados_<timestamp>.csv)",
    )

    dash_parser = subparsers.add_parser(
        "dashboard",
        help="Mostrar tabela + gráficos a partir de um CSV",
    )
    dash_parser.add_argument("arquivo_csv")

    subparsers.add_parser("list", help="Listar instâncias disponíveis")

    gerar_parser = subparsers.add_parser(
        "gerar",
        help="Gerar um lote reprodutível de instâncias",
    )
    gerar_parser.add_argument(
        "-n", "--quantidade", type=int, default=50,
        help="Quantidade de instâncias a gerar (default: 50)",
    )
    gerar_parser.add_argument(
        "--seed", type=int, default=42,
        help="Seed base (incrementado por instância) (default: 42)",
    )
    gerar_parser.add_argument(
        "--destino", default="src/instances/generated",
        help="Diretório de saída (default: src/instances/generated)",
    )

    args = parser.parse_args()

    commands = {
        "run": cmd_run,
        "exportar": cmd_exportar,
        "dashboard": cmd_dashboard,
        "list": cmd_list,
        "gerar": cmd_gerar,
    }

    if args.command is None:
        parser.print_help()
    else:
        commands[args.command](args)


if __name__ == "__main__":
    main()
