import math
import time
from numbers import Real

import psutil

from swarmlab.world import World
from swarmlab.scenario import create_random_robots
from swarmlab.simulation import Simulation
from swarmlab.comms import Comms
from swarmlab.metrics import Metrics

# process_time() ticks every ~15 ms on Windows: below this wall time the CPU ratio is meaningless.
MIN_CPU_WALL_TIME_S = 0.5


def world_for_density(num_robots: int, cells_per_robot: float) -> World:
    if not isinstance(num_robots, int) or isinstance(num_robots, bool) or num_robots < 1:
        raise ValueError("num_robots must be an integer of at least 1")
    if (not isinstance(cells_per_robot, Real) or isinstance(cells_per_robot, bool)
            or not 0 < cells_per_robot < math.inf):
        raise ValueError("cells_per_robot must be a positive number")
    side = max(1, round(math.sqrt(num_robots * cells_per_robot)))
    return World(width=side, height=side, cell_size=1)


def measure_performance(num_robots: int, world: World, seed: int, steps: int, speed: float = 1.0,
                        comm_range: float = 3.0, dt: float = 1.0) -> dict:
    if not isinstance(steps, int) or isinstance(steps, bool) or steps < 1:
        raise ValueError("steps must be an integer of at least 1")
    process = psutil.Process()
    memory_before_mb = process.memory_info().rss / 1024 ** 2

    robots = create_random_robots(num_robots, world, speed, seed)
    communication = Comms(comm_range)
    metrics = Metrics()
    simulation = Simulation(world, robots, communication, metrics, dt)

    wall_start = time.perf_counter()
    cpu_start = time.process_time()

    for _ in range(steps):
        simulation.step()

    wall_time = time.perf_counter() - wall_start
    cpu_time = time.process_time() - cpu_start

    mean_step_ms = wall_time / steps * 1000
    real_time_factor = (steps * dt) / wall_time
    cpu_percent = cpu_time / wall_time * 100 if wall_time >= MIN_CPU_WALL_TIME_S else None
    memory_mb = process.memory_info().rss / 1024 ** 2
    messages_per_step = communication.messages_sent / steps
    return {
        "num_robots": num_robots,
        "steps": steps,
        "mean_step_ms": mean_step_ms,
        "real_time_factor": real_time_factor,
        "cpu_percent": cpu_percent,
        "memory_mb": memory_mb,
        "memory_delta_mb": memory_mb - memory_before_mb,
        "messages_per_step": messages_per_step,
    }
