import argparse
import math

from swarmlab.experiment import run_trial
from swarmlab.progress import progress
from swarmlab.world import World

DT = 0.1
MAX_STEPS = 2000
TARGET = 0.8
MAX_SPEED = 1 / DT


def positive_int(text: str) -> int:
    try:
        value = int(text)
    except ValueError:
        value = 0
    if value < 1:
        raise argparse.ArgumentTypeError(f"{text} is not a whole number greater than 0")
    return value


def speed(text: str) -> float:
    value = _to_float(text)
    if not 0 < value < math.inf:
        raise argparse.ArgumentTypeError(f"{text} is not a number greater than 0")
    if value > MAX_SPEED:
        raise argparse.ArgumentTypeError(f"{text} is more than {MAX_SPEED:g}, so robots would skip cells")
    return value


def distance(text: str) -> float:
    value = _to_float(text)
    if not value >= 0:
        raise argparse.ArgumentTypeError(f"{text} is not 0 or a positive number")
    return value


def share(text: str) -> float:
    value = _to_float(text)
    if not 0 <= value <= 1:
        raise argparse.ArgumentTypeError(f"{text} is not between 0 and 1")
    return value


def _to_float(text: str) -> float:
    try:
        return float(text)
    except ValueError:
        return math.nan


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m swarmlab",
        description=f"Simulate a swarm and measure the mean time until each robot knows, on average, "
                    f"{100 * TARGET:g} % of the map.",
        epilog=f"Each run stops after {MAX_STEPS * DT:g} time units at the latest, with steps of {DT} time units.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("--robots", type=positive_int, default=10, metavar="N", help="number of robots")
    parser.add_argument("--comm-range", type=distance, default=3.0, metavar="CELLS",
                        help="communication range in cells; 0 for no communication, inf for unlimited")
    parser.add_argument("--loss", type=share, default=0.0, metavar="SHARE",
                        help="share of the messages lost, from 0 to 1")
    parser.add_argument("--speed", type=speed, default=1.0, metavar="SPEED",
                        help=f"speed in cells per time unit, at most {MAX_SPEED:g}")
    parser.add_argument("--strategy", choices=["random", "frontier"], default="random",
                        help="random: straight lines; frontier: towards the nearest unknown cell")
    parser.add_argument("--size", type=positive_int, default=20, metavar="CELLS",
                        help="side of the square world in cells")
    parser.add_argument("--seeds", type=positive_int, default=5, metavar="N",
                        help="number of runs, each with other start positions")
    return parser


def describe(options: argparse.Namespace) -> str:
    if options.comm_range == 0:
        radio = "no communication"
    elif options.comm_range == math.inf:
        radio = "unlimited comm range"
    else:
        radio = f"comm range {options.comm_range:g}"
    noun = "robot" if options.robots == 1 else "robots"
    parts = [f"{options.robots} {noun} ({options.strategy})", radio, f"speed {options.speed:g}"]
    if options.comm_range > 0:
        parts.append(f"{100 * options.loss:g} % of the messages lost")
    parts.append(f"{options.size} x {options.size} cells")
    return ", ".join(parts)


def run(options: argparse.Namespace) -> list[dict]:
    world = World(options.size, options.size, 1)
    trials = (run_trial(options.robots, options.comm_range > 0, seed, world, speed=options.speed,
                        comm_range=options.comm_range, dt=DT, max_steps=MAX_STEPS, target=TARGET,
                        strategy=options.strategy, loss_rate=options.loss) for seed in range(options.seeds))
    return list(progress(trials, options.seeds, "Simulating runs"))


def summarize(results: list[dict]) -> str:
    goal = f"{100 * TARGET:g} % knowledge"
    times = [result["knowledge_time"] for result in results if result["knowledge_time"] is not None]
    if not times:
        knowledge = sum(result["knowledge"] for result in results) / len(results)
        return (f"{goal} not reached in {MAX_STEPS * DT:g} time units (0 of {len(results)} runs)\n"
                f"Mean knowledge at the end: {100 * knowledge:.0f} %")
    label = "Mean time" if len(times) == len(results) else "Mean time of the runs that reached it"
    return (f"{goal} reached in {len(times)} of {len(results)} runs\n"
            f"{label}: {sum(times) / len(times):.1f} time units")


def main(argv: list[str] | None = None):
    parser = create_parser()
    options = parser.parse_args(argv)
    print(describe(options), flush=True)
    try:
        results = run(options)
    except ValueError as error:
        parser.error(str(error))
    print(summarize(results))


if __name__ == "__main__":
    main()
