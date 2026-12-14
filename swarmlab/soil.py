from collections.abc import Iterable

import numpy as np
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import RBF, WhiteKernel

from swarmlab.cell import Cell


def make_soil_field(rows: int, cols: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    rows_idx, cols_idx = np.meshgrid(np.arange(rows), np.arange(cols), indexing="ij")

    field = np.full((rows, cols), 10.0)
    for _ in range(3):
        cy = rng.uniform(0, rows)
        cx = rng.uniform(0, cols)
        amplitude = rng.uniform(5, 15)
        width = rng.uniform(2, max(2.0, max(rows, cols) / 3))
        distance2 = (rows_idx - cy) ** 2 + (cols_idx - cx) ** 2
        field += amplitude * np.exp(-distance2 / (2 * width ** 2))

    return field


def samples_from_cells(cells: Iterable[Cell], field: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    ordered = sorted(cells, key=lambda cell: (cell.row, cell.col))
    rows, cols = field.shape
    for cell in ordered:
        if not (0 <= cell.row < rows and 0 <= cell.col < cols):
            raise ValueError(f"{cell} is outside the field of shape {field.shape}")
    X = np.array([[cell.row, cell.col] for cell in ordered], dtype=float).reshape(-1, 2)
    y = np.array([field[cell.row, cell.col] for cell in ordered], dtype=float)
    return X, y


def estimate_map(X: np.ndarray, y: np.ndarray, rows: int, cols: int) -> tuple[np.ndarray, np.ndarray]:
    if len(X) == 0:
        raise ValueError("At least one sample is needed to estimate the map")
    kernel = (RBF(length_scale=5.0, length_scale_bounds=(1.0, 100.0))
              + WhiteKernel(noise_level=0.01, noise_level_bounds=(1e-8, 1.0)))
    gp = GaussianProcessRegressor(kernel=kernel, normalize_y=True)
    gp.fit(X, y)

    rows_idx, cols_idx = np.meshgrid(np.arange(rows), np.arange(cols), indexing="ij")
    grid = np.column_stack([rows_idx.ravel(), cols_idx.ravel()])
    mean, std = gp.predict(grid, return_std=True)
    return mean.reshape(rows, cols), std.reshape(rows, cols)


def rmse(estimate: np.ndarray, truth: np.ndarray) -> float:
    if estimate.shape != truth.shape:
        raise ValueError(f"Shapes differ: {estimate.shape} vs {truth.shape}")
    return float(np.sqrt(np.mean((estimate - truth) ** 2)))


def back_transform(raw: float | np.ndarray) -> float | np.ndarray:
    return np.expm1(raw / 10)


def block_mean(array: np.ndarray, factor: int) -> np.ndarray:
    if not isinstance(factor, int) or isinstance(factor, bool) or factor < 1:
        raise ValueError(f"factor must be a positive integer, got {factor!r}")
    if array.shape[0] % factor != 0 or array.shape[1] % factor != 0:
        raise ValueError(f"Shape {array.shape} is not a multiple of {factor}")
    rows = array.shape[0] // factor
    cols = array.shape[1] // factor
    return array.reshape(rows, factor, cols, factor).mean(axis=(1, 3))
