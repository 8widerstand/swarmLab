import pytest

from swarmlab.cell import Cell
from swarmlab.vector2d import Vector2D
from swarmlab.world import World


def test_total_cells_with_cell_size_1():
    world = World(width=10, height=5, cell_size=1)
    assert world.total_cells() == 50


def test_total_cells_with_cell_size_2():
    world = World(width=10, height=10, cell_size=2)
    assert world.total_cells() == 25


def test_cell_at_row_comes_from_y_and_col_from_x():
    world = World(width=10, height=5, cell_size=1)
    assert world.cell_at(Vector2D(2.5, 3.7)) == Cell(row=3, col=2)


def test_cell_at_with_cell_size_2():
    world = World(width=10, height=10, cell_size=2)
    assert world.cell_at(Vector2D(5, 1)) == Cell(row=0, col=2)


@pytest.mark.parametrize("x, y", [(-1, 2), (10, 2), (2, -1), (2, 5)])
def test_cell_at_outside_world_raises_value_error(x, y):
    world = World(width=10, height=5, cell_size=1)
    with pytest.raises(ValueError):
        world.cell_at(Vector2D(x, y))


@pytest.mark.parametrize("width, height, cell_size", [(10, 10, 0), (10, 10, -1), (10, 5, 3), (9, 10, 2),
                                                       (0, 0, 1), (-10, 5, 1), (10, 0, 1)])
def test_invalid_world_size_raises_value_error(width, height, cell_size):
    with pytest.raises(ValueError):
        World(width=width, height=height, cell_size=cell_size)


def test_float_cell_size_is_accepted():
    world = World(width=1, height=1, cell_size=0.1)
    assert world.total_cells() == 100


@pytest.mark.parametrize("x, y", [(0, 0), (9.9, 4.9), (5, 2.5)])
def test_contains_position_inside_world(x, y):
    world = World(width=10, height=5, cell_size=1)
    assert world.contains(Vector2D(x, y))


@pytest.mark.parametrize("x, y", [(-0.1, 2), (10, 2), (2, -0.1), (2, 5)])
def test_does_not_contain_position_outside_world(x, y):
    world = World(width=10, height=5, cell_size=1)
    assert not world.contains(Vector2D(x, y))


@pytest.mark.parametrize("x, expected_col", [(0.3, 3), (0.6, 6), (0.7, 7), (0.9, 9), (0.25, 2)])
def test_cell_at_on_float_grid_uses_correct_cell(x, expected_col):
    world = World(width=1, height=1, cell_size=0.1)
    assert world.cell_at(Vector2D(x, 0)) == Cell(row=0, col=expected_col)
