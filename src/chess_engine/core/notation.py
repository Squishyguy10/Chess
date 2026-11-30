from .move import Move
from .position import Piece


PROMOTION_LETTERS: dict[int, str] = {
    Piece.KNIGHT: "n",
    Piece.BISHOP: "b",
    Piece.ROOK: "r",
    Piece.QUEEN: "q"
}


def square_name(square: tuple[int, int]) -> str:
    row, col = square
    if not (0 <= row < 8 and 0 <= col < 8):
        raise ValueError(f"Invalid square: {square}")
    return f"{'abcdefgh'[col]}{8 - row}"

def move_to_uci(move: Move) -> str:
    text = square_name(move.from_square) + square_name(move.to_square)
    if move.promotion is not None:
        if move.promotion not in PROMOTION_LETTERS:
            raise ValueError(f"Invalid promotion piece: {move.promotion}")
        text += PROMOTION_LETTERS[move.promotion]
    return text