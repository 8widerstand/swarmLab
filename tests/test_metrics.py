import pytest

from swarmlab.metrics import Metrics
from swarmlab.sim_robot import SimRobot
from swarmlab.vector2d import Vector2D
from swarmlab.world import World


@pytest.fixture
def world():
    """A 2x2 world: 4 cells."""
    return World(width=2, height=2, cell_size=1)


def make_robot(world, robot_id, *positions):
    """Create a robot that has mapped the cell at each given (x, y)."""
    robot = SimRobot(robot_id=robot_id, position=Vector2D(*positions[0]))
    for x, y in positions:
        robot.position = Vector2D(x, y)
        robot.map_cell(world)
    return robot


def test_new_metrics_start_empty():
    metrics = Metrics()
    assert metrics.coverage == 0.0
    assert metrics.mission_time is None


def test_coverage_is_zero_when_nothing_is_mapped(world):
    robot = SimRobot(robot_id=1, position=Vector2D(0.5, 0.5))
    metrics = Metrics()
    metrics.update([robot], world, time=1)
    assert metrics.coverage == 0.0


def test_coverage_is_mapped_cells_divided_by_total_cells(world):
    robot = make_robot(world, 1, (0.5, 0.5), (1.5, 0.5))
    metrics = Metrics()
    metrics.update([robot], world, time=1)
    assert metrics.coverage == pytest.approx(0.5)


def test_cell_known_by_several_robots_counts_once(world):
    a = make_robot(world, 1, (0.5, 0.5))
    b = make_robot(world, 2, (0.5, 0.5))
    metrics = Metrics()
    metrics.update([a, b], world, time=1)
    assert metrics.coverage == pytest.approx(0.25)


def test_mission_time_is_none_until_target_is_reached(world):
    robot = make_robot(world, 1, (0.5, 0.5), (1.5, 0.5), (0.5, 1.5))
    metrics = Metrics()
    metrics.update([robot], world, time=5)
    assert metrics.mission_time is None


def test_mission_time_is_recorded_when_target_is_reached(world):
    robot = make_robot(world, 1, (0.5, 0.5), (1.5, 0.5), (0.5, 1.5), (1.5, 1.5))
    metrics = Metrics()
    metrics.update([robot], world, time=7)
    assert metrics.coverage == pytest.approx(1.0)
    assert metrics.mission_time == 7


def test_mission_time_is_recorded_on_later_update_when_target_is_reached(world):
    robot = make_robot(world, 1, (0.5, 0.5), (1.5, 0.5))
    metrics = Metrics()
    metrics.update([robot], world, time=5)
    assert metrics.mission_time is None
    for x, y in [(0.5, 1.5), (1.5, 1.5)]:
        robot.position = Vector2D(x, y)
        robot.map_cell(world)
    metrics.update([robot], world, time=7)
    assert metrics.mission_time == 7


def test_mission_time_does_not_change_after_being_recorded(world):
    robot = make_robot(world, 1, (0.5, 0.5), (1.5, 0.5), (0.5, 1.5), (1.5, 1.5))
    metrics = Metrics()
    metrics.update([robot], world, time=7)
    metrics.update([robot], world, time=9)
    assert metrics.mission_time == 7


def test_lower_target_ends_mission_earlier(world):
    robot = make_robot(world, 1, (0.5, 0.5), (1.5, 0.5))
    metrics = Metrics(target_coverage=0.5)
    metrics.update([robot], world, time=3)
    assert metrics.mission_time == 3


def test_new_metrics_start_with_no_knowledge():
    metrics = Metrics()
    assert metrics.knowledge == 0.0
    assert metrics.knowledge_time is None


def test_update_with_no_robots_gives_zero_knowledge(world):
    metrics = Metrics()
    metrics.update([], world, time=0)
    assert metrics.coverage == 0.0
    assert metrics.knowledge == 0.0


def test_knowledge_is_average_share_of_map_known_per_robot():
    world = World(width=10, height=1, cell_size=1)  # 10 cells
    a = make_robot(world, 1, (0.5, 0.5), (1.5, 0.5))  # knows 2 cells
    b = make_robot(world, 2, (0.5, 0.5), (1.5, 0.5), (2.5, 0.5), (3.5, 0.5))  # knows 4 cells
    metrics = Metrics()
    metrics.update([a, b], world, time=1)
    assert metrics.knowledge == pytest.approx(0.3)  # (2 + 4) / 2 robots / 10 cells


def test_knowledge_equals_coverage_when_robots_know_the_same_cells(world):
    a = make_robot(world, 1, (0.5, 0.5), (1.5, 0.5))
    b = make_robot(world, 2, (0.5, 0.5), (1.5, 0.5))
    metrics = Metrics()
    metrics.update([a, b], world, time=1)
    assert metrics.knowledge == pytest.approx(metrics.coverage)


def test_knowledge_is_lower_than_coverage_when_robots_know_different_cells(world):
    a = make_robot(world, 1, (0.5, 0.5))
    b = make_robot(world, 2, (1.5, 0.5))
    metrics = Metrics()
    metrics.update([a, b], world, time=1)
    assert metrics.coverage == pytest.approx(0.5)
    assert metrics.knowledge == pytest.approx(0.25)


def test_knowledge_time_is_recorded_once_when_target_is_reached(world):
    a = make_robot(world, 1, (0.5, 0.5))
    b = make_robot(world, 2, (1.5, 0.5))
    metrics = Metrics(target_coverage=0.5)
    metrics.update([a, b], world, time=1)
    assert metrics.knowledge_time is None  # knowledge = 0.25
    a.receive_message(b.create_message())
    b.receive_message(a.create_message())
    metrics.update([a, b], world, time=2)
    assert metrics.knowledge_time == 2  # knowledge = 0.5
    metrics.update([a, b], world, time=3)
    assert metrics.knowledge_time == 2


@pytest.mark.parametrize("target", [0, -0.5, 1.5, float("nan")])
def test_invalid_target_coverage_raises_value_error(target):
    with pytest.raises(ValueError):
        Metrics(target_coverage=target)


def test_overlapping_maps_give_the_right_coverage_and_knowledge(world):
    a = make_robot(world, 1, (0.5, 0.5), (1.5, 0.5))
    b = make_robot(world, 2, (1.5, 0.5), (0.5, 1.5))
    metrics = Metrics()
    metrics.update([a, b], world, time=1)
    assert metrics.coverage == pytest.approx(0.75)
    assert metrics.knowledge == pytest.approx(0.5)


def test_update_does_not_change_the_maps_of_the_robots(world):
    a = make_robot(world, 1, (0.5, 0.5))
    b = make_robot(world, 2, (1.5, 1.5))
    metrics = Metrics()
    metrics.update([a, b], world, time=1)
    metrics.update([a, b], world, time=2)
    assert a.mapped_cells == {world.cell_at(Vector2D(0.5, 0.5))}
    assert b.mapped_cells == {world.cell_at(Vector2D(1.5, 1.5))}
