import csv
import json
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path

from scheduling.model import Gpu, Task

TASK_COLUMNS = {"Task", "Workload", "Memory", "Deadline", "Weight", "ArrivalTime"}


def _parse_time(value: str, field: str) -> Fraction:
    try:
        time = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError(f"{field} must be a non-negative decimal") from exc
    if not time.is_finite() or time < 0:
        raise ValueError(f"{field} must be a non-negative decimal")
    return Fraction(time)


def load_tasks(path: Path) -> tuple[Task, ...]:
    tasks: list[Task] = []
    task_ids: set[str] = set()
    with path.open(encoding="utf-8-sig", newline="") as file:
        rows = csv.DictReader(file, strict=True)
        if (
            rows.fieldnames is None
            or len(rows.fieldnames) != len(TASK_COLUMNS)
            or set(rows.fieldnames) != TASK_COLUMNS
        ):
            raise ValueError(
                f"{path}: expected columns {', '.join(sorted(TASK_COLUMNS))}"
            )

        for row in rows:
            try:
                if None in row or None in row.values():
                    raise ValueError("expected one value for every column")
                task_id = row["Task"].strip()
                if not task_id or task_id in task_ids:
                    raise ValueError(
                        f"task ID must be non-empty and unique: {task_id!r}"
                    )
                workload = int(row["Workload"])
                memory = int(row["Memory"])
                weight = int(row["Weight"])
                if min(workload, memory, weight) <= 0:
                    raise ValueError(
                        "Workload, Memory and Weight must be positive integers"
                    )
                tasks.append(
                    Task(
                        id=task_id,
                        workload=workload,
                        memory=memory,
                        deadline=_parse_time(row["Deadline"], "Deadline"),
                        weight=weight,
                        arrival_time=_parse_time(row["ArrivalTime"], "ArrivalTime"),
                    )
                )
                task_ids.add(task_id)
            except ValueError as exc:
                raise ValueError(f"{path}:{rows.line_num}: {exc}") from exc
    return tuple(tasks)


def load_gpus(path: Path) -> tuple[Gpu, ...]:
    with path.open(encoding="utf-8") as file:
        data: object = json.load(file, parse_float=Decimal)
    if not isinstance(data, list) or not data:
        raise ValueError(f"{path}: expected a non-empty list of GPU objects")

    gpus: list[Gpu] = []
    gpu_ids: set[str] = set()
    for index, item in enumerate(data, start=1):
        where = f"{path}: GPU {index}"
        if not isinstance(item, dict) or set(item) != {"id", "speed", "memory"}:
            raise ValueError(f"{where}: expected id, speed and memory")
        gpu_id, speed, memory = item["id"], item["speed"], item["memory"]
        if (
            not isinstance(gpu_id, str)
            or not gpu_id.strip()
            or gpu_id.strip() in gpu_ids
        ):
            raise ValueError(f"{where}: id must be a non-empty unique string")
        if (
            isinstance(speed, bool)
            or not isinstance(speed, (int, Decimal))
            or (isinstance(speed, Decimal) and not speed.is_finite())
            or speed <= 0
        ):
            raise ValueError(f"{where}: speed must be a positive number")
        if isinstance(memory, bool) or not isinstance(memory, int) or memory <= 0:
            raise ValueError(f"{where}: memory must be a positive integer")
        gpus.append(Gpu(gpu_id.strip(), Fraction(speed), memory))
        gpu_ids.add(gpu_id.strip())
    return tuple(gpus)
