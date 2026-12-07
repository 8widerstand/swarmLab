import math
import numbers
from dataclasses import dataclass


@dataclass(frozen=True)
class Vector2D:

    x: float
    y: float

    def __add__(self, other):
        if not isinstance(other, Vector2D):
            return NotImplemented
        return Vector2D(self.x + other.x, self.y + other.y)

    def __mul__(self, k):
        if not isinstance(k, numbers.Real) or isinstance(k, bool):
            return NotImplemented
        return Vector2D(self.x * k, self.y * k)

    def __rmul__(self, k):
        return self.__mul__(k)

    def distance_to(self, other):
        return math.hypot(self.x - other.x, self.y - other.y)
