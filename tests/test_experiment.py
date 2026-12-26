import csv

import pytest

from swarmlab.comms import Comms
from swarmlab.experiment import run_experiment, run_trial, save_csv
from swarmlab.metrics import Metrics
from swarmlab.scenario import create_random_robots
from swarmlab.simulation import Simulation
from swarmlab.world import World


@pytest.fixture
def world():
    return World(width=10, height=10, cell_size=1)


def trial(world, **overrides):
    params = dict(num_robots=10, comms_enabled=True, seed=42, world=world,
                  speed=1.0, comm_range=3.0, dt=1.0, max_steps=20, target=0.8)
    params.update(overrides)
    return run_trial(**params)


def test_same_parameters_give_same_result(world):
    assert trial(world) == trial(world)


def test_comms_increase_knowledge_but_not_coverage(world):
    with_comms = trial(world, comms_enabled=True)
    without_comms = trial(world, comms_enabled=False)
    assert with_comms["coverage"] == pytest.approx(without_comms["coverage"])
    assert with_comms["knowledge"] > without_comms["knowledge"]


def test_result_describes_the_trial(world):
    result = trial(world, num_robots=5, comms_enabled=False, seed=7)
    assert result["num_robots"] == 5
    assert result["comms"] is False
    assert result["seed"] == 7


def test_history_starts_at_time_zero_and_has_at_most_max_steps_plus_one_values(world):
    result = trial(world, max_steps=5, target=1.0)
    history = result["knowledge_history"]
    assert len(history) == 6
    assert history[0] == pytest.approx(1 / world.total_cells())
    assert history[-1] == pytest.approx(result["knowledge"])
    assert result["steps"] == 5


def test_trial_stops_as_soon_as_knowledge_target_is_reached(world):
    result = trial(world, max_steps=1000, comm_range=100.0, target=0.3)
    assert result["knowledge_time"] is not None
    assert result["steps"] < 1000
    assert result["knowledge_time"] == pytest.approx(result["steps"] * 1.0)
    assert len(result["knowledge_history"]) == result["steps"] + 1


def test_knowledge_time_is_none_when_target_is_not_reached(world):
    result = trial(world, max_steps=0)
    assert result["knowledge_time"] is None
    assert result["steps"] == 0


@pytest.mark.parametrize("max_steps", [-1, 1.5, None, True])
def test_invalid_max_steps_raises_value_error(world, max_steps):
    with pytest.raises(ValueError):
        trial(world, max_steps=max_steps)


def test_run_experiment_runs_every_combination(world):
    results = run_experiment([3, 4], seeds=[1, 2], world=world, max_steps=3)
    assert len(results) == 2 * 2 * 2
    combinations = {(r["num_robots"], r["comms"], r["seed"]) for r in results}
    assert combinations == {(n, c, s) for n in (3, 4) for c in (False, True) for s in (1, 2)}


def test_save_csv_writes_header_and_one_row_per_trial(world, tmp_path):
    results = run_experiment([3], seeds=[1, 2], world=world, max_steps=0)
    path = tmp_path / "out" / "experiment.csv"
    save_csv(results, path)

    with open(path, newline="") as file:
        rows = list(csv.DictReader(file))

    assert len(rows) == len(results)
    assert "knowledge_history" not in rows[0]
    assert rows[0]["num_robots"] == "3"
    assert rows[0]["knowledge_time"] == ""


def test_save_csv_writes_only_the_given_fields(tmp_path):
    path = tmp_path / "soil.csv"
    save_csv([{"seed": 0, "rmse": 1.5, "field": "not saved"}], path, fields=["seed", "rmse"])

    with open(path, newline="") as file:
        rows = list(csv.DictReader(file))

    assert rows == [{"seed": "0", "rmse": "1.5"}]


def test_frontier_strategy_runs_and_is_recorded(world):
    result = trial(world, strategy="frontier")
    assert result["strategy"] == "frontier"
    assert 0 < result["knowledge"] <= 1


def test_unknown_strategy_raises_value_error(world):
    with pytest.raises(ValueError):
        trial(world, strategy="spiral")


def test_small_battery_limits_the_knowledge(world):
    unlimited = run_trial(3, True, 0, world, max_steps=50, target=1.0)
    limited = run_trial(3, True, 0, world, max_steps=50, target=1.0, battery=2)
    assert limited["knowledge"] < unlimited["knowledge"]


def test_battery_with_frontier_robots_raises_value_error(world):
    with pytest.raises(ValueError):
        run_trial(3, True, 0, world, strategy="frontier", battery=10)


def test_trial_stops_once_every_battery_is_empty(world):
    trial = run_trial(3, True, 0, world, max_steps=1000, target=1.0, battery=5)
    assert trial["steps"] < 100


@pytest.mark.parametrize("seed", range(5))
def test_stopping_with_empty_batteries_does_not_change_the_knowledge(seed):
    big_world = World(width=20, height=20, cell_size=1)
    trial = run_trial(8, True, seed, big_world, comm_range=4.0, dt=0.1, max_steps=2000, target=1.0, battery=40)
    robots = create_random_robots(8, big_world, speed=1.0, seed=seed, battery=40)
    simulation = Simulation(big_world, robots, Comms(4.0), Metrics(), dt=0.1)
    for _ in range(1000):
        simulation.step()
    assert trial["steps"] < 1000
    assert trial["knowledge"] == simulation.metrics.knowledge


@pytest.mark.parametrize("seed", range(3))
def test_empty_batteries_do_not_cut_a_trial_with_message_loss_short(seed):
    big_world = World(width=20, height=20, cell_size=1)
    trial = run_trial(10, True, seed, big_world, dt=0.1, max_steps=2000, target=1.0, battery=40, loss_rate=0.95)
    robots = create_random_robots(10, big_world, speed=1.0, seed=seed, battery=40)
    simulation = Simulation(big_world, robots, Comms(3.0, loss_rate=0.95, seed=seed), Metrics(), dt=0.1)
    for _ in range(2000):
        simulation.step()
    assert trial["knowledge"] == simulation.metrics.knowledge


def test_trial_without_loss_rate_loses_no_message(world):
    result = trial(world)
    assert result["messages_sent"] > 0
    assert result["messages_lost"] == 0


def test_trial_that_loses_every_message_is_like_a_trial_without_comms(world):
    lossy = trial(world, loss_rate=1.0)
    silent = trial(world, comms_enabled=False)
    assert lossy["messages_lost"] == lossy["messages_sent"] > 0
    assert lossy["knowledge_history"] == silent["knowledge_history"]


def test_same_seed_gives_same_result_with_message_loss(world):
    assert trial(world, loss_rate=0.5) == trial(world, loss_rate=0.5)


def test_trial_seed_is_passed_to_the_message_loss(world, monkeypatch):
    seeds = []

    class RecordingComms(Comms):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            seeds.append(self.seed)

    monkeypatch.setattr("swarmlab.experiment.Comms", RecordingComms)
    trial(world, seed=7, loss_rate=0.5)
    assert seeds == [7]
