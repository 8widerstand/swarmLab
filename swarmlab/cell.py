from dataclasses import dataclass


@dataclass(frozen=True)
class Cell:
    """A grid cell. Frozen (immutable) because cells are stored in sets."""
    row: int
    col: int
