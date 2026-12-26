import csv
from pathlib import Path

from swarmlab.comms import Comms
from swarmlab.metrics import Metrics
from swarmlab.progress import progress
from swarmlab.scenario import create_frontier_robots, create_random_robots
from swarmlab.simulation import Simulation, battery_is_empty
from swarmlab.world import World

CSV_FIELDS = ["num_robots", "comms", "seed", "coverage", "knowledge",
              "mission_time", "knowledge_time", "steps"]


def run_trial(num_robots: int, comms_enabled: bool, seed: int, world: World,
              speed: float = 1.0, comm_range: float = 3.0, dt: float = 1.0,
              max_steps: int = 200, target: float = 0.8, strategy: str = "random",
              battery: float | None = None, loss_rate: float = 0.0) -> dict:
    if not isinstance(max_steps, int) or isinstance(max_steps, bool) or max_steps < 0:
        raise ValueError("max_steps must be a non-negative integer")

    if strategy == "random":
        robots = create_random_robots(num_robots, world, speed, seed, battery)
    elif strategy == "frontier":
        if battery is not None:
            raise ValueError("A limited battery is only supported with the 'random' strategy")
        robots = create_frontier_robots(num_robots, world, speed, seed)
    else:
        raise ValueError(f"strategy must be 'random' or 'frontier', got {strategy!r}")

    comms = Comms(comm_range, enabled=comms_enabled, loss_rate=loss_rate, seed=seed)
    simulation = Simulation(world, robots, comms, Metrics(target_coverage=target), dt=dt)

    knowledge_history = [simulation.metrics.knowledge]
    steps = 0
    steps_since_empty = 0
    while steps < max_steps and simulation.metrics.knowledge_time is None and steps_since_empty <= num_robots:
        if loss_rate == 0 and all(battery_is_empty(robot) for robot in robots):
            steps_since_empty += 1
        simulation.step()
        knowledge_history.append(simulation.metrics.knowledge)
        steps += 1

    metrics = simulation.metrics
    return {
        "strategy": strategy,
        "num_robots": num_robots,
        "comms": comms_enabled,
        "seed": seed,
        "coverage": metrics.coverage,
        "knowledge": metrics.knowledge,
        "mission_time": metrics.mission_time,
        "knowledge_time": metrics.knowledge_time,
        "steps": steps,
        "knowledge_history": knowledge_history,
        "messages_sent": comms.messages_sent,
        "messages_lost": comms.messages_lost,
    }


def run_experiment(robot_counts: list[int], seeds: list[int], world: World,
                   show_progress: bool = False, **params) -> list[dict]:
    trials = [(num_robots, comms_enabled, seed)
              for num_robots in robot_counts for comms_enabled in (False, True) for seed in seeds]
    results = (run_trial(*trial, world, **params) for trial in trials)
    if show_progress:
        results = progress(results, len(trials), "Simulating runs")
    return list(results)


def save_csv(results: list[dict], path, fields: list[str] = CSV_FIELDS) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(results)
