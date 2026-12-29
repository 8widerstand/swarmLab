import subprocess
import sys

import pytest

from swarmlab import __main__ as cli

SMALL = ["--size", "5", "--seeds", "2"]


@pytest.fixture
def calls(monkeypatch):
    recorded = []

    def fake_trial(num_robots, comms_enabled, seed, world, **params):
        recorded.append(dict(num_robots=num_robots, comms_enabled=comms_enabled, seed=seed, side=world.width, **params))
        return {"knowledge_time": 10.0 + seed, "knowledge": 0.8}

    monkeypatch.setattr(cli, "run_trial", fake_trial)
    return recorded


def fake_results(monkeypatch, times):
    results = iter([{"knowledge_time": time, "knowledge": 0.8 if time is not None else 0.5} for time in times])
    monkeypatch.setattr(cli, "run_trial", lambda *args, **params: next(results))


def test_default_values_match_the_communication_experiment(calls):
    cli.main([])
    assert [call["seed"] for call in calls] == [0, 1, 2, 3, 4]
    assert calls[0] == dict(num_robots=10, comms_enabled=True, seed=0, side=20, speed=1.0, comm_range=3.0, dt=0.1,
                            max_steps=2000, target=0.8, strategy="random", loss_rate=0.0)


def test_default_run_gives_the_time_published_in_the_readme(capsys):
    cli.main([])
    output = capsys.readouterr().out
    assert "5 of 5 runs" in output
    assert "Mean time: 71.4 time units" in output


def test_every_option_reaches_the_simulation(calls):
    cli.main(["--robots", "7", "--comm-range", "2.5", "--loss", "0.9", "--speed", "2", "--strategy", "frontier",
              "--size", "8", "--seeds", "1"])
    assert calls == [dict(num_robots=7, comms_enabled=True, seed=0, side=8, speed=2.0, comm_range=2.5, dt=0.1,
                          max_steps=2000, target=0.8, strategy="frontier", loss_rate=0.9)]


def test_settings_are_printed(calls, capsys):
    cli.main(["--robots", "50", "--loss", "0.9"])
    assert ("50 robots (random), comm range 3, speed 1, 90 % of the messages lost, 20 x 20 cells"
            in capsys.readouterr().out)


def test_one_robot_is_singular(calls, capsys):
    cli.main(["--robots", "1"])
    assert "1 robot (random)" in capsys.readouterr().out


def test_comm_range_0_switches_communication_off(calls, capsys):
    cli.main(["--comm-range", "0", "--loss", "0.5"])
    output = capsys.readouterr().out
    assert calls[0]["comms_enabled"] is False
    assert "no communication" in output
    assert "messages lost" not in output


def test_unlimited_comm_range_is_accepted(calls, capsys):
    cli.main(["--comm-range", "inf"])
    assert calls[0]["comm_range"] == float("inf")
    assert "unlimited comm range" in capsys.readouterr().out


def test_target_never_reached(monkeypatch, capsys):
    fake_results(monkeypatch, [None, None])
    cli.main(["--seeds", "2"])
    output = capsys.readouterr().out
    assert "80 % knowledge not reached in 200 time units (0 of 2 runs)" in output
    assert "Mean knowledge at the end: 50 %" in output
    assert "Mean time" not in output


def test_mean_time_covers_only_the_runs_that_reached_the_target(monkeypatch, capsys):
    fake_results(monkeypatch, [10.0, None, 20.0])
    cli.main(["--seeds", "3"])
    output = capsys.readouterr().out
    assert "80 % knowledge reached in 2 of 3 runs" in output
    assert "Mean time of the runs that reached it: 15.0 time units" in output


@pytest.mark.parametrize("strategy", ["random", "frontier"])
def test_both_strategies_run(strategy, capsys):
    cli.main(["--robots", "3", "--strategy", strategy, *SMALL])
    assert "2 of 2 runs" in capsys.readouterr().out


@pytest.mark.parametrize("option, value", [
    ("--robots", "0"), ("--robots", "-3"), ("--robots", "2.5"),
    ("--seeds", "0"), ("--size", "0"),
    ("--loss", "1.5"), ("--loss", "-0.1"), ("--loss", "nan"),
    ("--comm-range", "-1"), ("--comm-range", "nan"),
    ("--speed", "0"), ("--speed", "-1"), ("--speed", "nan"), ("--speed", "inf"),
    ("--speed", "10.1"), ("--speed", "60"),
    ("--strategy", "clever"),
])
def test_impossible_value_gives_a_clear_message(option, value, calls, capsys):
    with pytest.raises(SystemExit) as error:
        cli.main([f"{option}={value}"])
    assert error.value.code == 2
    assert option in capsys.readouterr().err
    assert calls == []


def test_speed_that_would_skip_cells_is_refused_with_the_reason(calls, capsys):
    with pytest.raises(SystemExit):
        cli.main(["--speed", "60"])
    assert "60 is more than 10, so robots would skip cells" in capsys.readouterr().err


def test_speed_of_one_cell_per_step_is_accepted(calls):
    cli.main(["--speed", "10"])
    assert calls[0]["speed"] == 10


def test_error_raised_by_the_simulation_gives_a_clear_message(capsys):
    with pytest.raises(SystemExit) as error:
        cli.main(["--speed", "9", "--size", "1"])
    assert error.value.code == 2
    assert "reduce its speed" in capsys.readouterr().err


def test_help_explains_every_option(capsys):
    with pytest.raises(SystemExit) as end:
        cli.main(["--help"])
    assert end.value.code == 0
    output = capsys.readouterr().out
    for option in ("--robots", "--comm-range", "--loss", "--speed", "--strategy", "--size", "--seeds"):
        assert option in output
    assert "80 % of the map" in " ".join(output.split())


def test_command_runs_as_a_module():
    result = subprocess.run([sys.executable, "-m", "swarmlab", "--robots", "3", *SMALL],
                            capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    assert "2 of 2 runs" in result.stdout
