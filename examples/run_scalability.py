import csv
from pathlib import Path

import matplotlib.pyplot as plt

from swarmlab.performance import measure_performance
from swarmlab.progress import progress
from swarmlab.world import World

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
ROBOT_COUNTS = [10, 100, 1000]
STEPS = 20
CSV_FIELDS = ["num_robots", "steps", "mean_step_ms", "real_time_factor",
              "cpu_percent", "memory_mb", "memory_delta_mb", "messages_per_step"]


def save_csv(results: list[dict], path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(results)


def plot_scalability(results: list[dict], path: Path):
    counts = [r["num_robots"] for r in results]
    fig, (ax_time, ax_messages) = plt.subplots(1, 2, figsize=(10, 4))

    ax_time.plot(counts, [r["mean_step_ms"] for r in results], marker="o")
    ax_time.set_ylabel("mean time per step (ms)")

    ax_messages.plot(counts, [r["messages_per_step"] for r in results], marker="o")
    ax_messages.set_ylabel("messages delivered per step")

    for ax in (ax_time, ax_messages):
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel("number of robots")
    fig.suptitle(f"Scalability, {STEPS} steps per run")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def print_summary(results: list[dict]):
    print(f"{'robots':>7} {'ms/step':>9} {'RTF':>9} {'CPU %':>7} {'RAM MB':>8} {'+RAM MB':>8} {'msg/step':>10}")
    for r in results:
        cpu = "-" if r["cpu_percent"] is None else f"{r['cpu_percent']:.0f}"
        print(f"{r['num_robots']:>7} {r['mean_step_ms']:>9.2f} {r['real_time_factor']:>9.1f} "
              f"{cpu:>7} {r['memory_mb']:>8.1f} {r['memory_delta_mb']:>8.1f} {r['messages_per_step']:>10.0f}")
    print("CPU % is shown only for runs of at least 0.5 s; +RAM MB is the memory added by that run.")


def main():
    world = World(width=50, height=50, cell_size=1)
    measurements = (measure_performance(n, world, seed=0, steps=STEPS) for n in ROBOT_COUNTS)
    results = list(progress(measurements, len(ROBOT_COUNTS), "Measuring swarm sizes"))
    save_csv(results, RESULTS_DIR / "scalability.csv")
    plot_scalability(results, RESULTS_DIR / "scalability.png")
    print_summary(results)
    print(f"Results written to {RESULTS_DIR}")


if __name__ == "__main__":
    main()
