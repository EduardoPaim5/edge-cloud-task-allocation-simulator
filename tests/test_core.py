from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from edgecloudsim.cli import main
from edgecloudsim.formulas import execution_cost, execution_time_seconds, total_latency_ms
from edgecloudsim.models import Node, NodeKind, Scenario, Task
from edgecloudsim.policies import run_policy_by_name
from edgecloudsim.scenario_io import load_scenario

ROOT = Path(__file__).resolve().parents[1]


class CoreTest(unittest.TestCase):
    def test_latency_formula_includes_wait_transfer_execution_and_base(self) -> None:
        node = Node(
            id="edge",
            kind=NodeKind.EDGE,
            cpu_cores=2,
            memory_gb=4,
            compute_units_per_second=50,
            base_latency_ms=10,
            bandwidth_mbps=100,
            energy_watts=50,
            cost_per_second=0.01,
        )
        task = Task(
            id="t",
            arrival_time=0,
            compute_units=100,
            memory_gb=1,
            input_mb=10,
            output_mb=5,
            deadline_ms=5000,
        )
        self.assertEqual(execution_time_seconds(task, node), 2.0)
        self.assertAlmostEqual(execution_cost(task, node), 0.02)
        self.assertAlmostEqual(total_latency_ms(task, node, queue_wait_seconds=1), 4210.0)

    def test_seed_reproducibility(self) -> None:
        scenario = load_scenario(ROOT / "scenarios" / "balanced.json")
        first = run_policy_by_name(scenario, "weighted_greedy")
        second = run_policy_by_name(scenario, "weighted_greedy")
        self.assertEqual(first.metrics, second.metrics)
        self.assertEqual(first.decisions, second.decisions)

    def test_insufficient_memory_marks_task_unallocated(self) -> None:
        scenario = Scenario(
            name="insufficient-memory",
            description="No node can host the task.",
            seed=1,
            nodes=(
                Node(
                    id="edge",
                    kind=NodeKind.EDGE,
                    cpu_cores=2,
                    memory_gb=2,
                    compute_units_per_second=20,
                    base_latency_ms=10,
                    bandwidth_mbps=100,
                    energy_watts=50,
                    cost_per_second=0.01,
                ),
            ),
            tasks=(
                Task(
                    id="too-large",
                    arrival_time=0,
                    compute_units=10,
                    memory_gb=8,
                    input_mb=1,
                    output_mb=1,
                    deadline_ms=1000,
                ),
            ),
        )
        result = run_policy_by_name(scenario, "edge_first")
        failed = [decision for decision in result.decisions if not decision.allocated]
        self.assertEqual([decision.task_id for decision in failed], ["too-large"])

    def test_cli_run_benchmark_and_report(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            scenario = ROOT / "scenarios" / "balanced.json"
            self.assertEqual(
                main(
                    [
                        "run",
                        "--scenario",
                        str(scenario),
                        "--policy",
                        "agentic_planner",
                        "--out",
                        str(temp / "run"),
                    ]
                ),
                0,
            )
            self.assertTrue((temp / "run" / "metrics.json").exists())
            self.assertEqual(
                main(
                    [
                        "benchmark",
                        "--scenario",
                        str(scenario),
                        "--policies",
                        "cloud_first",
                        "edge_first",
                        "least_loaded",
                        "weighted_greedy",
                        "--seeds",
                        "1",
                        "2",
                        "--out",
                        str(temp / "bench"),
                    ]
                ),
                0,
            )
            self.assertTrue((temp / "bench" / "metrics.csv").exists())
            self.assertEqual(
                main(
                    [
                        "report",
                        "--input",
                        str(temp / "bench"),
                        "--out",
                        str(temp / "report.html"),
                    ]
                ),
                0,
            )
            self.assertTrue((temp / "report.html").exists())


if __name__ == "__main__":
    unittest.main()
