import math

from swarmlab.vector2d import Vector2D
from swarmlab.cell import Cell


class World:
    def __init__(self, width, height, cell_size):
        if cell_size <= 0:
            raise ValueError('cell_size must be positive')
        if width <= 0 or height <= 0:
            raise ValueError('width and height must be positive')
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
        col = _cell_index(position.x, self.cell_size, round(self.width / self.cell_size))
        row = _cell_index(position.y, self.cell_size, round(self.height / self.cell_size))

        return Cell(row, col)

    def total_cells(self) -> int:
        cols = round(self.width / self.cell_size)
        rows = round(self.height / self.cell_size)
        return cols * rows

    def contains(self, position: Vector2D) -> bool:
        return self.contains_x(position.x) and self.contains_y(position.y)

    def contains_x(self, x: float) -> bool:
        return 0 <= x < self.width

    def contains_y(self, y: float) -> bool:
        return 0 <= y < self.height


def _is_multiple(value, step):
    n = value / step
    return math.isclose(n, round(n))


def _cell_index(value, step, count):
    n = value / step
    index = round(n) if math.isclose(n, round(n)) else math.floor(n)
    return min(index, count - 1)
