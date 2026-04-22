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

        recursos = instancia.todos_recursos
        self._recursos = recursos

        self._capacidades_por_recurso: Dict[str, set] = {}
        for robo in instancia.robos:
            self._capacidades_por_recurso[robo["id"]] = set(robo.get("capacidades", []))
        for estacao in instancia.estacoes:
            self._capacidades_por_recurso[estacao["id"]] = set(estacao.get("capacidades", []))

        self._itens_tarefas: Dict[int, List[str]] = {
            item["id"]: item["tarefas"] for item in instancia.itens
        }

        todas_tarefas = set()
        for tarefas in self._itens_tarefas.values():
            todas_tarefas.update(tarefas)

        self._recursos_por_tarefa: Dict[str, List[str]] = {
            t: [r for r in recursos if t in self._capacidades_por_recurso[r]]
            for t in todas_tarefas
        }

        # Menor tempo de transporte CHEGANDO em cada recurso (a partir de qualquer outro).
        # Usado para o limite inferior da heurística — independe do estado.
        self._min_transp_para: Dict[str, float] = {
            r: min(instancia.tempo_transporte(de, r) for de in recursos)
            for r in recursos
        }

        # Para cada tarefa, o melhor (tempo_exec + transporte mínimo de chegada).
        # É o custo ótimo isolado de executar essa tarefa em qualquer lugar.
        self._h_tarefa: Dict[str, float] = {}
        for tarefa in todas_tarefas:
            melhor = float('inf')
            for r in self._recursos_por_tarefa[tarefa]:
                t_exec = instancia.tempo_execucao(tarefa, r)
                if t_exec == float('inf'):
                    continue
                candidato = t_exec + self._min_transp_para[r]
                if candidato < melhor:
                    melhor = candidato
            self._h_tarefa[tarefa] = 0.0 if melhor == float('inf') else melhor

        self._total_tarefas = instancia.n_itens * instancia.tarefas_por_item

        estado_inicial = Estado()
        super().__init__(initial_state=estado_inicial)

    def _contagem_tarefas_feitas(self, estado: Estado) -> Dict[int, int]:
        """Conta quantas tarefas já foram alocadas por item."""
        contagem: Dict[int, int] = {}
        for item_id, _, _ in estado.medicoes:
            contagem[item_id] = contagem.get(item_id, 0) + 1
        return contagem

    def actions(self, estado: Estado) -> List[Tuple[int, int, str]]:
        """
        Retorna todas as ações legais para o estado atual.
        Ação = (item_id, tarefa_idx, recurso_id)
        """
        tarefas_feitas = self._contagem_tarefas_feitas(estado)

        acoes: List[Tuple[int, int, str]] = []
        for item_id, tarefas_item in self._itens_tarefas.items():
            idx = tarefas_feitas.get(item_id, 0)
            if idx >= len(tarefas_item):
                continue
            tarefa = tarefas_item[idx]
            for recurso in self._recursos_por_tarefa.get(tarefa, ()):
                acoes.append((item_id, idx, recurso))

        return acoes

    def result(self, estado: Estado, action: Tuple[int, int, str]) -> Estado:
        """
        Aplica uma ação e retorna o novo estado.
        Action = (item_id, tarefa_idx, recurso_id)

        O novo `medicoes` é mantido ordenado para que conjuntos de alocações
        equivalentes (alcançados por ordens diferentes de despacho) produzam
        o mesmo estado e sejam deduplicados pelo graph_search. Isso é seguro
        porque o makespan resultante só depende do conjunto de alocações,
        não da ordem em que foram atribuídas.
        """
        item_id, tarefa_idx, recurso_id = action
        tarefa = self._itens_tarefas[item_id][tarefa_idx]

        tempo_exec = self.instancia.tempo_execucao(tarefa, recurso_id)

        tempo_inicio = estado.makespan
        if recurso_id in estado.ocupacao:
            tempo_inicio = max(tempo_inicio, estado.ocupacao[recurso_id])

        if tarefa_idx > 0:
            for m_item_id, m_tarefa_idx, m_recurso in estado.medicoes:
                if m_item_id == item_id and m_tarefa_idx == tarefa_idx - 1:
                    tempo_transp = self.instancia.tempo_transporte(m_recurso, recurso_id)
                    tempo_inicio = max(
                        tempo_inicio,
                        estado.ocupacao.get(m_recurso, 0) + tempo_transp,
                    )
                    break

        tempo_fim = tempo_inicio + tempo_exec

        nova_ocupacao = dict(estado.ocupacao)
        nova_ocupacao[recurso_id] = tempo_fim

        novo_makespan = max(estado.makespan, tempo_fim)

        novas_medicoes = tuple(sorted(estado.medicoes + (action,)))

        return Estado(
            medicoes=novas_medicoes,
            ocupacao=nova_ocupacao,
            makespan=novo_makespan,
        )

    def is_goal(self, estado: Estado) -> bool:
        """Verifica se o estado é um estado objetivo."""
        return len(estado.medicoes) == self._total_tarefas

    def heuristic(self, estado: Estado) -> float:
        """
        Heurística MTBC (Menor Tempo de Conclusão Balanceado).
        Estima o custo restante até o estado objetivo usando, por tarefa
        pendente, o melhor (tempo_exec + transporte mínimo de chegada)
        pré-computado. É admissível porque cada tarefa tem que pagar pelo
        menos esse custo, e o gargalo de um item é um limite inferior do
        tempo total restante.
        """
        if len(estado.medicoes) == self._total_tarefas:
            return 0.0

        tarefas_feitas = self._contagem_tarefas_feitas(estado)

        max_tempo_item = 0.0
        for item_id, tarefas_item in self._itens_tarefas.items():
            idx_atual = tarefas_feitas.get(item_id, 0)
            if idx_atual >= len(tarefas_item):
                continue
            tempo_item = 0.0
            for idx in range(idx_atual, len(tarefas_item)):
                tempo_item += self._h_tarefa.get(tarefas_item[idx], 0.0)
            if tempo_item > max_tempo_item:
                max_tempo_item = tempo_item

        return max_tempo_item

    def value(self, estado: Estado) -> float:
        """Retorna o valor do estado (makespan) para busca gulosa."""
        return -estado.makespan

    def cost(self, state1: Estado, action, state2: Estado) -> float:
        """Custo da transição entre estados."""
        return state2.makespan - state1.makespan