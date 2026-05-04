"""
Problema de Reconfiguração de Célula de Manufatura.
Modelagem como Flexible Job Shop Scheduling Problem (FJSSP).
"""
import json
from dataclasses import dataclass, field
from typing import Tuple, List, Dict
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

    def __post_init__(self):
        self._validar()

    @property
    def todos_recursos(self) -> List[str]:
        """Retorna todos os recursos (robôs + estações)."""
        return [r["id"] for r in self.robos] + [e["id"] for e in self.estacoes]

    def _capacidades_por_recurso(self) -> Dict[str, set]:
        capacidades: Dict[str, set] = {}
        for robo in self.robos:
            capacidades[robo["id"]] = set(robo.get("capacidades", []))
        for estacao in self.estacoes:
            capacidades[estacao["id"]] = set(estacao.get("capacidades", []))
        return capacidades

    def _validar(self) -> None:
        """Valida contratos estruturais mínimos da instância."""
        recursos = self.todos_recursos
        recursos_set = set(recursos)
        if len(recursos) != len(recursos_set):
            raise ValueError("IDs de recursos duplicados na instância")

        capacidades = self._capacidades_por_recurso()

        chaves_exec = set(self.tempos_execucao)
        if chaves_exec != recursos_set:
            faltantes = sorted(recursos_set - chaves_exec)
            desconhecidos = sorted(chaves_exec - recursos_set)
            partes = []
            if faltantes:
                partes.append(f"faltando linhas de execução para {faltantes}")
            if desconhecidos:
                partes.append(f"recursos desconhecidos em tempos_execucao {desconhecidos}")
            raise ValueError("; ".join(partes))

        for recurso, tempos in self.tempos_execucao.items():
            extras = sorted(set(tempos) - capacidades[recurso])
            if extras:
                raise ValueError(
                    f"tempos_execucao de {recurso} contém tarefas fora das capacidades: {extras}"
                )

        chaves_transp = set(self.tempos_transporte)
        if chaves_transp != recursos_set:
            faltantes = sorted(recursos_set - chaves_transp)
            desconhecidos = sorted(chaves_transp - recursos_set)
            partes = []
            if faltantes:
                partes.append(f"faltando linhas de transporte para {faltantes}")
            if desconhecidos:
                partes.append(f"recursos desconhecidos em tempos_transporte {desconhecidos}")
            raise ValueError("; ".join(partes))

        for de in recursos:
            destinos = set(self.tempos_transporte.get(de, {}))
            desconhecidos = sorted(destinos - recursos_set)
            if desconhecidos:
                raise ValueError(
                    f"tempos_transporte de {de} contém destinos desconhecidos: {desconhecidos}"
                )
            faltantes = sorted(r for r in recursos if r != de and r not in destinos)
            if faltantes:
                raise ValueError(
                    f"tempos_transporte de {de} não define pares para: {faltantes}"
                )

        tarefas_por_recurso = {
            tarefa: [r for r in recursos if tarefa in capacidades[r]]
            for tarefa in {t for item in self.itens for t in item.get("tarefas", [])}
        }
        for tarefa, capazes in tarefas_por_recurso.items():
            if not capazes:
                raise ValueError(f"nenhum recurso executa a tarefa '{tarefa}'")
            sem_tempo = [r for r in capazes if tarefa not in self.tempos_execucao[r]]
            if sem_tempo:
                raise ValueError(
                    f"tarefa '{tarefa}' não tem tempo de execução em recursos capazes: {sem_tempo}"
                )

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
        if de == para:
            return 0.0
        try:
            return self.tempos_transporte[de][para]
        except KeyError as exc:
            raise ValueError(
                f"Tempo de transporte ausente entre recursos distintos: {de} -> {para}"
            ) from exc


@dataclass
class Estado:
    """
    Representa um estado do problema de busca.
    
    - medicoes: sequência de alocações (item_id, tarefa_idx, recurso_id)
    - ocupacao: dict {recurso: tempo_livre}
    - conclusoes: dict {(item_id, tarefa_idx): tempo_fim}
    - recursos_tarefas: dict {(item_id, tarefa_idx): recurso_id}
    - makespan: tempo total decorrido
    """
    medicoes: Tuple = field(default_factory=tuple)
    ocupacao: Dict[str, float] = field(default_factory=dict)
    conclusoes: Dict[Tuple[int, int], float] = field(default_factory=dict)
    recursos_tarefas: Dict[Tuple[int, int], str] = field(default_factory=dict)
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

        # Para cada tarefa, o menor tempo de execução possível. Transporte e
        # contenção de recursos são ignorados aqui de propósito: isso mantém a
        # heurística como limite inferior admissível do tempo restante.
        self._h_tarefa: Dict[str, float] = {}
        for tarefa in todas_tarefas:
            melhor = float('inf')
            for r in self._recursos_por_tarefa[tarefa]:
                t_exec = instancia.tempo_execucao(tarefa, r)
                if t_exec == float('inf'):
                    continue
                if t_exec < melhor:
                    melhor = t_exec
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

        O estado mantém a ordem de despacho em `medicoes`, pois a ordem em que
        tarefas entram nos recursos afeta a ocupação e o makespan. Tarefas de
        itens diferentes podem iniciar em paralelo quando usam recursos livres.
        """
        item_id, tarefa_idx, recurso_id = action
        tarefa = self._itens_tarefas[item_id][tarefa_idx]

        tempo_exec = self.instancia.tempo_execucao(tarefa, recurso_id)

        tempo_inicio = estado.ocupacao.get(recurso_id, 0.0)

        if tarefa_idx > 0:
            chave_anterior = (item_id, tarefa_idx - 1)
            recurso_anterior = estado.recursos_tarefas[chave_anterior]
            fim_anterior = estado.conclusoes[chave_anterior]
            tempo_transp = self.instancia.tempo_transporte(recurso_anterior, recurso_id)
            tempo_inicio = max(tempo_inicio, fim_anterior + tempo_transp)

        tempo_fim = tempo_inicio + tempo_exec

        nova_ocupacao = dict(estado.ocupacao)
        nova_ocupacao[recurso_id] = tempo_fim

        novo_makespan = max(estado.makespan, tempo_fim)

        novas_medicoes = estado.medicoes + (action,)
        novas_conclusoes = dict(estado.conclusoes)
        novas_conclusoes[(item_id, tarefa_idx)] = tempo_fim
        novos_recursos_tarefas = dict(estado.recursos_tarefas)
        novos_recursos_tarefas[(item_id, tarefa_idx)] = recurso_id

        return Estado(
            medicoes=novas_medicoes,
            ocupacao=nova_ocupacao,
            conclusoes=novas_conclusoes,
            recursos_tarefas=novos_recursos_tarefas,
            makespan=novo_makespan,
        )

    def is_goal(self, estado: Estado) -> bool:
        """Verifica se o estado é um estado objetivo."""
        return len(estado.medicoes) == self._total_tarefas

    def heuristic(self, estado: Estado) -> float:
        """
        Heurística MTBC (Menor Tempo de Conclusão Balanceado).
        Para cada item, soma os menores tempos de execução das tarefas
        pendentes a partir do instante em que o item já está pronto. Ignora
        transportes futuros e contenção de recursos, portanto nunca supera o
        tempo adicional real necessário para concluir o lote.
        """
        if len(estado.medicoes) == self._total_tarefas:
            return 0.0

        tarefas_feitas = self._contagem_tarefas_feitas(estado)

        menor_makespan_final = estado.makespan
        for item_id, tarefas_item in self._itens_tarefas.items():
            idx_atual = tarefas_feitas.get(item_id, 0)
            if idx_atual >= len(tarefas_item):
                continue

            if idx_atual == 0:
                tempo_pronto_item = 0.0
            else:
                tempo_pronto_item = estado.conclusoes[(item_id, idx_atual - 1)]

            tempo_item = tempo_pronto_item
            for idx in range(idx_atual, len(tarefas_item)):
                tempo_item += self._h_tarefa.get(tarefas_item[idx], 0.0)
            if tempo_item > menor_makespan_final:
                menor_makespan_final = tempo_item

        return max(0.0, menor_makespan_final - estado.makespan)

    def cost(self, state1: Estado, action, state2: Estado) -> float:
        """Custo da transição entre estados."""
        return state2.makespan - state1.makespan
