from __future__ import annotations

import random
from collections.abc import Callable

from edgecloudsim.formulas import (
    energy_joules,
    execution_cost,
    execution_time_seconds,
    total_latency_ms,
)
from edgecloudsim.metrics import calculate_metrics
from edgecloudsim.models import (
    CandidateEvaluation,
    Decision,
    Node,
    Scenario,
    SimulationResult,
    Task,
)

PolicySelector = Callable[
    [Task, list[CandidateEvaluation], "SimulationState"], CandidateEvaluation | None
]


class SimulationState:
    def __init__(self, scenario: Scenario, rng: random.Random):
        self.scenario = scenario
        self.rng = rng
        self.node_available_at = {node.id: 0.0 for node in scenario.nodes}
        self.node_allocations = {node.id: 0 for node in scenario.nodes}

    def evaluate(
        self, task: Task, node: Node, weights: dict[str, float]
    ) -> CandidateEvaluation | None:
        if task.memory_gb > node.memory_gb:
            return None
        if self.rng.random() > node.availability:
            return None
        start_time = max(task.arrival_time, self.node_available_at[node.id])
        execution_time = execution_time_seconds(task, node)
        finish_time = start_time + execution_time
        queue_wait = start_time - task.arrival_time
        latency_ms = total_latency_ms(task, node, queue_wait)
        cost = execution_cost(task, node)
        energy = energy_joules(task, node)
        sla_met = latency_ms <= task.deadline_ms
        score = candidate_score(task, node, latency_ms, cost, energy, sla_met, weights)
        explanation = (
            f"{node.id} estimado com latencia={latency_ms:.1f}ms, "
            f"custo={cost:.4f}, energia={energy:.1f}J, SLA={'ok' if sla_met else 'violado'}."
        )
        return CandidateEvaluation(
            node=node,
            start_time=start_time,
            finish_time=finish_time,
            execution_time=execution_time,
            latency_ms=latency_ms,
            cost=cost,
            energy_joules=energy,
            sla_met=sla_met,
            score=score,
            explanation=explanation,
        )

    def commit(self, candidate: CandidateEvaluation) -> None:
        self.node_available_at[candidate.node.id] = candidate.finish_time
        self.node_allocations[candidate.node.id] += 1


def candidate_score(
    task: Task,
    node: Node,
    latency_ms: float,
    cost: float,
    energy: float,
    sla_met: bool,
    weights: dict[str, float],
) -> float:
    priority_boost = 1 + (task.priority - 1) * 0.1
    sla_component = 1.0 if sla_met else -1.0 * priority_boost
    latency_component = latency_ms / max(task.deadline_ms, 1)
    cost_component = cost / 10
    energy_component = energy / 100_000
    edge_bonus = 0.03 if node.kind == "edge" and task.deadline_ms < 1000 else 0.0
    return (
        weights.get("sla", 0.45) * sla_component
        - weights.get("latency", 0.25) * latency_component
        - weights.get("cost", 0.15) * cost_component
        - weights.get("energy", 0.15) * energy_component
        + edge_bonus
    )


def run_simulation(
    scenario: Scenario, policy_name: str, selector: PolicySelector
) -> SimulationResult:
    rng = random.Random(scenario.seed)
    state = SimulationState(scenario, rng)
    weights = scenario.objective_weights or {
        "sla": 0.45,
        "latency": 0.25,
        "cost": 0.15,
        "energy": 0.15,
    }
    decisions: list[Decision] = []
    for task in sorted(scenario.tasks, key=lambda item: (item.arrival_time, item.id)):
        candidates = [
            candidate
            for node in scenario.nodes
            if (candidate := state.evaluate(task, node, weights)) is not None
        ]
        selected = selector(task, candidates, state)
        if selected is None:
            decisions.append(
                Decision(
                    task_id=task.id,
                    node_id=None,
                    policy=policy_name,
                    start_time=None,
                    finish_time=None,
                    execution_time=None,
                    latency_ms=None,
                    cost=0.0,
                    energy_joules=0.0,
                    sla_met=False,
                    allocated=False,
                    explanation=(
                        "Nenhum no disponivel respeitou as restricoes minimas de "
                        "memoria/disponibilidade."
                    ),
                )
            )
            continue
        state.commit(selected)
        decisions.append(
            Decision(
                task_id=task.id,
                node_id=selected.node.id,
                policy=policy_name,
                start_time=selected.start_time,
                finish_time=selected.finish_time,
                execution_time=selected.execution_time,
                latency_ms=selected.latency_ms,
                cost=selected.cost,
                energy_joules=selected.energy_joules,
                sla_met=selected.sla_met,
                allocated=True,
                explanation=selected.explanation,
            )
        )
    metrics = calculate_metrics(scenario, policy_name, decisions, weights)
    return SimulationResult(
        scenario=scenario,
        policy=policy_name,
        decisions=decisions,
        metrics=metrics,
    )
