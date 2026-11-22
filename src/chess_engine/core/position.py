from enum import IntEnum
import numpy as np


class Piece(IntEnum):
    EMPTY = 0
    PAWN = 1
    KNIGHT = 2
    BISHOP = 3
    ROOK = 4
    QUEEN = 5
    KING = 6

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

    def _init_board(self):
            self.board = np.zeros((8, 8), dtype=np.int8)
            self.board[0, :] = [-Piece.ROOK, -Piece.KNIGHT, -Piece.BISHOP, -Piece.QUEEN, -Piece.KING, -Piece.BISHOP, -Piece.KNIGHT, -Piece.ROOK]
            self.board[1, :] = -Piece.PAWN
            self.board[6, :] = Piece.PAWN
            self.board[7, :] = [Piece.ROOK, Piece.KNIGHT, Piece.BISHOP, Piece.QUEEN, Piece.KING, Piece.BISHOP, Piece.KNIGHT, Piece.ROOK]
