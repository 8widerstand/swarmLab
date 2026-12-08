from swarmlab.robot import Robot
from swarmlab.world import World
from swarmlab.cell import Cell


class Metrics:
    def __init__(self, target_coverage: float = 1.0):
        if not 0 < target_coverage <= 1:
            raise ValueError("target_coverage must be greater than 0 and at most 1")
        self.target_coverage = target_coverage
        self.coverage: float = 0.0
        self.mission_time: float | None = None
        self.knowledge: float = 0.0
        self.knowledge_time: float | None = None

    def update(self, robots: list[Robot], world: World, time: float):
        total_mapped_cells: set[Cell] = set()
        total_known: int = 0

        for robot in robots:
            total_known += len(robot.mapped_cells)
            for mapped_cell in robot.mapped_cells:
                total_mapped_cells.add(mapped_cell)

        self.coverage = len(total_mapped_cells) / world.total_cells()
        self.knowledge = total_known / (len(robots) * world.total_cells()) if robots else 0.0

        if self.coverage >= self.target_coverage:
            if self.mission_time is None:
                self.mission_time = time

        # knowledge shares the target_coverage threshold. Since knowledge <= coverage,
        # Simulation.run() (which stops at mission_time) usually ends before
        # knowledge_time is reached: call step() in your own loop to measure it.
        if self.knowledge >= self.target_coverage:
            if self.knowledge_time is None:
                self.knowledge_time = time
