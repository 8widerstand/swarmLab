from swarmlab.world import World
from swarmlab.robot import Robot
from swarmlab.comms import Comms
from swarmlab.vector2d import Vector2D
from swarmlab.metrics import Metrics


class Simulation:
    def __init__(self, robots: list[Robot], world: World, comms: Comms, metrics: Metrics, dt: float = 1.0):
        self.robots = robots
        self.world = world
        self.comms = comms
        self.metrics = metrics
        if dt <= 0:
            raise ValueError("dt must be positive")
        if len(self.robots) == 0:
            raise ValueError("The list of robots must not be empty")
        self.dt = dt
        self.time = 0.0

        for robot in self.robots:
            robot.map_cell(self.world)

        self.metrics.update(self.robots, self.world, self.time)

    def step(self):
        for robot in self.robots:
            old_position = robot.position
            robot.move(self.dt)
            _bounce_robot(robot, self.world, old_position)
            robot.map_cell(self.world)
        self.comms.deliver(self.robots)
        self.time += self.dt
        self.metrics.update(self.robots, self.world, self.time)

    def run(self, max_steps: int):
        for _ in range(max_steps):
            if self.metrics.mission_time is not None:
                break
            self.step()


def _bounce_robot(robot: Robot, world: World, old_position: Vector2D):
    if not world.contains(robot.position):
        if not 0 <= robot.position.x < world.width:
            robot.velocity = Vector2D(-robot.velocity.x, robot.velocity.y)
        if not 0 <= robot.position.y < world.height:
            robot.velocity = Vector2D(robot.velocity.x, -robot.velocity.y)
        robot.position = old_position
