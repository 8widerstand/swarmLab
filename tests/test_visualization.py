import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib.animation import FuncAnimation

from swarmlab.cell import Cell
from swarmlab.comms import Comms
from swarmlab.metrics import Metrics
from swarmlab.sim_robot import SimRobot
from swarmlab.simulation import Simulation
from swarmlab.vector2d import Vector2D
from swarmlab.visualization import SimulationView, coverage_grid
from swarmlab.world import World

# animate() builds a FuncAnimation that is never shown in these headless tests.
pytestmark = pytest.mark.filterwarnings("ignore:Animation was deleted without rendering")


@pytest.fixture(autouse=True)
def close_figures():
    """Close every figure a test opened, so figures don't pile up across the run."""
    yield
    plt.close("all")


@pytest.fixture
def world():
    """A non-square world (10 wide, 5 high) so rows and cols can't be swapped by accident."""
    return World(width=10, height=5, cell_size=1)


@pytest.fixture
def view(world):
    robot = SimRobot(robot_id=1, position=Vector2D(0.5, 0.5))
    sim = Simulation(world, [robot], Comms(comm_range=3), Metrics())
    return SimulationView(sim)


def test_coverage_grid_is_empty_when_nothing_is_mapped(world):
    robot = SimRobot(robot_id=1, position=Vector2D(0.5, 0.5))
    grid = coverage_grid([robot], world)
    assert grid.shape == (5, 10)
    assert grid.sum() == 0


def test_coverage_grid_uses_row_then_col(world):
    robot = SimRobot(robot_id=1, position=Vector2D(0.5, 0.5))
    robot.mapped_cells.add(Cell(row=2, col=7))
    grid = coverage_grid([robot], world)
    assert grid[2, 7] == 1
    assert grid.sum() == 1


def test_view_image_shows_coverage_grid(view):
    expected = coverage_grid(view.simulation.robots, view.simulation.world)
    np.testing.assert_array_equal(view.image.get_array(), expected)


def test_view_points_are_at_robot_positions(view):
    np.testing.assert_allclose(view.points.get_offsets(), [[0.5, 0.5]])


def test_title_shows_time_and_coverage(view):
    assert view.ax.get_title() == "t = 0.0 | coverage = 2%"


def test_update_advances_simulation_and_redraws(world):
    robot = SimRobot(robot_id=1, position=Vector2D(0.5, 0.5), velocity=Vector2D(1, 0))
    sim = Simulation(world, [robot], Comms(comm_range=3), Metrics())
    view = SimulationView(sim)
    view.update(0)
    assert sim.time == 1
    np.testing.assert_allclose(view.points.get_offsets(), [[1.5, 0.5]])
    np.testing.assert_array_equal(view.image.get_array(), coverage_grid([robot], world))
    assert view.ax.get_title() == "t = 1.0 | coverage = 4%"


def test_animate_returns_func_animation(view):
    animation = view.animate(10)
    assert isinstance(animation, FuncAnimation)


def test_first_draw_shows_start_state_without_stepping(view):
    animation = view.animate(5)
    view.fig.canvas.draw()
    assert view.simulation.time == 0
    assert animation is not None


def test_frames_stop_after_max_steps(view):
    assert list(view._frames(3)) == [0, 1, 2]


def test_frames_stop_when_mission_is_done():
    tiny_world = World(width=1, height=1, cell_size=1)
    robot = SimRobot(robot_id=1, position=Vector2D(0.5, 0.5))
    sim = Simulation(tiny_world, [robot], Comms(comm_range=3), Metrics())
    view = SimulationView(sim)
    assert list(view._frames(10)) == []
