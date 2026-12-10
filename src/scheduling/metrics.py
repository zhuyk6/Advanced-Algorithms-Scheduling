from dataclasses import dataclass
from fractions import Fraction

from scheduling.model import Schedule


@dataclass(frozen=True)
class Metrics:
    task_count: int
    makespan: Fraction
    weighted_completion_time: Fraction
    mean_completion_time: Fraction
    mean_flow_time: Fraction
    deadline_misses: int
    gpu_utilization: dict[str, Fraction]
    mean_gpu_utilization: Fraction
    throughput: Fraction
    utilization_gap: Fraction


def measure(schedule: Schedule) -> Metrics:
    busy_time = dict.fromkeys((gpu.id for gpu in schedule.gpus), Fraction(0))
    weighted_completion = Fraction(0)
    total_completion = Fraction(0)
    total_flow = Fraction(0)
    makespan = Fraction(0)
    misses = 0
    for execution in schedule.executions:
        completion = execution.completion_time
        weighted_completion += execution.task.weight * completion
        total_completion += completion
        total_flow += completion - execution.task.arrival_time
        busy_time[execution.gpu.id] += completion - execution.start_time
        makespan = max(makespan, completion)
        misses += execution.missed_deadline

    task_count = len(schedule.executions)
    utilization = {
        gpu_id: busy / makespan if makespan else Fraction(0)
        for gpu_id, busy in busy_time.items()
    }
    return Metrics(
        task_count=task_count,
        makespan=makespan,
        weighted_completion_time=weighted_completion,
        mean_completion_time=total_completion / task_count
        if task_count
        else Fraction(0),
        mean_flow_time=total_flow / task_count if task_count else Fraction(0),
        deadline_misses=misses,
        gpu_utilization=utilization,
        mean_gpu_utilization=sum(utilization.values(), Fraction(0)) / len(utilization),
        throughput=task_count / makespan if makespan else Fraction(0),
        utilization_gap=max(utilization.values()) - min(utilization.values()),
    )
