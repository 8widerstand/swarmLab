import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from sklearn.exceptions import ConvergenceWarning

from swarmlab.comms import Comms
from swarmlab.experiment import save_csv
from swarmlab.metrics import Metrics
from swarmlab.progress import progress
from swarmlab.scenario import create_random_robots
from swarmlab.simulation import Simulation
from swarmlab.soil import back_transform, block_mean, estimate_map, make_soil_field, rmse, samples_from_cells
from swarmlab.world import World

ISDASOIL_PATH = Path(__file__).resolve().parent.parent / "data" / "isdasoil_ethiopia_raw.npy"
RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
SIZE = 20
NUM_ROBOTS = 10
SEEDS = [0, 1, 2, 3, 4]
STEPS = 200
DT = 0.1
PLOTTED_SEED = 0


def explore(seed: int, comms_enabled: bool, world: World) -> set:
    robots = create_random_robots(NUM_ROBOTS, world, speed=1.0, seed=seed)
    simulation = Simulation(world, robots, Comms(3.0, enabled=comms_enabled), Metrics(), dt=DT)
    for _ in range(STEPS):
        simulation.step()
    return robots[0].mapped_cells


def run_trial(seed: int, comms_enabled: bool, world: World, field: np.ndarray) -> dict:
    X, y = samples_from_cells(explore(seed, comms_enabled, world), field)
    mean, std = estimate_map(X, y, SIZE, SIZE)
    return {"comms": comms_enabled, "seed": seed, "samples": len(y), "rmse": rmse(mean, field),
            "baseline_rmse": float(field.std()),
            "field": field, "mean": mean, "std": std, "X": X}


def plot_maps(trial: dict, path: Path, label: str):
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
    fig.suptitle(f"{label}: soil map known by robot 0, {NUM_ROBOTS} robots {comms} comms, "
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
    baseline = sum(r["baseline_rmse"] for r in results) / len(results)
    print(f"mean RMSE when guessing the field mean everywhere: {baseline:.2f} g/kg")


def run_case(fields: dict, world: World, csv_name: str, png_name: str, label: str):
    trials = [(seed, comms) for comms in (False, True) for seed in SEEDS]
    results = (run_trial(seed, comms, world, fields[seed]) for seed, comms in trials)
    results = list(progress(results, len(trials), label))
    save_csv(results, RESULTS_DIR / csv_name, fields=["comms", "seed", "samples", "rmse", "baseline_rmse"])
    plotted = next(r for r in results if r["comms"] and r["seed"] == PLOTTED_SEED)
    plot_maps(plotted, RESULTS_DIR / png_name, label)
    print(csv_name)
    print_summary(results)


def load_isdasoil_field() -> np.ndarray:
    raw = np.load(ISDASOIL_PATH)
    factor = raw.shape[0] // SIZE
    if factor < 1 or raw.shape != (SIZE * factor, SIZE * factor):
        raise ValueError(f"The iSDAsoil window {raw.shape} cannot be averaged into {SIZE} x {SIZE} cells")
    return block_mean(back_transform(raw), factor)


def main():
    warnings.filterwarnings("ignore", category=ConvergenceWarning)
    world = World(width=SIZE, height=SIZE, cell_size=1)
    synthetic = {seed: make_soil_field(SIZE, SIZE, seed) for seed in SEEDS}
    real = load_isdasoil_field()
    run_case(synthetic, world, "soil_mapping.csv", "soil_map.png", "Synthetic field")
    run_case({seed: real for seed in SEEDS}, world, "soil_mapping_isdasoil.csv", "soil_map_isdasoil.png", "iSDAsoil, Holeta")
    print(f"Results written to {RESULTS_DIR.resolve()}")


if __name__ == "__main__":
    main()
