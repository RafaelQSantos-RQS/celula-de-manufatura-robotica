import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from comparador import executar_algoritmo, executar_comparacao  # noqa: E402
from problema import Instancia, ProblemaManufatura, carregar_instancia  # noqa: E402


class ProblemaManufaturaTest(unittest.TestCase):
    def test_itens_independentes_podem_rodar_em_paralelo(self):
        instancia = Instancia(
            nome="paralelo_minimo",
            n_robos=2,
            n_estacoes=1,
            n_itens=2,
            tarefas_por_item=1,
            robos=[
                {"id": "R1", "capacidades": ["soldagem"]},
                {"id": "R2", "capacidades": ["soldagem"]},
            ],
            estacoes=[{"id": "E1", "tipo": "apoio", "capacidades": []}],
            itens=[
                {"id": 1, "tarefas": ["soldagem"]},
                {"id": 2, "tarefas": ["soldagem"]},
            ],
            tempos_execucao={
                "R1": {"soldagem": 10},
                "R2": {"soldagem": 10},
                "E1": {},
            },
            tempos_transporte={
                "R1": {"R2": 1, "E1": 1},
                "R2": {"R1": 1, "E1": 1},
                "E1": {"R1": 1, "R2": 1},
            },
        )
        problema = ProblemaManufatura(instancia)

        s1 = problema.result(problema.initial_state, (1, 0, "R1"))
        s2 = problema.result(s1, (2, 0, "R2"))

        self.assertEqual(s2.makespan, 10)

        resultado = executar_algoritmo(problema, "UCS", instancia.nome, timeout_segundos=5)
        self.assertTrue(resultado.sucesso)
        self.assertEqual(resultado.makespan, 10)

    def test_mesmo_recurso_nao_paga_transporte(self):
        instancia = Instancia(
            nome="mesmo_recurso",
            n_robos=1,
            n_estacoes=1,
            n_itens=1,
            tarefas_por_item=2,
            robos=[{"id": "R1", "capacidades": ["a", "b"]}],
            estacoes=[{"id": "E1", "tipo": "apoio", "capacidades": []}],
            itens=[{"id": 1, "tarefas": ["a", "b"]}],
            tempos_execucao={"R1": {"a": 5, "b": 5}, "E1": {}},
            tempos_transporte={"R1": {"E1": 7}, "E1": {"R1": 7}},
        )
        problema = ProblemaManufatura(instancia)

        s1 = problema.result(problema.initial_state, (1, 0, "R1"))
        s2 = problema.result(s1, (1, 1, "R1"))

        self.assertEqual(s2.makespan, 10)

    def test_heuristica_nao_superestima_instancia_minima(self):
        instancia = Instancia(
            nome="heuristica_minima",
            n_robos=1,
            n_estacoes=1,
            n_itens=1,
            tarefas_por_item=1,
            robos=[{"id": "R1", "capacidades": ["a"]}],
            estacoes=[{"id": "E1", "tipo": "apoio", "capacidades": []}],
            itens=[{"id": 1, "tarefas": ["a"]}],
            tempos_execucao={"R1": {"a": 5}, "E1": {}},
            tempos_transporte={"R1": {"E1": 7}, "E1": {"R1": 7}},
        )
        problema = ProblemaManufatura(instancia)
        custo_otimo = problema.result(problema.initial_state, (1, 0, "R1")).makespan

        self.assertLessEqual(problema.heuristic(problema.initial_state), custo_otimo)

    def test_instancia_invalida_sem_transporte_falha_no_carregamento(self):
        dados = dict(
            nome="transporte_incompleto",
            n_robos=1,
            n_estacoes=1,
            n_itens=1,
            tarefas_por_item=1,
            robos=[{"id": "R1", "capacidades": ["a"]}],
            estacoes=[{"id": "E1", "tipo": "apoio", "capacidades": []}],
            itens=[{"id": 1, "tarefas": ["a"]}],
            tempos_execucao={"R1": {"a": 5}, "E1": {}},
            tempos_transporte={"R1": {}, "E1": {"R1": 2}},
        )

        with self.assertRaisesRegex(ValueError, "tempos_transporte de R1"):
            Instancia(**dados)

    def test_tres_instancias_manuais_tem_transporte_completo(self):
        for nome in ("instancia1.json", "instancia2.json", "instancia3.json"):
            instancia = carregar_instancia(str(ROOT / "src/instances" / nome))
            recursos = instancia.todos_recursos

            for de in recursos:
                for para in recursos:
                    if de == para:
                        self.assertEqual(instancia.tempo_transporte(de, para), 0.0)
                    else:
                        self.assertIsInstance(instancia.tempo_transporte(de, para), (int, float))

    def test_instancia1_roda_todos_algoritmos(self):
        instancia = carregar_instancia(str(ROOT / "src/instances/instancia1.json"))

        resultados = executar_comparacao(instancia, timeout_segundos=5)

        self.assertEqual(len(resultados), 5)
        self.assertTrue(all(r.sucesso for r in resultados))
        self.assertTrue(all(r.nos_expandidos > 0 for r in resultados))


if __name__ == "__main__":
    unittest.main()
