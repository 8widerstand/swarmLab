import math
from pathlib import Path

import matplotlib.pyplot as plt

from swarmlab.experiment import run_trial, save_csv
from swarmlab.progress import progress
from swarmlab.world import World

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
NUM_ROBOTS = 10
SEEDS = [0, 1, 2, 3, 4]
DT = 0.1
MAX_STEPS = 2000
NOT_REACHED = MAX_STEPS * DT
STRATEGIES = ["random", "frontier"]
COMMS = [("no comms", False, 0.0), ("range 2", True, 2.0), ("range 5", True, 5.0), ("unlimited", True, math.inf)]


def run_one(world: World, strategy: str, comms: tuple[str, bool, float], seed: int) -> dict:
    label, enabled, comm_range = comms
    result = run_trial(NUM_ROBOTS, enabled, seed, world, speed=1.0, comm_range=comm_range, dt=DT,
                       max_steps=MAX_STEPS, target=0.8, strategy=strategy)
    result["comm_setting"] = label
    return result


def run_all(world: World) -> list[dict]:
    trials = [(strategy, comms, seed) for strategy in STRATEGIES for comms in COMMS for seed in SEEDS]
    results = (run_one(world, *trial) for trial in trials)
    return list(progress(results, len(trials), "Simulating runs"))


def mean_time(results: list[dict], strategy: str, label: str) -> tuple[float, int]:
    trials = [r for r in results if r["strategy"] == strategy and r["comm_setting"] == label]
    times = [r["knowledge_time"] if r["knowledge_time"] is not None else NOT_REACHED for r in trials]
    reached = sum(r["knowledge_time"] is not None for r in trials)
    return sum(times) / len(times), reached


def final_knowledge(results: list[dict], strategy: str) -> list[float]:
    means = []
    for label, _, _ in COMMS:
        trials = [r for r in results if r["strategy"] == strategy and r["comm_setting"] == label]
        means.append(sum(r["knowledge"] for r in trials) / len(trials))
    return means


def plot(results: list[dict], path: Path):
    fig, ax = plt.subplots(figsize=(8, 4.5))
    width = 0.38
    for i, strategy in enumerate(STRATEGIES):
        xs = [j + (i - 0.5) * width for j in range(len(COMMS))]
        stats = [mean_time(results, strategy, label) for label, _, _ in COMMS]
        bars = ax.bar(xs, [time for time, _ in stats], width, label=strategy)
        labels = [f"{time:.1f}\n{reached}/{len(SEEDS)}" if reached else f"0/{len(SEEDS)}\nk = {knowledge:.2f}"
                  for (time, reached), knowledge in zip(stats, final_knowledge(results, strategy))]
        ax.bar_label(bars, labels=labels, fontsize=8)
    ax.set_xticks(range(len(COMMS)), [label for label, _, _ in COMMS])
    ax.set_ylabel("mean time to reach 80 % knowledge (time units)")
    ax.set_ylim(0, NOT_REACHED * 1.2)
    ax.set_title(f"{NUM_ROBOTS} robots, 20 x 20 cells, mean over {len(SEEDS)} seeds\n"
                 f"label: mean time, runs that reached 80 %; {NOT_REACHED:g} = not reached, k = final knowledge",
                 fontsize=10)
    ax.legend(title="strategy")
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)


def main():
    world = World(width=20, height=20, cell_size=1)
    results = run_all(world)
    save_csv(results, RESULTS_DIR / "frontier.csv",
             fields=["strategy", "comm_setting", "seed", "coverage", "knowledge", "knowledge_time", "steps"])
    plot(results, RESULTS_DIR / "frontier.png")
    print(f"{'strategy':>9} {'comms':>10} {'mean time to 80 %':>18} {'reached':>8}")
    for strategy in STRATEGIES:
        for label, _, _ in COMMS:
            time, reached = mean_time(results, strategy, label)
            print(f"{strategy:>9} {label:>10} {time:>18.1f} {reached:>4}/{len(SEEDS)}")
    print(f"Results written to {RESULTS_DIR.resolve()}")


if __name__ == "__main__":
    main()
