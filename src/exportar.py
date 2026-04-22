"""
Batch de execução: roda um conjunto de algoritmos sobre um conjunto de
instâncias, aplica timeout real por execução e grava um CSV com colunas
estendidas (tamanho da instância) para posterior análise comparativa.

O CSV é compatível com `dashboard.ler_resultados`: mantém as colunas
originais e adiciona `n_robos`, `n_estacoes`, `n_itens`,
`tarefas_por_item`, `n_tarefas_total`, `mensagem_erro`.
"""
import csv
import time
from pathlib import Path
from typing import Iterable, List, Optional

from problema import carregar_instancia
from comparador import executar_algoritmo, ALGORITMOS, Resultado
from problema import ProblemaManufatura


CAMPOS_CSV = [
    "algoritmo",
    "instancia",
    "sucesso",
    "makespan",
    "tempo_cpu",
    "nos_expandidos",
    "profundidade",
    "nos_gerados",
    "n_robos",
    "n_estacoes",
    "n_itens",
    "tarefas_por_item",
    "n_tarefas_total",
    "mensagem_erro",
]


def _listar_instancias(caminhos: Iterable) -> List[Path]:
    """Normaliza entradas (arquivos ou diretórios) para uma lista de JSONs."""
    resultado: List[Path] = []
    for c in caminhos:
        p = Path(c)
        if p.is_dir():
            resultado.extend(sorted(p.glob("*.json")))
        elif p.is_file():
            resultado.append(p)
    return resultado


def executar_batch(
    caminhos_instancias: Iterable,
    algoritmos: Optional[List[str]] = None,
    timeout_segundos: Optional[float] = None,
    csv_path: Optional[Path] = None,
    verbose: bool = True,
) -> Path:
    """
    Executa `algoritmos` em cada instância listada, com `timeout_segundos`
    por execução, e escreve o CSV em `csv_path` (ou em
    `output/resultados_<timestamp>.csv`). Retorna o caminho gerado.
    """
    algoritmos = algoritmos or list(ALGORITMOS.keys())
    instancias = _listar_instancias(caminhos_instancias)
    if not instancias:
        raise ValueError("Nenhuma instância encontrada nas entradas fornecidas.")

    if csv_path is None:
        Path("output").mkdir(exist_ok=True)
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        csv_path = Path("output") / f"resultados_{timestamp}.csv"
    else:
        csv_path = Path(csv_path)
        csv_path.parent.mkdir(parents=True, exist_ok=True)

    total = len(instancias) * len(algoritmos)
    feitos = 0

    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CAMPOS_CSV)
        writer.writeheader()

        for inst_path in instancias:
            instancia = carregar_instancia(str(inst_path))
            nome = inst_path.stem
            n_tarefas_total = instancia.n_itens * instancia.tarefas_por_item

            if verbose:
                print(
                    f"\n[{inst_path.name}] "
                    f"r={instancia.n_robos} e={instancia.n_estacoes} "
                    f"i={instancia.n_itens} t={instancia.tarefas_por_item}"
                )

            for alg in algoritmos:
                feitos += 1
                if verbose:
                    print(f"  ({feitos}/{total}) {alg}...", end=" ", flush=True)

                problema = ProblemaManufatura(instancia)
                r: Resultado = executar_algoritmo(
                    problema,
                    alg,
                    nome,
                    timeout_segundos=timeout_segundos,
                )

                if verbose:
                    if r.sucesso:
                        print(f"OK makespan={r.makespan} tempo={r.tempo_cpu:.2f}s")
                    else:
                        print(f"falhou ({r.mensagem_erro or 'sem solução'})")

                writer.writerow(
                    {
                        "algoritmo": r.algoritmo,
                        "instancia": r.instancia,
                        "sucesso": r.sucesso,
                        "makespan": "" if r.makespan is None else r.makespan,
                        "tempo_cpu": f"{r.tempo_cpu:.6f}",
                        "nos_expandidos": r.nos_expandidos,
                        "profundidade": r.profundidade,
                        "nos_gerados": r.nos_gerados,
                        "n_robos": instancia.n_robos,
                        "n_estacoes": instancia.n_estacoes,
                        "n_itens": instancia.n_itens,
                        "tarefas_por_item": instancia.tarefas_por_item,
                        "n_tarefas_total": n_tarefas_total,
                        "mensagem_erro": r.mensagem_erro,
                    }
                )
                f.flush()

    if verbose:
        print(f"\nResultados salvos em: {csv_path}")

    return csv_path
