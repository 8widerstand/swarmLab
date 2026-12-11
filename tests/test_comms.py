from swarmlab.cell import Cell
from swarmlab.comms import Comms
from swarmlab.sim_robot import SimRobot
from swarmlab.vector2d import Vector2D
from swarmlab.world import World


def make_robots(*xs):
    """Create one robot per x position (y = 0.5) and let each map its own cell."""
    world = World(width=20, height=20, cell_size=1)
    robots = [SimRobot(robot_id=i, position=Vector2D(x, 0.5)) for i, x in enumerate(xs)]
    for robot in robots:
        robot.map_cell(world)
    return robots


def test_robots_in_range_exchange_cells():
    a, b = make_robots(0.5, 2.5)
    Comms(comm_range=3).deliver([a, b])
    assert a.mapped_cells == {Cell(0, 0), Cell(0, 2)}
    assert b.mapped_cells == {Cell(0, 0), Cell(0, 2)}


def test_robot_exactly_at_range_receives_message():
    a, b = make_robots(0.5, 3.5)
    Comms(comm_range=3).deliver([a, b])
    assert Cell(0, 0) in b.mapped_cells


def test_robots_out_of_range_exchange_nothing():
    a, b = make_robots(0.5, 5.5)
    Comms(comm_range=3).deliver([a, b])
    assert a.mapped_cells == {Cell(0, 0)}
    assert b.mapped_cells == {Cell(0, 5)}


def test_disabled_comms_exchange_nothing():
    a, b = make_robots(0.5, 1.5)
    Comms(comm_range=3, enabled=False).deliver([a, b])
    assert a.mapped_cells == {Cell(0, 0)}
    assert b.mapped_cells == {Cell(0, 1)}


def test_robots_not_next_to_each_other_in_list_still_communicate():
    a, far, c = make_robots(0.5, 15.5, 1.5)
    Comms(comm_range=3).deliver([a, far, c])
    assert Cell(0, 0) in c.mapped_cells
    assert Cell(0, 1) in a.mapped_cells


def test_information_moves_one_hop_per_deliver():
    a, b, c = make_robots(0.5, 2.5, 4.5)
    comms = Comms(comm_range=3)
    comms.deliver([a, b, c])
    assert Cell(0, 0) not in c.mapped_cells
    comms.deliver([a, b, c])
    assert Cell(0, 0) in c.mapped_cells


def test_result_does_not_depend_on_list_order():
    a1, b1, c1 = make_robots(0.5, 2.5, 4.5)
    a2, b2, c2 = make_robots(0.5, 2.5, 4.5)
    Comms(comm_range=3).deliver([a1, b1, c1])
    Comms(comm_range=3).deliver([c2, b2, a2])
    assert [a1.mapped_cells, b1.mapped_cells, c1.mapped_cells] == [a2.mapped_cells, b2.mapped_cells, c2.mapped_cells]


def test_robots_with_same_id_do_not_overwrite_each_other_messages():
    world = World(width=20, height=20, cell_size=1)
    a = SimRobot(robot_id=1, position=Vector2D(0.5, 0.5))
    b = SimRobot(robot_id=1, position=Vector2D(2.5, 0.5))
    a.map_cell(world)
    b.map_cell(world)
    Comms(comm_range=3).deliver([a, b])
    assert Cell(0, 0) in b.mapped_cells
    assert Cell(0, 2) in a.mapped_cells


def test_new_comms_have_sent_no_messages():
    assert Comms(comm_range=3).messages_sent == 0


def test_two_robots_in_range_count_two_messages():
    a, b = make_robots(0.5, 2.5)
    comms = Comms(comm_range=3)
    comms.deliver([a, b])
    assert comms.messages_sent == 2  # each robot receives the other's message


def test_robots_out_of_range_count_no_message():
    a, b = make_robots(0.5, 5.5)
    comms = Comms(comm_range=3)
    comms.deliver([a, b])
    assert comms.messages_sent == 0


def test_disabled_comms_count_no_message():
    a, b = make_robots(0.5, 1.5)
    comms = Comms(comm_range=3, enabled=False)
    comms.deliver([a, b])
    assert comms.messages_sent == 0


def test_message_count_adds_up_over_deliveries():
    a, b = make_robots(0.5, 2.5)
    comms = Comms(comm_range=3)
    comms.deliver([a, b])
    comms.deliver([a, b])
    assert comms.messages_sent == 4
