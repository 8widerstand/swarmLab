import pytest

from swarmlab.performance import measure_performance
from swarmlab.world import World

KEYS = {"num_robots", "steps", "mean_step_ms", "real_time_factor",
        "cpu_percent", "memory_mb", "messages_per_step"}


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
    # process_time() has a coarse resolution on Windows (~15 ms), so a tiny run can show 0 %.
    assert result["cpu_percent"] >= 0
    assert result["messages_per_step"] >= 0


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
