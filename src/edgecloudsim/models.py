from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class NodeKind(StrEnum):
    EDGE = "edge"
    CLOUD = "cloud"


@dataclass(frozen=True)
class Node:
    id: str
    kind: NodeKind
    cpu_cores: float
    memory_gb: float
    compute_units_per_second: float
    base_latency_ms: float
    bandwidth_mbps: float
    energy_watts: float
    cost_per_second: float
    availability: float = 1.0


@dataclass(frozen=True)
class Task:
    id: str
    arrival_time: float
    compute_units: float
    memory_gb: float
    input_mb: float
    output_mb: float
    deadline_ms: float
    priority: int = 1


@dataclass(frozen=True)
class Scenario:
    name: str
    description: str
    seed: int
    nodes: tuple[Node, ...]
    tasks: tuple[Task, ...]
    objective_weights: dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class Decision:
    task_id: str
    node_id: str | None
    policy: str
    start_time: float | None
    finish_time: float | None
    execution_time: float | None
    latency_ms: float | None
    cost: float
    energy_joules: float
    sla_met: bool
    allocated: bool
    explanation: str


@dataclass(frozen=True)
class Metrics:
    policy: str
    scenario: str
    seed: int
    total_tasks: int
    allocated_tasks: int
    sla_met_tasks: int
    sla_rate: float
    avg_latency_ms: float
    p95_latency_ms: float
    makespan: float
    total_cost: float
    total_energy_joules: float
    edge_allocations: int
    cloud_allocations: int
    failed_allocations: int
    score: float


@dataclass
class SimulationResult:
    scenario: Scenario
    policy: str
    decisions: list[Decision]
    metrics: Metrics
    notes: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class CandidateEvaluation:
    node: Node
    start_time: float
    finish_time: float
    execution_time: float
    latency_ms: float
    cost: float
    energy_joules: float
    sla_met: bool
    score: float
    explanation: str


def scenario_from_dict(data: dict[str, Any]) -> Scenario:
    nodes = tuple(
        Node(
            id=item["id"],
            kind=NodeKind(item["kind"]),
            cpu_cores=float(item["cpu_cores"]),
            memory_gb=float(item["memory_gb"]),
            compute_units_per_second=float(item["compute_units_per_second"]),
            base_latency_ms=float(item["base_latency_ms"]),
            bandwidth_mbps=float(item["bandwidth_mbps"]),
            energy_watts=float(item["energy_watts"]),
            cost_per_second=float(item["cost_per_second"]),
            availability=float(item.get("availability", 1.0)),
        )
        for item in data["nodes"]
    )
    tasks = tuple(
        Task(
            id=item["id"],
            arrival_time=float(item.get("arrival_time", 0.0)),
            compute_units=float(item["compute_units"]),
            memory_gb=float(item["memory_gb"]),
            input_mb=float(item["input_mb"]),
            output_mb=float(item["output_mb"]),
            deadline_ms=float(item["deadline_ms"]),
            priority=int(item.get("priority", 1)),
        )
        for item in data["tasks"]
    )
    return Scenario(
        name=data["name"],
        description=data.get("description", ""),
        seed=int(data.get("seed", 1)),
        nodes=nodes,
        tasks=tasks,
        objective_weights={
            key: float(value)
            for key, value in data.get("objective_weights", {}).items()
        },
    )


def scenario_to_dict(scenario: Scenario) -> dict[str, Any]:
    return {
        "name": scenario.name,
        "description": scenario.description,
        "seed": scenario.seed,
        "objective_weights": scenario.objective_weights,
        "nodes": [node.__dict__ | {"kind": node.kind.value} for node in scenario.nodes],
        "tasks": [task.__dict__ for task in scenario.tasks],
    }
