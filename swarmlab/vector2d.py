import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Vector2D:

    x: float
    y: float

    def __add__(self, other):
        return Vector2D(self.x + other.x, self.y + other.y)

    def __mul__(self, k):
        return Vector2D(self.x * k, self.y * k)

    def distance_to(self, other):
        return math.hypot(self.x - other.x, self.y - other.y)
