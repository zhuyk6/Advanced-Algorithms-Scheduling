from fractions import Fraction

import pytest

from scheduling.local_search import search_local
from scheduling.metrics import measure
from scheduling.model import Gpu, Task
from scheduling.simulation import simulate_fifo


def test_local_search_can_idle_for_a_later_high_weight_task() -> None:
    gpus = (Gpu("gpu", Fraction(1), 4),)
    tasks = (
        Task("arrives-first", 5, 4, Fraction(9), 1, Fraction(0)),
        Task("high-weight", 1, 4, Fraction(2), 10, Fraction(1)),
    )

    fifo = simulate_fifo(tasks, gpus)
    improved = search_local(tasks, gpus, max_evaluations=1)

    assert [
        (r.task.id, r.start_time, r.completion_time) for r in improved.executions
    ] == [
        ("high-weight", 1, 2),
        ("arrives-first", 2, 7),
    ]
    assert measure(fifo).weighted_completion_time == 65
    assert measure(improved).weighted_completion_time == 27


def test_local_search_budget_counts_scored_cross_gpu_relocations() -> None:
    gpus = (Gpu("fast", Fraction(4), 4), Gpu("slow", Fraction(2), 8))
    tasks = (
        Task("fifo-first", 4, 4, Fraction(5), 1, Fraction(0)),
        Task("high-weight", 4, 4, Fraction(5), 10, Fraction(0)),
    )

    fifo = simulate_fifo(tasks, gpus)
    assert search_local(tasks, gpus, max_evaluations=0) == fifo
    assert search_local(tasks, gpus, max_evaluations=1) == fifo

    improved = search_local(tasks, gpus, max_evaluations=2)

    assert [
        (r.task.id, r.gpu.id, r.start_time, r.completion_time)
        for r in improved.executions
    ] == [
        ("high-weight", "fast", 0, 1),
        ("fifo-first", "fast", 1, 2),
    ]
    assert measure(improved).weighted_completion_time == 12
    assert search_local(tasks, gpus, max_evaluations=2) == improved


def test_local_search_rejects_relocations_exceeding_gpu_memory() -> None:
    gpus = (Gpu("fast", Fraction(4), 4), Gpu("slow", Fraction(2), 8))
    tasks = (
        Task("fits-both", 4, 4, Fraction(5), 1, Fraction(0)),
        Task("needs-memory", 4, 8, Fraction(5), 10, Fraction(0)),
    )

    assert search_local(tasks, gpus, max_evaluations=100) == simulate_fifo(tasks, gpus)


def test_local_search_keeps_fifo_when_only_deadline_misses_might_improve() -> None:
    gpus = (Gpu("gpu", Fraction(1), 4),)
    tasks = (
        Task("late-deadline", 1, 4, Fraction(2), 1, Fraction(0)),
        Task("early-deadline", 1, 4, Fraction(1), 1, Fraction(0)),
    )

    fifo = simulate_fifo(tasks, gpus)
    assert measure(fifo).deadline_misses == 1
    assert search_local(tasks, gpus) == fifo


def test_local_search_rejects_negative_budget() -> None:
    gpus = (Gpu("gpu", Fraction(1), 4),)

    with pytest.raises(ValueError, match="max_evaluations must be nonnegative"):
        search_local((), gpus, max_evaluations=-1)
