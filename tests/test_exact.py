from fractions import Fraction
from itertools import permutations, product

import pytest

from scheduling.exact import solve_exact
from scheduling.metrics import measure
from scheduling.model import Gpu, Schedule, Task
from scheduling.simulation import simulate_fifo


def _brute_force_cost(tasks: tuple[Task, ...], gpus: tuple[Gpu, ...]) -> Fraction:
    costs: list[Fraction] = []
    for assignment in product(range(len(gpus)), repeat=len(tasks)):
        if any(tasks[i].memory > gpus[gpu].memory for i, gpu in enumerate(assignment)):
            continue
        for order in permutations(range(len(tasks))):
            end_times = [Fraction(0) for _ in gpus]
            cost = Fraction(0)
            for index in order:
                task = tasks[index]
                gpu = assignment[index]
                completion = (
                    max(task.arrival_time, end_times[gpu])
                    + task.workload / gpus[gpu].speed
                )
                end_times[gpu] = completion
                cost += task.weight * completion
            costs.append(cost)
    return min(costs)


def test_exact_can_idle_for_a_later_high_weight_task() -> None:
    gpus = (Gpu("only", Fraction(1), 8),)
    tasks = (
        Task("first", 2, 8, Fraction(4), 1, Fraction(0)),
        Task("heavy", 1, 8, Fraction(4), 10, Fraction(1)),
    )

    best = solve_exact(tasks, gpus)

    assert [
        (run.task.id, run.start_time, run.completion_time) for run in best.executions
    ] == [
        ("heavy", 1, 2),
        ("first", 2, 4),
    ]
    assert measure(best).weighted_completion_time == 24
    assert measure(simulate_fifo(tasks, gpus)).weighted_completion_time == 32


@pytest.mark.parametrize("third_gpu", [False, True])
def test_exact_matches_independent_assignment_and_order_enumeration(
    third_gpu: bool,
) -> None:
    gpus = (Gpu("fast", Fraction(5, 2), 4), Gpu("roomy", Fraction(3, 2), 8))
    if third_gpu:
        gpus = (*gpus, Gpu("slow", Fraction(1, 2), 8))
    tasks = (
        Task("a", 5, 4, Fraction(3), 2, Fraction(0)),
        Task("b", 2, 8, Fraction(3), 3, Fraction(1, 3)),
        Task("c", 3, 4, Fraction(3), 5, Fraction(2, 3)),
        Task("d", 2, 4, Fraction(3), 1, Fraction(0)),
    )

    best = solve_exact(tasks, gpus)

    assert measure(best).weighted_completion_time == _brute_force_cost(tasks, gpus)
    assert best.gpus == gpus
    assert {run.task for run in best.executions} == set(tasks)
    assert len(best.executions) == len(tasks)
    for gpu in gpus:
        available_at = Fraction(0)
        for run in best.executions:
            if run.gpu == gpu:
                assert run.task.memory <= gpu.memory
                assert run.start_time >= max(run.task.arrival_time, available_at)
                assert (
                    run.completion_time - run.start_time
                    == run.task.workload / gpu.speed
                )
                available_at = run.completion_time


def test_exact_keeps_fifo_on_equal_objective() -> None:
    gpus = (Gpu("first", Fraction(1), 8), Gpu("second", Fraction(1), 8))
    tasks = (
        Task("a", 1, 4, Fraction(1), 1, Fraction(0)),
        Task("b", 1, 4, Fraction(1), 1, Fraction(0)),
    )

    assert solve_exact(tasks, gpus) == simulate_fifo(tasks, gpus)


def test_exact_handles_empty_workload() -> None:
    gpus = (Gpu("only", Fraction(1), 4),)

    assert solve_exact((), gpus) == Schedule(gpus, ())


def test_exact_rejects_task_without_a_compatible_gpu() -> None:
    gpus = (Gpu("small", Fraction(1), 3),)
    tasks = (Task("oversized", 1, 4, Fraction(3), 1, Fraction(0)),)

    with pytest.raises(ValueError, match="requires more memory than any GPU provides"):
        solve_exact(tasks, gpus)
