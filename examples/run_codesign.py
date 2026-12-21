import math
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import NamedTuple

import matplotlib.pyplot as plt

from swarmlab.codesign import Design, battery_capacity, cost, evolve, is_feasible
from swarmlab.comms import Comms
from swarmlab.experiment import run_trial, save_csv
from swarmlab.metrics import Metrics
from swarmlab.progress import progress
from swarmlab.scenario import create_random_robots
from swarmlab.simulation import Simulation
from swarmlab.world import World

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
BUDGET = 20
SEEDS = range(20)
DT = 0.1
MAX_STEPS = 2000
NOT_REACHED = MAX_STEPS * DT
POP_SIZE = 12
GENERATIONS = 30
MUTATION_RATE = 0.6
GA_SEEDS = range(10)
WORLD = World(width=20, height=20, cell_size=1)
CURVE_DURATION = 120
WORKERS = max(1, (os.cpu_count() or 2) // 2)


class Evaluation(NamedTuple):
    mean_time: float
    seeds_reached: int
    mean_knowledge: float


def steps_until_maps_are_final(design: Design) -> int:
    steps_until_empty = math.ceil(battery_capacity(design) / (design.speed * DT)) + 1
    return min(MAX_STEPS, steps_until_empty + design.num_robots)


def evaluate(design: Design) -> Evaluation:
    trials = [run_trial(design.num_robots, design.comm_range > 0, seed, WORLD, speed=float(design.speed),
                        comm_range=float(design.comm_range), dt=DT, max_steps=steps_until_maps_are_final(design),
                        target=0.8, battery=battery_capacity(design)) for seed in SEEDS]
    reached = [trial["knowledge_time"] for trial in trials if trial["knowledge_time"] is not None]
    total_time = sum(reached) + NOT_REACHED * (len(trials) - len(reached))
    return Evaluation(total_time / len(trials), len(reached), sum(t["knowledge"] for t in trials) / len(trials))


def evaluate_all(designs: list[Design]) -> dict[Design, Evaluation]:
    with ProcessPoolExecutor(WORKERS) as executor:
        results = executor.map(evaluate, designs, chunksize=4)
        return dict(zip(designs, progress(results, len(designs), "Simulating designs")))


def all_feasible_designs() -> list[Design]:
    designs = [Design(n, r, s, b) for n in range(2, 21) for r in range(0, 9) for s in range(1, 4)
               for b in range(1, 4)]
    return [design for design in designs if is_feasible(design, BUDGET)]


def best_per_battery(evaluations: dict[Design, Evaluation]) -> list[Design]:
    def rank(design: Design) -> tuple[float, float]:
        return evaluations[design].mean_time, -evaluations[design].mean_knowledge

    levels = sorted({design.battery for design in evaluations})
    return [min((d for d in evaluations if d.battery == level), key=rank) for level in levels]


def plot_best_per_battery(evaluations: dict[Design, Evaluation], path: Path):
    bests = best_per_battery(evaluations)
    times = [evaluations[design].mean_time for design in bests]
    fig, ax = plt.subplots(figsize=(8, 4.6))
    labels = []
    for x, (design, t) in enumerate(zip(bests, times)):
        reached = evaluations[design].seeds_reached
        ax.bar(x, t, width=0.55, color="#257de0" if reached else "#c8c8c8")
        ax.text(x, t + 3, f"{t:.1f}" if reached else "never reaches 80 %", ha="center", va="bottom", fontsize=10,
                color="#191919", fontweight="bold" if t == min(times) else "normal")
        if reached:
            ax.text(x, t / 2, f"{reached} of {len(SEEDS)} seeds\nreach 80 %", ha="center", va="center", fontsize=9,
                    color="white")
        team = f"{design.num_robots} robots, comm range {design.comm_range}, speed {design.speed}"
        labels.append(f"battery {design.battery} ({battery_capacity(design)} cells)\n{team if reached else 'all designs'}")
    ax.set_xticks(range(len(bests)), labels, fontsize=9)
    ax.set_ylim(0, max(times) * 1.15)
    ax.set_ylabel(f"mean time to reach 80 % knowledge\n(time units, {NOT_REACHED:g} if not reached)", color="#666666")
    ax.set_title(f"Budget {BUDGET}: best design for each battery level, mean over {len(SEEDS)} seeds", fontsize=11)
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
        curves = list(progress((knowledge_curve(design, seed) for seed in SEEDS), len(SEEDS),
                               f"Knowledge curves, battery {design.battery}"))
        mean = [100 * sum(values) / len(values) for values in zip(*curves)]
        radio = "no radio" if design.comm_range == 0 else f"comm range {design.comm_range}"
        ax.plot(times, mean, color=color, linewidth=2,
                label=f"battery {design.battery}: {design.num_robots} robots, {radio}, speed {design.speed}")
    ax.axhline(80, color="#666666", linestyle="--", linewidth=1)
    ax.text(1, 81, "target: 80 %", ha="left", va="bottom", fontsize=9, color="#666666")
    ax.set_xlim(0, CURVE_DURATION)
    ax.set_ylim(0, 100)
    ax.set_xlabel("time (time units)", color="#666666")
    ax.set_ylabel("share of the map known per robot (%)", color="#666666")
    ax.set_title(f"Best design for each battery level, budget {BUDGET}, mean over {len(SEEDS)} seeds", fontsize=11)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(colors="#666666")
    ax.grid(axis="y", color="#e6e6e6")
    ax.legend(loc="lower right", frameon=False, fontsize=9)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=120)
    plt.close(fig)


def run_ga(ga_seed: int, evaluations: dict[Design, Evaluation]) -> tuple[Design, float, int]:
    evaluated = set()

    def fitness(design: Design) -> float:
        evaluated.add(design)
        return evaluations[design].mean_time

    best, best_time, _ = evolve(fitness, BUDGET, POP_SIZE, GENERATIONS, ga_seed, MUTATION_RATE)
    return best, best_time, len(evaluated)


def main():
    evaluations = evaluate_all(all_feasible_designs())
    optimum = min(evaluations, key=lambda design: evaluations[design].mean_time)
    optimum_time = evaluations[optimum].mean_time
    runs = [run_ga(ga_seed, evaluations) for ga_seed in GA_SEEDS]

    rows = [{"num_robots": d.num_robots, "comm_range": d.comm_range, "speed": d.speed, "battery": d.battery,
             "cost": round(cost(d), 2), "mean_knowledge_time": round(e.mean_time, 2),
             "seeds_reached": e.seeds_reached} for d, e in evaluations.items()]
    save_csv(rows, RESULTS_DIR / "codesign.csv", fields=list(rows[0]))
    plot_best_per_battery(evaluations, RESULTS_DIR / "codesign.png")
    plot_swarms(best_per_battery(evaluations), RESULTS_DIR / "codesign_swarms.png")

    print(f"Exhaustive, mean over {len(SEEDS)} seeds: {optimum}, cost {cost(optimum):.1f}, mean time {optimum_time:.1f} time units, "
          f"{evaluations[optimum].seeds_reached} seeds reached, {len(evaluations)} designs simulated")
    for ga_seed, (best, best_time, evaluated) in zip(GA_SEEDS, runs):
        gap = (best_time - optimum_time) / optimum_time * 100
        print(f"GA seed {ga_seed}: {best}, mean time {best_time:.1f} time units, {gap:.1f} % above the optimum, "
              f"{evaluated} designs evaluated")
    found = sum(best_time == optimum_time for _, best_time, _ in runs)
    mean_evaluated = sum(evaluated for _, _, evaluated in runs) / len(runs)
    print(f"The GA found the optimum in {found} of {len(runs)} runs, "
          f"evaluating {mean_evaluated:.1f} designs on average instead of {len(evaluations)}")
    print(f"Results written to {RESULTS_DIR.resolve()}")


if __name__ == "__main__":
    main()
