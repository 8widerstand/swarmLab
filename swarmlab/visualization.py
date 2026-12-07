import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import numpy as np

from swarmlab.robot import Robot
from swarmlab.simulation import Simulation
from swarmlab.world import World


def coverage_grid(robots: list[Robot], world: World) -> np.ndarray:
    cols = round(world.width / world.cell_size)
    rows = round(world.height / world.cell_size)
    grid = np.zeros((rows, cols))

    for robot in robots:
        for cell in robot.mapped_cells:
            grid[cell.row, cell.col] = 1
    return grid


class SimulationView:
    def __init__(self, simulation: Simulation):
        self.simulation = simulation
        self.fig, self.ax = plt.subplots()
        world = simulation.world
        robots = simulation.robots
        grid = coverage_grid(robots, world)
        self.image = self.ax.imshow(grid, origin="lower", extent=(0, world.width, 0, world.height), vmin=0, vmax=1)
        xs = [robot.position.x for robot in robots]
        ys = [robot.position.y for robot in robots]
        self.points = self.ax.scatter(xs, ys)
        self._update_title()

    def _update_title(self):
        self.ax.set_title(f"t = {self.simulation.time:.1f} | coverage = {self.simulation.metrics.coverage:.0%}")

    def update(self, frame: int):
        self.simulation.step()
        robots = self.simulation.robots
        world = self.simulation.world
        self.image.set_data(coverage_grid(robots, world))
        self.points.set_offsets([(robot.position.x, robot.position.y) for robot in robots])
        self._update_title()

    def _frames(self, max_steps: int):
        for step in range(max_steps):
            if self.simulation.metrics.mission_time is not None:
                return
            yield step

    def animate(self, max_steps: int, interval_ms: int = 100) -> FuncAnimation:
        return FuncAnimation(
            self.fig,
            self.update,
            frames=self._frames(max_steps),
            # Without init_func, the first draw would call update() and skip the t = 0 state.
            init_func=lambda: (self.image, self.points),
            interval=interval_ms,
            repeat=False,
            cache_frame_data=False,
        )
