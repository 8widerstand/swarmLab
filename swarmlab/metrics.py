from swarmlab.robot import Robot
from swarmlab.world import World
from swarmlab.cell import Cell


class Metrics:
    def __init__(self, target_coverage: float = 1.0):
        if target_coverage <= 0 or target_coverage > 1:
            raise ValueError("target_coverage must be between 0 and 1")
        self.target_coverage = target_coverage
        self.coverage: float = 0.0
        self.mission_time: float | None = None

    def update(self, robots: list[Robot], world: World, time: float):
        total_mapped_cells: set[Cell] = set()
        for robot in robots:
            for mapped_cell in robot.mapped_cells:
                total_mapped_cells.add(mapped_cell)
        self.coverage = len(total_mapped_cells) / world.total_cells()
        if self.coverage >= self.target_coverage:
            if self.mission_time is None:
                self.mission_time = time
