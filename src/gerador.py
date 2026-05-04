"""
Gerador reprodutível de instâncias para o problema de reconfiguração
da célula de manufatura.

A geração é determinística para um dado `seed` e produz o mesmo schema
JSON consumido por `carregar_instancia` em `problema.py`. Invariantes:
  - toda tarefa usada em `itens[].tarefas` tem ao menos um recurso capaz;
  - `tempos_execucao[r][t]` só existe para pares (r, t) onde `r` é capaz;
  - `tempos_transporte[de][para]` existe para todo par distinto de recursos;
  - tempos são inteiros positivos.
"""
import json
import random
from pathlib import Path
from typing import Dict, List, Optional, Tuple


CAPACIDADES = [
    "soldagem",
    "montagem",
    "pintura",
    "teste",
    "inspecao",
    "embalagem",
    "usinagem",
    "calibragem",
]

TIPOS_ESTACAO = {
    "pintura": "pintura",
    "teste": "teste",
    "embalagem": "embalagem",
    "inspecao": "inspecao",
    "usinagem": "usinagem",
    "calibragem": "calibragem",
    "soldagem": "soldagem",
    "montagem": "montagem",
}

FAIXA_EXEC = (2, 8)
FAIXA_TRANSP = (1, 4)
CAPS_POR_ROBO = (2, 3)


def _capacidades_disponiveis(robos: List[Dict], estacoes: List[Dict]) -> set:
    cobertura = set()
    for r in robos:
        cobertura.update(r["capacidades"])
    for e in estacoes:
        cobertura.update(e["capacidades"])
    return cobertura


def gerar_instancia(
    seed: int,
    n_robos: int,
    n_estacoes: int,
    n_itens: int,
    tarefas_por_item: int,
    nome: Optional[str] = None,
) -> Dict:
    """Gera uma instância válida como dicionário (pronto para serializar)."""
    rng = random.Random(seed)

    if n_robos < 1 or n_estacoes < 1 or n_itens < 1 or tarefas_por_item < 1:
        raise ValueError("Parâmetros devem ser >= 1")

    # Cada estação vira especialista numa capacidade distinta (quando possível).
    caps_disponiveis = list(CAPACIDADES)
    rng.shuffle(caps_disponiveis)
    if n_estacoes > len(caps_disponiveis):
        # permite repetição controlada caso o usuário peça muitas estações
        caps_estacoes = [rng.choice(CAPACIDADES) for _ in range(n_estacoes)]
    else:
        caps_estacoes = caps_disponiveis[:n_estacoes]

    estacoes = []
    for i, cap in enumerate(caps_estacoes, start=1):
        estacoes.append(
            {
                "id": f"E{i}",
                "tipo": TIPOS_ESTACAO.get(cap, cap),
                "capacidades": [cap],
            }
        )

    # Robôs recebem 2-3 capacidades. Ao menos um robô garante cada
    # capacidade que ficou de fora das estações (quando cabível).
    robos = []
    for i in range(1, n_robos + 1):
        k = rng.randint(*CAPS_POR_ROBO)
        k = min(k, len(CAPACIDADES))
        caps = rng.sample(CAPACIDADES, k)
        robos.append({"id": f"R{i}", "capacidades": caps})

    # Tarefas dos itens são escolhidas apenas entre capacidades efetivamente
    # cobertas por algum recurso (garante solvabilidade por construção).
    cobertura = _capacidades_disponiveis(robos, estacoes)
    pool_tarefas = sorted(cobertura)

    itens = []
    for item_id in range(1, n_itens + 1):
        tarefas = [rng.choice(pool_tarefas) for _ in range(tarefas_por_item)]
        itens.append({"id": item_id, "tarefas": tarefas})

    # Tempos de execução somente para pares (recurso, tarefa) capazes.
    tempos_execucao: Dict[str, Dict[str, int]] = {}
    for r in robos:
        tempos_execucao[r["id"]] = {
            t: rng.randint(*FAIXA_EXEC) for t in r["capacidades"]
        }
    for e in estacoes:
        tempos_execucao[e["id"]] = {
            t: rng.randint(*FAIXA_EXEC) for t in e["capacidades"]
        }

    # Tempos de transporte para todo par distinto.
    recursos = [r["id"] for r in robos] + [e["id"] for e in estacoes]
    tempos_transporte: Dict[str, Dict[str, int]] = {r: {} for r in recursos}
    for de in recursos:
        for para in recursos:
            if de == para:
                continue
            tempos_transporte[de][para] = rng.randint(*FAIXA_TRANSP)

    if nome is None:
        nome = (
            f"Gerada seed={seed} "
            f"r={n_robos} e={n_estacoes} i={n_itens} t={tarefas_por_item}"
        )

    return {
        "nome": nome,
        "n_robos": n_robos,
        "n_estacoes": n_estacoes,
        "n_itens": n_itens,
        "tarefas_por_item": tarefas_por_item,
        "robos": robos,
        "estacoes": estacoes,
        "itens": itens,
        "tempos_execucao": tempos_execucao,
        "tempos_transporte": tempos_transporte,
    }


def salvar_instancia(inst: Dict, caminho: str) -> None:
    """Serializa a instância em JSON com chaves ordenadas (reprodutibilidade byte-a-byte)."""
    Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    with open(caminho, "w") as f:
        json.dump(inst, f, indent=2, ensure_ascii=False, sort_keys=True)
        f.write("\n")


# Perfis (n_robos, n_estacoes, n_itens, tarefas_por_item) usados em `gerar_lote`.
# O lote padrão do relatório usa 35 instâncias pequenas e 15 moderadas para
# manter reprodutibilidade e ainda expor o efeito de escala.
PERFIS_PADRAO: List[Tuple[int, int, int, int]] = (
    [(2, 2, 2, 2)] * 35
    + [(3, 3, 3, 2)] * 15
)


def gerar_lote(
    seed_base: int,
    destino: Path,
    quantidade: int = 50,
    perfis: Optional[List[Tuple[int, int, int, int]]] = None,
) -> List[Path]:
    """
    Gera `quantidade` instâncias em `destino`, uma por arquivo, seeds deterministas.
    Se `perfis` for None, usa `PERFIS_PADRAO` ciclicamente até preencher `quantidade`.
    """
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)

    perfis = perfis or PERFIS_PADRAO
    caminhos: List[Path] = []
    for i in range(quantidade):
        n_robos, n_estacoes, n_itens, tarefas_por_item = perfis[i % len(perfis)]
        seed = seed_base + i
        inst = gerar_instancia(
            seed=seed,
            n_robos=n_robos,
            n_estacoes=n_estacoes,
            n_itens=n_itens,
            tarefas_por_item=tarefas_por_item,
        )
        nome_arquivo = (
            f"gen_s{seed}_r{n_robos}_e{n_estacoes}_i{n_itens}_t{tarefas_por_item}.json"
        )
        caminho = destino / nome_arquivo
        salvar_instancia(inst, str(caminho))
        caminhos.append(caminho)

    return caminhos
