import argparse
import csv
import subprocess
from collections import Counter
from dataclasses import dataclass, replace
from fractions import Fraction
from pathlib import Path
from shutil import which
from time import perf_counter

from scheduling.exact import solve_exact
from scheduling.local_search import CandidateOrder, search_local_with_stats
from scheduling.metrics import Metrics, measure
from scheduling.model import Schedule
from scheduling.simulation import DispatchPolicy, simulate

if __package__:
    from .experiment_cases import (
        ROOT,
        Scenario,
        course_scenarios,
        course_variations,
        small_scenarios,
        synthetic_scenario,
    )
else:
    from experiment_cases import (
        ROOT,
        Scenario,
        course_scenarios,
        course_variations,
        small_scenarios,
        synthetic_scenario,
    )

STANDARD_BUDGET = 2_000
EXTENDED_BUDGET = 10_000


@dataclass(frozen=True)
class Trial:
    method: str
    elapsed_seconds: float
    metrics: Metrics
    weighted_flow: Fraction
    candidate_order: CandidateOrder | None = None
    budget: int | None = None
    scored: int | None = None
    accepted: int | None = None
    termination: str | None = None


def verify_schedule(scenario: Scenario, schedule: Schedule) -> None:
    if schedule.gpus != scenario.gpus:
        raise ValueError(f"{scenario.name}: unexpected GPU configuration")
    expected = Counter(task.id for task in scenario.tasks)
    returned = Counter(execution.task.id for execution in schedule.executions)
    if expected != returned:
        raise ValueError(f"{scenario.name}: unexpected task coverage")

    tasks = {task.id: task for task in scenario.tasks}
    gpus = {gpu.id: gpu for gpu in scenario.gpus}
    available = dict.fromkeys(gpus, Fraction(0))
    for execution in sorted(schedule.executions, key=lambda run: run.start_time):
        task, gpu = execution.task, execution.gpu
        if (
            task != tasks[task.id]
            or gpu != gpus.get(gpu.id)
            or task.memory > gpu.memory
            or execution.start_time < max(task.arrival_time, available[gpu.id])
            or execution.completion_time - execution.start_time
            != task.workload / gpu.speed
        ):
            raise ValueError(f"{scenario.name}: infeasible execution for {task.id}")
        available[gpu.id] = execution.completion_time


def measure_trial(
    scenario: Scenario,
    method: str,
    *,
    order: CandidateOrder | None = None,
    budget: int = STANDARD_BUDGET,
) -> Trial:
    start = perf_counter()
    search = None
    if order is not None:
        search = search_local_with_stats(
            scenario.tasks, scenario.gpus, max_evaluations=budget, candidate_order=order
        )
        schedule = search.schedule
    elif method == "exact":
        schedule = solve_exact(scenario.tasks, scenario.gpus)
    else:
        schedule = simulate(scenario.tasks, scenario.gpus, DispatchPolicy(method))
    elapsed = perf_counter() - start
    verify_schedule(scenario, schedule)
    metrics = measure(schedule)
    arrival_cost = sum(
        (task.weight * task.arrival_time for task in scenario.tasks), Fraction()
    )
    return Trial(
        method=method,
        elapsed_seconds=elapsed,
        metrics=metrics,
        weighted_flow=metrics.weighted_completion_time - arrival_cost,
        candidate_order=order,
        budget=budget if search is not None else None,
        scored=search.evaluated_candidates if search is not None else None,
        accepted=search.accepted_moves if search is not None else None,
        termination=search.termination if search is not None else None,
    )


Numeric = str | int | float | Fraction | None


def create_rows(
    dataset: str,
    scenario: str,
    index: int,
    fifo: Trial,
    trials: tuple[Trial, ...],
    *,
    optimal: Trial | None = None,
) -> list[dict[str, Numeric]]:
    rows: list[dict[str, Numeric]] = []
    for trial in trials:
        metrics = trial.metrics
        gap = None if optimal is None else trial.weighted_flow - optimal.weighted_flow
        rows.append(
            {
                "case_index": index,
                "dataset": dataset,
                "scenario": scenario,
                "method": trial.method,
                "candidate_order": trial.candidate_order,
                "budget": trial.budget,
                "scored": trial.scored,
                "accepted": trial.accepted,
                "termination": trial.termination,
                "elapsed_seconds": trial.elapsed_seconds,
                "task_count": metrics.task_count,
                "weighted_completion_time": metrics.weighted_completion_time,
                "weighted_flow_time": trial.weighted_flow,
                "wft_improvement_percent": 100
                * (fifo.weighted_flow - trial.weighted_flow)
                / fifo.weighted_flow,
                "optimal_gap_absolute": gap,
                "optimal_gap_wft_percent": None
                if gap is None or optimal is None
                else 100 * gap / optimal.weighted_flow,
                "mean_completion_time": metrics.mean_completion_time,
                "mean_flow_time": metrics.mean_flow_time,
                "deadline_misses": metrics.deadline_misses,
                "mean_gpu_utilization": metrics.mean_gpu_utilization,
                "throughput": metrics.throughput,
                "utilization_gap": metrics.utilization_gap,
                "makespan": metrics.makespan,
            }
        )
    return rows


def write_rows(path: Path, rows: list[dict[str, Numeric]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=tuple(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(
            {
                field: format(value, ".12f")
                if isinstance(value, (float, Fraction))
                else value
                for field, value in row.items()
            }
            for row in rows
        )
    print(f"{path}: {len(rows)} rows", flush=True)


def verify_order(fifo: Trial, search: Trial, optimal: Trial | None = None) -> None:
    if search.weighted_flow > fifo.weighted_flow:
        raise ValueError("Local search exceeded FIFO weighted completion time")
    if optimal is not None and search.weighted_flow < optimal.weighted_flow:
        raise ValueError("A heuristic beat the exact optimizer")
    if search.scored is None or search.budget is None or search.scored > search.budget:
        raise ValueError("Search exceeded the requested budget")


def run_small(output: Path) -> None:
    rows = []
    for index, scenario in enumerate(small_scenarios(), start=1):
        optimal = measure_trial(scenario, "exact")
        fifo = measure_trial(scenario, "fifo")
        queue = measure_trial(scenario, "local-queue", order="queue")
        weighted = measure_trial(scenario, "local-weighted-wait", order="weighted-wait")
        verify_order(fifo, queue, optimal)
        verify_order(fifo, weighted, optimal)
        rows.extend(
            create_rows(
                scenario.name,
                "small",
                index,
                fifo,
                (optimal, fifo, queue, weighted),
                optimal=optimal,
            )
        )
    write_rows(output / "small-optimal.csv", rows)


def run_controls(
    output: Path, course: dict[str, Scenario]
) -> tuple[CandidateOrder, dict[str, tuple[Trial, Trial]]]:
    rows = []
    short_trials: dict[str, tuple[Trial, Trial, Trial]] = {}
    for index, (dataset, scenario) in enumerate(course.items(), start=1):
        fifo = measure_trial(scenario, "fifo")
        queue = measure_trial(scenario, "queue-2000", order="queue")
        extended = measure_trial(
            scenario, "queue-10000", order="queue", budget=EXTENDED_BUDGET
        )
        weighted = measure_trial(scenario, "weighted-wait-2000", order="weighted-wait")
        for trial in (queue, extended, weighted):
            verify_order(fifo, trial)
        if extended.weighted_flow > queue.weighted_flow:
            raise ValueError(
                "Increasing queue-order budget raised weighted completion time"
            )
        short_trials[dataset] = (fifo, queue, weighted)
        rows.extend(
            create_rows(
                dataset, scenario.name, index, fifo, (fifo, queue, extended, weighted)
            )
        )
        print(f"Controlled comparison complete: {dataset}", flush=True)
    write_rows(output / "controls.csv", rows)
    queue_cost = sum(trial[1].weighted_flow for trial in short_trials.values())
    weighted_cost = sum(trial[2].weighted_flow for trial in short_trials.values())
    order: CandidateOrder = "weighted-wait" if weighted_cost < queue_cost else "queue"
    selected = {
        dataset: (trials[0], trials[2 if order == "weighted-wait" else 1])
        for dataset, trials in short_trials.items()
    }
    print(f"Scenario order selected at budget {STANDARD_BUDGET}: {order}", flush=True)
    return order, selected


def run_matrix(
    output: Path,
    course: dict[str, Scenario],
    order: CandidateOrder,
    budget: int,
    references: dict[str, tuple[Trial, Trial]] | None = None,
) -> None:
    cases = [
        (dataset, scenario)
        for dataset, reference in course.items()
        for scenario in (reference, *course_variations(reference))
    ]
    sample = synthetic_scenario(next(iter(course.values())).gpus)
    cases.append(("synthetic", sample))
    rows = []
    for index, (dataset, scenario) in enumerate(cases, start=1):
        reference = (
            references.get(dataset)
            if references is not None and scenario.name == "reference"
            else None
        )
        fifo = (
            reference[0] if reference is not None else measure_trial(scenario, "fifo")
        )
        cached_local = reference[1] if reference is not None else None
        if (
            cached_local is not None
            and cached_local.candidate_order == order
            and cached_local.budget == budget
        ):
            local = replace(cached_local, method="local-search")
        else:
            local = measure_trial(scenario, "local-search", order=order, budget=budget)
            verify_order(fifo, local)
        spt = measure_trial(scenario, "spt")
        edf = measure_trial(scenario, "edf")
        rows.extend(
            create_rows(dataset, scenario.name, index, fifo, (fifo, spt, edf, local))
        )
        print(f"Scenario complete: {dataset}/{scenario.name}", flush=True)
    write_rows(output / "scenarios.csv", rows)


def plot_results(gnuplot: str, output: Path, stage: str) -> None:
    subprocess.run(
        [
            gnuplot,
            "-c",
            str(ROOT / "scripts" / "plot_experiments.gp"),
            str(output),
            stage,
        ],
        check=True,
    )
    names = (
        ("small-optimal",)
        if stage == "small"
        else ("small-optimal", "controls", "scenarios")
    )
    for name in names:
        path = output / f"{name}.svg"
        svg = path.read_text(encoding="utf-8")
        # Gnuplot leaves a trailing space before the line break in the opening tag.
        path.write_text(svg.replace("<svg \n", "<svg\n", 1), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the scheduling experiment matrix."
    )
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "experiments")
    parser.add_argument("--stage", choices=("all", "small"), default="all")
    parser.add_argument(
        "--plots", action="store_true", help="generate SVG figures with Gnuplot"
    )
    args = parser.parse_args()
    gnuplot = which("gnuplot") if args.plots else None
    if args.plots and gnuplot is None:
        parser.error("--plots requires gnuplot")
    output = args.output
    output.mkdir(parents=True, exist_ok=True)
    run_small(output)
    if args.stage == "all":
        course = course_scenarios()
        order, selected = run_controls(output, course)
        run_matrix(output, course, order, STANDARD_BUDGET, selected)
    if gnuplot is not None:
        plot_results(gnuplot, output, args.stage)


if __name__ == "__main__":
    main()
