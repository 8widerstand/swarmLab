import io

import pytest

from swarmlab.experiment import run_experiment
from swarmlab.progress import progress
from swarmlab.world import World


class Terminal(io.StringIO):
    def isatty(self):
        return True


def test_progress_yields_every_item_in_order():
    assert list(progress(iter("abc"), total=3, label="Letters", stream=Terminal())) == ["a", "b", "c"]


def test_progress_goes_from_0_to_100_percent():
    terminal = Terminal()
    list(progress(range(4), total=4, label="Designs", stream=terminal))
    updates = terminal.getvalue().split("\r")[1:]
    assert len(updates) == 5
    assert "0/4" in updates[0] and "0 %" in updates[0]
    assert "2/4" in updates[2] and "50 %" in updates[2]
    assert "4/4" in updates[4] and "100 %" in updates[4]
    assert terminal.getvalue().endswith("\n")


def test_progress_is_silent_when_the_output_is_not_a_terminal():
    stream = io.StringIO()
    assert list(progress(range(3), total=3, label="Designs", stream=stream)) == [0, 1, 2]
    assert stream.getvalue() == ""


def test_progress_ends_the_line_when_the_loop_is_interrupted():
    terminal = Terminal()
    items = progress(range(3), total=3, label="Designs", stream=terminal)
    next(items)
    items.close()
    assert terminal.getvalue().endswith("\n")


def test_progress_without_items_does_not_fail():
    assert list(progress([], total=0, label="Designs", stream=Terminal())) == []


@pytest.mark.parametrize("show_progress", [False, True])
def test_run_experiment_shows_progress_only_when_asked(monkeypatch, show_progress):
    terminal = Terminal()
    monkeypatch.setattr("sys.stderr", terminal)
    results = run_experiment([2], [0, 1], World(5, 5, 1), show_progress=show_progress, max_steps=2)
    assert len(results) == 4
    assert ("4/4" in terminal.getvalue()) == show_progress
