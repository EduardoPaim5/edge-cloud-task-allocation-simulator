from __future__ import annotations

import csv
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from edgecloudsim.models import Metrics, SimulationResult


def ensure_dir(path: str | Path) -> Path:
    directory = Path(path)
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def write_run_outputs(result: SimulationResult, out_dir: str | Path) -> None:
    directory = ensure_dir(out_dir)
    write_json(directory / "decisions.json", [asdict(decision) for decision in result.decisions])
    write_json(directory / "metrics.json", asdict(result.metrics))
    write_decisions_csv(directory / "decisions.csv", result)


def write_benchmark_outputs(results: list[SimulationResult], out_dir: str | Path) -> None:
    directory = ensure_dir(out_dir)
    write_json(directory / "metrics.json", [asdict(result.metrics) for result in results])
    write_metrics_csv(directory / "metrics.csv", [result.metrics for result in results])
    all_decisions: list[dict[str, Any]] = []
    for result in results:
        for decision in result.decisions:
            row = asdict(decision)
            row["scenario"] = result.scenario.name
            row["seed"] = result.scenario.seed
            all_decisions.append(row)
    write_json(directory / "decisions.json", all_decisions)


def write_json(path: str | Path, data: Any) -> None:
    with Path(path).open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)
        file.write("\n")


def write_decisions_csv(path: str | Path, result: SimulationResult) -> None:
    rows = [asdict(decision) for decision in result.decisions]
    if not rows:
        return
    with Path(path).open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def write_metrics_csv(path: str | Path, metrics: list[Metrics]) -> None:
    rows = [asdict(item) for item in metrics]
    if not rows:
        return
    with Path(path).open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
