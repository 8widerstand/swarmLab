from pathlib import Path

import numpy as np
import pytest

from swarmlab.cell import Cell
from swarmlab.soil import back_transform, block_mean, estimate_map, make_soil_field, rmse, samples_from_cells


FEW_SAMPLES_WARNING = pytest.mark.filterwarnings("ignore::sklearn.exceptions.ConvergenceWarning")

FIELD = np.array([[10.0, 11.0, 12.0],
                  [13.0, 14.0, 15.0]])


def test_field_has_requested_shape():
    assert make_soil_field(5, 8, seed=0).shape == (5, 8)


def test_field_values_are_positive():
    assert (make_soil_field(20, 20, seed=0) > 0).all()


def test_same_seed_gives_same_field():
    assert np.array_equal(make_soil_field(20, 20, seed=1), make_soil_field(20, 20, seed=1))


def test_different_seeds_give_different_fields():
    assert not np.array_equal(make_soil_field(20, 20, seed=1), make_soil_field(20, 20, seed=2))


def test_small_field_does_not_crash():
    assert make_soil_field(3, 3, seed=0).shape == (3, 3)


def test_x_has_one_row_col_line_per_cell():
    X, _ = samples_from_cells({Cell(1, 2), Cell(0, 1)}, FIELD)
    assert X.shape == (2, 2)


def test_y_is_the_field_value_of_each_cell():
    X, y = samples_from_cells({Cell(1, 2), Cell(0, 1), Cell(1, 0)}, FIELD)
    for (row, col), value in zip(X.astype(int), y):
        assert value == FIELD[row, col]


def test_cells_are_sorted_by_row_then_col():
    X, y = samples_from_cells([Cell(1, 2), Cell(0, 1), Cell(0, 0)], FIELD)
    assert X.tolist() == [[0, 0], [0, 1], [1, 2]]
    assert y.tolist() == [10.0, 11.0, 15.0]


@pytest.mark.parametrize("cell", [Cell(-1, 0), Cell(0, -1), Cell(2, 0), Cell(0, 3)])
def test_cell_outside_the_field_raises_value_error(cell):
    with pytest.raises(ValueError):
        samples_from_cells({cell}, FIELD)


def test_no_cells_gives_empty_arrays():
    X, y = samples_from_cells(set(), FIELD)
    assert X.shape == (0, 2)
    assert y.shape == (0,)


@FEW_SAMPLES_WARNING
def test_estimate_has_the_shape_of_the_field():
    X = np.array([[0.0, 0.0], [5.0, 5.0], [9.0, 2.0]])
    y = np.array([10.0, 20.0, 15.0])
    mean, std = estimate_map(X, y, rows=10, cols=8)
    assert mean.shape == (10, 8)
    assert std.shape == (10, 8)


def test_estimate_matches_the_field_at_sampled_cells():
    field = make_soil_field(20, 20, seed=0)
    cells = np.random.default_rng(0).choice(400, size=150, replace=False)
    rows, cols = cells // 20, cells % 20
    X = np.column_stack([rows, cols]).astype(float)
    mean, _ = estimate_map(X, field[rows, cols], 20, 20)
    assert mean[rows, cols] == pytest.approx(field[rows, cols], abs=1.0)


@FEW_SAMPLES_WARNING
def test_uncertainty_is_lower_at_a_sample_than_far_away():
    X = np.array([[0.0, 0.0], [1.0, 0.0], [0.0, 1.0]])
    y = np.array([10.0, 11.0, 10.5])
    _, std = estimate_map(X, y, rows=20, cols=20)
    assert std[0, 0] < std[19, 19]


@FEW_SAMPLES_WARNING
def test_more_samples_give_a_better_map():
    field = make_soil_field(20, 20, seed=0)
    rng = np.random.default_rng(0)

    def error_with(n):
        cells = rng.choice(400, size=n, replace=False)
        rows, cols = cells // 20, cells % 20
        X = np.column_stack([rows, cols]).astype(float)
        mean, _ = estimate_map(X, field[rows, cols], 20, 20)
        return rmse(mean, field)

    assert error_with(150) < error_with(10)


def test_estimate_without_samples_raises_value_error():
    with pytest.raises(ValueError):
        estimate_map(np.empty((0, 2)), np.empty(0), rows=5, cols=5)


def test_rmse_of_identical_maps_is_zero():
    a = np.array([[1.0, 2.0], [3.0, 4.0]])
    assert rmse(a, a) == 0.0


def test_rmse_matches_hand_computed_value():
    estimate = np.array([12.0, 14.0, 13.0])
    truth = np.array([10.0, 14.0, 15.0])
    assert rmse(estimate, truth) == pytest.approx(np.sqrt(8 / 3))


def test_rmse_with_different_shapes_raises_value_error():
    with pytest.raises(ValueError):
        rmse(np.zeros((2, 2)), np.zeros((3, 3)))


def test_back_transform_of_zero_is_zero():
    assert back_transform(0) == 0


def test_back_transform_of_ten_is_e_minus_one():
    assert back_transform(10) == pytest.approx(np.e - 1)


def test_back_transform_works_on_an_array():
    raw = np.array([[0, 10], [20, 30]])
    assert back_transform(raw) == pytest.approx(np.expm1(np.array([[0, 1], [2, 3]])))


def test_block_mean_averages_each_block():
    array = np.array([[1, 3, 5, 7],
                      [2, 4, 6, 8],
                      [9, 11, 13, 15],
                      [10, 12, 14, 16]], dtype=float)
    assert block_mean(array, 2).tolist() == [[2.5, 6.5], [10.5, 14.5]]


def test_block_mean_with_factor_one_keeps_the_array():
    array = np.array([[1.0, 2.0], [3.0, 4.0]])
    assert block_mean(array, 1).tolist() == array.tolist()


@pytest.mark.parametrize("factor", [0, -2, True, 1.5])
def test_block_mean_with_invalid_factor_raises_value_error(factor):
    with pytest.raises(ValueError):
        block_mean(np.zeros((4, 4)), factor)


@pytest.mark.parametrize("shape", [(5, 4), (4, 5)])
def test_block_mean_with_shape_not_a_multiple_raises_value_error(shape):
    with pytest.raises(ValueError):
        block_mean(np.zeros(shape), 2)


def test_committed_isdasoil_window_is_valid():
    raw = np.load(Path(__file__).resolve().parent.parent / "data" / "isdasoil_ethiopia_raw.npy")
    assert raw.shape == (60, 60)
    assert raw.dtype == np.uint8
    assert raw.min() >= 26
    assert raw.max() <= 32
