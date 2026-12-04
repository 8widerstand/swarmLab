from dataclasses import FrozenInstanceError

import pytest

from swarmlab.cell import Cell


def test_cells_with_same_row_and_col_are_equal():
    assert Cell(3, 2) == Cell(3, 2)


def test_cells_with_different_row_or_col_are_not_equal():
    assert Cell(3, 2) != Cell(2, 3)


def test_equal_cells_count_once_in_a_set():
    cells = {Cell(3, 2), Cell(3, 2), Cell(0, 1)}
    assert len(cells) == 2


def test_cell_is_not_equal_to_other_type():
    assert Cell(1, 2) != 5


def test_cell_cannot_be_modified():
    cell = Cell(1, 2)
    with pytest.raises(FrozenInstanceError):
        cell.row = 5
