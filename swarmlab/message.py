from dataclasses import dataclass

from swarmlab.cell import Cell


@dataclass(frozen=True)
class Message:
    sender_id: int
    cells: frozenset[Cell]
