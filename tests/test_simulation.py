import pytest

from swarmlab.cell import Cell
from swarmlab.comms import Comms
from swarmlab.metrics import Metrics
from swarmlab.scenario import create_random_robots
from swarmlab.sim_robot import SimRobot
from swarmlab.simulation import Simulation
from swarmlab.vector2d import Vector2D
from swarmlab.world import World


@pytest.fixture
def world():
    return World(width=10, height=10, cell_size=1)


def make_simulation(world, robots, comm_range=3, enabled=True, dt=1.0, target_coverage=1.0):
    return Simulation(world, robots, Comms(comm_range=comm_range, enabled=enabled),
                      Metrics(target_coverage=target_coverage), dt=dt)


@pytest.mark.parametrize("dt", [0, -1])
def test_invalid_dt_raises_value_error(world, dt):
    robot = SimRobot(robot_id=1, position=Vector2D(0.5, 0.5))
    with pytest.raises(ValueError):
        make_simulation(world, [robot], dt=dt)


@pytest.mark.parametrize("velocity, dt", [(Vector2D(6, 0), 1), (Vector2D(0, 5), 1), (Vector2D(2, 0), 2.5)])
def test_step_of_half_world_or_more_raises_value_error(world, velocity, dt):
    robot = SimRobot(robot_id=1, position=Vector2D(5.5, 5.5), velocity=velocity)
    with pytest.raises(ValueError):
        make_simulation(world, [robot], dt=dt)


def test_robot_starting_outside_world_raises_value_error(world):
    robot = SimRobot(robot_id=3, position=Vector2D(10, 0.5))
    with pytest.raises(ValueError, match="Robot 3"):
        make_simulation(world, [robot])


@pytest.mark.parametrize("max_steps", [-1, 2.5, True])
def test_invalid_max_steps_raises_value_error(world, max_steps):
    robot = SimRobot(robot_id=1, position=Vector2D(0.5, 0.5))
    sim = make_simulation(world, [robot])
    with pytest.raises(ValueError):
        sim.run(max_steps)


def test_empty_robot_list_raises_value_error(world):
    with pytest.raises(ValueError):
        make_simulation(world, [])


def test_start_maps_initial_cells_and_updates_metrics(world):
    robot = SimRobot(robot_id=1, position=Vector2D(0.5, 0.5))
    sim = make_simulation(world, [robot])
    assert sim.time == 0
    assert robot.mapped_cells == {Cell(0, 0)}
    assert sim.metrics.coverage == pytest.approx(0.01)


def test_step_moves_maps_and_advances_time(world):
    robot = SimRobot(robot_id=1, position=Vector2D(0.5, 0.5), velocity=Vector2D(1, 0))
    sim = make_simulation(world, [robot])
    sim.step()
    assert robot.position == Vector2D(1.5, 0.5)
    assert Cell(0, 1) in robot.mapped_cells
    assert sim.time == 1


def test_step_updates_coverage(world):
    robot = SimRobot(robot_id=1, position=Vector2D(0.5, 0.5), velocity=Vector2D(1, 0))
    sim = make_simulation(world, [robot])
    sim.step()
    assert sim.metrics.coverage == pytest.approx(0.02)


def test_robots_in_range_share_cells_after_step(world):
    a = SimRobot(robot_id=1, position=Vector2D(0.5, 0.5))
    b = SimRobot(robot_id=2, position=Vector2D(2.5, 0.5))
    sim = make_simulation(world, [a, b])
    sim.step()
    assert a.mapped_cells == {Cell(0, 0), Cell(0, 2)}
    assert b.mapped_cells == {Cell(0, 0), Cell(0, 2)}


def test_disabled_comms_share_nothing_after_step(world):
    a = SimRobot(robot_id=1, position=Vector2D(0.5, 0.5))
    b = SimRobot(robot_id=2, position=Vector2D(2.5, 0.5))
    sim = make_simulation(world, [a, b], enabled=False)
    sim.step()
    assert a.mapped_cells == {Cell(0, 0)}
    assert b.mapped_cells == {Cell(0, 2)}


@pytest.mark.parametrize("position, velocity, bounced_velocity", [
    (Vector2D(9.5, 0.5), Vector2D(1, 0), Vector2D(-1, 0)),
    (Vector2D(0.5, 0.5), Vector2D(-1, 0), Vector2D(1, 0)),
    (Vector2D(0.5, 9.5), Vector2D(0, 1), Vector2D(0, -1)),
    (Vector2D(0.5, 0.5), Vector2D(0, -1), Vector2D(0, 1)),
])
def test_robot_bounces_on_each_border(world, position, velocity, bounced_velocity):
    robot = SimRobot(robot_id=1, position=position, velocity=velocity)
    sim = make_simulation(world, [robot])
    sim.step()
    assert robot.position == position
    assert robot.velocity == bounced_velocity
    assert robot.mapped_cells == {world.cell_at(position)}


def test_robot_moves_back_after_bounce(world):
    robot = SimRobot(robot_id=1, position=Vector2D(9.5, 0.5), velocity=Vector2D(1, 0))
    sim = make_simulation(world, [robot])
    sim.step()
    sim.step()
    assert robot.position == Vector2D(8.5, 0.5)


def test_diagonal_bounce_flips_only_the_crossed_axis(world):
    robot = SimRobot(robot_id=1, position=Vector2D(9.5, 0.5), velocity=Vector2D(1, 1))
    sim = make_simulation(world, [robot])
    sim.step()
    assert robot.velocity == Vector2D(-1, 1)


def test_corner_bounce_flips_both_axes(world):
    robot = SimRobot(robot_id=1, position=Vector2D(9.5, 9.5), velocity=Vector2D(1, 1))
    sim = make_simulation(world, [robot])
    sim.step()
    assert robot.position == Vector2D(9.5, 9.5)
    assert robot.velocity == Vector2D(-1, -1)


def test_run_without_reaching_target_runs_all_steps(world):
    robot = SimRobot(robot_id=1, position=Vector2D(0.5, 0.5))
    sim = make_simulation(world, [robot], dt=0.5)
    sim.run(5)
    assert sim.time == pytest.approx(2.5)
    assert sim.metrics.mission_time is None


def test_run_stops_early_when_target_is_reached():
    small_world = World(width=3, height=1, cell_size=1)
    robot = SimRobot(robot_id=1, position=Vector2D(0.5, 0.5), velocity=Vector2D(1, 0))
    sim = make_simulation(small_world, [robot])
    sim.run(100)
    assert sim.metrics.mission_time == 2
    assert sim.time == sim.metrics.mission_time


def test_run_does_nothing_when_mission_is_already_done_at_start():
    tiny_world = World(width=1, height=1, cell_size=1)
    robot = SimRobot(robot_id=1, position=Vector2D(0.5, 0.5))
    sim = make_simulation(tiny_world, [robot])
    sim.run(5)
    assert sim.metrics.mission_time == 0
    assert sim.time == 0


def test_comms_increase_knowledge_but_not_coverage(world):
    def run(enabled):
        robots = create_random_robots(10, world, speed=1.0, seed=42)
        simulation = make_simulation(world, robots, comm_range=20, enabled=enabled)
        for _ in range(10):
            simulation.step()
        return simulation.metrics

    with_comms = run(enabled=True)
    without_comms = run(enabled=False)
    assert with_comms.coverage == pytest.approx(without_comms.coverage)
    assert with_comms.knowledge > without_comms.knowledge


@pytest.mark.parametrize("dt, steps", [(1.0, 5), (0.1, 50)])
def test_robot_stops_when_its_battery_is_empty(world, dt, steps):
    robot = SimRobot(robot_id=1, position=Vector2D(0.5, 0.5), velocity=Vector2D(1, 0), battery=2)
    simulation = make_simulation(world, [robot], dt=dt)
    for _ in range(steps):
        simulation.step()
    assert robot.position.x == pytest.approx(2.5)
    assert robot.battery == pytest.approx(0)


def test_faster_robot_empties_its_battery_sooner(world):
    slow = SimRobot(robot_id=1, position=Vector2D(0.5, 0.5), velocity=Vector2D(1, 0), battery=4)
    fast = SimRobot(robot_id=2, position=Vector2D(0.5, 5.5), velocity=Vector2D(2, 0), battery=4)
    simulation = make_simulation(world, [slow, fast])
    simulation.step()
    simulation.step()
    assert slow.battery == pytest.approx(2)
    assert fast.battery == pytest.approx(0)


def test_robot_without_battery_limit_keeps_moving(world):
    robot = SimRobot(robot_id=1, position=Vector2D(0.5, 0.5), velocity=Vector2D(1, 0))
    simulation = make_simulation(world, [robot])
    for _ in range(5):
        simulation.step()
    assert robot.position == Vector2D(5.5, 0.5)
    assert robot.battery is None


def test_robot_with_an_empty_battery_still_exchanges_maps(world):
    stopped = SimRobot(robot_id=1, position=Vector2D(0.5, 0.5), velocity=Vector2D(1, 0), battery=1)
    moving = SimRobot(robot_id=2, position=Vector2D(1.5, 2.5), velocity=Vector2D(1, 0))
    simulation = make_simulation(world, [stopped, moving], comm_range=3)
    simulation.step()
    simulation.step()
    assert stopped.position == Vector2D(1.5, 0.5)
    assert world.cell_at(Vector2D(3.5, 2.5)) in stopped.mapped_cells
    assert world.cell_at(Vector2D(0.5, 0.5)) in moving.mapped_cells


@pytest.mark.parametrize("speed, battery", [(1, 0.5), (1, 2.5), (3, 4)])
def test_robot_never_travels_further_than_its_battery(world, speed, battery):
    robot = SimRobot(robot_id=1, position=Vector2D(0.5, 0.5), velocity=Vector2D(speed, 0), battery=battery)
    simulation = make_simulation(world, [robot])
    for _ in range(5):
        simulation.step()
    assert robot.position.x == pytest.approx(0.5 + battery)
    assert robot.battery == pytest.approx(0)


def test_bounce_does_not_use_the_battery(world):
    robot = SimRobot(robot_id=1, position=Vector2D(9.5, 0.5), velocity=Vector2D(1, 0), battery=1)
    simulation = make_simulation(world, [robot])
    simulation.step()
    assert robot.position == Vector2D(9.5, 0.5)
    assert robot.battery == 1
    simulation.step()
    assert robot.position == Vector2D(8.5, 0.5)
    assert robot.battery == pytest.approx(0)
