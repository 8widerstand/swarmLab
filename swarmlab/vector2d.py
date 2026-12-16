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

    def __sub__(self, other):
        if not isinstance(other, Vector2D):
            return NotImplemented
        return Vector2D(self.x - other.x, self.y - other.y)

    def distance_to(self, other):
        return math.hypot(self.x - other.x, self.y - other.y)

    def length(self):
        return math.hypot(self.x, self.y)

    def normalized(self):
        length = self.length()
        if length == 0:
            raise ValueError("Cannot normalize the zero vector")
        return Vector2D(self.x / length, self.y / length)
