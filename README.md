# Edge-Cloud Task Allocation Simulator

Mini-simulador reprodutivel em Python para decidir onde executar tarefas em uma infraestrutura Edge-Cloud. O projeto compara politicas classicas, uma meta-heuristica simples e um planejador agentic offline para apoiar analise de trade-offs entre SLA, latencia, custo e energia.

Este repositório foi planejado para o desafio tecnico de bolsa do AI Horizon Labs / UNIPAMPA.

## Instalação

Requisito: Python 3.11 ou superior.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

Tambem e possivel rodar sem instalar, usando `PYTHONPATH=src`.

## Como executar

Executar um unico cenario:

```bash
PYTHONPATH=src python -m edgecloudsim.cli run \
  --scenario scenarios/balanced.json \
  --policy agentic_planner \
  --out results/run
```

Comparar politicas em multiplas seeds:

```bash
PYTHONPATH=src python -m edgecloudsim.cli benchmark \
  --scenario scenarios/latency_critical.json \
  --policies cloud_first edge_first least_loaded weighted_greedy simulated_annealing agentic_planner \
  --seeds 1 2 3 4 5 \
  --out results/benchmark
```

Tambem e possivel passar varios cenarios no mesmo benchmark:

```bash
PYTHONPATH=src python -m edgecloudsim.cli benchmark \
  --scenario scenarios/balanced.json scenarios/edge_overload.json scenarios/latency_critical.json \
  --policies cloud_first edge_first least_loaded weighted_greedy simulated_annealing agentic_planner \
  --seeds 1 2 3 \
  --out results/benchmark-all
```

Gerar relatorio interpretativo:

```bash
PYTHONPATH=src python -m edgecloudsim.cli report \
  --input results/benchmark \
  --out docs/report.html
```

## Implementação Planejada

O simulador usa modelos simples para:

- `Node`: no de borda ou nuvem, CPU, memoria, latencia base, banda, energia, custo e disponibilidade.
- `Task`: carga computacional, memoria exigida, dados de entrada/saida, deadline e prioridade.
- `Decision`: no escolhido, tempos, custo, energia, SLA e explicacao.
- `Metrics`: SLA, latencia media/p95, makespan, custo, energia, alocacoes edge/cloud e score.

Politicas implementadas:

- `cloud_first`: prioriza nuvem.
- `edge_first`: prioriza borda.
- `least_loaded`: escolhe o no menos carregado.
- `weighted_greedy`: usa score ponderado por SLA, latencia, custo e energia.
- `simulated_annealing`: variacao exploratoria simples sobre o score.
- `agentic_planner`: planejador agentic offline e explicavel.

O simulador continua funcional mesmo que as politicas avancadas sejam ignoradas.

## Agentic Planner

O `agentic_planner` e um planejador agentic offline, explicavel e reprodutivel. Ele nao usa LLM real por padrao e nao decide magicamente.

Fluxo:

1. Perceber o estado da tarefa e dos nos candidatos.
2. Analisar se o cenario e mais sensivel a latencia, custo, energia, carga ou prioridade.
3. Usar ferramentas internas para estimar latencia, custo, energia, SLA e carga.
4. Comparar alternativas candidatas.
5. Escolher a decisao mais adequada ao perfil identificado.
6. Explicar a decisao tomada.

Esse componente simula uma arquitetura agentic offline inspirada em Agentic AI. Uma integracao futura com LLM local, como Ollama, pode ser adicionada sem tornar o projeto dependente de servicos pagos.

## Fórmulas Documentadas

As formulas sao simplificadas para manter interpretabilidade:

- `tempo_transferencia_s = (entrada_mb + saida_mb) * 8 / banda_mbps`
- `tempo_execucao_s = carga_computacional / capacidade_do_no`
- `latencia_total_ms = latencia_base_ms + transferencia_ms + execucao_ms + espera_em_fila_ms`
- `custo = tempo_execucao_s * custo_por_segundo`
- `energia_joules = tempo_execucao_s * watts_do_no`

O score geral combina SLA, latencia, custo e energia com pesos definidos em cada cenario JSON.

## Cenários

- `balanced.json`: cenario equilibrado.
- `edge_overload.json`: bordas com poucos recursos.
- `latency_critical.json`: tarefas sensiveis a latencia.
- `energy_sensitive.json`: foco em menor consumo energetico.
- `cloud_expensive.json`: nuvem com custo elevado.
- `high_priority_mix.json`: mistura de tarefas criticas e normais.

## Reprodutibilidade

Todos os experimentos usam seeds fixas, cenarios versionados em JSON e comandos documentados. Assim, qualquer pessoa pode reproduzir os resultados localmente sem depender de servicos externos.

## Relatório e interpretação

O relatorio Markdown/HTML destaca:

- ranking por cenario;
- melhor SLA;
- menor latencia;
- menor custo;
- menor energia;
- melhor equilibrio geral;
- analise de trade-offs.

O ranking geral considera SLA, latencia, custo e energia. Os pesos podem ser ajustados conforme o objetivo do cenario.

## Limitações

Este simulador e uma abstracao simplificada. Ele nao executa aplicacoes reais em nos fisicos, nao modela todos os detalhes de rede e usa formulas aproximadas para latencia, custo e energia.

O `agentic_planner` e offline e explicavel, sem uso obrigatorio de LLM externo. O objetivo e demonstrar uma arquitetura reprodutivel para comparacao de estrategias de alocacao.

## Trabalhos futuros

- Integracao opcional com LLM local usando Ollama.
- Simulacao temporal mais realista.
- Inclusao de falhas de rede, mobilidade e indisponibilidade de nos.
- Comparacao com outras meta-heuristicas.
- Execucao real usando Docker, Kubernetes ou ambientes Edge-Cloud.
- Expansao para cenarios com multiplas aplicacoes e dependencias entre tarefas.

## Testes

```bash
PYTHONPATH=src python -m unittest discover -s tests -p 'test_*.py'
```

Os testes validam formulas, determinismo por seed, restricoes de memoria, geracao de metricas e comandos CLI.

## Critérios de Conclusão

O projeto e considerado concluido quando:

- todos os cenarios JSON puderem ser executados pela CLI;
- pelo menos quatro politicas classicas estiverem funcionando;
- o benchmark gerar resultados em CSV/JSON;
- o relatorio Markdown/HTML for gerado automaticamente;
- o README explicar instalacao, execucao, metodologia, formulas, limitacoes e interpretacao dos resultados;
- houver testes basicos passando;
