from functools import cache
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

from swarmlab.codesign import Design, cost, evolve, is_feasible
from swarmlab.comms import Comms
from swarmlab.experiment import run_trial, save_csv
from swarmlab.metrics import Metrics
from swarmlab.scenario import create_random_robots
from swarmlab.simulation import Simulation
from swarmlab.visualization import coverage_grid
from swarmlab.world import World

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
BUDGET = 20
SEEDS = [0, 1, 2]
DT = 0.5
MAX_STEPS = 400
NOT_REACHED = MAX_STEPS * DT
POP_SIZE = 12
GENERATIONS = 10
MUTATION_RATE = 0.6
GA_SEEDS = range(10)
WORLD = World(width=20, height=20, cell_size=1)
SNAPSHOT_TIME = 60
SNAPSHOT_SEED = 0


@cache
def mean_time(num_robots: int, comm_range: int) -> float:
    times = []
    for seed in SEEDS:
        trial = run_trial(num_robots, comm_range > 0, seed, WORLD, speed=1.0, comm_range=float(comm_range),
                          dt=DT, max_steps=MAX_STEPS, target=0.8)
        times.append(trial["knowledge_time"] if trial["knowledge_time"] is not None else NOT_REACHED)
    return sum(times) / len(times)


def fitness(design: Design) -> float:
    return mean_time(design.num_robots, design.comm_range)


def all_feasible_designs() -> list[Design]:
    return [Design(n, r) for n in range(2, 21) for r in range(0, 9) if is_feasible(Design(n, r), BUDGET)]


def plot_histories(histories: list[list[float]], optimum: float, path: Path):
    fig, ax = plt.subplots()
    for i, history in enumerate(histories):
        ax.plot(range(1, len(history) + 1), history, color="tab:blue", alpha=0.4,
                label="best design found by the GA, one line per GA seed" if i == 0 else None)
    ax.axhline(optimum, color="grey", linestyle="--", label="optimum (exhaustive search, mean over 3 seeds)")
    ax.set_xlabel("generation")
    ax.set_ylabel("mean time to reach 80 % knowledge (time units)")
    ax.set_title(f"Co-design under a budget of {BUDGET}, {POP_SIZE} designs per generation")
    ax.legend()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)


def run_until(design: Design, seed: int, time: float) -> list:
    robots = create_random_robots(design.num_robots, WORLD, speed=1.0, seed=seed)
    simulation = Simulation(WORLD, robots, Comms(float(design.comm_range), enabled=design.comm_range > 0),
                            Metrics(), dt=DT)
    for _ in range(round(time / DT)):
        simulation.step()
    return robots


def draw_swarm(ax, design: Design, robots: list):
    known = coverage_grid([robots[0]], WORLD)
    ax.imshow(known, origin="lower", extent=(0, WORLD.width, 0, WORLD.height), vmin=0, vmax=1,
              cmap=ListedColormap(["white", "#9ecae1"]))
    for i, a in enumerate(robots):
        for b in robots[i + 1:]:
            if design.comm_range > 0 and a.position.distance_to(b.position) <= design.comm_range:
                ax.plot([a.position.x, b.position.x], [a.position.y, b.position.y], color="tab:green", linewidth=1)
        if design.comm_range > 0:
            ax.add_patch(plt.Circle((a.position.x, a.position.y), design.comm_range, color="tab:green",
                                    fill=False, linestyle="--", linewidth=0.8, alpha=0.6))
    ax.scatter([r.position.x for r in robots[1:]], [r.position.y for r in robots[1:]], color="black", s=18,
               zorder=3, label="other robots")
    ax.scatter(robots[0].position.x, robots[0].position.y, color="tab:red", s=60, zorder=4, label="robot 0")
    ax.set_xlim(0, WORLD.width)
    ax.set_ylim(0, WORLD.height)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    share = len(robots[0].mapped_cells) / WORLD.total_cells()
    mean = fitness(design)
    time_text = f"never reaches 80 % in {NOT_REACHED:g}" if mean >= NOT_REACHED else f"mean time to 80 %: {mean:.1f}"
    ax.set_title(f"{design.num_robots} robots, comm range {design.comm_range} cells\n"
                 f"cost {cost(design):.1f}, {time_text}\n"
                 f"robot 0 knows {share:.0%} of the map", fontsize=10)


def plot_swarms(designs: list[Design], path: Path):
    fig, axes = plt.subplots(1, len(designs), figsize=(4.5 * len(designs), 5.2))
    for ax, design in zip(axes, designs):
        draw_swarm(ax, design, run_until(design, SNAPSHOT_SEED, SNAPSHOT_TIME))
    axes[0].legend(loc="lower left", fontsize=8)
    fig.suptitle(f"Three swarms with the same budget of {BUDGET}, after {SNAPSHOT_TIME} time units (seed {SNAPSHOT_SEED})\n"
                 "blue: cells known by robot 0, dashed circle: radio range, green line: robots in contact")
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    fig.savefig(path)
    plt.close(fig)


def main():
    runs = []
    for ga_seed in GA_SEEDS:
        mean_time.cache_clear()
        best, best_time, history = evolve(fitness, BUDGET, POP_SIZE, GENERATIONS, ga_seed, MUTATION_RATE)
        runs.append((best, best_time, history, mean_time.cache_info().currsize))

    feasible = all_feasible_designs()
    optimum = min(feasible, key=fitness)
    optimum_time = fitness(optimum)

    rows = [{"num_robots": d.num_robots, "comm_range": d.comm_range, "cost": round(cost(d), 2),
             "mean_knowledge_time": fitness(d)} for d in feasible]
    save_csv(rows, RESULTS_DIR / "codesign.csv", fields=["num_robots", "comm_range", "cost", "mean_knowledge_time"])
    plot_histories([history for _, _, history, _ in runs], optimum_time, RESULTS_DIR / "codesign.png")
    plot_swarms([Design(20, 0), Design(10, 5), optimum], RESULTS_DIR / "codesign_swarms.png")

    print(f"Exhaustive, mean over {len(SEEDS)} seeds: {optimum}, cost {cost(optimum):.1f}, mean time {optimum_time:.1f} time units, "
          f"{len(feasible)} designs simulated")
    for ga_seed, (best, best_time, _, evaluations) in zip(GA_SEEDS, runs):
        gap = (best_time - optimum_time) / optimum_time * 100
        print(f"GA seed {ga_seed}: {best}, mean time {best_time:.1f} time units, {gap:.1f} % above the optimum, "
              f"{evaluations} designs simulated")
    found = sum(best_time == optimum_time for _, best_time, _, _ in runs)
    mean_evaluations = sum(evaluations for _, _, _, evaluations in runs) / len(runs)
    print(f"The GA found the optimum in {found} of {len(runs)} runs, "
          f"simulating {mean_evaluations:.1f} designs on average instead of {len(feasible)}")
    print(f"Results written to {RESULTS_DIR.resolve()}")


if __name__ == "__main__":
    main()
