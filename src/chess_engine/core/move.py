from dataclasses import dataclass


@dataclass(frozen=True)
class Move:
    from_square: tuple[int, int]
    to_square: tuple[int, int]
    promotion: int | None = None  # Positive piece type, for either color.

