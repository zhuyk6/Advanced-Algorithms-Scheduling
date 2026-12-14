import argparse
import csv
import json
from dataclasses import asdict
from pathlib import Path

from scheduling.inputs import load_gpus, load_tasks
from scheduling.local_search import (
    CANDIDATE_ORDERS,
    DEFAULT_MAX_EVALUATIONS,
    search_local,
)
from scheduling.metrics import measure
from scheduling.model import Schedule
from scheduling.simulation import DispatchPolicy, simulate


def _write_trace(path: Path, schedule: Schedule) -> None:
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(
            (
                "Task",
                "GPU",
                "ArrivalTime",
                "StartTime",
                "CompletionTime",
                "Deadline",
                "Missed",
            )
        )
        for execution in schedule.executions:
            writer.writerow(
                (
                    execution.task.id,
                    execution.gpu.id,
                    format(execution.task.arrival_time, ".12f"),
                    format(execution.start_time, ".12f"),
                    format(execution.completion_time, ".12f"),
                    format(execution.task.deadline, ".12f"),
                    int(execution.missed_deadline),
                )
            )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Simulate a scheduling policy on a GPU cluster."
    )
    parser.add_argument("tasks", type=Path, help="task CSV")
    parser.add_argument(
        "--cluster", type=Path, required=True, help="GPU configuration JSON"
    )
    parser.add_argument(
        "--policy",
        choices=[*DispatchPolicy, "local-search"],
        default=DispatchPolicy.FIFO,
        help="dispatch policy (default: fifo)",
    )
    parser.add_argument(
        "--max-evaluations",
        type=int,
        default=DEFAULT_MAX_EVALUATIONS,
        help="maximum candidate evaluations for local-search (default: %(default)s)",
    )
    parser.add_argument(
        "--candidate-order",
        choices=CANDIDATE_ORDERS,
        default="queue",
        help="source task order for local-search (default: %(default)s)",
    )
    parser.add_argument(
        "--trace", type=Path, help="write the dispatch trace to this CSV"
    )
    args = parser.parse_args()

    try:
        tasks = load_tasks(args.tasks)
        gpus = load_gpus(args.cluster)
        if args.policy == "local-search":
            schedule = search_local(
                tasks,
                gpus,
                max_evaluations=args.max_evaluations,
                candidate_order=args.candidate_order,
            )
        else:
            schedule = simulate(tasks, gpus, DispatchPolicy(args.policy))
        if args.trace is not None:
            if args.trace.resolve() in (args.tasks.resolve(), args.cluster.resolve()):
                raise ValueError("trace and input files must have different paths")
            _write_trace(args.trace, schedule)
        print(json.dumps(asdict(measure(schedule)), indent=2, default=float))
    except (OSError, ValueError, csv.Error) as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")
