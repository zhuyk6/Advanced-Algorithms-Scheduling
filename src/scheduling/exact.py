from collections.abc import Sequence
from fractions import Fraction

from scheduling.metrics import measure
from scheduling.model import Execution, Gpu, Schedule, Task
from scheduling.simulation import simulate_fifo


def solve_exact(tasks: Sequence[Task], gpus: Sequence[Gpu]) -> Schedule:
    """Find a minimum weighted completion schedule by enumerating GPU queues."""
    best = simulate_fifo(tasks, gpus)
    best_cost = measure(best).weighted_completion_time
    durations = [
        [
            task.workload / gpu.speed if task.memory <= gpu.memory else None
            for task in tasks
        ]
        for gpu in gpus
    ]
    prefix: list[Execution] = []

    def visit(
        gpu_index: int,
        available_at: Fraction,
        remaining: tuple[int, ...],
        cost: Fraction,
    ) -> None:
        nonlocal best, best_cost
        if not remaining:
            if cost < best_cost:
                best = Schedule(
                    best.gpus, tuple(sorted(prefix, key=lambda run: run.start_time))
                )
                best_cost = cost
            return

        # Price each pending task as if it were next on its preferred open GPU.
        # Ignoring competition between pending tasks gives a lower bound.
        lower_bound = cost
        for index in remaining:
            task = tasks[index]
            earliest_completion = min(
                (
                    max(
                        task.arrival_time, available_at if candidate == gpu_index else 0
                    )
                    + duration
                    for candidate in range(gpu_index, len(gpus))
                    if (duration := durations[candidate][index]) is not None
                ),
                default=None,
            )
            if earliest_completion is None:
                return
            lower_bound += task.weight * earliest_completion
        if lower_bound >= best_cost:
            return

        gpu = gpus[gpu_index]
        for position, index in enumerate(remaining):
            duration = durations[gpu_index][index]
            if duration is None:
                continue
            task = tasks[index]
            start = max(task.arrival_time, available_at)
            completion = start + duration
            prefix.append(Execution(task, gpu, start, completion))
            visit(
                gpu_index,
                completion,
                remaining[:position] + remaining[position + 1 :],
                cost + task.weight * completion,
            )
            prefix.pop()

        # Close this queue permanently to enumerate each set of queues once.
        if gpu_index + 1 < len(gpus):
            visit(gpu_index + 1, Fraction(0), remaining, cost)

    visit(0, Fraction(0), tuple(range(len(tasks))), Fraction(0))
    return best
