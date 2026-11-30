from .move import Move
from .position import Piece, Position


KNIGHT_OFFSETS = (
    (-2, -1), (-2, 1), (-1, -2), (-1, 2),
    (1, -2), (1, 2), (2, -1), (2, 1)
)


def _validate_source_square(position: Position, source: tuple[int, int], piece_type: int) -> None:
    row, col = source
    if not (0 <= row < 8 and 0 <= col < 8):
        raise ValueError(f"Invalid square: {source}")
    
    piece = position.board[source]
    if abs(piece) != piece_type:
        raise ValueError(f"Piece at {source} is not of type {piece_type}")
    if (piece > 0) != position.is_white_to_move:
        raise ValueError(f"Piece at {source} does not belong to the player to move")


def knight_moves(position: Position, source: tuple[int, int]) -> list[Move]:
    _validate_source_square(position, source, Piece.KNIGHT)
    row, col = source
    moves = []
    for dr, dc in KNIGHT_OFFSETS:
        new_row, new_col = row + dr, col + dc
        if 0 <= new_row < 8 and 0 <= new_col < 8:
            target = position.board[new_row, new_col]
            if (abs(target) != Piece.KING) and (target == 0 or (target > 0) != position.is_white_to_move):
                moves.append(Move(from_square=source, to_square=(new_row, new_col)))
    return moves


def king_moves(position: Position, source: tuple[int, int]) -> list[Move]:
    _validate_source_square(position, source, Piece.KING)
    row, col = source
    moves = []
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if dr == 0 and dc == 0:
                continue
            new_row, new_col = row + dr, col + dc
            if 0 <= new_row < 8 and 0 <= new_col < 8:
                target = position.board[new_row, new_col]
                if target == 0 or (abs(target) != Piece.KING and (target > 0) != position.is_white_to_move):
                    moves.append(Move(from_square=source, to_square=(new_row, new_col)))
    return moves


def pawn_moves(position: Position, source: tuple[int, int]) -> list[Move]:
    _validate_source_square(position, source, Piece.PAWN)
    row, col = source
    moves = []
    direction = -1 if position.is_white_to_move else 1
    # Single square forward
    new_row = row + direction
    if 0 <= new_row < 8 and position.board[new_row, col] == 0:
        moves.append(Move(from_square=source, to_square=(new_row, col)))
        # Double square forward from starting position
        if (position.is_white_to_move and row == 6) or (not position.is_white_to_move and row == 1):
            new_row2 = row + 2 * direction
            if position.board[new_row2, col] == 0:
                moves.append(Move(from_square=source, to_square=(new_row2, col)))
    # Captures
    for dc in (-1, 1):
        new_col = col + dc
        if 0 <= new_col < 8 and 0 <= new_row < 8:
            target = position.board[new_row, new_col]
            if target != 0 and abs(target) != Piece.KING and (target > 0) != position.is_white_to_move:
                moves.append(Move(from_square=source, to_square=(new_row, new_col)))
    return moves


def rook_moves(position: Position, source: tuple[int, int]) -> list[Move]:
    _validate_source_square(position, source, Piece.ROOK)
    row, col = source
    moves = []
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        new_row, new_col = row + dr, col + dc
        while 0 <= new_row < 8 and 0 <= new_col < 8:
            target = position.board[new_row, new_col]
            if target == 0:
                moves.append(Move(from_square=source, to_square=(new_row, new_col)))
            elif abs(target) != Piece.KING and (target > 0) != position.is_white_to_move:
                moves.append(Move(from_square=source, to_square=(new_row, new_col)))
                break
            else:
                break
            new_row += dr
            new_col += dc
    return moves


def bishop_moves(position: Position, source: tuple[int, int]) -> list[Move]:
    _validate_source_square(position, source, Piece.BISHOP)
    row, col = source
    moves = []
    for dr, dc in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
        new_row, new_col = row + dr, col + dc
        while 0 <= new_row < 8 and 0 <= new_col < 8:
            target = position.board[new_row, new_col]
            if target == 0:
                moves.append(Move(from_square=source, to_square=(new_row, new_col)))
            elif abs(target) != Piece.KING and (target > 0) != position.is_white_to_move:
                moves.append(Move(from_square=source, to_square=(new_row, new_col)))
                break
            else:
                break
            new_row += dr
            new_col += dc
    return moves


def queen_moves(position: Position, source: tuple[int, int]) -> list[Move]:
    _validate_source_square(position, source, Piece.QUEEN)
    row, col = source
    moves = []
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
        new_row, new_col = row + dr, col + dc
        while 0 <= new_row < 8 and 0 <= new_col < 8:
            target = position.board[new_row, new_col]
            if target == 0:
                moves.append(Move(from_square=source, to_square=(new_row, new_col)))
            elif abs(target) != Piece.KING and (target > 0) != position.is_white_to_move:
                moves.append(Move(from_square=source, to_square=(new_row, new_col)))
                break
            else:
                break
            new_row += dr
            new_col += dc
    return moves
