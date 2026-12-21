from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from swarmlab.experiment import run_experiment, save_csv
from swarmlab.world import World

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
ROBOT_COUNTS = [10, 50, 100]
SEEDS = [0, 1, 2, 3, 4]
PLOTTED_ROBOT_COUNT = 50
DT = 0.1
MAX_STEPS = 2000


def truncate(histories: list[list[float]]) -> np.ndarray:
    length = min(len(history) for history in histories)
    return np.array([history[:length] for history in histories])


def plot_knowledge_over_time(results: list[dict], num_robots: int, path: Path):
    fig, ax = plt.subplots()
    for comms_enabled, label in [(False, "without comms"), (True, "with comms")]:
        histories = [r["knowledge_history"] for r in results
                     if r["num_robots"] == num_robots and r["comms"] == comms_enabled]
        mean = truncate(histories).mean(axis=0)
        time = [i * DT for i in range(len(mean))]
        ax.plot(time, mean, label=label)
    ax.set_xlabel("time")
    ax.set_ylabel("mean share of the map known per robot")
    ax.set_title(f"{num_robots} robots, mean over {len(SEEDS)} seeds")
    ax.set_ylim(0, 1)
    ax.legend()
    fig.savefig(path)
    plt.close(fig)


def print_summary(results: list[dict]):
    print(f"{'robots':>6} {'comms':>6} {'mean knowledge_time':>20} {'reached':>8}")
    for num_robots in ROBOT_COUNTS:
        for comms_enabled in (False, True):
            trials = [r for r in results if r["num_robots"] == num_robots and r["comms"] == comms_enabled]
            times = [r["knowledge_time"] for r in trials if r["knowledge_time"] is not None]
            mean_time = f"{sum(times) / len(times):.1f}" if times else "-"
            print(f"{num_robots:>6} {str(comms_enabled):>6} {mean_time:>20} {len(times):>4}/{len(trials)}")


def main():
    if PLOTTED_ROBOT_COUNT not in ROBOT_COUNTS:
        raise ValueError(f"PLOTTED_ROBOT_COUNT ({PLOTTED_ROBOT_COUNT}) must be one of ROBOT_COUNTS {ROBOT_COUNTS}")
    world = World(width=20, height=20, cell_size=1)
    results = run_experiment(ROBOT_COUNTS, SEEDS, world, speed=1.0, comm_range=3.0,
                             dt=DT, max_steps=MAX_STEPS, target=0.8, show_progress=True)
    save_csv(results, RESULTS_DIR / "experiment.csv")
    plot_knowledge_over_time(results, PLOTTED_ROBOT_COUNT, RESULTS_DIR / "knowledge_over_time.png")
    print_summary(results)
    print(f"Results written to {RESULTS_DIR.resolve()}")


if __name__ == "__main__":
    main()
