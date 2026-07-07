from __future__ import annotations

import html
import json
from dataclasses import asdict, dataclass
from pathlib import Path

from edgecloudsim.models import Metrics


@dataclass(frozen=True)
class ReportRow:
    scenario: str
    policy: str
    runs: int
    total_tasks: float
    allocated_tasks: float
    sla_rate: float
    avg_latency_ms: float
    p95_latency_ms: float
    makespan: float
    total_cost: float
    total_energy_joules: float
    edge_allocations: float
    cloud_allocations: float
    failed_allocations: float
    score: float


def load_metrics(path: str | Path) -> list[Metrics]:
    source = Path(path)
    if source.is_dir():
        source = source / "metrics.json"
    with source.open(encoding="utf-8") as file:
        data = json.load(file)
    if isinstance(data, dict):
        data = [data]
    return [Metrics(**item) for item in data]


def aggregate_metrics(metrics: list[Metrics]) -> list[ReportRow]:
    groups: dict[tuple[str, str], list[Metrics]] = {}
    for item in metrics:
        groups.setdefault((item.scenario, item.policy), []).append(item)

    rows = []
    for (scenario, policy), items in groups.items():
        runs = len(items)
        rows.append(
            ReportRow(
                scenario=scenario,
                policy=policy,
                runs=runs,
                total_tasks=avg(item.total_tasks for item in items),
                allocated_tasks=avg(item.allocated_tasks for item in items),
                sla_rate=avg(item.sla_rate for item in items),
                avg_latency_ms=avg(item.avg_latency_ms for item in items),
                p95_latency_ms=avg(item.p95_latency_ms for item in items),
                makespan=avg(item.makespan for item in items),
                total_cost=avg(item.total_cost for item in items),
                total_energy_joules=avg(item.total_energy_joules for item in items),
                edge_allocations=avg(item.edge_allocations for item in items),
                cloud_allocations=avg(item.cloud_allocations for item in items),
                failed_allocations=avg(item.failed_allocations for item in items),
                score=avg(item.score for item in items),
            )
        )
    return sorted(rows, key=lambda item: (item.scenario, -item.score))


def avg(values) -> float:
    values = list(values)
    return sum(values) / len(values) if values else 0.0


def build_markdown_report(metrics: list[Metrics]) -> str:
    rows = aggregate_metrics(metrics)
    grouped = group_by_scenario(rows)
    lines = [
        "# Relatorio de Benchmark Edge-Cloud",
        "",
        "Este relatorio compara estrategias de alocacao de tarefas em cenarios Edge-Cloud.",
        "Os valores abaixo sao medias por politica considerando as seeds executadas.",
        "",
        "## Ranking geral",
        "",
    ]
    lines.extend(report_table(sorted(rows, key=lambda item: item.score, reverse=True)))
    lines.extend(["", "## Analise por cenario", ""])
    for scenario, scenario_rows in grouped.items():
        ordered = sorted(scenario_rows, key=lambda item: item.score, reverse=True)
        lines.extend([f"### {scenario}", ""])
        lines.extend(ranking_lines(ordered))
        lines.extend(["", interpret_scenario(ordered), ""])
        lines.extend(report_table(ordered))
        lines.append("")
    lines.extend(static_analysis_sections())
    return "\n".join(lines)


def report_table(rows: list[ReportRow]) -> list[str]:
    lines = [
        "| Politica | Runs | SLA | Lat. media (ms) | p95 (ms) | Custo | Energia (J) | "
        "Edge | Cloud | Falhas | Score |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for item in rows:
        lines.append(
            f"| {item.policy} | {item.runs} | {item.sla_rate:.2%} | "
            f"{item.avg_latency_ms:.1f} | {item.p95_latency_ms:.1f} | "
            f"{item.total_cost:.4f} | {item.total_energy_joules:.1f} | "
            f"{item.edge_allocations:.1f} | {item.cloud_allocations:.1f} | "
            f"{item.failed_allocations:.1f} | {item.score:.4f} |"
        )
    return lines


def ranking_lines(rows: list[ReportRow]) -> list[str]:
    lines = [
        "Ranking pelo score ponderado de SLA, latencia, custo e energia. "
        "Os pesos podem ser ajustados conforme o objetivo do cenario.",
        "",
    ]
    for index, item in enumerate(rows, start=1):
        lines.append(f"{index}. {item.policy} - score medio {item.score:.4f}")
    return lines


def interpret_scenario(rows: list[ReportRow]) -> str:
    if not rows:
        return "Sem resultados para interpretar."
    best_sla = max(rows, key=lambda item: item.sla_rate)
    best_latency = min(rows, key=lambda item: item.avg_latency_ms)
    best_cost = min(rows, key=lambda item: item.total_cost)
    best_energy = min(rows, key=lambda item: item.total_energy_joules)
    best_overall = max(rows, key=lambda item: item.score)
    return (
        f"Interpretacao: `{best_overall.policy}` teve o melhor equilibrio geral. "
        f"`{best_sla.policy}` obteve o melhor SLA medio, "
        f"`{best_latency.policy}` a menor latencia media, "
        f"`{best_cost.policy}` o menor custo medio e "
        f"`{best_energy.policy}` o menor consumo energetico medio. "
        "Diferencas entre esses vencedores indicam trade-offs entre desempenho, "
        "custo e eficiencia."
    )


def group_by_scenario(rows: list[ReportRow]) -> dict[str, list[ReportRow]]:
    grouped: dict[str, list[ReportRow]] = {}
    for item in rows:
        grouped.setdefault(item.scenario, []).append(item)
    return grouped


def static_analysis_sections() -> list[str]:
    return [
        "## Analise de trade-offs",
        "",
        "- Menor latencia nem sempre significa menor custo.",
        "- Priorizar borda pode melhorar SLA, mas aumenta risco de saturacao dos nos edge.",
        "- Usar nuvem como fallback melhora a taxa de alocacao, mas pode aumentar "
        "latencia e custo.",
        "- Estrategias balanceadas tendem a ter melhor desempenho geral em cenarios mistos.",
        "",
        "## Limitacoes",
        "",
        "Este simulador e uma abstracao simplificada. Ele nao executa aplicacoes reais "
        "em nos fisicos, nao modela todos os detalhes de rede e usa formulas aproximadas "
        "para latencia, custo e energia.",
        "",
        "O agentic_planner e offline e explicavel, sem uso obrigatorio de LLM externo. "
        "O objetivo e demonstrar uma arquitetura reprodutivel para comparacao de estrategias "
        "de alocacao.",
        "",
        "## Trabalhos futuros",
        "",
        "- Integracao opcional com LLM local usando Ollama.",
        "- Simulacao temporal mais realista.",
        "- Inclusao de falhas de rede, mobilidade e indisponibilidade de nos.",
        "- Comparacao com outras meta-heuristicas.",
        "- Execucao real usando Docker, Kubernetes ou ambientes Edge-Cloud.",
        "- Expansao para cenarios com multiplas aplicacoes e dependencias entre tarefas.",
        "",
    ]


def write_report(metrics: list[Metrics], out_path: str | Path) -> None:
    target = Path(out_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.suffix.lower() == ".html":
        target.write_text(build_html_report(metrics), encoding="utf-8")
    else:
        target.write_text(build_markdown_report(metrics), encoding="utf-8")


def build_html_report(metrics: list[Metrics]) -> str:
    rows = aggregate_metrics(metrics)
    grouped = group_by_scenario(rows)
    scenario_sections = "\n".join(
        scenario_html_section(scenario, sorted(items, key=lambda item: item.score, reverse=True))
        for scenario, items in grouped.items()
    )
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Relatorio Edge-Cloud</title>
  <style>
    :root {{ color-scheme: light; }}
    body {{ font-family: Arial, sans-serif; margin: 32px; line-height: 1.5; color: #172033; }}
    h1, h2, h3 {{ color: #0b1f5d; }}
    .summary {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 12px;
    }}
    .metric {{ border: 1px solid #d6dbe6; border-radius: 8px; padding: 12px; background: #f8fafc; }}
    .metric strong {{ display: block; font-size: 1.4rem; color: #f04a23; }}
    table {{ border-collapse: collapse; width: 100%; margin: 16px 0 28px; font-size: 0.95rem; }}
    th, td {{ border: 1px solid #d6dbe6; padding: 8px; text-align: right; }}
    th:first-child, td:first-child {{ text-align: left; }}
    th {{ background: #edf2f7; }}
    .note {{ background: #f8fafc; border-left: 4px solid #f04a23; padding: 12px 16px; }}
    code {{ background: #eef2ff; padding: 2px 4px; border-radius: 4px; }}
  </style>
</head>
<body>
  <h1>Relatorio Edge-Cloud</h1>
  <p>
    Relatorio interpretativo gerado a partir dos resultados de benchmark.
    Os valores sao medias por politica considerando as seeds executadas.
  </p>
  <section class="summary">
    <div class="metric"><span>Cenarios</span><strong>{len(grouped)}</strong></div>
    <div class="metric">
      <span>Politicas avaliadas</span><strong>{count_policies(rows)}</strong>
    </div>
    <div class="metric"><span>Execucoes brutas</span><strong>{len(metrics)}</strong></div>
  </section>
  <h2>Ranking geral</h2>
  {html_table(sorted(rows, key=lambda item: item.score, reverse=True))}
  <h2>Analise por cenario</h2>
  {scenario_sections}
  {static_html_sections()}
  <script type="application/json" id="metrics-data">
{html.escape(json.dumps([asdict(item) for item in rows], ensure_ascii=False, indent=2))}
  </script>
</body>
</html>
"""


def scenario_html_section(scenario: str, rows: list[ReportRow]) -> str:
    ranking = "".join(
        f"<li><code>{html.escape(item.policy)}</code> - score medio {item.score:.4f}</li>"
        for item in rows
    )
    return f"""
  <section>
    <h3>{html.escape(scenario)}</h3>
    <p class="note">{html.escape(interpret_scenario(rows))}</p>
    <ol>{ranking}</ol>
    {html_table(rows)}
  </section>
"""


def html_table(rows: list[ReportRow]) -> str:
    body = "\n".join(
        "<tr>"
        f"<td>{html.escape(item.policy)}</td>"
        f"<td>{item.runs}</td>"
        f"<td>{item.sla_rate:.2%}</td>"
        f"<td>{item.avg_latency_ms:.1f}</td>"
        f"<td>{item.p95_latency_ms:.1f}</td>"
        f"<td>{item.total_cost:.4f}</td>"
        f"<td>{item.total_energy_joules:.1f}</td>"
        f"<td>{item.edge_allocations:.1f}</td>"
        f"<td>{item.cloud_allocations:.1f}</td>"
        f"<td>{item.failed_allocations:.1f}</td>"
        f"<td>{item.score:.4f}</td>"
        "</tr>"
        for item in rows
    )
    return f"""
  <table>
    <thead>
      <tr>
        <th>Politica</th><th>Runs</th><th>SLA</th><th>Lat. media</th>
        <th>p95</th><th>Custo</th><th>Energia</th><th>Edge</th>
        <th>Cloud</th><th>Falhas</th><th>Score</th>
      </tr>
    </thead>
    <tbody>{body}</tbody>
  </table>
"""


def static_html_sections() -> str:
    return """
  <h2>Analise de trade-offs</h2>
  <ul>
    <li>Menor latencia nem sempre significa menor custo.</li>
    <li>Priorizar borda pode melhorar SLA, mas aumenta risco de saturacao dos nos edge.</li>
    <li>Usar nuvem como fallback melhora taxa de alocacao, mas pode aumentar latencia e custo.</li>
    <li>Estrategias balanceadas tendem a ter melhor desempenho geral em cenarios mistos.</li>
  </ul>
  <h2>Limitacoes</h2>
  <p>
    Este simulador e uma abstracao simplificada. Ele nao executa aplicacoes reais
    em nos fisicos, nao modela todos os detalhes de rede e usa formulas aproximadas
    para latencia, custo e energia.
  </p>
  <p>
    O <code>agentic_planner</code> e offline e explicavel, sem uso obrigatorio de LLM externo.
    O objetivo e demonstrar uma arquitetura reprodutivel para comparacao de estrategias.
  </p>
  <h2>Trabalhos futuros</h2>
  <ul>
    <li>Integracao opcional com LLM local usando Ollama.</li>
    <li>Simulacao temporal mais realista.</li>
    <li>Inclusao de falhas de rede, mobilidade e indisponibilidade de nos.</li>
    <li>Comparacao com outras meta-heuristicas.</li>
    <li>Execucao real usando Docker, Kubernetes ou ambientes Edge-Cloud.</li>
    <li>Expansao para cenarios com multiplas aplicacoes e dependencias entre tarefas.</li>
  </ul>
"""


def count_policies(rows: list[ReportRow]) -> int:
    return len({item.policy for item in rows})
