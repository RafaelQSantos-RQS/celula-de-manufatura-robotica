"""
Exporta resultados dos algoritmos de busca para CSV.
Executa todos os algoritmos em todas as instâncias.
"""
import csv
import time
import sys
from pathlib import Path

from problema import carregar_instancia, ProblemaManufatura
from comparador import (
    executar_algoritmo,
    ALGORITMOS,
)


def executar_todos(caminho_instancia: str, timeout: int = None, verbose: bool = True) -> list:
    """Executa todos os algoritmos em uma instância."""

    instancia = carregar_instancia(caminho_instancia)
    problema = ProblemaManufatura(instancia)
    nome_instancia = Path(caminho_instancia).stem

    if verbose:
        print(f"\n=== {instancia.nome} ===")

    resultados = []

    for alg_nome in ALGORITMOS.keys():
        if verbose:
            print(f"Executando {alg_nome}...", end=" ", flush=True)

        inicio = time.time()
        resultado = executar_algoritmo(problema, alg_nome, nome_instancia)

        tempo = time.time() - inicio

        if timeout and tempo > timeout:
            if verbose:
                print(f"TIMEOUT ({tempo:.1f}s)")
            resultado.sucesso = False
            resultado.makespan = None
            resultado.tempo_cpu = tempo
            resultado.mensagem_erro = "Timeout"

        if verbose:
            if resultado.sucesso:
                print(f"OK: makespan={resultado.makespan}, tempo={tempo:.2f}s")
            else:
                print(f"FALHOU: {resultado.mensagem_erro or 'erro desconhecido'}")

        resultado.tempo_cpu = tempo
        resultados.append(resultado)

    return resultados


def main():
    instancias = [
        "instances/instancia1.json",
        "instances/instancia2.json",
        "instances/instancia3.json",
    ]

    timestamp = time.strftime("%Y%m%d_%H%M%S")
    output_file = f"../output/resultados_{timestamp}.csv"

    Path(output_file).parent.mkdir(parents=True, exist_ok=True)

    with open(output_file, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([
            "algoritmo", "instancia", "sucesso", "makespan",
            "tempo_cpu", "nos_expandidos", "profundidade", "nos_gerados"
        ])

        for inst_path in instancias:
            print(f"\nArquivo: {inst_path}")
            resultados = executar_todos(inst_path)

            for r in resultados:
                writer.writerow([
                    r.algoritmo,
                    r.instancia,
                    r.sucesso,
                    r.makespan or "",
                    r.tempo_cpu,
                    r.nos_expandidos,
                    r.profundidade,
                    r.nos_gerados
                ])

    print(f"\n=== Resultados salvos em: {output_file} ===")


if __name__ == "__main__":
    main()