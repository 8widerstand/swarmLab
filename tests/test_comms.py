import pytest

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


def lost_after_each_delivery(loss_rate, seed=0, deliveries=500):
    a, b = make_robots(0.5, 2.5)
    comms = Comms(comm_range=3, loss_rate=loss_rate, seed=seed)
    history = []
    for _ in range(deliveries):
        comms.deliver([a, b])
        history.append(comms.messages_lost)
    assert comms.messages_sent == 2 * deliveries
    return history


def test_no_message_is_lost_by_default():
    a, b = make_robots(0.5, 2.5)
    comms = Comms(comm_range=3)
    comms.deliver([a, b])
    assert comms.messages_lost == 0


def test_loss_rate_zero_loses_no_message():
    assert lost_after_each_delivery(loss_rate=0)[-1] == 0


def test_loss_rate_one_loses_every_message():
    a, b = make_robots(0.5, 2.5)
    comms = Comms(comm_range=3, loss_rate=1)
    comms.deliver([a, b])
    assert comms.messages_sent == comms.messages_lost == 2
    assert a.mapped_cells == {Cell(0, 0)}
    assert b.mapped_cells == {Cell(0, 2)}


@pytest.mark.parametrize("loss_rate", [0.1, 0.3, 0.9])
def test_share_of_lost_messages_is_close_to_the_loss_rate(loss_rate):
    assert lost_after_each_delivery(loss_rate)[-1] / 1000 == pytest.approx(loss_rate, abs=0.05)


def test_receiver_learns_only_from_messages_that_arrive():
    outcomes = set()
    for seed in range(20):
        a, b = make_robots(0.5, 2.5)
        comms = Comms(comm_range=3, loss_rate=0.5, seed=seed)
        comms.deliver([a, b])
        received = (len(a.mapped_cells) - 1) + (len(b.mapped_cells) - 1)
        assert received == comms.messages_sent - comms.messages_lost
        outcomes.add(received)
    assert outcomes == {0, 1, 2}


def test_robot_catches_up_with_the_next_message_that_arrives():
    a, b = make_robots(0.5, 2.5)
    comms = Comms(comm_range=3, loss_rate=0.9)
    for _ in range(200):
        comms.deliver([a, b])
    assert a.mapped_cells == b.mapped_cells == {Cell(0, 0), Cell(0, 2)}


def test_same_seed_loses_the_same_messages():
    assert lost_after_each_delivery(0.5, seed=3) == lost_after_each_delivery(0.5, seed=3)
    assert lost_after_each_delivery(0.5, seed=3) != lost_after_each_delivery(0.5, seed=4)


def test_robots_out_of_range_lose_no_message():
    a, b = make_robots(0.5, 9.5)
    comms = Comms(comm_range=3, loss_rate=1)
    comms.deliver([a, b])
    assert comms.messages_sent == comms.messages_lost == 0


@pytest.mark.parametrize("loss_rate", [-0.1, 1.5, True, False, float("nan")])
def test_invalid_loss_rate_raises_value_error(loss_rate):
    with pytest.raises(ValueError):
        Comms(comm_range=3, loss_rate=loss_rate)
