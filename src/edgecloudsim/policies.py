from __future__ import annotations

from collections import Counter

from edgecloudsim.models import CandidateEvaluation, NodeKind, Task
from edgecloudsim.simulator import SimulationState, run_simulation


def cloud_first(
    task: Task, candidates: list[CandidateEvaluation], state: SimulationState
) -> CandidateEvaluation | None:
    del task, state
    cloud = [candidate for candidate in candidates if candidate.node.kind == NodeKind.CLOUD]
    return min(cloud or candidates, key=lambda candidate: candidate.finish_time, default=None)


def edge_first(
    task: Task, candidates: list[CandidateEvaluation], state: SimulationState
) -> CandidateEvaluation | None:
    del task, state
    edge = [candidate for candidate in candidates if candidate.node.kind == NodeKind.EDGE]
    return min(edge or candidates, key=lambda candidate: candidate.latency_ms, default=None)


def least_loaded(
    task: Task, candidates: list[CandidateEvaluation], state: SimulationState
) -> CandidateEvaluation | None:
    del task
    return min(
        candidates,
        key=lambda candidate: (
            state.node_allocations[candidate.node.id],
            state.node_available_at[candidate.node.id],
            candidate.latency_ms,
        ),
        default=None,
    )


def weighted_greedy(
    task: Task, candidates: list[CandidateEvaluation], state: SimulationState
) -> CandidateEvaluation | None:
    del task, state
    return max(candidates, key=lambda candidate: candidate.score, default=None)


def simulated_annealing(
    task: Task, candidates: list[CandidateEvaluation], state: SimulationState
) -> CandidateEvaluation | None:
    del task
    if not candidates:
        return None
    ordered = sorted(candidates, key=lambda candidate: candidate.score, reverse=True)
    if len(ordered) == 1:
        return ordered[0]
    exploration_probability = 0.12
    if state.rng.random() < exploration_probability:
        return state.rng.choice(ordered[: min(3, len(ordered))])
    return ordered[0]


def agentic_planner(
    task: Task, candidates: list[CandidateEvaluation], state: SimulationState
) -> CandidateEvaluation | None:
    if not candidates:
        return None
    profile = inspect_scenario(task, candidates, state)
    if profile["critical_dimension"] == "latency":
        shortlist = sorted(candidates, key=lambda candidate: candidate.latency_ms)
    elif profile["critical_dimension"] == "cost":
        shortlist = sorted(candidates, key=lambda candidate: candidate.cost)
    elif profile["critical_dimension"] == "energy":
        shortlist = sorted(candidates, key=lambda candidate: candidate.energy_joules)
    elif profile["critical_dimension"] == "load":
        shortlist = sorted(
            candidates,
            key=lambda candidate: (
                state.node_allocations[candidate.node.id],
                candidate.finish_time,
            ),
        )
    else:
        shortlist = sorted(candidates, key=lambda candidate: candidate.score, reverse=True)

    selected = shortlist[0]
    object.__setattr__(
        selected,
        "explanation",
        agentic_explanation(task, selected, profile),
    )
    return selected


def inspect_scenario(
    task: Task,
    candidates: list[CandidateEvaluation],
    state: SimulationState,
) -> dict[str, str | float]:
    weights = state.scenario.objective_weights
    edge_candidates = [
        candidate for candidate in candidates if candidate.node.kind == NodeKind.EDGE
    ]
    cloud_candidates = [
        candidate for candidate in candidates if candidate.node.kind == NodeKind.CLOUD
    ]
    avg_edge_load = average_allocations(edge_candidates, state)
    avg_cloud_load = average_allocations(cloud_candidates, state)
    best_latency = min(candidate.latency_ms for candidate in candidates)
    deadline_pressure = best_latency / max(task.deadline_ms, 1)
    strongest_weight = max(weights, key=weights.get) if weights else "balanced"

    if task.priority >= 4 or deadline_pressure > 0.75 or strongest_weight == "latency":
        critical = "latency"
    elif strongest_weight == "cost":
        critical = "cost"
    elif strongest_weight == "energy":
        critical = "energy"
    elif avg_edge_load > avg_cloud_load + 2:
        critical = "load"
    else:
        critical = "balanced"

    return {
        "critical_dimension": critical,
        "deadline_pressure": deadline_pressure,
        "edge_candidates": float(len(edge_candidates)),
        "cloud_candidates": float(len(cloud_candidates)),
        "avg_edge_load": avg_edge_load,
        "avg_cloud_load": avg_cloud_load,
    }


def average_allocations(candidates: list[CandidateEvaluation], state: SimulationState) -> float:
    if not candidates:
        return 0.0
    return sum(
        state.node_allocations[candidate.node.id] for candidate in candidates
    ) / len(candidates)


def agentic_explanation(
    task: Task,
    selected: CandidateEvaluation,
    profile: dict[str, str | float],
) -> str:
    return (
        "agentic_planner: percebeu a tarefa "
        f"{task.id}, analisou dimensao critica={profile['critical_dimension']}, "
        "consultou ferramentas internas de latencia/custo/energia/carga, "
        f"planejou a escolha e decidiu por {selected.node.id}. "
        f"Estimativas: latencia={selected.latency_ms:.1f}ms, custo={selected.cost:.4f}, "
        f"energia={selected.energy_joules:.1f}J, SLA={'ok' if selected.sla_met else 'violado'}."
    )


POLICIES = {
    "cloud_first": cloud_first,
    "edge_first": edge_first,
    "least_loaded": least_loaded,
    "weighted_greedy": weighted_greedy,
    "simulated_annealing": simulated_annealing,
    "agentic_planner": agentic_planner,
}


CLASSIC_POLICIES = ["cloud_first", "edge_first", "least_loaded", "weighted_greedy"]
ADVANCED_POLICIES = ["simulated_annealing", "agentic_planner"]


def run_policy_by_name(scenario, policy_name: str):
    if policy_name not in POLICIES:
        known = ", ".join(POLICIES)
        raise ValueError(f"Politica desconhecida: {policy_name}. Politicas disponiveis: {known}")
    return run_simulation(scenario, policy_name, POLICIES[policy_name])


def explain_policy_mix(policy_names: list[str]) -> str:
    counts = Counter(
        "advanced" if item in ADVANCED_POLICIES else "classic" for item in policy_names
    )
    return f"{counts['classic']} politicas classicas e {counts['advanced']} politicas avancadas"
