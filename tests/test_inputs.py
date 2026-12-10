from fractions import Fraction
from pathlib import Path

import pytest

from scheduling.inputs import load_gpus, load_tasks
from scheduling.model import Gpu, Task

HEADER = "Task,Workload,Memory,Deadline,Weight,ArrivalTime\n"


def test_load_tasks_preserves_decimal_times_and_row_order(tmp_path: Path) -> None:
    path = tmp_path / "tasks.csv"
    path.write_text(
        HEADER + "T2,3,12,1.53,2,0.41\nT1,7,6,3.20,1,0.40\n", encoding="utf-8"
    )

    assert load_tasks(path) == (
        Task("T2", 3, 12, Fraction("1.53"), 2, Fraction("0.41")),
        Task("T1", 7, 6, Fraction("3.20"), 1, Fraction("0.40")),
    )


@pytest.mark.parametrize(
    ("rows", "error"),
    [
        ("T1,3,12,1.53,2\n", "one value for every column"),
        ("T1,3,12,NaN,2,0.41\n", "Deadline must be a non-negative decimal"),
        ("T1,3,12,1.53,0,0.41\n", "must be positive integers"),
        (
            "T1,3,12,1.53,2,0.41\nT1,3,12,1.53,2,0.41\n",
            "task ID must be non-empty and unique",
        ),
    ],
)
def test_load_tasks_reports_invalid_rows(tmp_path: Path, rows: str, error: str) -> None:
    path = tmp_path / "tasks.csv"
    path.write_text(HEADER + rows, encoding="utf-8")

    with pytest.raises(ValueError, match=error):
        load_tasks(path)


def test_load_gpus_preserves_fractional_speed(tmp_path: Path) -> None:
    path = tmp_path / "cluster.json"
    path.write_text('[{"id":"A","speed":2.3,"memory":12}]', encoding="utf-8")

    assert load_gpus(path) == (Gpu("A", Fraction("2.3"), 12),)


def test_load_gpus_rejects_boolean_speed(tmp_path: Path) -> None:
    path = tmp_path / "cluster.json"
    path.write_text('[{"id":"A","speed":true,"memory":12}]', encoding="utf-8")

    with pytest.raises(ValueError, match="speed must be a positive number"):
        load_gpus(path)
