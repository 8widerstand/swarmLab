import math
import random

import pytest

from swarmlab.codesign import (Design, battery_capacity, cost, crossover, evolve, is_feasible, mutate, random_design,
                               score, tournament)


def distance_to_7_3(design):
    return abs(design.num_robots - 7) + abs(design.comm_range - 3) + abs(design.speed - 1) \
        + abs(design.battery - 1)


@pytest.mark.parametrize("num_robots, comm_range", [(10, 5), (2, 0), (20, 8)])
def test_valid_design_is_accepted(num_robots, comm_range):
    design = Design(num_robots, comm_range)
    assert (design.num_robots, design.comm_range) == (num_robots, comm_range)


@pytest.mark.parametrize("num_robots, comm_range", [
    (21, 0), (1, 3), (50, 3), (True, 3), ("a", 3), (5.0, 3),
    (5, 9), (5, -1), (5, 2.5), (5, True),
])
def test_invalid_design_raises_value_error(num_robots, comm_range):
    with pytest.raises(ValueError):
        Design(num_robots, comm_range)


def test_speed_defaults_to_1():
    assert Design(10, 5).speed == 1


@pytest.mark.parametrize("speed", [1, 2, 3])
def test_valid_speed_is_accepted(speed):
    assert Design(10, 2, speed).speed == speed


@pytest.mark.parametrize("speed", [0, 4, -1, 1.5, 2.0, True, "2"])
def test_invalid_speed_raises_value_error(speed):
    with pytest.raises(ValueError):
        Design(10, 2, speed)


def test_battery_defaults_to_1():
    assert Design(10, 5, 2).battery == 1


@pytest.mark.parametrize("battery", [0, 4, -1, 1.5, 2.0, True, "2"])
def test_invalid_battery_raises_value_error(battery):
    with pytest.raises(ValueError):
        Design(10, 2, 1, battery)


@pytest.mark.parametrize("battery, cells", [(1, 40), (2, 80), (3, 120)])
def test_battery_capacity_is_40_cells_per_level(battery, cells):
    assert battery_capacity(Design(10, 2, 1, battery)) == cells


def test_cost_grows_with_the_battery():
    assert cost(Design(6, 4, 2, 1)) == pytest.approx(19.8)
    assert cost(Design(5, 4, 2, 3)) == pytest.approx(19.5)


def test_cost_grows_with_robots_and_range():
    assert cost(Design(10, 5)) == pytest.approx(20.0)
    assert cost(Design(20, 0)) == pytest.approx(20.0)
    assert cost(Design(4, 8)) == pytest.approx(10.4)


def test_cost_grows_with_the_square_of_the_speed():
    assert cost(Design(14, 2, 1)) == pytest.approx(19.6)
    assert cost(Design(6, 2, 2)) == pytest.approx(17.4)
    assert cost(Design(4, 0, 3)) == pytest.approx(20.0)


def test_faster_robots_can_go_over_the_budget():
    assert is_feasible(Design(3, 2, 3), budget=20)
    assert not is_feasible(Design(4, 2, 3), budget=20)


def test_design_at_the_budget_is_feasible():
    assert is_feasible(Design(10, 5), budget=20)


def test_design_over_the_budget_is_not_feasible():
    assert not is_feasible(Design(11, 5), budget=20)


def test_random_design_stays_within_bounds():
    rng = random.Random(0)
    designs = [random_design(rng) for _ in range(1000)]
    assert {d.num_robots for d in designs} == set(range(2, 21))
    assert {d.comm_range for d in designs} == set(range(0, 9))
    assert {d.speed for d in designs} == {1, 2, 3}
    assert {d.battery for d in designs} == {1, 2, 3}


def test_crossover_takes_each_gene_from_a_parent():
    rng = random.Random(0)
    children = {crossover(Design(10, 2, 1, 1), Design(4, 7, 3, 2), rng) for _ in range(1000)}
    assert children == {Design(n, r, s, b) for n in (10, 4) for r in (2, 7) for s in (1, 3) for b in (1, 2)}


@pytest.mark.parametrize("design", [Design(2, 0, 1, 1), Design(20, 8, 3, 3), Design(10, 4, 2, 2)])
def test_mutate_stays_within_bounds(design):
    rng = random.Random(0)
    for _ in range(1000):
        mutated = mutate(design, rng, rate=1.0)
        assert abs(mutated.num_robots - design.num_robots) <= 1
        assert abs(mutated.comm_range - design.comm_range) <= 1
        assert abs(mutated.speed - design.speed) <= 1
        assert abs(mutated.battery - design.battery) <= 1


def test_mutate_changes_the_speed():
    rng = random.Random(0)
    speeds = {mutate(Design(10, 4, 2), rng, rate=1.0).speed for _ in range(200)}
    assert speeds == {1, 3}


def test_mutate_changes_the_battery():
    rng = random.Random(0)
    batteries = {mutate(Design(10, 4, 2, 2), rng, rate=1.0).battery for _ in range(200)}
    assert batteries == {1, 3}


def test_mutate_with_rate_zero_keeps_the_design():
    rng = random.Random(0)
    assert all(mutate(Design(10, 4), rng, rate=0.0) == Design(10, 4) for _ in range(100))


def test_mutate_returns_a_new_design():
    design = Design(10, 4)
    mutate(design, random.Random(0), rate=1.0)
    assert design == Design(10, 4)


def test_tournament_with_whole_population_returns_the_best():
    population = [Design(5, 1), Design(7, 3), Design(12, 0), Design(3, 8)]
    fitnesses = [6, 0, 11, 9]
    rng = random.Random(0)
    for _ in range(20):
        assert tournament(population, fitnesses, rng, k=4) == Design(7, 3)


def test_tournament_returns_the_best_of_the_drawn_designs():
    population = [Design(5, 1), Design(7, 3), Design(12, 0), Design(3, 8)]
    fitnesses = [6, 0, 11, 9]
    rng = random.Random(0)
    for _ in range(100):
        winner = tournament(population, fitnesses, rng, k=2)
        assert winner != Design(12, 0)


def test_score_of_a_design_over_the_budget_is_infinite():
    assert score(Design(20, 8), distance_to_7_3, budget=20) == math.inf


def test_score_of_a_feasible_design_is_its_fitness():
    assert score(Design(8, 3), distance_to_7_3, budget=20) == 1


@pytest.mark.parametrize("seed", [0, 1, 2, 3, 4])
def test_evolve_finds_the_known_optimum(seed):
    best, best_fitness, _ = evolve(distance_to_7_3, budget=20, pop_size=12, generations=10, seed=seed)
    assert best == Design(7, 3)
    assert best_fitness == 0


def test_history_never_gets_worse():
    _, _, history = evolve(distance_to_7_3, budget=20, pop_size=12, generations=10, seed=0)
    assert len(history) == 10
    assert all(later <= earlier for earlier, later in zip(history, history[1:]))


def test_same_seed_gives_the_same_result():
    first = evolve(distance_to_7_3, budget=20, pop_size=12, generations=10, seed=3)
    second = evolve(distance_to_7_3, budget=20, pop_size=12, generations=10, seed=3)
    assert first == second


def test_best_design_is_never_over_the_budget():
    def more_is_better(design):
        return -design.num_robots - design.comm_range

    best, best_fitness, _ = evolve(more_is_better, budget=20, pop_size=12, generations=15, seed=0)
    assert is_feasible(best, budget=20)
    assert best_fitness != math.inf


@pytest.mark.parametrize("k", [0, 5])
def test_tournament_with_invalid_k_raises_value_error(k):
    population = [Design(5, 1), Design(7, 3), Design(12, 0), Design(3, 8)]
    with pytest.raises(ValueError):
        tournament(population, [6, 0, 11, 9], random.Random(0), k=k)


def test_evolve_with_a_population_smaller_than_the_tournament_raises_value_error():
    with pytest.raises(ValueError):
        evolve(distance_to_7_3, budget=20, pop_size=2, generations=5, seed=0)


def test_evolve_without_any_feasible_design_raises_value_error():
    with pytest.raises(ValueError):
        evolve(distance_to_7_3, budget=1, pop_size=12, generations=5, seed=0)


@pytest.mark.parametrize("seed", [0, 1, 2, 3, 4])
def test_evolve_with_a_high_mutation_rate_still_finds_the_known_optimum(seed):
    best, _, _ = evolve(distance_to_7_3, budget=20, pop_size=12, generations=25, seed=seed, mutation_rate=0.6)
    assert best == Design(7, 3)


def test_design_costing_exactly_a_decimal_budget_is_feasible():
    assert is_feasible(Design(4, 7), budget=9.6)


@pytest.mark.parametrize("mutation_rate", [-0.1, 1.5, 6, True])
def test_evolve_with_invalid_mutation_rate_raises_value_error(mutation_rate):
    with pytest.raises(ValueError):
        evolve(distance_to_7_3, budget=20, pop_size=12, generations=5, seed=0, mutation_rate=mutation_rate)


def test_evolve_scores_each_design_only_once():
    calls = []

    def counted(design):
        calls.append(design)
        return distance_to_7_3(design)

    evolve(counted, budget=20, pop_size=12, generations=10, seed=0)
    assert len(calls) == len(set(calls))


@pytest.mark.parametrize("seed", range(20))
def test_evolve_with_a_tight_budget_returns_a_feasible_design(seed):
    best, best_fitness, _ = evolve(distance_to_7_3, budget=4, pop_size=12, generations=5, seed=seed)
    assert is_feasible(best, budget=4)
    assert best_fitness != math.inf
