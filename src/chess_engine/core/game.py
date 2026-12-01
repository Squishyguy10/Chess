from .position import Position
from .move import Move
from .rules import legal_moves


class Game:
    def __init__(self):
        self.position = Position()
        self.moves: list[Move] = []

    def play_move(self, move: Move) -> None:
        """Validate a move, update the position, and record successful play."""
        if move not in legal_moves(self.position, move.from_square):
            raise ValueError(f"Illegal move: {move}")

        self.position.apply_move_unchecked(move)
        self.moves.append(move)
