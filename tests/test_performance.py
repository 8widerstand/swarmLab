import pytest

from swarmlab import performance
from swarmlab.comms import Comms
from swarmlab.metrics import Metrics
from swarmlab.performance import measure_long_run, measure_performance, world_for_density
from swarmlab.scenario import create_random_robots
from swarmlab.simulation import Simulation
from swarmlab.world import World

KEYS = {"num_robots", "steps", "mean_step_ms", "real_time_factor",
        "cpu_percent", "memory_mb", "memory_delta_mb", "messages_per_step"}


@pytest.fixture
def world():
    return World(width=10, height=10, cell_size=1)


def test_result_has_all_keys(world):
    result = measure_performance(3, world, seed=1, steps=5)
    assert set(result) == KEYS


def test_result_describes_the_run(world):
    result = measure_performance(3, world, seed=1, steps=5)
    assert result["num_robots"] == 3
    assert result["steps"] == 5


def test_measured_values_are_positive(world):
    result = measure_performance(3, world, seed=1, steps=5)
    assert result["mean_step_ms"] > 0
    assert result["real_time_factor"] > 0
    assert result["memory_mb"] > 0
    assert result["messages_per_step"] >= 0


def test_cpu_percent_is_none_when_run_is_too_short(world):
    result = measure_performance(3, world, seed=1, steps=1)
    assert result["cpu_percent"] is None


def test_cpu_percent_is_measured_when_run_is_long_enough(world, monkeypatch):
    monkeypatch.setattr(performance, "MIN_CPU_WALL_TIME_S", 0.0)
    result = measure_performance(3, world, seed=1, steps=5)
    assert result["cpu_percent"] >= 0


def test_memory_delta_is_memory_after_minus_memory_before(world, monkeypatch):
    rss_values = iter([100 * 1024 ** 2, 130 * 1024 ** 2])  # before, after (bytes)

    class FakeProcess:
        def memory_info(self):
            class Info:
                rss = next(rss_values)
            return Info()

    monkeypatch.setattr(performance.psutil, "Process", FakeProcess)
    result = measure_performance(3, world, seed=1, steps=2)
    assert result["memory_mb"] == pytest.approx(130)
    assert result["memory_delta_mb"] == pytest.approx(30)


def test_real_time_factor_matches_mean_step_time(world):
    dt = 0.5
    steps = 5
    result = measure_performance(3, world, seed=1, steps=steps, dt=dt)
    wall_time = steps * result["mean_step_ms"] / 1000
    assert result["real_time_factor"] == pytest.approx(steps * dt / wall_time)


def test_robots_all_in_range_send_n_times_n_minus_1_messages_per_step(world):
    # comm_range covers the whole 10x10 world: each of the 3 robots receives 2 messages per step.
    result = measure_performance(3, world, seed=1, steps=4, comm_range=100.0)
    assert result["messages_per_step"] == 3 * 2


@pytest.mark.parametrize("steps", [0, -1, 2.5, None, True])
def test_invalid_steps_raises_value_error(world, steps):
    with pytest.raises(ValueError):
        measure_performance(3, world, seed=1, steps=steps)


@pytest.mark.parametrize("num_robots, side", [(10, 16), (100, 50), (1000, 158)])
def test_world_for_density_keeps_the_number_of_cells_per_robot(num_robots, side):
    world = world_for_density(num_robots, cells_per_robot=25)
    assert (world.width, world.height, world.cell_size) == (side, side, 1)
    assert world.total_cells() / num_robots == pytest.approx(25, rel=0.03)


@pytest.mark.parametrize("num_robots", [0, -1, 2.5, None, True])
def test_world_for_density_rejects_an_invalid_number_of_robots(num_robots):
    with pytest.raises(ValueError):
        world_for_density(num_robots, cells_per_robot=25)


@pytest.mark.parametrize("cells_per_robot", [0, -1, None, True, "25", float("nan"), float("inf")])
def test_world_for_density_rejects_an_invalid_density(cells_per_robot):
    with pytest.raises(ValueError):
        world_for_density(10, cells_per_robot)


def test_world_for_density_is_never_empty():
    assert world_for_density(1, cells_per_robot=0.1).total_cells() == 1


def test_long_run_is_split_into_blocks_of_steps(world):
    blocks = measure_long_run(3, world, seed=1, steps=6, block=2)
    assert [(b["first_step"], b["last_step"]) for b in blocks] == [(1, 2), (3, 4), (5, 6)]
    assert all(b["mean_step_ms"] > 0 for b in blocks)


def test_long_run_reports_the_cells_known_at_the_end_of_each_block(world):
    blocks = measure_long_run(5, world, seed=1, steps=20, block=10)
    simulation = Simulation(world, create_random_robots(5, world, 1.0, 1), Comms(3.0), Metrics(), dt=1.0)
    for block in blocks:
        for _ in range(10):
            simulation.step()
        assert block["mean_cells_known"] == sum(len(r.mapped_cells) for r in simulation.robots) / 5


@pytest.mark.parametrize("steps, block", [(0, 1), (10, 0), (10, 3), (10, -5), (2.0, 1), (10, True), (True, 1)])
def test_long_run_rejects_steps_that_do_not_fill_the_blocks(world, steps, block):
    with pytest.raises(ValueError):
        measure_long_run(3, world, seed=1, steps=steps, block=block)
