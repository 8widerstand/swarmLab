import math
import random

from swarmlab.sim_robot import SimRobot
from swarmlab.vector2d import Vector2D
from swarmlab.world import World
from swarmlab.frontier_robot import FrontierRobot


def create_random_robots(number: int, world: World, speed: float, seed: int) -> list[SimRobot]:
    robots = []
    _validate_parameters(number, speed, seed)

    random_number = random.Random(seed)
    for robot_id in range(number):
        position = _create_random_position(random_number, world)
        angle = random_number.uniform(0, 2 * math.pi)
        velocity = Vector2D(speed * math.cos(angle), speed * math.sin(angle))
        robot = SimRobot(robot_id, position, velocity)
        robots.append(robot)
    return robots


def _create_random_position(random_number: random.Random, world: World) -> Vector2D:
    x_position = random_number.random() * world.width
    y_position = random_number.random() * world.height
    return Vector2D(x_position, y_position)


def create_frontier_robots(number: int, world: World, speed: float, seed: int) -> list[FrontierRobot]:
    _validate_parameters(number, speed, seed)
    random_number = random.Random(seed)
    robots = []
    for robot_id in range(number):
        position = _create_random_position(random_number, world)
        random_number.uniform(0, 2 * math.pi)
        robot = FrontierRobot(robot_id, position, speed, world)
        robots.append(robot)
    return robots


def _validate_parameters(number: int, speed: float, seed: int):
    if not isinstance(number, int) or number <= 0:
        raise ValueError(f"Number of robots is {number} but should be an integer greater than 0")
    if not speed >= 0:
        raise ValueError(f"Speed is {speed} but must not be negative")
    if seed is None:
        raise ValueError("A seed is required so that the scenario is reproducible")
