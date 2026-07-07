from __future__ import annotations

import argparse
import copy
import sys
from dataclasses import replace
from pathlib import Path

from edgecloudsim.output import write_benchmark_outputs, write_run_outputs
from edgecloudsim.policies import CLASSIC_POLICIES, POLICIES, explain_policy_mix, run_policy_by_name
from edgecloudsim.report import load_metrics, write_report
from edgecloudsim.scenario_io import load_scenario


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except Exception as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="edgecloudsim")
    subparsers = parser.add_subparsers(required=True)

    run_parser = subparsers.add_parser("run", help="Executa um cenario com uma politica.")
    run_parser.add_argument("--scenario", required=True)
    run_parser.add_argument("--policy", default="weighted_greedy", choices=sorted(POLICIES))
    run_parser.add_argument("--seed", type=int)
    run_parser.add_argument("--out", default="results/run")
    run_parser.set_defaults(func=run_command)

    benchmark_parser = subparsers.add_parser(
        "benchmark",
        help="Compara politicas em uma ou mais seeds.",
    )
    benchmark_parser.add_argument("--scenario", required=True, nargs="+")
    benchmark_parser.add_argument("--policies", nargs="+", default=CLASSIC_POLICIES)
    benchmark_parser.add_argument("--seeds", nargs="+", type=int, default=[1, 2, 3, 4, 5])
    benchmark_parser.add_argument("--out", default="results/benchmark")
    benchmark_parser.set_defaults(func=benchmark_command)

    report_parser = subparsers.add_parser("report", help="Gera relatorio Markdown ou HTML.")
    report_parser.add_argument("--input", required=True)
    report_parser.add_argument("--out", default="docs/report.html")
    report_parser.set_defaults(func=report_command)

    return parser


def run_command(args: argparse.Namespace) -> int:
    scenario = load_scenario(args.scenario)
    if args.seed is not None:
        scenario = replace(scenario, seed=args.seed)
    result = run_policy_by_name(scenario, args.policy)
    write_run_outputs(result, args.out)
    print(
        f"Run concluido: scenario={scenario.name} policy={args.policy} "
        f"SLA={result.metrics.sla_rate:.2%} score={result.metrics.score:.4f} out={args.out}"
    )
    return 0


def benchmark_command(args: argparse.Namespace) -> int:
    unknown = [policy for policy in args.policies if policy not in POLICIES]
    if unknown:
        raise ValueError(f"Politicas desconhecidas: {', '.join(unknown)}")
    results = []
    scenario_names = []
    for scenario_path in args.scenario:
        base_scenario = load_scenario(scenario_path)
        scenario_names.append(base_scenario.name)
        for seed in args.seeds:
            for policy in args.policies:
                scenario = copy.deepcopy(replace(base_scenario, seed=seed))
                results.append(run_policy_by_name(scenario, policy))
    write_benchmark_outputs(results, args.out)
    print(
        f"Benchmark concluido: {', '.join(scenario_names)}, {explain_policy_mix(args.policies)}, "
        f"seeds={args.seeds}, out={args.out}"
    )
    return 0


def report_command(args: argparse.Namespace) -> int:
    metrics = load_metrics(args.input)
    write_report(metrics, Path(args.out))
    print(f"Relatorio gerado: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
