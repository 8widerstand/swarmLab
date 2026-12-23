from swarmlab.world import World
from swarmlab.robot import Robot
from swarmlab.comms import Comms
from swarmlab.vector2d import Vector2D
from swarmlab.metrics import Metrics


EMPTY_BATTERY = 1e-9


class Simulation:
    def __init__(self, world: World, robots: list[Robot], comms: Comms, metrics: Metrics, dt: float = 1.0):
        self.robots = robots
        self.world = world
        self.comms = comms
        self.metrics = metrics
        if dt <= 0:
            raise ValueError("dt must be positive")
        if len(self.robots) == 0:
            raise ValueError("The list of robots must not be empty")
        for robot in self.robots:
            if not world.contains(robot.position):
                raise ValueError(f"Robot {robot.robot_id} starts outside the world")
            if abs(robot.velocity.x) * dt >= world.width / 2 or abs(robot.velocity.y) * dt >= world.height / 2:
                raise ValueError(f"Robot {robot.robot_id} moves too far in one step: reduce its speed or dt")
        self.dt = dt
        self.time = 0.0

        for robot in self.robots:
            robot.map_cell(self.world)

        self.metrics.update(self.robots, self.world, self.time)

    def step(self):
        for robot in self.robots:
            if battery_is_empty(robot):
                continue
            old_position = robot.position
            robot.move(_longest_move(robot, self.dt))
            _bounce_robot(robot, self.world, old_position)
            if robot.battery is not None:
                robot.battery = max(0.0, robot.battery - old_position.distance_to(robot.position))
            robot.map_cell(self.world)
        self.comms.deliver(self.robots)
        self.time += self.dt
        self.metrics.update(self.robots, self.world, self.time)

    def run(self, max_steps: int):
        if not isinstance(max_steps, int) or isinstance(max_steps, bool) or max_steps < 0:
            raise ValueError("max_steps must be a non-negative integer")
        for _ in range(max_steps):
            if self.metrics.mission_time is not None:
                break
            self.step()


def battery_is_empty(robot: Robot) -> bool:
    return robot.battery is not None and robot.battery <= EMPTY_BATTERY


def _longest_move(robot: Robot, dt: float) -> float:
    speed = robot.velocity.length()
    if robot.battery is None or speed * dt <= robot.battery:
        return dt
    return robot.battery / speed


def _bounce_robot(robot: Robot, world: World, old_position: Vector2D):
    if not world.contains(robot.position):
        if not world.contains_x(robot.position.x):
            robot.velocity = Vector2D(-robot.velocity.x, robot.velocity.y)
        if not world.contains_y(robot.position.y):
            robot.velocity = Vector2D(robot.velocity.x, -robot.velocity.y)
        robot.position = old_position
