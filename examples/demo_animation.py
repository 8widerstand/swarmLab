import matplotlib.pyplot as plt

from swarmlab.comms import Comms
from swarmlab.metrics import Metrics
from swarmlab.scenario import create_random_robots
from swarmlab.simulation import Simulation
from swarmlab.visualization import SimulationView
from swarmlab.world import World


def main():
    world = World(width=20, height=20, cell_size=1)
    robots = create_random_robots(20, world, speed=2, seed=0)
    simulation = Simulation(world, robots, Comms(comm_range=3), Metrics(), dt=0.1)
    view = SimulationView(simulation)
    animation = view.animate(200)
    plt.show()


if __name__ == "__main__":
    main()
