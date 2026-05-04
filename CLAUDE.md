# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Authoritative specification — read first

`Exemplos-Aula-IA/` is the **base code provided by the professor** for the class to develop their assignments. This project was built on top of it, so any change must remain **similar to and not diverge from** the structures, conventions, and approaches found in those examples (especially `Exemplos-Aula-IA/Busca/`, which is the direct reference for the search algorithms used here). Before introducing new patterns, check whether an equivalent already exists in the professor's base code and follow it.

Two `.docx` files at the repository root define what this project must deliver. Any change must stay consistent with them:

- **`Projeto 2 - Células de Manufatura 1.docx`** — the problem statement. The code is a modeling of this: robôs colaborativos com capacidades/velocidades distintas, estações especializadas, esteiras com tempos de trânsito, produtos com sequência fixa de tarefas; objetivo = minimizar o tempo total de produção do lote (makespan). Any change to the domain model (`src/problema.py`, instance JSON schema) must remain faithful to this description.
- **`Trabalho 1 - Estrutura do Trabalho e Entregáveis.docx`** — the deliverables spec. Mandates: PEAS detalhada, modelagem de busca completa (espaço de estados, estado inicial/objetivo, operadores, custo, hipóteses), heurística **com justificativa de admissibilidade**, descrição da implementação, análise comparativa dos 5 algoritmos com métricas (sucesso, custo, tempo, nós expandidos/gerados), **referência de ~50 instâncias** (ou justificativa muito bem fundamentada para menos), conclusão, referências, e declaração de uso de IA generativa com prompts e modelo.

Both files are stored as Word zip; read their content with `unzip -p <file.docx> word/document.xml | python -c 'import sys,re; print("\n".join(t for t in [*re.findall(r"<w:t[^>]*>([^<]*)</w:t>", sys.stdin.read())] if t.strip()))'` or similar, since there's no PDF export committed.

## Commands

Package management is via `uv`. There is no test suite and no linter configured.

```bash
uv run python main.py list                                           # list original + generated instances
uv run python main.py gerar -n 50 --seed 42                          # reproducible batch into src/instances/generated/
uv run python main.py run -i src/instances/instancia1.json --todos-algoritmos
uv run python main.py run -i <instancia> -a A* Gulosa -t 30 -v       # specific algs, per-algorithm timeout (s)
uv run python main.py run -i <instancia> -s output/run.csv           # persist a single run to CSV
uv run python main.py exportar --dir src/instances/generated --timeout 20   # batch: N×5 runs -> output/resultados_<ts>.csv
uv run python main.py exportar -i <path1> <path2> -a A*              # ad-hoc selection
uv run python main.py dashboard output/resultados_<ts>.csv           # prints table + writes <ts>_graficos.png
uv add <package>                                                     # add a dependency
```

Algorithm names (case-sensitive): `BFS`, `DFS`, `UCS`, `Gulosa`, `A*`.

## Architecture

The project models manufacturing cell reconfiguration as a Flexible Job Shop Scheduling Problem (FJSSP) and compares classical search algorithms on it. Everything is wired through the `simpleai` library.

- **`src/problema.py`** — domain model.
  - `Instancia` (dataclass): loaded from JSON via `carregar_instancia`. Knows the resources (robots + stations), items, per-(recurso, tarefa) execution times, and pairwise transport times.
  - `Estado` (dataclass): search state. `medicoes` is the chronological tuple of `(item_id, tarefa_idx, recurso_id)` dispatch decisions. `ocupacao` stores each resource's next-free time; `conclusoes` stores each `(item_id, tarefa_idx)` finish time; `recursos_tarefas` stores the resource used by each completed task; `makespan` is the max finish time. `__hash__` is `hash(medicoes)`.
  - `ProblemaManufatura(SearchProblem)` implements `actions`, `result`, `is_goal`, `heuristic`, `cost`. Static data (capable-resource lists and per-task best execution time) is precomputed in `__init__`. The transition model allows real parallelism: a task starts at `max(resource_next_free, previous_item_task_finish + transport)`, without waiting for the current global makespan. The heuristic is **MTBC** (Menor Tempo de Conclusão Balanceado): for each item, `ready_time + sum(best_exec_remaining)`; return only the additional lower bound above current makespan. It ignores future transport and resource contention, so it is admissible. Greedy search uses `heuristic()`, not a separate `value()` method.
- **`src/comparador.py`** — thin orchestration over simpleai's `breadth_first`, `depth_first`, `uniform_cost`, `greedy`, `astar`. The `ALGORITMOS` dict maps names to functions. Accepts `timeout_segundos` (Unix-only, `signal.SIGALRM`-based — **won't work on Windows**). Metrics via `BaseViewer`, `time.process_time()`, `tracemalloc`. Re-exports the dashboard helpers for back-compat with older imports.
- **`src/gerador.py`** — reproducible instance generator. `gerar_instancia(seed, n_robos, n_estacoes, n_itens, tarefas_por_item)` returns the same dict shape the loader expects, with invariants enforced (every task used has ≥1 capable resource and every distinct resource pair has transport). `gerar_lote` cycles through `PERFIS_PADRAO` (35 pequenas `(2,2,2,2)` + 15 moderadas `(3,3,3,2)` by default). Same seed → byte-identical JSON.
- **`src/exportar.py`** — batch runner used by `cmd_exportar`. Writes an **enriched CSV** with extra columns (`n_robos`, `n_estacoes`, `n_itens`, `tarefas_por_item`, `n_tarefas_total`, `mensagem_erro`) so the dashboard can plot scaling. Timeout is applied per (instance × algorithm).
- **`src/dashboard.py`** — `ler_resultados`, `mostrar_tabela`, `mostrar_estatisticas`, `gerar_graficos`. Plots four panels: tempo vs tamanho (log y), nós expandidos vs tamanho (log y), boxplot de makespan por algoritmo, taxa de sucesso por faixa de tamanho. Matplotlib is optional (guarded import); missing it disables plots but keeps the rest working. PNG is saved next to the CSV as `<csv_stem>_graficos.png`.
- **`main.py`** — argparse CLI. Thin dispatcher: `run`, `exportar`, `dashboard`, `list`, `gerar`.
- **`src/instances/instancia{1,2,3}.json`** — hand-crafted baseline instances. **`src/instances/generated/`** — generator output, gitignored (reproducible via seed).

### Conventions to preserve

- Everything (identifiers, docstrings, CLI help, printed output) is in **Portuguese**. Keep new code in Portuguese.
- `src/` is not a Python package — `main.py` adds it to `sys.path` and modules inside `src/` import each other with bare names (`from problema import ...`, not `from src.problema import ...`).
- `output/` is gitignored and created on demand. So is `src/instances/generated/` contents.
- A valid instance JSON must satisfy: every task in `itens[].tarefas` appears in at least one resource's `capacidades`, every capable task-resource pair has an execution time, every key in `tempos_execucao`/`tempos_transporte` matches a resource ID, and every distinct resource pair has an explicit transport time. The loader validates these contracts and raises `ValueError` for invalid instances.
- `medicoes` must preserve chronological dispatch order. Do not sort it: the order in which tasks enter resources affects resource occupation and makespan.
- `tempo_transporte(de, para)` must return `0` when `de == para`; staying on the same resource has no conveyor transit. For distinct pairs, missing transport is an explicit data error, never a silent fallback.
- Any change that touches deliverables (PEAS, heurística, análise, instâncias) must be cross-checked against the two `.docx` specs above, not just against existing code.
