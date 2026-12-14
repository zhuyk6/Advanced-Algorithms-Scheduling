from bisect import bisect_left
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from fractions import Fraction
from itertools import accumulate
from typing import Literal

from scheduling.model import Execution, Gpu, Schedule, Task
from scheduling.simulation import simulate_fifo

DEFAULT_MAX_EVALUATIONS = 2_000
type CandidateOrder = Literal["queue", "weighted-wait"]
type SearchTermination = Literal["budget-exhausted", "neighborhood-exhausted"]
CANDIDATE_ORDERS: tuple[CandidateOrder, ...] = ("queue", "weighted-wait")


@dataclass(frozen=True)
class LocalSearchResult:
    schedule: Schedule
    evaluated_candidates: int
    accepted_moves: int
    termination: SearchTermination


@dataclass
class _Queue:
    gpu: Gpu
    executions: list[Execution]
    prefix_costs: list[Fraction]

    @property
    def cost(self) -> Fraction:
        return self.prefix_costs[-1]


@dataclass(frozen=True)
class _Relocation:
    source: int
    source_position: int
    destination: int
    destination_position: int


def _relocations(
    queues: Sequence[_Queue], candidate_order: CandidateOrder
) -> Iterator[_Relocation]:
    largest_queue = max(len(queue.executions) for queue in queues)
    positions = [
        (source_index, position, execution)
        for source_index, source in enumerate(queues)
        for position, execution in enumerate(source.executions)
    ]
    if candidate_order == "weighted-wait":
        positions.sort(
            key=lambda source: (
                source[2].task.weight
                * (source[2].start_time - source[2].task.arrival_time)
            ),
            reverse=True,
        )

    for distance in range(largest_queue + 1):
        for source_index, position, execution in positions:
            for destination_index, destination in enumerate(queues):
                if execution.task.memory > destination.gpu.memory:
                    continue
                last_position = len(destination.executions)
                if source_index == destination_index:
                    if distance == 0:
                        continue
                    anchor = position
                    last_position -= 1
                else:
                    anchor = bisect_left(
                        destination.executions,
                        execution.task.arrival_time,
                        key=lambda run: run.start_time,
                    )
                before = anchor - distance
                after = anchor + distance
                if before >= 0:
                    yield _Relocation(source_index, position, destination_index, before)
                if distance > 0 and after <= last_position:
                    yield _Relocation(source_index, position, destination_index, after)


def _retime(queue: _Queue, tasks: Sequence[Task], affected_from: int) -> _Queue:
    executions = queue.executions[:affected_from]
    prefix_costs = queue.prefix_costs[: affected_from + 1]
    available_at = executions[-1].completion_time if executions else Fraction(0)
    for task in tasks[affected_from:]:
        start_time = max(task.arrival_time, available_at)
        available_at = start_time + task.workload / queue.gpu.speed
        executions.append(Execution(task, queue.gpu, start_time, available_at))
        prefix_costs.append(prefix_costs[-1] + task.weight * available_at)
    return _Queue(queue.gpu, executions, prefix_costs)


def _improve(queues: list[_Queue], move: _Relocation) -> list[_Queue] | None:
    source = queues[move.source]
    remaining = [run.task for run in source.executions]
    task = remaining.pop(move.source_position)

    if move.source == move.destination:
        remaining.insert(move.destination_position, task)
        updated = _retime(
            source, remaining, min(move.source_position, move.destination_position)
        )
        if updated.cost < source.cost:
            candidate = queues.copy()
            candidate[move.source] = updated
            return candidate
    else:
        destination = queues[move.destination]
        destination_tasks = [run.task for run in destination.executions]
        destination_tasks.insert(move.destination_position, task)
        updated_source = _retime(source, remaining, move.source_position)
        updated_destination = _retime(
            destination, destination_tasks, move.destination_position
        )
        if (
            updated_source.cost + updated_destination.cost
            < source.cost + destination.cost
        ):
            candidate = queues.copy()
            candidate[move.source] = updated_source
            candidate[move.destination] = updated_destination
            return candidate
    return None


def search_local(
    tasks: Sequence[Task],
    gpus: Sequence[Gpu],
    *,
    max_evaluations: int = DEFAULT_MAX_EVALUATIONS,
    candidate_order: CandidateOrder = "queue",
) -> Schedule:
    """Improve a FIFO schedule using strictly improving, feasible task relocations."""
    return search_local_with_stats(
        tasks, gpus, max_evaluations=max_evaluations, candidate_order=candidate_order
    ).schedule


def search_local_with_stats(
    tasks: Sequence[Task],
    gpus: Sequence[Gpu],
    *,
    max_evaluations: int = DEFAULT_MAX_EVALUATIONS,
    candidate_order: CandidateOrder = "queue",
) -> LocalSearchResult:
    """Return the improved schedule and the relocation search's budget usage."""
    if max_evaluations < 0:
        raise ValueError("max_evaluations must be nonnegative")
    if candidate_order not in CANDIDATE_ORDERS:
        raise ValueError(f"unknown candidate order: {candidate_order!r}")

    fifo = simulate_fifo(tasks, gpus)
    if max_evaluations == 0:
        return LocalSearchResult(fifo, 0, 0, "budget-exhausted")
    if not fifo.executions:
        return LocalSearchResult(fifo, 0, 0, "neighborhood-exhausted")

    executions_by_gpu: dict[str, list[Execution]] = {gpu.id: [] for gpu in fifo.gpus}
    for run in fifo.executions:
        executions_by_gpu[run.gpu.id].append(run)
    queues = [
        _Queue(
            gpu,
            executions_by_gpu[gpu.id],
            list(
                accumulate(
                    (
                        run.task.weight * run.completion_time
                        for run in executions_by_gpu[gpu.id]
                    ),
                    initial=Fraction(0),
                )
            ),
        )
        for gpu in fifo.gpus
    ]
    evaluated_candidates = 0
    accepted_moves = 0
    termination: SearchTermination = "budget-exhausted"
    neighbors = _relocations(queues, candidate_order)
    for _ in range(max_evaluations):
        move = next(neighbors, None)
        if move is None:
            termination = "neighborhood-exhausted"
            break
        evaluated_candidates += 1
        candidate = _improve(queues, move)
        if candidate is not None:
            accepted_moves += 1
            queues = candidate
            neighbors = _relocations(queues, candidate_order)

    schedule = fifo
    if accepted_moves:
        executions = [run for queue in queues for run in queue.executions]
        executions.sort(key=lambda run: run.start_time)
        schedule = Schedule(fifo.gpus, tuple(executions))
    return LocalSearchResult(
        schedule, evaluated_candidates, accepted_moves, termination
    )
