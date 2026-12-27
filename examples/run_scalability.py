from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import median

import matplotlib.pyplot as plt

from swarmlab.experiment import save_csv
from swarmlab.performance import measure_long_run, measure_performance, world_for_density
from swarmlab.progress import progress
from swarmlab.world import World

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
ROBOT_COUNTS = [10, 100, 1000]
SCENARIOS = ["fixed world", "constant density"]
FIXED_WORLD = World(width=50, height=50, cell_size=1)
CELLS_PER_ROBOT = 25
SEEDS = range(5)
STEPS = 20
REAL_TIME_MS = 1000
LONG_RUN_ROBOTS = 1000
LONG_RUN_SEEDS = range(3)
LONG_RUN_STEPS = 100
CSV_FIELDS = ["scenario", "num_robots", "world_side", "seed", "steps", "mean_step_ms", "real_time_factor",
              "cpu_percent", "memory_mb", "memory_delta_mb", "messages_per_step", "messages_per_robot"]
LONG_RUN_FIELDS = ["scenario", "num_robots", "world_side", "seed", "first_step", "last_step", "mean_step_ms",
                   "mean_cells_known"]


def create_world(scenario: str, num_robots: int) -> World:
    return FIXED_WORLD if scenario == "fixed world" else world_for_density(num_robots, CELLS_PER_ROBOT)


def run_one(trial: tuple[int, str, int]) -> dict:
    seed, scenario, num_robots = trial
    world = create_world(scenario, num_robots)
    measure_performance(10, FIXED_WORLD, seed=0, steps=STEPS)
    result = measure_performance(num_robots, world, seed=seed, steps=STEPS)
    result["scenario"] = scenario
    result["world_side"] = world.width
    result["seed"] = seed
    result["messages_per_robot"] = result["messages_per_step"] / num_robots
    return result


def run_all() -> list[dict]:
    trials = [(seed, scenario, n) for seed in SEEDS for scenario in SCENARIOS for n in ROBOT_COUNTS]
    with ProcessPoolExecutor(max_workers=1, max_tasks_per_child=1) as executor:
        return list(progress(executor.map(run_one, trials), len(trials), "Measuring swarm sizes"))


def run_long(trial: tuple[int, str]) -> list[dict]:
    seed, scenario = trial
    world = create_world(scenario, LONG_RUN_ROBOTS)
    blocks = measure_long_run(LONG_RUN_ROBOTS, world, seed, LONG_RUN_STEPS, block=STEPS)
    run = {"scenario": scenario, "num_robots": LONG_RUN_ROBOTS, "world_side": world.width, "seed": seed}
    return [run | block for block in blocks]


def run_all_long() -> list[dict]:
    trials = [(seed, scenario) for seed in LONG_RUN_SEEDS for scenario in SCENARIOS]
    with ProcessPoolExecutor(max_workers=1, max_tasks_per_child=1) as executor:
        runs = progress(executor.map(run_long, trials), len(trials), "Measuring long runs")
        return [block for run in runs for block in run]


def values(results: list[dict], scenario: str, num_robots: int, field: str) -> list[float]:
    return [r[field] for r in results if r["scenario"] == scenario and r["num_robots"] == num_robots]


def plot_scalability(results: list[dict], path: Path):
    fig, ax = plt.subplots(figsize=(8, 4.8))
    labels = {"fixed world": "same 50 × 50 world:\nmore and more neighbours",
              "constant density": "world grows with the swarm:\nabout 1 neighbour per robot"}
    for scenario, color, side in zip(SCENARIOS, ["#f47230", "#257de0"], ["bottom", "center"]):
        times = [median(values(results, scenario, n, "mean_step_ms")) for n in ROBOT_COUNTS]
        ax.plot(ROBOT_COUNTS, times, color=color, linewidth=2, marker="o")
        ax.text(ROBOT_COUNTS[-1] * 1.12, times[-1], f"{times[-1]:.0f} ms\n{labels[scenario]}", color=color,
                ha="left", va=side, fontsize=9.5, fontweight="bold")
    shared = median(values(results, "constant density", 100, "mean_step_ms"))
    ax.text(100, shared * 1.8, f"{shared:.1f} ms", color="#444444", ha="right", fontsize=9.5)
    ax.axhline(REAL_TIME_MS, color="#888888", linestyle="--", linewidth=1)
    ax.text(9, REAL_TIME_MS * 1.2, "real time: above this line, the simulation is too slow", color="#666666",
            fontsize=9)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks(ROBOT_COUNTS, [str(n) for n in ROBOT_COUNTS])
    ax.set_yticks([0.1, 1, 10, 100, 1000], ["0.1", "1", "10", "100", "1000"])
    ax.minorticks_off()
    ax.set_xlim(8, 1100)
    ax.set_ylim(0.03, 3000)
    ax.set_xlabel("number of robots", color="#666666")
    ax.set_ylabel("computing time per step (ms, log scale)", color="#666666")
    ax.set_title(f"Computing time of one step, first {STEPS} steps, median of {len(SEEDS)} runs", fontsize=11)
    for border in ("top", "right"):
        ax.spines[border].set_visible(False)
    ax.tick_params(colors="#666666")
    ax.grid(axis="y", color="#e6e6e6")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=120)
    plt.close(fig)


def print_summary(results: list[dict]):
    print(f"{'scenario':<17} {'robots':>6} {'world':>9} {'ms/step median (min-max)':>27} {'RTF':>8} "
          f"{'+RAM MB':>8} {'msg/step':>9} {'msg/robot':>9}")
    for scenario in SCENARIOS:
        for n in ROBOT_COUNTS:
            times = values(results, scenario, n, "mean_step_ms")
            side = values(results, scenario, n, "world_side")[0]
            spread = f"{median(times):.3f} ({min(times):.3f}-{max(times):.3f})"
            rest = [median(values(results, scenario, n, field)) for field in
                    ("real_time_factor", "memory_delta_mb", "messages_per_step", "messages_per_robot")]
            print(f"{scenario:<17} {n:>6} {f'{side} x {side}':>9} {spread:>27} {rest[0]:>8.1f} "
                  f"{rest[1]:>8.1f} {rest[2]:>9.1f} {rest[3]:>9.2f}")


def print_long_summary(results: list[dict]):
    print(f"\nLong runs, {LONG_RUN_ROBOTS} robots, median of {len(LONG_RUN_SEEDS)} runs")
    print(f"{'scenario':<17} {'steps':>8} {'ms/step median (min-max)':>27} {'cells known':>12}")
    for scenario in SCENARIOS:
        for last_step in range(STEPS, LONG_RUN_STEPS + 1, STEPS):
            blocks = [r for r in results if r["scenario"] == scenario and r["last_step"] == last_step]
            times = [r["mean_step_ms"] for r in blocks]
            spread = f"{median(times):.0f} ({min(times):.0f}-{max(times):.0f})"
            steps = f"{last_step - STEPS + 1}-{last_step}"
            print(f"{scenario:<17} {steps:>8} {spread:>27} {median(r['mean_cells_known'] for r in blocks):>12.0f}")


def main():
    results = run_all()
    save_csv(results, RESULTS_DIR / "scalability.csv", fields=CSV_FIELDS)
    plot_scalability(results, RESULTS_DIR / "scalability.png")
    print_summary(results)
    long_results = run_all_long()
    save_csv(long_results, RESULTS_DIR / "scalability_long.csv", fields=LONG_RUN_FIELDS)
    print_long_summary(long_results)
    print(f"Results written to {RESULTS_DIR}")


if __name__ == "__main__":
    main()
