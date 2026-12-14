from fractions import Fraction

import pytest

from scheduling.model import Gpu, Task
from scheduling.simulation import DispatchPolicy, simulate


def test_spt_recalculates_duration_on_the_fastest_compatible_idle_gpu() -> None:
    fast = Gpu("fast", Fraction(8), 2)
    slow = Gpu("slow", Fraction(2), 6)
    tasks = (
        Task("flexible", 3, 2, Fraction(4), 1, Fraction(0)),
        Task("needs-memory", 1, 6, Fraction(4), 1, Fraction(0)),
        Task("first-on-fast", 2, 2, Fraction(4), 1, Fraction(0)),
    )

    schedule = simulate(tasks, (slow, fast), DispatchPolicy.SPT)

    assert [
        (run.task.id, run.gpu.id, run.start_time, run.completion_time)
        for run in schedule.executions
    ] == [
        ("first-on-fast", "fast", 0, Fraction(1, 4)),
        ("needs-memory", "slow", 0, Fraction(1, 2)),
        ("flexible", "fast", Fraction(1, 4), Fraction(5, 8)),
    ]


def test_edf_uses_absolute_deadlines_and_dispatches_overdue_tasks() -> None:
    fast = Gpu("fast", Fraction(4), 24)
    slow = Gpu("slow", Fraction(2), 8)
    tasks = (
        Task("occupies-fast", 8, 24, Fraction(9), 1, Fraction(0)),
        Task("needs-memory", 4, 24, Fraction(3, 2), 1, Fraction(1)),
        Task("later-deadline", 2, 8, Fraction(7), 1, Fraction(1)),
        Task("earlier-deadline", 2, 8, Fraction(2), 1, Fraction(1)),
    )

    schedule = simulate(tasks, (fast, slow), DispatchPolicy.EDF)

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
        ("occupies-fast", "fast", 0, 2, False),
        ("earlier-deadline", "slow", 1, 2, False),
        ("needs-memory", "fast", 2, 3, True),
        ("later-deadline", "slow", 2, 3, False),
    ]


@pytest.mark.parametrize("policy", tuple(DispatchPolicy))
def test_dispatch_breaks_priority_ties_by_arrival_then_input_order(
    policy: DispatchPolicy,
) -> None:
    gpus = (Gpu("B", Fraction(1), 8), Gpu("A", Fraction(1), 8))
    tasks = (
        Task("later-arrival", 1, 8, Fraction(10), 1, Fraction(2)),
        Task("occupies-first", 4, 8, Fraction(10), 1, Fraction(0)),
        Task("earlier-first", 1, 8, Fraction(10), 1, Fraction(1)),
        Task("earlier-second", 1, 8, Fraction(10), 1, Fraction(1)),
        Task("occupies-second", 4, 8, Fraction(10), 1, Fraction(0)),
    )

    schedule = simulate(tasks, gpus, policy)

    assert [
        (run.task.id, run.gpu.id, run.start_time) for run in schedule.executions
    ] == [
        ("occupies-first", "B", 0),
        ("occupies-second", "A", 0),
        ("earlier-first", "B", 4),
        ("earlier-second", "A", 4),
        ("later-arrival", "B", 5),
    ]
