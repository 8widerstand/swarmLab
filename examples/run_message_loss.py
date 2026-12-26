import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import matplotlib.pyplot as plt

from swarmlab.experiment import run_trial, save_csv
from swarmlab.progress import progress
from swarmlab.world import World

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
WORLD = World(width=20, height=20, cell_size=1)
ROBOT_COUNTS = [10, 50]
LOSS_RATES = [0.0, 0.5, 0.8, 0.9, 0.95, 0.99]
SEEDS = range(10)
COMM_RANGE = 3.0
DT = 0.1
MAX_STEPS = 2000
NOT_REACHED = MAX_STEPS * DT
WORKERS = max(1, (os.cpu_count() or 2) // 2)
CSV_FIELDS = ["num_robots", "loss_rate", "seed", "messages_sent", "messages_lost", "measured_loss_rate",
              "knowledge", "knowledge_time"]


def run_one(trial: tuple[int, float, int]) -> dict:
    num_robots, loss_rate, seed = trial
    result = run_trial(num_robots, True, seed, WORLD, speed=1.0, comm_range=COMM_RANGE, dt=DT, max_steps=MAX_STEPS,
                       target=0.8, loss_rate=loss_rate)
    result["loss_rate"] = loss_rate
    sent = result["messages_sent"]
    result["measured_loss_rate"] = round(result["messages_lost"] / sent, 4) if sent else None
    return result


def run_all() -> list[dict]:
    trials = [(n, loss_rate, seed) for n in ROBOT_COUNTS for loss_rate in LOSS_RATES for seed in SEEDS]
    with ProcessPoolExecutor(WORKERS) as executor:
        return list(progress(executor.map(run_one, trials), len(trials), "Simulating runs"))


def mean_time(results: list[dict], num_robots: int, loss_rate: float) -> tuple[float, int]:
    times = [r["knowledge_time"] for r in results if r["num_robots"] == num_robots and r["loss_rate"] == loss_rate]
    reached = [time for time in times if time is not None]
    return (sum(reached) + NOT_REACHED * (len(times) - len(reached))) / len(times), len(reached)


def plot_message_loss(results: list[dict], path: Path):
    fig, ax = plt.subplots(figsize=(8, 4.6))
    positions = range(len(LOSS_RATES))
    for num_robots, color in zip(ROBOT_COUNTS, ["#257de0", "#f47230"]):
        times = [mean_time(results, num_robots, loss_rate)[0] for loss_rate in LOSS_RATES]
        ax.plot(positions, times, color=color, linewidth=2, marker="o")
        for x, time in zip(positions, times):
            slowdown = f"\n+{100 * (time / times[0] - 1):.0f} %" if x else ""
            shift = 0.15 if 0 < x < len(times) - 1 else 0
            ax.text(x - shift, time + 3, f"{time:.1f}{slowdown}", ha="center", va="bottom", fontsize=9, color=color)
        ax.text(0, times[0] - 5, f"{num_robots} robots", ha="center", va="top", fontsize=10, color=color,
                fontweight="bold")
    ax.set_xticks(positions, [f"{100 * loss_rate:.0f} %" for loss_rate in LOSS_RATES])
    ax.set_xlim(-0.4, len(LOSS_RATES) - 0.5)
    ax.set_ylim(0, 140)
    ax.set_xlabel("share of messages lost", color="#666666")
    ax.set_ylabel("mean time to reach 80 % knowledge\n(time units, lower is better)", color="#666666")
    ax.set_title(f"Effect of message loss, compared with no loss, mean over {len(SEEDS)} seeds", fontsize=11)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(colors="#666666")
    ax.grid(axis="y", color="#e6e6e6")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=120)
    plt.close(fig)


def print_summary(results: list[dict]):
    print(f"{'robots':>6} {'loss':>6} {'mean time to 80 %':>18} {'reached':>8}")
    for num_robots in ROBOT_COUNTS:
        for loss_rate in LOSS_RATES:
            time, reached = mean_time(results, num_robots, loss_rate)
            print(f"{num_robots:>6} {loss_rate:>6.0%} {time:>18.1f} {reached:>5}/{len(SEEDS)}")


def main():
    results = run_all()
    save_csv(results, RESULTS_DIR / "message_loss.csv", fields=CSV_FIELDS)
    plot_message_loss(results, RESULTS_DIR / "message_loss.png")
    print_summary(results)
    print(f"Results written to {RESULTS_DIR.resolve()}")


if __name__ == "__main__":
    main()
