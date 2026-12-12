import csv
import warnings
from pathlib import Path

import matplotlib.pyplot as plt
from sklearn.exceptions import ConvergenceWarning

from swarmlab.comms import Comms
from swarmlab.metrics import Metrics
from swarmlab.scenario import create_random_robots
from swarmlab.simulation import Simulation
from swarmlab.soil import estimate_map, make_soil_field, rmse, samples_from_cells
from swarmlab.world import World

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
SIZE = 20
NUM_ROBOTS = 10
SEEDS = [0, 1, 2, 3, 4]
STEPS = 40
DT = 0.5
PLOTTED_SEED = 0


def explore(seed: int, comms_enabled: bool, world: World) -> set:
    robots = create_random_robots(NUM_ROBOTS, world, speed=1.0, seed=seed)
    simulation = Simulation(world, robots, Comms(3.0, enabled=comms_enabled), Metrics(), dt=DT)
    for _ in range(STEPS):  # not run(): it stops early once coverage is reached
        simulation.step()
    return robots[0].mapped_cells  # what one robot knows


def run_trial(seed: int, comms_enabled: bool, world: World) -> dict:
    field = make_soil_field(SIZE, SIZE, seed)
    X, y = samples_from_cells(explore(seed, comms_enabled, world), field)
    mean, std = estimate_map(X, y, SIZE, SIZE)
    return {"comms": comms_enabled, "seed": seed, "samples": len(y), "rmse": rmse(mean, field),
            "field": field, "mean": mean, "std": std, "X": X}


def save_csv(results: list[dict], path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["comms", "seed", "samples", "rmse"], extrasaction="ignore")
        writer.writeheader()
        writer.writerows(results)


def plot_maps(trial: dict, path: Path):
    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    vmin, vmax = trial["field"].min(), trial["field"].max()
    panels = [(trial["field"], "true map (g/kg)", dict(vmin=vmin, vmax=vmax)),
              (trial["mean"], f"estimate, {trial['samples']} samples (g/kg)", dict(vmin=vmin, vmax=vmax)),
              (trial["std"], "uncertainty, std (g/kg)", {})]
    for ax, (data, title, limits) in zip(axes, panels):
        image = ax.imshow(data, origin="lower", **limits)
        ax.set_title(title)
        fig.colorbar(image, ax=ax)
    axes[1].scatter(trial["X"][:, 1], trial["X"][:, 0], s=6, c="white")
    comms = "with" if trial["comms"] else "without"
    fig.suptitle(f"Soil map known by robot 0, {NUM_ROBOTS} robots {comms} comms, "
                 f"{STEPS * DT:g} time units, RMSE {trial['rmse']:.2f} g/kg")
    fig.savefig(path)
    plt.close(fig)


def print_summary(results: list[dict]):
    print(f"{'comms':>6} {'mean samples':>13} {'mean RMSE (g/kg)':>17}")
    for comms_enabled in (False, True):
        trials = [r for r in results if r["comms"] == comms_enabled]
        samples = sum(r["samples"] for r in trials) / len(trials)
        error = sum(r["rmse"] for r in trials) / len(trials)
        print(f"{str(comms_enabled):>6} {samples:>13.1f} {error:>17.2f}")


def main():
    warnings.filterwarnings("ignore", category=ConvergenceWarning)
    world = World(width=SIZE, height=SIZE, cell_size=1)
    results = [run_trial(seed, comms, world) for comms in (False, True) for seed in SEEDS]
    save_csv(results, RESULTS_DIR / "soil_mapping.csv")
    plotted = next(r for r in results if r["comms"] and r["seed"] == PLOTTED_SEED)
    plot_maps(plotted, RESULTS_DIR / "soil_map.png")
    print_summary(results)
    print(f"Results written to {RESULTS_DIR.resolve()}")


if __name__ == "__main__":
    main()
