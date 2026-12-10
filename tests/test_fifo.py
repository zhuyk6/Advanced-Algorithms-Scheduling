from fractions import Fraction

import pytest

from scheduling.metrics import measure
from scheduling.model import Gpu, Task
from scheduling.simulation import simulate_fifo


def test_fifo_matches_hand_worked_schedule() -> None:
    fast = Gpu("A", Fraction(4), 24)
    slow = Gpu("B", Fraction(2), 8)
    tasks = (
        Task("T1", 8, 8, Fraction(2), 1, Fraction(0)),
        Task("T2", 4, 24, Fraction(2), 1, Fraction(0)),
        Task("T3", 2, 8, Fraction(2), 1, Fraction(1)),
        Task("T4", 4, 8, Fraction(4), 1, Fraction(2)),
    )

    schedule = simulate_fifo(tasks, (slow, fast))

    assert [
        (
            run.task.id,
            run.gpu.id,
            run.start_time,
            run.completion_time,
            run.missed_deadline,
        )
        for run in schedule.executions
    ] == [
        ("T1", "A", 0, 2, False),
        ("T3", "B", 1, 2, False),
        ("T2", "A", 2, 3, True),
        ("T4", "B", 2, 4, False),
    ]
    metrics = measure(schedule)
    assert metrics.weighted_completion_time == 11
    assert metrics.mean_completion_time == Fraction(11, 4)
    assert metrics.mean_flow_time == 2
    assert metrics.deadline_misses == 1
    assert metrics.gpu_utilization == {"A": Fraction(3, 4), "B": Fraction(3, 4)}
    assert metrics.throughput == 1


def test_finish_exactly_on_decimal_deadline() -> None:
    gpus = (
        Gpu("configured-first", Fraction(5), 8),
        Gpu("configured-second", Fraction(5), 8),
    )
    task = Task("T1", 1, 8, Fraction("0.3"), 3, Fraction("0.1"))

    schedule = simulate_fifo((task,), gpus)

    (execution,) = schedule.executions
    assert execution.gpu == gpus[0]
    assert execution.completion_time == task.deadline
    assert measure(schedule).deadline_misses == 0
    assert measure(schedule).weighted_completion_time == Fraction("0.9")


def test_rejects_task_that_cannot_fit_any_gpu() -> None:
    task = Task("too-large", 1, 9, Fraction(1), 1, Fraction(0))

    with pytest.raises(ValueError, match="too-large.*more memory than any GPU"):
        simulate_fifo((task,), (Gpu("A", Fraction(1), 8),))


def test_empty_workload_has_zero_metrics() -> None:
    schedule = simulate_fifo((), (Gpu("A", Fraction(1), 8),))

    metrics = measure(schedule)
    assert schedule.executions == ()
    assert (
        metrics.makespan == metrics.weighted_completion_time == metrics.throughput == 0
    )
    assert metrics.gpu_utilization == {"A": 0}
