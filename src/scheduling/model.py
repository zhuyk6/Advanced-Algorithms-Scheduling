from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Task:
    id: str
    workload: int
    memory: int
    deadline: Fraction
    weight: int
    arrival_time: Fraction


@dataclass(frozen=True)
class Gpu:
    id: str
    speed: Fraction
    memory: int


@dataclass(frozen=True)
class Execution:
    task: Task
    gpu: Gpu
    start_time: Fraction
    completion_time: Fraction

    @property
    def missed_deadline(self) -> bool:
        return self.completion_time > self.task.deadline


@dataclass(frozen=True)
class Schedule:
    gpus: tuple[Gpu, ...]
    executions: tuple[Execution, ...]
