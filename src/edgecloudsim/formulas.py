from __future__ import annotations

from edgecloudsim.models import Node, Task


def transfer_time_seconds(task: Task, node: Node) -> float:
    transferred_megabits = (task.input_mb + task.output_mb) * 8
    return transferred_megabits / node.bandwidth_mbps


def execution_time_seconds(task: Task, node: Node) -> float:
    return task.compute_units / node.compute_units_per_second


def total_latency_ms(task: Task, node: Node, queue_wait_seconds: float) -> float:
    transfer_ms = transfer_time_seconds(task, node) * 1000
    execution_ms = execution_time_seconds(task, node) * 1000
    wait_ms = queue_wait_seconds * 1000
    return node.base_latency_ms + transfer_ms + execution_ms + wait_ms


def execution_cost(task: Task, node: Node) -> float:
    return execution_time_seconds(task, node) * node.cost_per_second


def energy_joules(task: Task, node: Node) -> float:
    return execution_time_seconds(task, node) * node.energy_watts
