from collections import deque
from collections.abc import Sequence
from fractions import Fraction

from scheduling.model import Execution, Gpu, Schedule, Task


def simulate_fifo(tasks: Sequence[Task], gpus: Sequence[Gpu]) -> Schedule:
    """Dispatch the oldest eligible tasks, breaking ties by input order."""
    if not gpus:
        raise ValueError("FIFO requires at least one GPU")
    largest_memory = max(gpu.memory for gpu in gpus)
    for task in tasks:
        if task.memory > largest_memory:
            raise ValueError(
                f"task {task.id!r} requires more memory than any GPU provides"
            )

    future_tasks = deque(sorted(tasks, key=lambda task: task.arrival_time))
    fastest_first = sorted(gpus, key=lambda gpu: gpu.speed, reverse=True)
    available_at = {gpu.id: Fraction(0) for gpu in gpus}
    waiting: list[Task] = []
    executions: list[Execution] = []
    now = Fraction(0)

    while future_tasks or waiting:
        while future_tasks and future_tasks[0].arrival_time <= now:
            waiting.append(future_tasks.popleft())

        idle_gpus = [gpu for gpu in fastest_first if available_at[gpu.id] <= now]
        if idle_gpus and waiting:
            still_waiting: list[Task] = []
            for task in waiting:
                gpu = next(
                    (gpu for gpu in idle_gpus if gpu.memory >= task.memory), None
                )
                if gpu is None:
                    still_waiting.append(task)
                    continue
                completion = now + task.workload / gpu.speed
                executions.append(Execution(task, gpu, now, completion))
                available_at[gpu.id] = completion
                idle_gpus.remove(gpu)
            waiting = still_waiting

        if not future_tasks and not waiting:
            break
        next_events = [
            completion for completion in available_at.values() if completion > now
        ]
        if future_tasks:
            next_events.append(future_tasks[0].arrival_time)
        now = min(next_events)

    return Schedule(tuple(gpus), tuple(executions))
