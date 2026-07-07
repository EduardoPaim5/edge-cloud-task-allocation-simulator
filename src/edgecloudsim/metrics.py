from __future__ import annotations

from edgecloudsim.models import Decision, Metrics, NodeKind, Scenario


def percentile(values: list[float], percentile_value: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = (len(ordered) - 1) * percentile_value
    lower = int(index)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = index - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction


def calculate_metrics(
    scenario: Scenario,
    policy: str,
    decisions: list[Decision],
    weights: dict[str, float] | None = None,
) -> Metrics:
    weights = weights or scenario.objective_weights or {
        "sla": 0.45,
        "latency": 0.25,
        "cost": 0.15,
        "energy": 0.15,
    }
    node_kinds = {node.id: node.kind for node in scenario.nodes}
    allocated = [decision for decision in decisions if decision.allocated]
    latencies = [decision.latency_ms or 0.0 for decision in allocated]
    total_tasks = len(decisions)
    sla_met_tasks = sum(1 for decision in decisions if decision.sla_met)
    edge_allocations = sum(
        1
        for decision in allocated
        if decision.node_id and node_kinds[decision.node_id] == NodeKind.EDGE
    )
    cloud_allocations = sum(
        1
        for decision in allocated
        if decision.node_id and node_kinds[decision.node_id] == NodeKind.CLOUD
    )
    avg_latency = sum(latencies) / len(latencies) if latencies else 0.0
    makespan = max((decision.finish_time or 0.0 for decision in decisions), default=0.0)
    total_cost = sum(decision.cost for decision in decisions)
    total_energy = sum(decision.energy_joules for decision in decisions)
    sla_rate = sla_met_tasks / total_tasks if total_tasks else 0.0
    score = general_score(
        sla_rate=sla_rate,
        avg_latency_ms=avg_latency,
        total_cost=total_cost,
        total_energy_joules=total_energy,
        weights=weights,
    )
    return Metrics(
        policy=policy,
        scenario=scenario.name,
        seed=scenario.seed,
        total_tasks=total_tasks,
        allocated_tasks=len(allocated),
        sla_met_tasks=sla_met_tasks,
        sla_rate=sla_rate,
        avg_latency_ms=avg_latency,
        p95_latency_ms=percentile(latencies, 0.95),
        makespan=makespan,
        total_cost=total_cost,
        total_energy_joules=total_energy,
        edge_allocations=edge_allocations,
        cloud_allocations=cloud_allocations,
        failed_allocations=total_tasks - len(allocated),
        score=score,
    )


def general_score(
    sla_rate: float,
    avg_latency_ms: float,
    total_cost: float,
    total_energy_joules: float,
    weights: dict[str, float],
) -> float:
    latency_penalty = avg_latency_ms / 10_000
    cost_penalty = total_cost / 100
    energy_penalty = total_energy_joules / 1_000_000
    return (
        weights.get("sla", 0.45) * sla_rate
        - weights.get("latency", 0.25) * latency_penalty
        - weights.get("cost", 0.15) * cost_penalty
        - weights.get("energy", 0.15) * energy_penalty
    )
