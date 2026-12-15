from functools import cache
from pathlib import Path

import matplotlib.pyplot as plt

from swarmlab.codesign import Design, cost, evolve, is_feasible
from swarmlab.experiment import run_trial, save_csv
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
    ax.axhline(optimum, color="grey", linestyle="--", label="optimum (exhaustive search)")
    ax.set_xlabel("generation")
    ax.set_ylabel("mean time to reach 80 % knowledge (time units)")
    ax.set_title(f"Co-design under a budget of {BUDGET}, {POP_SIZE} designs per generation")
    ax.legend()
    path.parent.mkdir(parents=True, exist_ok=True)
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

    print(f"Exhaustive: {optimum}, cost {cost(optimum):.1f}, mean time {optimum_time:.1f} time units, "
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
