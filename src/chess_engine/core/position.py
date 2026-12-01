from enum import IntEnum
import numpy as np

from .move import Move


class Piece(IntEnum):
    EMPTY = 0
    PAWN = 1
    KNIGHT = 2
    BISHOP = 3
    ROOK = 4
    QUEEN = 5
    KING = 6


PROMOTION_PIECES = (Piece.QUEEN, Piece.ROOK, Piece.BISHOP, Piece.KNIGHT)


CASTLING_ROOKS = {
    (7, 7): (Piece.ROOK, 0b0001),   # White kingside
    (7, 0): (Piece.ROOK, 0b0010),   # White queenside
    (0, 7): (-Piece.ROOK, 0b0100),  # Black kingside
    (0, 0): (-Piece.ROOK, 0b1000),  # Black queenside
}


class Position:
    def __init__(self, other=None):
        if other is not None:
            self.board = np.copy(other.board)
            self.is_white_to_move = other.is_white_to_move
            self.castle_options = other.castle_options
            self.en_passant_square = other.en_passant_square
            self.halfmove_clock = other.halfmove_clock
            self.fullmove_number = other.fullmove_number
        else:
            self._init_board()
            self.is_white_to_move = True    # white to move
            self.castle_options = 0b1111    # all castling options available initially
            self.en_passant_square = None   # no en passant square initially
            self.halfmove_clock = 0         # halfmove clock starts at 0
            self.fullmove_number = 1        # fullmove number starts at 1

    def apply_move_unchecked(self, move: Move) -> None:
        piece = int(self.board[move.from_square])
        captured = int(self.board[move.to_square])
        from_row, from_col = move.from_square
        to_row, to_col = move.to_square
        if (
            abs(piece) == Piece.PAWN
            and move.to_square == self.en_passant_square
            and from_col != to_col
            and captured == Piece.EMPTY
        ):
            captured = int(self.board[from_row, to_col])
            self.board[from_row, to_col] = Piece.EMPTY

        if abs(piece) == Piece.KING:
            self.castle_options &= ~(0b0011 if piece > 0 else 0b1100)
            if abs(to_col - from_col) == 2:
                rook_col, rook_target_col = (7, 5) if to_col > from_col else (0, 3)
                self.board[from_row, rook_target_col] = self.board[from_row, rook_col]
                self.board[from_row, rook_col] = Piece.EMPTY
        for square, (rook, right) in CASTLING_ROOKS.items():
            if (move.from_square == square and piece == rook) or \
               (move.to_square == square and captured == rook):
                self.castle_options &= ~right

        self.en_passant_square = None
        if abs(piece) == Piece.PAWN and abs(to_row - from_row) == 2:
            self.en_passant_square = ((from_row + to_row) // 2, from_col)

        if abs(piece) == Piece.PAWN or captured != Piece.EMPTY:
            self.halfmove_clock = 0
        else:
            self.halfmove_clock += 1
        if not self.is_white_to_move:
            self.fullmove_number += 1

        self.board[move.to_square] = (piece if move.promotion is None else move.promotion * (1 if piece > 0 else -1))
        self.board[move.from_square] = Piece.EMPTY
        self.is_white_to_move = not self.is_white_to_move

    def _init_board(self):
            self.board = np.zeros((8, 8), dtype=np.int8)
            self.board[0, :] = [-Piece.ROOK, -Piece.KNIGHT, -Piece.BISHOP, -Piece.QUEEN, -Piece.KING, -Piece.BISHOP, -Piece.KNIGHT, -Piece.ROOK]
            self.board[1, :] = -Piece.PAWN
            self.board[6, :] = Piece.PAWN
            self.board[7, :] = [Piece.ROOK, Piece.KNIGHT, Piece.BISHOP, Piece.QUEEN, Piece.KING, Piece.BISHOP, Piece.KNIGHT, Piece.ROOK]
