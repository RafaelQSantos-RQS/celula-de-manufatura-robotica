# Declaração sobre o uso de ferramentas de IA generativa

O grupo utilizou uma ferramenta de IA generativa como apoio pontual em partes específicas do desenvolvimento, em linha com o previsto no enunciado do Trabalho 1. O grupo continua responsável por validar, explicar e defender a modelagem, a heurística, os experimentos e o código entregues.

## Ferramenta e modelo

- **Claude Code**, usando o modelo **Claude Opus 4.7** (Anthropic).
- **Codex**, agente de programação baseado em **GPT-5** (OpenAI).

## Etapas em que a ferramenta foi utilizada

- Sugestões de refatoração de performance nos algoritmos de busca (memoização da heurística e canonicalização de estados para deduplicação no `graph_search`).
- Auxílio na estruturação de módulos utilitários acessórios: gerador reprodutível de instâncias, batch de execução com timeout por algoritmo e geração dos gráficos comparativos.
- Redação do arquivo `CLAUDE.md` (documentação interna de apoio ao próprio uso da ferramenta).
- Verificação de conformidade do projeto com as especificações dos dois `.docx` do enunciado.
- Diagnóstico e correção de bug na coleta de métricas: o `BaseViewer` do `simpleai` 0.8.3 não expõe `expanded_nodes`/`generated_nodes` em `stats`, então a leitura em `src/comparador.py` resultava sempre em zero. A correção foi introduzir uma subclasse `_ContadorViewer` que sobrescreve `handle_expanded` para acumular as duas contagens, alinhada à abordagem do exemplo `Exemplos-Aula-IA/Busca/exemplo_oito_rainhas.py` fornecido pelo professor.
- Diagnóstico e correção da modelagem temporal para permitir paralelismo real entre recursos, transporte zero quando a tarefa permanece no mesmo recurso e heurística admissível baseada em menor tempo de execução restante.

Itens **não** produzidos com apoio da ferramenta: escolha e interpretação dos experimentos, análise comparativa dos algoritmos, conclusões finais e apresentação oral.

## Transcrição dos prompts utilizados

A seguir, em ordem cronológica, os prompts fornecidos à ferramenta. Mensagens puramente operacionais (ex.: pedidos de checagem de progresso de execução em segundo plano) foram omitidas por não gerarem conteúdo.

---

**1.**

```
/init
```

**2.**

```
Otimize os algoritmos principalmente o A* que está demandando muito tempo
para rodar na instance2.json. Tenha em vista a arquitetura e padrao do
projeto e evite de as alterar a nao ser que seja necessário. Evite erros
e valide.
```

**3.**

```
O projeto está atendendo as especificacoes e requerimentos de
"Trabalho 1 - Estrutura do Trabalho e Entregáveis.docx" e
"Projeto 2 - Células de Manufatura 1.docx" ?
```

**4.**

```
Em que parte esta a exigencia de ~50 instancias?
```

**5.**

```
Tirando a parte do relatório que faremos pelo final. Atenda as outras
questoes que vc apontou. Sobre as instancias talvez seja o ideal criar
um arquivo de gerador de instancias, analise se essa é a melhor forma
viavel.
```

**6.**

```
Com o gerador agora, como eu executo as instancias?
```

**7.**

```
Atualize o Claude.md para que adicione no contexto a necessidade de
seguir as especificacoes e requerimentos de
"Trabalho 1 - Estrutura do Trabalho e Entregáveis.docx" e
"Projeto 2 - Células de Manufatura 1.docx".
```

**8.**

```
Tendo em vista o requerimento de IA do docx, inicie essa seção do
relatório com os prompts e comandos que foram usados. Coloque apenas
o que for necessário.
```

**9.**

```
Verifique se está atendendo todos os requisitos/requerimentos propostos
```

**10.** (Codex, GPT-5 — pedido de análise dos algoritmos contra o material-base do professor em `Exemplos-Aula-IA/`)

```
Analise a pasta Exemplos-Aula-IA fornecida pelo professor e veja se o
projeto está de acordo com os algoritmos. Aponte divergências.
```

**11.**

```
A pasta Exemplos-Aula-IA/ é o repositorio que o professor da disciplina
forneceu para ser usado como base para criar esse projeto. Pedi para o
codex analisar e ver se está de acordo com os algoritmos e ele forneceu
o output a seguir. Analise para ver se é valido.

[output do Codex apontando que `BaseViewer.stats` em simpleai 0.8.3 só
expõe `max_fringe_size`, `visited_nodes` e `iterations`, e que o exemplo
do professor conta expansões via eventos `expanded` em `viewer.events` —
portanto as leituras `expanded_nodes`/`generated_nodes` em
`src/comparador.py:119` retornam sempre 0]
```

**12.**

```
prossiga
```

_(autorização para implementar a correção planejada: subclasse
`_ContadorViewer(BaseViewer)` em `src/comparador.py` que acumula
`expanded_nodes` e `generated_nodes` ao interceptar `handle_expanded`.)_

**13.** (Codex, GPT-5 — verificação de requisitos, discussão de modelagem temporal e heurística)

```
Verifique se o codigo desse projeto está atendendo tudos os requerimentos/requesitos propostos, menos a criacao de relatório que será criado depois.
```

**14.**

```
Pq a modelagem temporal não representa paralelismo real e a heurística, como está, não é admissível? O claude nunca apontoou isso nas analises que ele fez.
```

**15.**

```
Mas isso tudo que vc falou é proposto como requesito para as tarefas nos documentos? E também há isso implementado no repostorio fornecido pelo professor?
```

**16.**

```
Honetamente nao entendi o que vc explicou. Porém se há implementacao disso tudo que disse no codigo de professor, me mostre exemplos.
```

**17.**

```
Entao implemente tudo que vc sugeriu, se eu nao gostar do seu plano, recusarei.
```

**18.**

```
Implement the plan.
```

**19.**

```
Sobre os cvs, remova os desatualizados. Também analise novamente se há algo a ser modificado para atender os requisitos.
```

**20.**

```
Entao altere o timeout para 30s
```

**20.** (Codex, GPT-5 — criação de skill local do Codex baseada na skill do Claude)

```
baseado na skill que fiz pelo claude em .claude/skills/verificar-requisitos/SKILL.md faça uma skill para vc nesse projeto
```

_Resposta/ação resumida: criação de `.codex/skills/verificar-requisitos/SKILL.md` e `.codex/skills/verificar-requisitos/agents/openai.yaml`, adaptando o fluxo da auditoria de requisitos para o ambiente do Codex e mantendo as fontes autoritativas do projeto._
