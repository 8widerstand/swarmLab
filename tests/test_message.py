from dataclasses import FrozenInstanceError

import pytest

from swarmlab.cell import Cell
from swarmlab.message import Message
from swarmlab.sim_robot import SimRobot
from swarmlab.vector2d import Vector2D
from swarmlab.world import World


@pytest.fixture
def world():
    return World(width=10, height=10, cell_size=1)


def test_create_message_contains_sender_id_and_cells(world):
    robot = SimRobot(robot_id=7, position=Vector2D(2.5, 3.5))
    robot.map_cell(world)
    message = robot.create_message()
    assert message.sender_id == 7
    assert message.cells == frozenset({Cell(row=3, col=2)})


def test_message_does_not_change_after_robot_maps_new_cell(world):
    robot = SimRobot(robot_id=1, position=Vector2D(0.5, 0.5), velocity=Vector2D(1, 0))
    robot.map_cell(world)
    message = robot.create_message()
    robot.move(1)
    robot.map_cell(world)
    assert message.cells == frozenset({Cell(row=0, col=0)})


def test_message_cannot_be_modified():
    message = Message(sender_id=1, cells=frozenset())
    with pytest.raises(FrozenInstanceError):
        message.sender_id = 2


def test_receive_message_adds_cells_to_own_cells(world):
    sender = SimRobot(robot_id=1, position=Vector2D(2.5, 3.5))
    receiver = SimRobot(robot_id=2, position=Vector2D(0.5, 0.5))
    sender.map_cell(world)
    receiver.map_cell(world)
    receiver.receive_message(sender.create_message())
    assert receiver.mapped_cells == {Cell(row=3, col=2), Cell(row=0, col=0)}


def test_receiving_same_message_twice_creates_no_duplicate(world):
    sender = SimRobot(robot_id=1, position=Vector2D(2.5, 3.5))
    receiver = SimRobot(robot_id=2, position=Vector2D(0.5, 0.5))
    sender.map_cell(world)
    message = sender.create_message()
    receiver.receive_message(message)
    receiver.receive_message(message)
    assert receiver.mapped_cells == {Cell(row=3, col=2)}
