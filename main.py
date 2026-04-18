"""
Main entry point para o projeto de busca em célula de manufatura.
Executa comparações de algoritmos de busca.
"""
import argparse
import sys
import csv
import time
from pathlib import Path
sys.path.insert(0, "src")
from problema import carregar_instancia, ProblemaManufatura
from comparador import (
    executar_comparacao,
    executar_algoritmo,
    imprimir_resultados,
    salvar_resultados,
    ALGORITMOS,
    ler_resultados,
    mostrar_tabela,
    mostrar_estatisticas,
)


def cmd_run(args):
    """Executa algoritmos de busca."""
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
    resultados = executar_comparacao(instancia, algoritmos, args.verbose)

    imprimir_resultados(resultados)

    if args.saida:
        salvar_resultados(resultados, args.saida)
        print(f"\nResultados salvos em: {args.saida}")


def cmd_exportar(args):
    """Exporta resultados para CSV."""
    sys.path.insert(0, "src")
    from problema import carregar_instancia, ProblemaManufatura
    from comparador import executar_algoritmo, ALGORITMOS

    instances = [
        "src/instances/instancia1.json",
        "src/instances/instancia2.json",
        "src/instances/instancia3.json",
    ]

    Path("output").mkdir(exist_ok=True)
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    output_file = f"output/resultados_{timestamp}.csv"

    with open(output_file, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([
            "algoritmo", "instancia", "sucesso", "makespan",
            "tempo_cpu", "nos_expandidos", "profundidade", "nos_gerados"
        ])

        for inst_path in instances:
            if not Path(inst_path).exists():
                continue
            print(f"\nArquivo: {inst_path}")
            instancia = carregar_instancia(inst_path)
            problema = ProblemaManufatura(instancia)
            nome_instancia = Path(inst_path).stem

            for alg_nome in ALGORITMOS.keys():
                print(f"  {alg_nome}...", end=" ", flush=True)
                resultado = executar_algoritmo(problema, alg_nome, nome_instancia)
                print(f"OK" if resultado.sucesso else "FALHOU")

                writer.writerow([
                    resultado.algoritmo,
                    resultado.instancia,
                    resultado.sucesso,
                    resultado.makespan or "",
                    resultado.tempo_cpu,
                    resultado.nos_expandidos,
                    resultado.profundidade,
                    resultado.nos_gerados
                ])

    print(f"\nResultados salvos em: {output_file}")


def cmd_dashboard(args):
    """Mostra dashboard de resultados."""
    sys.path.insert(0, "src")
    from comparador import ler_resultados, mostrar_tabela, mostrar_estatisticas

    caminho_csv = args.arquivo_csv
    if not Path(caminho_csv).exists():
        print(f"Arquivo não encontrado: {caminho_csv}")
        sys.exit(1)

    resultados = ler_resultados(caminho_csv)
    mostrar_tabela(resultados)
    mostrar_estatisticas(resultados)


def cmd_list(args):
    """Lista instâncias disponíveis."""
    instances_dir = Path("src/instances")
    if instances_dir.exists():
        print("Instâncias disponíveis:")
        for f in sorted(instances_dir.glob("*.json")):
            print(f"  {f}")
    else:
        print("Diretório de instâncias não encontrado")


def main():
    parser = argparse.ArgumentParser(
        description="Comparador de algoritmos de busca - Manufatura"
    )
    subparsers = parser.add_subparsers(dest="command", help="Comandos")

    run_parser = subparsers.add_parser("run", help="Executar algoritmos")
    run_parser.add_argument("-i", "--instancia", default="src/instances/instancia1.json")
    run_parser.add_argument("-a", "--algoritmos", nargs="+", default=["todos"])
    run_parser.add_argument("-v", "--verbose", action="store_true")
    run_parser.add_argument("-s", "--saida")
    run_parser.add_argument("--todos-algoritmos", action="store_true")

    subparsers.add_parser("exportar", help="Exportar resultados para CSV")

    dash_parser = subparsers.add_parser("dashboard", help="Mostrar dashboard")
    dash_parser.add_argument("arquivo_csv", nargs="?", default="output/resultados.csv")

    subparsers.add_parser("list", help="Listar instâncias disponíveis")

    args = parser.parse_args()

    commands = {
        "run": cmd_run,
        "exportar": cmd_exportar,
        "dashboard": cmd_dashboard,
        "list": cmd_list,
    }

    if args.command is None:
        parser.print_help()
    elif args.command in commands:
        commands[args.command](args)


if __name__ == "__main__":
    main()
