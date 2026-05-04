# Célula de Manufatura Robótica - Projeto de Inteligência Artificial

## T1: Agentes Solucionadores de Problemas

Este projeto implementa uma solução de busca heurística para o problema de reconfiguração otimizada de uma célula de manufatura robótica, modelado como uma extensão do **Flexible Job Shop Scheduling Problem (FJSSP)**.

---

## Contexto do Problema

Fábricas modernas utilizam células de manufatura altamente automatizadas, onde robôs colaborativos e estações de trabalho especializadas operam em conjunto. A agilidade em se adaptar a novas demandas de produção ou a falhas inesperadas de equipamentos é crucial para a eficiência e competitividade.

O problema consiste em determinar a melhor alocação de tarefas para os robôs e estações, e o roteamento dos componentes pelas esteiras, de forma a minimizar o tempo total de produção de um lote de N itens.

---

## Modelagem do Problema

### PEAS

**Medida de Desempenho (Performance)**
- Minimização do Makespan (tempo total para concluir o lote)
- Maximização da Vazão (Throughput)
- Eficiência de Balanceamento
- Agilidade de Reconfiguração

**Ambiente (Environment)**
- Totalmente conhecido no momento do planejamento
- Determinístico
- Sequencial nas decisões de despacho
- Parcialmente paralelo na execução das tarefas
- Discreto e estático durante cada rodada de busca

**Atuadores (Actuators)**
- Task Dispatcher (atribui sequências de operações)
- Roteadores de Esteira
- Controladores de Ritmo
- Skill Selector

**Sensores (Sensors)**
- Diagnóstico de Telemetria
- Sistemas de Rastreamento (RFID/Visão)
- Monitores de Ciclo
- Base de Conhecimento de Produção

### Espaço de Estados

Um estado é representado como:
```
Estado = {SequenciaAlocacoes, AgendaRecursos, ConclusoesPorItem, Makespan}
```

onde:
- SequenciaAlocacoes: ordem de despacho das tarefas já atribuídas
- AgendaRecursos: próximo tempo livre de cada robô/estação
- ConclusoesPorItem: término de cada tarefa para respeitar precedência e transporte
- Makespan: tempo total decorrido

### Estado Inicial
- Nenhuma tarefa alocada
- Todos os itens na posição inicial
- Recursos disponíveis

### Estados Objetivo
- Todas as tarefas de todos os itens concluídas
- Respeitando precedência e capacidades

### Função de Custo
```
Custo do caminho = aumento incremental do makespan
```

Ao final da busca, a soma dos custos de transição equivale ao makespan do lote.

### Heurística Proposta: MTBC (Menor Tempo de Conclusão Balanceado)

```
h(s) = max(0, max_i(pronto_i + sum_{t ∈ T_i^rest} min_{r ∈ R_t} T_exec(t,r)) - makespan(s))
```

A heurística estima um limite inferior do tempo adicional necessário para completar o lote. Ela considera o menor tempo de execução possível de cada tarefa pendente e ignora contenção de recursos e transportes futuros; por isso é conservadora e **admissível**.

---

## Algoritmos Implementados

| Algoritmo | Tipo | Descrição |
|---------|------|---------|
| BFS | Busca Cega | Expande nós em ordem de profundidade |
| DFS | Busca Cega | Expande nós em profundidade |
| UCS | Busca Cega | Expande pelo custo acumulado |
| Gulosa | Busca Heurística | Expande pelo menor custo estimado |
| A* | Busca Heurística | Expande por custo acumulado + heurística |

---

## Estrutura do Projeto

```
src/
├── instances/
│   ├── instancia1.json    (2 robôs, 2 estações, 2 itens × 2 tarefas)
│   ├── instancia2.json    (3 robôs, 3 estações, 3 itens × 3 tarefas)
│   └── instancia3.json    (4 robôs, 4 estações, 4 itens × 4 tarefas)
├── problema.py            # Classes: Instancia, Estado, ProblemaManufatura
└── comparador.py          # Executor de algoritmos e métricas

main.py                  # CLI unificada
output/                  # Resultados exportados (gitignore)
```

---

## Instalação

### Pré-requisitos
- Python 3.10+
- uv (gerenciador de pacotes)

### Instalar dependências

```bash
uv sync
```

---

## Uso

A CLI reúne todos os comandos. Use `uv run python main.py --help` para ver todas opções.

### Listar instâncias disponíveis

```bash
uv run python main.py list
```

### Executar algoritmos

```bash
uv run python main.py run -i src/instances/instancia1.json --todos-algoritmos
uv run python main.py run -i src/instances/instancia1.json -a A*
uv run python main.py run -i src/instances/instancia1.json -a BFS Gulosa -v
```

### Exportar resultados para CSV

```bash
uv run python main.py gerar -n 50 --seed 6000 --destino src/instances/generated-relatorio-final
uv run python main.py exportar --dir src/instances/generated-relatorio-final -t 30 -s output/resultados_relatorio_final.csv
```

### Visualizar dashboard

```bash
uv run python main.py dashboard output/resultados_relatorio_final.csv
```

### Ajuda

```bash
uv run python main.py --help
uv run python main.py run --help
```

---

## Resultados Esperados

Os resultados devem ser gerados a partir da CLI, pois dependem do timeout e da
modelagem temporal vigente. Para a análise final, gere um CSV novo:

```bash
uv run python main.py gerar -n 50 --seed 6000 --destino src/instances/generated-relatorio-final
uv run python main.py exportar --dir src/instances/generated-relatorio-final -t 30 -s output/resultados_relatorio_final.csv
uv run python main.py dashboard output/resultados_relatorio_final.csv
```

O lote final padrão tem 35 instâncias pequenas `(2,2,2,2)` e 15 moderadas
`(3,3,3,2)`. O arquivo `output/resultados_relatorio_final.csv` deve conter
250 execuções, ou 251 linhas contando o cabeçalho.

---

## Hipóteses e Simplificações

1. Tempos de execução conhecidos e determinísticos
2. Cada recurso executa uma tarefa por vez
3. Tarefas não são interrompidas
4. Sequência de operações de cada item é fixa
5. Tempos de transporte constantes
6. Tarefas de itens diferentes podem executar em paralelo quando usam recursos livres
7. A primeira tarefa de cada item não paga transporte de chegada
8. Permanecer no mesmo recurso entre duas tarefas tem transporte zero
9. Todo par de recursos distintos precisa ter tempo de transporte explícito
10. Falhas de recursos tratadas via reconfiguração

---

## Equipe

- Brunna Gabriella de Moura da Silva
- Carlos José Cidreira Ramos da Cruz
- Rafael Queiroz Santos
- Victor Hugo Santos Bitencourt

---

## Referências

- SimpleAI Library: https://github.com/simpleai-team/simpleai
- Russell, S. & Norvig, P. (2020). Artificial Intelligence: A Modern Approach
