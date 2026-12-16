from numbers import Real

from swarmlab.cell import Cell
from swarmlab.robot import Robot
from swarmlab.vector2d import Vector2D


class FrontierRobot(Robot):
    def __init__(self, robot_id, position, speed, world):
        if not isinstance(speed, Real) or isinstance(speed, bool) or not speed > 0:
            raise ValueError(f"Speed is {speed} but must be a positive number")
        super().__init__(robot_id, position)
        self.speed = speed
        self.world = world
        self.target = None

    def choose_target(self):
        rows = round(self.world.height / self.world.cell_size)
        cols = round(self.world.width / self.world.cell_size)
        centres = []
        for row in range(rows):
            for col in range(cols):
                if Cell(row, col) not in self.mapped_cells:
                    x = (col + 0.5) * self.world.cell_size
                    y = (row + 0.5) * self.world.cell_size
                    centres.append(Vector2D(x, y))
        if not centres:
            return None
        return min(centres, key=lambda centre: centre.distance_to(self.position))

    def move(self, dt):
        remaining = self.speed * dt
        while remaining > 0:
            if self.target is None or self.world.cell_at(self.target) in self.mapped_cells:
                self.target = self.choose_target()
            if self.target is None:
                self.velocity = Vector2D(0, 0)
                return
            distance = self.position.distance_to(self.target)
            if distance > 0:
                self.velocity = (self.target - self.position).normalized() * self.speed
            if distance <= remaining:
                self.position = self.target
                self.map_cell(self.world)
                remaining -= distance
            else:
                self.position = self.position + self.velocity * (remaining / self.speed)
                remaining = 0
