import math
import random
from dataclasses import dataclass

CELLS_PER_BATTERY_LEVEL = 40


@dataclass(frozen=True)
class Design:
    num_robots: int
    comm_range: int
    speed: int = 1
    battery: int = 1

    def __post_init__(self):
        if not isinstance(self.comm_range, int) or isinstance(self.comm_range, bool) or not 0 <= self.comm_range <= 8:
            raise ValueError("The communication range must be an integer between 0 and 8")
        if not isinstance(self.num_robots, int) or isinstance(self.num_robots, bool) or not 2 <= self.num_robots <= 20:
            raise ValueError("The number of robots must be an integer between 2 and 20")
        if not isinstance(self.speed, int) or isinstance(self.speed, bool) or not 1 <= self.speed <= 3:
            raise ValueError("The speed must be an integer between 1 and 3")
        if not isinstance(self.battery, int) or isinstance(self.battery, bool) or not 1 <= self.battery <= 3:
            raise ValueError("The battery level must be an integer between 1 and 3")


def cost(design: Design) -> float:
    return design.num_robots * (1 + 0.2 * design.comm_range + 0.5 * (design.speed ** 2 - 1)
                                + 0.3 * (design.battery - 1))


def battery_capacity(design: Design) -> float:
    return CELLS_PER_BATTERY_LEVEL * design.battery


def is_feasible(design: Design, budget: float) -> bool:
    return cost(design) <= budget + 1e-9


def random_design(rng: random.Random) -> Design:
    return Design(rng.randint(2, 20), rng.randint(0, 8), rng.randint(1, 3), rng.randint(1, 3))


def crossover(design1: Design, design2: Design, rng: random.Random) -> Design:
    num_robots = design1.num_robots if rng.random() < 0.5 else design2.num_robots
    comm_range = design1.comm_range if rng.random() < 0.5 else design2.comm_range
    speed = design1.speed if rng.random() < 0.5 else design2.speed
    battery = design1.battery if rng.random() < 0.5 else design2.battery
    return Design(num_robots, comm_range, speed, battery)


def mutate(design: Design, rng: random.Random, rate: float = 0.3) -> Design:
    num_robots = design.num_robots
    comm_range = design.comm_range
    speed = design.speed
    battery = design.battery
    if rng.random() < rate:
        num_robots = min(20, max(2, num_robots + rng.choice([-1, 1])))
    if rng.random() < rate:
        comm_range = min(8, max(0, comm_range + rng.choice([-1, 1])))
    if rng.random() < rate:
        speed = min(3, max(1, speed + rng.choice([-1, 1])))
    if rng.random() < rate:
        battery = min(3, max(1, battery + rng.choice([-1, 1])))

    return Design(num_robots, comm_range, speed, battery)


def tournament(population, fitnesses, rng, k=3):
    if not 1 <= k <= len(population):
        raise ValueError(f"k must be between 1 and the population size {len(population)}, got {k}")
    indices = rng.sample(range(len(population)), k)
    best = min(indices, key=lambda i: fitnesses[i])
    return population[best]


def score(design, fitness, budget):
    if not is_feasible(design, budget):
        return math.inf
    return fitness(design)


def evolve(fitness, budget, pop_size, generations, seed, mutation_rate=0.3):
    if pop_size < 3:
        raise ValueError(f"pop_size must be at least 3 for tournaments of 3, got {pop_size}")
    if isinstance(mutation_rate, bool) or not 0 <= mutation_rate <= 1:
        raise ValueError(f"mutation_rate must be between 0 and 1, got {mutation_rate!r}")
    rng = random.Random(seed)
    scores = {}

    def scored(design):
        if design not in scores:
            scores[design] = score(design, fitness, budget)
        return scores[design]

    if not is_feasible(Design(2, 0, 1, 1), budget):
        raise ValueError(f"No design fits within the budget {budget}")
    population = [random_design(rng) for _ in range(pop_size)]
    while not any(is_feasible(design, budget) for design in population):
        population = [random_design(rng) for _ in range(pop_size)]
    history = []

    for _ in range(generations):
        fitnesses = [scored(d) for d in population]
        best = min(range(pop_size), key=lambda i: fitnesses[i])
        history.append(fitnesses[best])

        children = [population[best]]
        while len(children) < pop_size:
            parent1 = tournament(population, fitnesses, rng)
            parent2 = tournament(population, fitnesses, rng)
            children.append(mutate(crossover(parent1, parent2, rng), rng, mutation_rate))
        population = children

    fitnesses = [scored(d) for d in population]
    best = min(range(pop_size), key=lambda i: fitnesses[i])
    if fitnesses[best] == math.inf:
        raise ValueError(f"No design within the budget {budget} was found")
    return population[best], fitnesses[best], history