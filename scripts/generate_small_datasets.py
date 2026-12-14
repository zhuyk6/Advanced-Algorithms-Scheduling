import argparse
import csv
from decimal import Decimal
from pathlib import Path
from random import Random

DEFAULT_OUTPUT = Path(__file__).resolve().parents[1] / "data" / "small"
TASK_COLUMNS = ("Task", "Workload", "Memory", "Deadline", "Weight", "ArrivalTime")

type TaskRow = tuple[str, int, int, int | Decimal, int, int | Decimal]


def _seeded_tasks(seed: int) -> list[TaskRow]:
    rng = Random(seed)
    tasks: list[TaskRow] = []
    for index in range(6):
        arrival = Decimal(rng.randrange(11)) / 2
        tasks.append(
            (
                str(index),
                rng.randint(1, 10),
                rng.choice((4, 8, 12, 16)),
                arrival + rng.randint(3, 11),
                rng.randint(1, 8),
                arrival,
            )
        )
    return tasks


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate the small experiment inputs."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="directory for the seven task CSVs (default: data/small)",
    )
    output: Path = parser.parse_args().output
    output.mkdir(parents=True, exist_ok=True)

    datasets: dict[str, list[TaskRow]] = {
        "future-heavy": [
            ("A", 2, 8, 5, 1, 0),
            ("B", 1, 8, 2, 10, 1),
        ],
        "fifo-optimal": [(str(size), size, 8, 10, 1, 0) for size in (1, 2, 3)],
        "memory-fit": [
            ("A", 4, 4, 8, 1, 0),
            ("B", 6, 12, 6, 5, 1),
            ("C", 8, 4, 15, 4, 1),
            ("D", 9, 4, 19, 1, 3),
            ("E", 3, 12, 11, 3, 4),
        ],
    }
    for seed in range(1701, 1705):
        datasets[f"seed-{seed}"] = _seeded_tasks(seed)

    for name, tasks in datasets.items():
        with (output / f"{name}.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(TASK_COLUMNS)
            writer.writerows(tasks)


if __name__ == "__main__":
    main()
