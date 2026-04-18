# Célula de Manufatura Robótica - Projeto de Inteligência Artificial

## T1: Agentes Solucionadores de Problemas

Este projeto implementa uma solução de busca heurística para o problema de reconfiguração otimizada de uma célula de manufatura robótica, modelado como uma extensão do **Flexible Job Shop Scheduling Problem (FJSSP)**.

---

## Contexto do Problema

Fábricas modernas utilizam células de manufatura altamente automatizadas, onde robôs colaborativos e estações de trabalho especializadas operam em conjunto. A agilidade em se adaptar a novas demandas de produção ou a falhas inesperadas de equipamentos é crucial para a eficiência e competitividade.

O problema consiste em determinar a melhor alocação de tarefas para os robôs e estações, e o roteamento dos componentes pelas esteiras, de forma a minimizar o tempo total de produção de um lote de N itens.

---

## modelagem do Problema

### PEAS

**Medida de Desempenho (Performance)**
- Minimização do Makespan (tempo total para concluir o lote)
- Maximização da Vazão (Throughput)
- Eficiência de Balanceamento
- Agilidade de Reconfiguração

**Ambiente (Environment)**
- Parcialmente Observável
- Estocástico
- Sequencial
- Dinâmico
- Contínuo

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
Estado = {TarefasAlocadas, AgendaRecursos, Makespan}
```

onde:
- TarefasAlocadas: conjunto de tarefas já atribuídas com tempos de início/término
- AgendaRecursos: ocupação temporal de cada robô/estação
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
Custo = max { tempo_termino(t) | t ∈ Tarefas }
```

### Heurística Proposta: MTBC (Menor Tempo de Conclusão Balanceado)

```
h(s) = max_i ( sum_{t ∈ T_i^rest} min_{r ∈ R_t} [ T_exec(t,r) + T_transp_min(t,r) ] )
```

A heurística estima o menor tempo possível para completar as tarefas restantes, considerando o melhor recurso para cada tarefa. É **admissível** porque usa tempos mínimos ideais.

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
uv add simpleai
```

---

## Uso

A CLI unified todos os comandos. Use `python main.py --help` para ver todas opções.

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
uv run python main.py exportar
```

### Visualizar dashboard

```bash
uv run python main.py dashboard output/resultados.csv
```

### Ajuda

```bash
uv run python main.py --help
uv run python main.py run --help
```

---

## Resultados Esperados

### Instância 1 (Mínima)
- BFS/DFS: makespan ≈ 22
- UCS/Gulosa/A*: makespan ≈ 20 (ótimo)

### Instância 2 (Média)
- Gulosa: makespan ≈ 35 (rápido)
- A*: makespan ≈ 35 (mais lento, ótimo)
- UCS/DFS: timeout

### Instância 3 (Alta)
- Gulosa: makespan ≈ 63 (recomendado)
- Demais algoritmos: timeout muito provável

---

## Hipóteses e Simplificações

1. Tempos de execução conhecidos e determinísticos
2. Cada recurso executa uma tarefa por vez
3. Tarefas não são interrompidas
4. Sequência de operações de cada item é fixa
5. Tempos de transporte constantes
6. Falhas de recursos tratadas via reconfiguração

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