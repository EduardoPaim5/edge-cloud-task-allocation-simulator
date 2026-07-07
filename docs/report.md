# Relatorio de Benchmark Edge-Cloud

Este relatorio compara estrategias de alocacao de tarefas em cenarios Edge-Cloud.
Os valores abaixo sao medias por politica considerando as seeds executadas.

## Ranking geral

| Politica | Runs | SLA | Lat. media (ms) | p95 (ms) | Custo | Energia (J) | Edge | Cloud | Falhas | Score |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| weighted_greedy | 5 | 100.00% | 858.7 | 1054.8 | 0.0647 | 570.5 | 1.0 | 5.0 | 0.0 | 0.4699 |
| agentic_planner | 5 | 100.00% | 858.7 | 1054.8 | 0.0647 | 570.5 | 1.0 | 5.0 | 0.0 | 0.4699 |
| simulated_annealing | 5 | 96.67% | 860.1 | 1132.7 | 0.0651 | 570.0 | 1.0 | 5.0 | 0.0 | 0.4531 |
| cloud_first | 5 | 83.33% | 928.6 | 1249.2 | 0.0629 | 573.5 | 0.0 | 6.0 | 0.0 | 0.3841 |
| least_loaded | 5 | 50.00% | 1361.3 | 2142.2 | 0.0783 | 559.9 | 4.0 | 2.0 | 0.0 | 0.2023 |
| edge_first | 5 | 16.67% | 1851.5 | 2771.4 | 0.0828 | 554.5 | 6.0 | 0.0 | 0.0 | 0.0184 |

## Analise por cenario

### latency_critical

Ranking pelo score ponderado de SLA, latencia, custo e energia. Os pesos podem ser ajustados conforme o objetivo do cenario.

1. weighted_greedy - score medio 0.4699
2. agentic_planner - score medio 0.4699
3. simulated_annealing - score medio 0.4531
4. cloud_first - score medio 0.3841
5. least_loaded - score medio 0.2023
6. edge_first - score medio 0.0184

Interpretacao: `weighted_greedy` teve o melhor equilibrio geral. `weighted_greedy` obteve o melhor SLA medio, `weighted_greedy` a menor latencia media, `cloud_first` o menor custo medio e `edge_first` o menor consumo energetico medio. Diferencas entre esses vencedores indicam trade-offs entre desempenho, custo e eficiencia.

| Politica | Runs | SLA | Lat. media (ms) | p95 (ms) | Custo | Energia (J) | Edge | Cloud | Falhas | Score |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| weighted_greedy | 5 | 100.00% | 858.7 | 1054.8 | 0.0647 | 570.5 | 1.0 | 5.0 | 0.0 | 0.4699 |
| agentic_planner | 5 | 100.00% | 858.7 | 1054.8 | 0.0647 | 570.5 | 1.0 | 5.0 | 0.0 | 0.4699 |
| simulated_annealing | 5 | 96.67% | 860.1 | 1132.7 | 0.0651 | 570.0 | 1.0 | 5.0 | 0.0 | 0.4531 |
| cloud_first | 5 | 83.33% | 928.6 | 1249.2 | 0.0629 | 573.5 | 0.0 | 6.0 | 0.0 | 0.3841 |
| least_loaded | 5 | 50.00% | 1361.3 | 2142.2 | 0.0783 | 559.9 | 4.0 | 2.0 | 0.0 | 0.2023 |
| edge_first | 5 | 16.67% | 1851.5 | 2771.4 | 0.0828 | 554.5 | 6.0 | 0.0 | 0.0 | 0.0184 |

## Analise de trade-offs

- Menor latencia nem sempre significa menor custo.
- Priorizar borda pode melhorar SLA, mas aumenta risco de saturacao dos nos edge.
- Usar nuvem como fallback melhora a taxa de alocacao, mas pode aumentar latencia e custo.
- Estrategias balanceadas tendem a ter melhor desempenho geral em cenarios mistos.

## Limitacoes

Este simulador e uma abstracao simplificada. Ele nao executa aplicacoes reais em nos fisicos, nao modela todos os detalhes de rede e usa formulas aproximadas para latencia, custo e energia.

O agentic_planner e offline e explicavel, sem uso obrigatorio de LLM externo. O objetivo e demonstrar uma arquitetura reprodutivel para comparacao de estrategias de alocacao.

## Trabalhos futuros

- Integracao opcional com LLM local usando Ollama.
- Simulacao temporal mais realista.
- Inclusao de falhas de rede, mobilidade e indisponibilidade de nos.
- Comparacao com outras meta-heuristicas.
- Execucao real usando Docker, Kubernetes ou ambientes Edge-Cloud.
- Expansao para cenarios com multiplas aplicacoes e dependencias entre tarefas.
