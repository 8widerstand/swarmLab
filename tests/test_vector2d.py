from dataclasses import FrozenInstanceError
from fractions import Fraction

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


@pytest.mark.parametrize("flag", [True, False])
def test_multiplying_by_a_bool_raises_type_error(flag):
    with pytest.raises(TypeError):
        Vector2D(1, 2) * flag
    with pytest.raises(TypeError):
        flag * Vector2D(1, 2)


def test_adding_a_number_raises_type_error():
    with pytest.raises(TypeError):
        Vector2D(1, 2) + 5


def test_scalar_on_the_left_multiplies_vector():
    assert 0.5 * Vector2D(2, 4) == Vector2D(1, 2)


@pytest.mark.parametrize("k", [3, 0.5, 0, -2, Fraction(1, 2)])
def test_multiplication_by_scalar_is_commutative(k):
    v = Vector2D(1.5, -2)
    assert k * v == v * k


def test_vector_times_vector_raises_type_error():
    with pytest.raises(TypeError):
        Vector2D(1, 2) * Vector2D(3, 4)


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


def test_subtracting_two_vectors():
    assert Vector2D(3, 4) - Vector2D(1, 1) == Vector2D(2, 3)


def test_subtracting_a_number_raises_type_error():
    with pytest.raises(TypeError):
        Vector2D(3, 4) - 1


def test_length_of_3_4_is_5():
    assert Vector2D(3, 4).length() == 5


def test_normalized_keeps_the_direction_with_length_one():
    v = Vector2D(3, 4).normalized()
    assert v.x == pytest.approx(0.6)
    assert v.y == pytest.approx(0.8)
    assert v.length() == pytest.approx(1)


def test_normalizing_the_zero_vector_raises_value_error():
    with pytest.raises(ValueError):
        Vector2D(0, 0).normalized()
