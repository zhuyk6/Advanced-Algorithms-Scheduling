from dataclasses import dataclass, replace
from fractions import Fraction
from pathlib import Path
from random import Random

from scheduling.inputs import load_gpus, load_tasks
from scheduling.model import Gpu, Task

ROOT = Path(__file__).resolve().parents[1]
SMALL_CASE_CONFIGS = (
    ("future-heavy", "small-single.json"),
    ("fifo-optimal", "small-single.json"),
    ("memory-fit", "small-mixed.json"),
    ("seed-1701", "small-mixed.json"),
    ("seed-1702", "small-mixed.json"),
    ("seed-1703", "small-mixed.json"),
    ("seed-1704", "small-mixed.json"),
)


@dataclass(frozen=True)
class Scenario:
    name: str
    tasks: tuple[Task, ...]
    gpus: tuple[Gpu, ...]


def small_scenarios() -> tuple[Scenario, ...]:
    configs = {
        name: load_gpus(ROOT / "configs" / name)
        for name in ("small-single.json", "small-mixed.json")
    }
    return tuple(
        Scenario(
            name, load_tasks(ROOT / "data" / "small" / f"{name}.csv"), configs[config]
        )
        for name, config in SMALL_CASE_CONFIGS
    )


def course_scenarios() -> dict[str, Scenario]:
    gpus = load_gpus(ROOT / "configs" / "example-cluster.json")
    return {
        name: Scenario("reference", load_tasks(ROOT / "data" / f"{name}.csv"), gpus)
        for name in ("tasks1", "tasks2")
    }


def course_variations(scenario: Scenario) -> tuple[Scenario, ...]:
    release_scale = Fraction(3, 4)
    compressed = tuple(
        replace(
            task,
            arrival_time=task.arrival_time * release_scale,
            deadline=task.deadline + task.arrival_time * (release_scale - 1),
        )
        for task in scenario.tasks
    )
    average_speed = sum((gpu.speed for gpu in scenario.gpus), Fraction()) / len(
        scenario.gpus
    )
    equal_speed = tuple(replace(gpu, speed=average_speed) for gpu in scenario.gpus)
    capacity = max(gpu.memory for gpu in scenario.gpus)
    wide_memory = tuple(replace(gpu, memory=capacity) for gpu in scenario.gpus)
    return (
        Scenario("compressed", compressed, scenario.gpus),
        replace(scenario, name="equal-speed", gpus=equal_speed),
        replace(scenario, name="wide-memory", gpus=wide_memory),
    )


def synthetic_scenario(gpus: tuple[Gpu, ...]) -> Scenario:
    rng = Random(1729)
    tasks = []
    for index in range(180):
        release = Fraction(44 * (index // 12)) + Fraction(rng.randrange(81), 10)
        tasks.append(
            Task(
                f"B{index + 1}",
                rng.randint(10, 800),
                rng.randint(6, 24),
                release + rng.randint(10, 50),
                rng.randint(1, 4),
                release,
            )
        )
    return Scenario("synthetic-bursts", tuple(tasks), gpus)
