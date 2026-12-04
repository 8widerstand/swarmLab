import math

from swarmlab.vector2d import Vector2D
from swarmlab.cell import Cell


class World:
    def __init__(self, width, height, cell_size):
        if cell_size <= 0:
            raise ValueError('cell_size must be positive')
        if not _is_multiple(width, cell_size) or not _is_multiple(height, cell_size):
            raise ValueError('width and height must be multiples of cell_size')
        self.width = width
        self.height = height
        self.cell_size = cell_size

    def cell_at(self, position: Vector2D) -> Cell:
        if position.x < 0 or position.x >= self.width:
            raise ValueError('Position outside the world')
        if position.y < 0 or position.y >= self.height:
            raise ValueError('Position outside the world')
        col = int(position.x // self.cell_size)
        row = int(position.y // self.cell_size)

        return Cell(row, col)

    def total_cells(self) -> int:
        cols = round(self.width / self.cell_size)
        rows = round(self.height / self.cell_size)
        return cols * rows


def _is_multiple(value, step):
    n = value / step
    return math.isclose(n, round(n))
