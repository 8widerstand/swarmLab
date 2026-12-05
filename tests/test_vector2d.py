from dataclasses import FrozenInstanceError

import pytest

from swarmlab.vector2d import Vector2D


def test_add_returns_sum_of_vectors():
    a = Vector2D(1, 2)
    b = Vector2D(3, 4)
    result = a + b
    assert result == Vector2D(4, 6)


def test_multiply_by_scalar():
    a = Vector2D(2, 2)
    scalar = 0.5
    result = a * scalar
    assert result == Vector2D(1, 1)


def test_distance_to():
    a = Vector2D(0, 0)
    b = Vector2D(3, 4)
    distance = a.distance_to(b)
    assert distance == 5.0


def test_equal_vectors():
    assert Vector2D(1, 2) == Vector2D(1, 2)


def test_operations_do_not_modify_original():
    a = Vector2D(1, 2)
    b = Vector2D(3, 4)
    a + b
    assert a == Vector2D(1, 2)


def test_vector_is_not_equal_to_other_type():
    assert Vector2D(1, 2) != 5


def test_equal_vectors_count_once_in_a_set():
    assert len({Vector2D(1, 2), Vector2D(1, 2)}) == 1


def test_vector_cannot_be_modified():
    v = Vector2D(1, 2)
    with pytest.raises(FrozenInstanceError):
        v.x = 5
