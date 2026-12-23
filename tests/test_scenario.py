import math

import pytest

from swarmlab.comms import Comms
from swarmlab.metrics import Metrics
from swarmlab.frontier_robot import FrontierRobot
from swarmlab.scenario import create_frontier_robots, create_random_robots
from swarmlab.sim_robot import SimRobot
from swarmlab.simulation import Simulation
from swarmlab.world import World


@pytest.fixture
def world():
    return World(width=10, height=10, cell_size=1)


def test_creates_requested_number_of_sim_robots_with_ids(world):
    robots = create_random_robots(10, world, speed=1, seed=0)
    assert len(robots) == 10
    assert all(isinstance(robot, SimRobot) for robot in robots)
    assert [robot.robot_id for robot in robots] == list(range(10))


def test_all_robots_start_inside_world(world):
    robots = create_random_robots(1000, world, speed=1, seed=0)
    assert all(world.contains(robot.position) for robot in robots)


def test_every_velocity_has_requested_speed(world):
    robots = create_random_robots(100, world, speed=1.5, seed=0)
    for robot in robots:
        assert math.hypot(robot.velocity.x, robot.velocity.y) == pytest.approx(1.5)


def test_same_seed_gives_same_robots(world):
    first = create_random_robots(20, world, speed=1, seed=42)
    second = create_random_robots(20, world, speed=1, seed=42)
    assert [r.position for r in first] == [r.position for r in second]
    assert [r.velocity for r in first] == [r.velocity for r in second]


def test_different_seeds_give_different_positions(world):
    first = create_random_robots(20, world, speed=1, seed=1)
    second = create_random_robots(20, world, speed=1, seed=2)
    assert [r.position for r in first] != [r.position for r in second]


def test_zero_speed_robots_do_not_move(world):
    robots = create_random_robots(5, world, speed=0, seed=0)
    start = [robot.position for robot in robots]
    for robot in robots:
        robot.move(1)
    assert [robot.position for robot in robots] == start


@pytest.mark.parametrize("number, speed", [(0, 1), (-3, 1), (5, -0.5), (5, float("nan")), (10.0, 1)])
def test_invalid_parameters_raise_value_error(world, number, speed):
    with pytest.raises(ValueError):
        create_random_robots(number, world, speed=speed, seed=0)


def test_simulation_runs_with_random_robots(world):
    robots = create_random_robots(100, world, speed=1, seed=0)
    sim = Simulation(world, robots, Comms(comm_range=3), Metrics(), dt=1.0)
    start_coverage = sim.metrics.coverage
    sim.run(50)
    assert sim.time == 50 or sim.metrics.mission_time is not None
    assert sim.metrics.coverage > start_coverage


def test_missing_seed_raises_value_error(world):
    with pytest.raises(ValueError):
        create_random_robots(5, world, speed=1, seed=None)


def test_frontier_robots_start_where_random_robots_start():
    world = World(20, 20, 1)
    random_robots = create_random_robots(10, world, speed=1.0, seed=3)
    frontier_robots = create_frontier_robots(10, world, speed=1.0, seed=3)
    assert [r.position for r in frontier_robots] == [r.position for r in random_robots]


def test_frontier_robots_are_frontier_robots():
    robots = create_frontier_robots(3, World(20, 20, 1), speed=1.0, seed=0)
    assert all(isinstance(r, FrontierRobot) for r in robots)


def test_random_robots_get_the_requested_battery(world):
    assert all(robot.battery == 40 for robot in create_random_robots(3, world, speed=1, seed=0, battery=40))
    assert all(robot.battery is None for robot in create_random_robots(3, world, speed=1, seed=0))
