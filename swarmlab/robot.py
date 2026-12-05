from abc import ABC, abstractmethod
from swarmlab.cell import Cell
from swarmlab.vector2d import Vector2D
from swarmlab.world import World


class Robot(ABC):
    def __init__(self, robot_id: int, position: Vector2D, velocity: Vector2D | None = None):
        self.robot_id = robot_id
        self.position = position
        self.mapped_cells: set[Cell] = set()
        if velocity is None:
            self.velocity = Vector2D(0, 0)
        else:
            self.velocity = velocity

    @abstractmethod
    def move(self, dt: float):
        pass

    def map_cell(self, world: World):
        cell = world.cell_at(self.position)
        self.mapped_cells.add(cell)
