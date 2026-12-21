from collections import Counter
from functools import cache
from pathlib import Path

import matplotlib.pyplot as plt

from swarmlab.codesign import Design, battery_capacity, cost, evolve, is_feasible
from swarmlab.comms import Comms
from swarmlab.experiment import run_trial, save_csv
from swarmlab.metrics import Metrics
from swarmlab.scenario import create_random_robots
from swarmlab.simulation import Simulation
from swarmlab.world import World

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
BUDGET = 20
SEEDS = [0, 1, 2]
DT = 0.1
MAX_STEPS = 2000
NOT_REACHED = MAX_STEPS * DT
POP_SIZE = 12
GENERATIONS = 10
MUTATION_RATE = 0.6
GA_SEEDS = range(10)
WORLD = World(width=20, height=20, cell_size=1)
CURVE_DURATION = 100


@cache
def fitness(design: Design) -> float:
    times = []
    for seed in SEEDS:
        trial = run_trial(design.num_robots, design.comm_range > 0, seed, WORLD, speed=float(design.speed),
                          comm_range=float(design.comm_range), dt=DT, max_steps=MAX_STEPS, target=0.8,
                          battery=battery_capacity(design))
        times.append(trial["knowledge_time"] if trial["knowledge_time"] is not None else NOT_REACHED)
    return sum(times) / len(times)


def all_feasible_designs() -> list[Design]:
    designs = [Design(n, r, s, b) for n in range(2, 21) for r in range(0, 9) for s in range(1, 4)
               for b in range(1, 4)]
    return [design for design in designs if is_feasible(design, BUDGET)]


def best_per_speed(designs: list[Design]) -> list[Design]:
    speeds = sorted({design.speed for design in designs})
    return [min((d for d in designs if d.speed == speed), key=fitness) for speed in speeds]


def plot_best_per_speed(designs: list[Design], ga_ends: Counter, path: Path):
    bests = best_per_speed(designs)
    times = [fitness(design) for design in bests]
    best = min(times)
    positions = range(len(bests))
    fig, ax = plt.subplots(figsize=(8, 4.6))
    ax.bar(positions, times, width=0.55, color=["#c8c8c8" if t >= NOT_REACHED else "#257de0" for t in times])
    for x, design, t in zip(positions, bests, times):
        text = "never\nreaches 80 %" if t >= NOT_REACHED else f"{t:.1f}"
        ax.text(x, t + 1.5, text, ha="center", va="bottom", fontsize=10, color="#191919",
                fontweight="bold" if t == best else "normal")
        runs = ga_ends[design]
        if runs:
            ax.text(x, t / 2, f"GA:\n{runs} of {sum(ga_ends.values())} runs", ha="center", va="center",
                    fontsize=8, color="white")
    ax.set_xticks(positions, [f"speed {d.speed}\n{d.num_robots} robots, comm range {d.comm_range}" for d in bests],
                  fontsize=9)
    ax.set_ylim(0, max(times) * 1.15)
    ax.set_ylabel("mean time to reach 80 % knowledge\n(time units, lower is better)", color="#666666")
    ax.set_title(f"Budget {BUDGET}: best design for each robot speed, mean over {len(SEEDS)} seeds\n"
                 f"{len(designs)} designs within the budget; GA: {sum(ga_ends[d] for d in bests)} "
                 f"of {sum(ga_ends.values())} runs ended on these designs", fontsize=10, color="#191919")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(colors="#666666")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=120)
    plt.close(fig)


def knowledge_curve(design: Design, seed: int) -> list[float]:
    robots = create_random_robots(design.num_robots, WORLD, speed=float(design.speed), seed=seed,
                                  battery=battery_capacity(design))
    simulation = Simulation(WORLD, robots, Comms(float(design.comm_range), enabled=design.comm_range > 0),
                            Metrics(), dt=DT)
    curve = [simulation.metrics.knowledge]
    for _ in range(round(CURVE_DURATION / DT)):
        simulation.step()
        curve.append(simulation.metrics.knowledge)
    return curve


def plot_swarms(designs: list[Design], path: Path):
    fig, ax = plt.subplots(figsize=(8, 4.6))
    times = [i * DT for i in range(round(CURVE_DURATION / DT) + 1)]
    for design, color in zip(designs, ["#257de0", "#f47230", "#00b894"]):
        curves = [knowledge_curve(design, seed) for seed in SEEDS]
        mean = [100 * sum(values) / len(values) for values in zip(*curves)]
        radio = "no radio" if design.comm_range == 0 else f"comm range {design.comm_range}"
        ax.plot(times, mean, color=color, linewidth=2,
                label=f"speed {design.speed}: {design.num_robots} robots, {radio} (cost {cost(design):.1f})")
    ax.axhline(80, color="#666666", linestyle="--", linewidth=1)
    ax.text(CURVE_DURATION, 81, "target: 80 %", ha="right", va="bottom", fontsize=9, color="#666666")
    ax.set_xlim(0, CURVE_DURATION)
    ax.set_ylim(0, 100)
    ax.set_xlabel("time (time units)", color="#666666")
    ax.set_ylabel("share of the map known per robot (%)", color="#666666")
    ax.set_title(f"Best design for each speed, budget {BUDGET}, mean over {len(SEEDS)} seeds", fontsize=11)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(colors="#666666")
    ax.grid(axis="y", color="#e6e6e6")
    ax.legend(loc="lower right", frameon=False, fontsize=9)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=120)
    plt.close(fig)


def run_ga(ga_seed: int) -> tuple[Design, float, int]:
    evaluated = set()

    def counted_fitness(design: Design) -> float:
        evaluated.add(design)
        return fitness(design)

    best, best_time, _ = evolve(counted_fitness, BUDGET, POP_SIZE, GENERATIONS, ga_seed, MUTATION_RATE)
    return best, best_time, len(evaluated)


def main():
    runs = [run_ga(ga_seed) for ga_seed in GA_SEEDS]

    feasible = all_feasible_designs()
    optimum = min(feasible, key=fitness)
    optimum_time = fitness(optimum)

    rows = [{"num_robots": d.num_robots, "comm_range": d.comm_range, "speed": d.speed, "battery": d.battery,
             "cost": round(cost(d), 2), "mean_knowledge_time": fitness(d)} for d in feasible]
    save_csv(rows, RESULTS_DIR / "codesign.csv",
             fields=["num_robots", "comm_range", "speed", "battery", "cost", "mean_knowledge_time"])
    plot_best_per_speed(feasible, Counter(best for best, _, _ in runs), RESULTS_DIR / "codesign.png")
    plot_swarms(best_per_speed(feasible), RESULTS_DIR / "codesign_swarms.png")

    print(f"Exhaustive, mean over {len(SEEDS)} seeds: {optimum}, cost {cost(optimum):.1f}, mean time {optimum_time:.1f} time units, "
          f"{len(feasible)} designs simulated")
    for ga_seed, (best, best_time, evaluations) in zip(GA_SEEDS, runs):
        gap = (best_time - optimum_time) / optimum_time * 100
        print(f"GA seed {ga_seed}: {best}, mean time {best_time:.1f} time units, {gap:.1f} % above the optimum, "
              f"{evaluations} designs simulated")
    found = sum(best_time == optimum_time for _, best_time, _ in runs)
    mean_evaluations = sum(evaluations for _, _, evaluations in runs) / len(runs)
    print(f"The GA found the optimum in {found} of {len(runs)} runs, "
          f"simulating {mean_evaluations:.1f} designs on average instead of {len(feasible)}")
    print(f"Results written to {RESULTS_DIR.resolve()}")


if __name__ == "__main__":
    main()
