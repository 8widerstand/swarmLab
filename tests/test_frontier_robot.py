import pytest

from swarmlab.cell import Cell
from swarmlab.comms import Comms
from swarmlab.frontier_robot import FrontierRobot
from swarmlab.message import Message
from swarmlab.metrics import Metrics
from swarmlab.simulation import Simulation
from swarmlab.vector2d import Vector2D
from swarmlab.world import World


@pytest.fixture
def world():
    return World(2, 2, 1)


def robot_at(x, y, world, speed=1.0):
    robot = FrontierRobot(0, Vector2D(x, y), speed=speed, world=world)
    robot.map_cell(world)
    return robot


def test_robot_targets_the_nearest_unknown_cell(world):
    assert robot_at(0.5, 0.5, world).choose_target() == Vector2D(1.5, 0.5)


def test_robot_that_knows_every_cell_has_no_target(world):
    robot = robot_at(0.5, 0.5, world)
    robot.mapped_cells.update({Cell(0, 1), Cell(1, 0), Cell(1, 1)})
    assert robot.choose_target() is None


def test_robot_moves_towards_a_far_target():
    world = World(4, 4, 1)
    robot = robot_at(0.5, 0.5, world)
    robot.target = Vector2D(3.5, 0.5)
    robot.move(dt=1)
    assert robot.position == Vector2D(1.5, 0.5)
    assert robot.velocity == Vector2D(1, 0)


def test_robot_lands_on_a_close_target_without_overshooting(world):
    robot = robot_at(0.8, 0.5, world)
    robot.target = Vector2D(1.5, 0.5)
    robot.move(dt=0.7)
    assert robot.position.x == pytest.approx(1.5)
    assert robot.position.y == pytest.approx(0.5)


def test_robot_spends_the_rest_of_its_step_on_the_next_target(world):
    robot = robot_at(0.8, 0.5, world)
    robot.target = Vector2D(1.5, 0.5)
    robot.move(dt=1)
    assert Cell(0, 1) in robot.mapped_cells
    assert robot.target == Vector2D(1.5, 1.5)
    assert robot.position.x == pytest.approx(1.5)
    assert robot.position.y == pytest.approx(0.8)


@pytest.mark.parametrize("speed", [0, -1, True, "1"])
def test_invalid_speed_raises_value_error(world, speed):
    with pytest.raises(ValueError):
        FrontierRobot(0, Vector2D(0.5, 0.5), speed=speed, world=world)


def test_robot_that_knows_every_cell_stops(world):
    robot = robot_at(0.5, 0.5, world)
    robot.mapped_cells.update({Cell(0, 1), Cell(1, 0), Cell(1, 1)})
    robot.move(dt=1)
    assert robot.position == Vector2D(0.5, 0.5)
    assert robot.velocity == Vector2D(0, 0)


def test_target_learned_by_radio_is_replaced(world):
    robot = robot_at(0.5, 0.5, world)
    robot.target = Vector2D(1.5, 0.5)
    robot.receive_message(Message(1, frozenset({Cell(0, 1)})))
    robot.move(dt=0.1)
    assert robot.target == Vector2D(0.5, 1.5)


def test_robot_stays_in_the_world_and_maps_everything():
    world = World(10, 10, 1)
    robot = FrontierRobot(0, Vector2D(4.3, 7.1), speed=1.0, world=world)
    simulation = Simulation(world, [robot], Comms(0.0, enabled=False), Metrics(), dt=0.5)
    for _ in range(400):
        simulation.step()
        assert world.contains(robot.position)
    assert len(robot.mapped_cells) == world.total_cells()
