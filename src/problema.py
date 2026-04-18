"""
Problema de Reconfiguração de Célula de Manufatura.
Modelagem como Flexible Job Shop Scheduling Problem (FJSSP).
"""
import json
from dataclasses import dataclass, field
from typing import Tuple, List, Dict, Optional, Any
from simpleai.search import SearchProblem


@dataclass
class Instancia:
    """Representa uma instância do problema."""
    nome: str
    n_robos: int
    n_estacoes: int
    n_itens: int
    tarefas_por_item: int
    robos: List[Dict]
    estacoes: List[Dict]
    itens: List[Dict]
    tempos_execucao: Dict[str, Dict[str, float]]
    tempos_transporte: Dict[str, Dict[str, float]]

    @property
    def todos_recursos(self) -> List[str]:
        """Retorna todos os recursos (robôs + estações)."""
        return [r["id"] for r in self.robos] + [e["id"] for e in self.estacoes]

    def pode_executar(self, tarefa: str, recurso: str) -> bool:
        """Verifica se um recurso pode executar uma tarefa."""
        for robo in self.robos:
            if robo["id"] == recurso:
                return tarefa in robo.get("capacidades", [])
        for estacao in self.estacoes:
            if estacao["id"] == recurso:
                return tarefa in estacao.get("capacidades", [])
        return False

    def tempo_execucao(self, tarefa: str, recurso: str) -> float:
        """Retorna o tempo de execução de uma tarefa em um recurso."""
        return self.tempos_execucao.get(recurso, {}).get(tarefa, float('inf'))

    def tempo_transporte(self, de: str, para: str) -> float:
        """Retorna o tempo de transporte entre dois recursos."""
        return self.tempos_transporte.get(de, {}).get(para, 1)


@dataclass
class Estado:
    """
    Representa um estado do problema de busca.
    
    - medicoes: tuple de alocações (item_id, tarefa_idx, recurso_id)
    - ocupacao: dict {recurso: tempo_livre}
    - makespan: tempo total decorrido
    """
    medicoes: Tuple = field(default_factory=tuple)
    ocupacao: Dict[str, float] = field(default_factory=dict)
    makespan: float = 0.0

    def __hash__(self):
        return hash(self.medicoes)


def carregar_instancia(caminho: str) -> Instancia:
    """Carrega uma instância a partir de um arquivo JSON."""
    with open(caminho, 'r') as f:
        dados = json.load(f)
    return Instancia(**dados)


class ProblemaManufatura(SearchProblem):
    """
    Problema de reconfiguração de célula de manufatura modelado como FJSSP.
    Herda de SearchProblem do simpleai.
    """

    def __init__(self, instancia: Instancia):
        self.instancia = instancia
        estado_inicial = Estado()
        super().__init__(initial_state=estado_inicial)

    def actions(self, estado: Estado) -> List[Tuple[int, int, str]]:
        """
        Retorna todas as ações legais para o estado atual.
        Ação = (item_id, tarefa_idx, recurso_id)
        """
        acoes = []

        tarefas_feitas = {}
        for item_id, tarefa_idx, _ in estado.medicoes:
            if item_id not in tarefas_feitas:
                tarefas_feitas[item_id] = 0
            tarefas_feitas[item_id] += 1

        for item in self.instancia.itens:
            item_id = item["id"]
            tarefas_item = item["tarefas"]

            idx = tarefas_feitas.get(item_id, 0)
            if idx >= len(tarefas_item):
                continue

            tarefa = tarefas_item[idx]

            for recurso in self.instancia.todos_recursos:
                if self.instancia.pode_executar(tarefa, recurso):
                    acoes.append((item_id, idx, recurso))

        return acoes

    def result(self, estado: Estado, action: Tuple[int, int, str]) -> Estado:
        """
        Aplica uma ação e retorna o novo estado.
        Action = (item_id, tarefa_idx, recurso_id)
        """
        item_id, tarefa_idx, recurso_id = action
        item = self.instancia.itens[item_id - 1]
        tarefa = item["tarefas"][tarefa_idx]

        tempo_exec = self.instancia.tempo_execucao(tarefa, recurso_id)

        tempo_inicio = estado.makespan
        if recurso_id in estado.ocupacao:
            tempo_inicio = max(tempo_inicio, estado.ocupacao[recurso_id])

        if tarefa_idx > 0:
            recurso_anterior = None
            for m_item_id, m_tarefa_idx, m_recurso in estado.medicoes:
                if m_item_id == item_id and m_tarefa_idx == tarefa_idx - 1:
                    recurso_anterior = m_recurso
                    break

            if recurso_anterior:
                tempo_transp = self.instancia.tempo_transporte(recurso_anterior, recurso_id)
                tempo_inicio = max(tempo_inicio, estado.ocupacao.get(recurso_anterior, 0) + tempo_transp)

        tempo_fim = tempo_inicio + tempo_exec

        nova_ocupacao = dict(estado.ocupacao)
        nova_ocupacao[recurso_id] = tempo_fim

        novo_makespan = max(estado.makespan, tempo_fim)

        novo_estado = Estado(
            medicoes=estado.medicoes + (action,),
            ocupacao=nova_ocupacao,
            makespan=novo_makespan
        )

        return novo_estado

    def is_goal(self, estado: Estado) -> bool:
        """Verifica se o estado é um estado objetivo."""
        total_tarefas = self.instancia.n_itens * self.instancia.tarefas_por_item
        return len(estado.medicoes) == total_tarefas

    def heuristic(self, estado: Estado) -> float:
        """
        Heurística MTBC (Menor Tempo de Conclusão Balanceado).
        Estima o custo restante até o estado objetivo.
        """
        tarefas_restantes = self.instancia.n_itens * self.instancia.tarefas_por_item - len(estado.medicoes)

        if tarefas_restantes == 0:
            return 0.0

        melhor_caso_tarefas = []

        tarefas_feitas = {}
        for item_id, tarefa_idx, _ in estado.medicoes:
            if item_id not in tarefas_feitas:
                tarefas_feitas[item_id] = []
            tarefas_feitas[item_id].append(tarefa_idx)

        for item in self.instancia.itens:
            item_id = item["id"]
            tarefas_item = item["tarefas"]

            idx_atual = tarefas_feitas.get(item_id, [-1])[-1] + 1 if item_id in tarefas_feitas else 0

            tempo_item = 0.0
            for idx in range(idx_atual, len(tarefas_item)):
                tarefa = tarefas_item[idx]

                melhor_tempo = float('inf')
                for recurso in self.instancia.todos_recursos:
                    if self.instancia.pode_executar(tarefa, recurso):
                        tempo = self.instancia.tempo_execucao(tarefa, recurso)
                        min_transp = min(
                            self.instancia.tempo_transporte(de, recurso)
                            for de in self.instancia.todos_recursos
                        )
                        melhor_tempo = min(melhor_tempo, tempo + min_transp)

                tempo_item += melhor_tempo if melhor_tempo != float('inf') else 0

            melhor_caso_tarefas.append(tempo_item)

        estimativa = max(melhor_caso_tarefas) if melhor_caso_tarefas else 0

        return estimativa

    def value(self, estado: Estado) -> float:
        """Retorna o valor do estado (makespan) para busca gulosa."""
        return -estado.makespan

    def cost(self, state1: Estado, action, state2: Estado) -> float:
        """Custo da transição entre estados."""
        return state2.makespan - state1.makespan