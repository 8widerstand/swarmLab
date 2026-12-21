import pytest

from swarmlab.cell import Cell
from swarmlab.robot import Robot
from swarmlab.sim_robot import SimRobot
from swarmlab.vector2d import Vector2D
from swarmlab.world import World


def test_abstract_robot_cannot_be_instantiated():
    with pytest.raises(TypeError):
        Robot(robot_id=1, position=Vector2D(0, 0))


def test_new_robot_has_zero_velocity_and_no_mapped_cells():
    robot = SimRobot(robot_id=1, position=Vector2D(0, 0))
    assert robot.velocity == Vector2D(0, 0)
    assert robot.mapped_cells == set()


def test_move_updates_position_with_velocity_and_dt():
    robot = SimRobot(robot_id=1, position=Vector2D(0, 0), velocity=Vector2D(1, 2))
    robot.move(0.5)
    assert robot.position == Vector2D(0.5, 1)


def test_move_with_zero_velocity_keeps_position():
    robot = SimRobot(robot_id=1, position=Vector2D(3, 4))
    robot.move(1)
    assert robot.position == Vector2D(3, 4)


def test_map_cell_adds_current_cell():
    world = World(width=10, height=5, cell_size=1)
    robot = SimRobot(robot_id=1, position=Vector2D(2.5, 3.7))
    robot.map_cell(world)
    assert Cell(row=3, col=2) in robot.mapped_cells


def test_map_cell_twice_on_same_cell_counts_once():
    world = World(width=10, height=5, cell_size=1)
    robot = SimRobot(robot_id=1, position=Vector2D(2.5, 3.7))
    robot.map_cell(world)
    robot.map_cell(world)
    assert len(robot.mapped_cells) == 1


def test_robots_do_not_share_mapped_cells():
    world = World(width=10, height=5, cell_size=1)
    robot_a = SimRobot(robot_id=1, position=Vector2D(2.5, 3.7))
    robot_b = SimRobot(robot_id=2, position=Vector2D(0, 0))
    robot_a.map_cell(world)
    assert robot_b.mapped_cells == set()


def test_map_cell_after_move_maps_new_cell():
    world = World(width=10, height=5, cell_size=1)
    robot = SimRobot(robot_id=1, position=Vector2D(0.5, 0.5), velocity=Vector2D(1, 0))
    robot.move(1)
    robot.map_cell(world)
    assert Cell(row=0, col=1) in robot.mapped_cells


def test_battery_is_unlimited_by_default():
    assert SimRobot(robot_id=1, position=Vector2D(0, 0)).battery is None


@pytest.mark.parametrize("battery", [0, -1, True, "2", float("nan")])
def test_invalid_battery_raises_value_error(battery):
    with pytest.raises(ValueError):
        SimRobot(robot_id=1, position=Vector2D(0, 0), battery=battery)
