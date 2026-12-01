from collections.abc import Callable

from .move import Move
from .position import CASTLING_ROOKS, PROMOTION_PIECES, Piece, Position


KNIGHT_OFFSETS = ((-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1))
ROOK_DIRECTIONS = ((-1, 0), (1, 0), (0, -1), (0, 1))
BISHOP_DIRECTIONS = ((-1, -1), (-1, 1), (1, -1), (1, 1))


def _validate_square(square: tuple[int, int]) -> None:
    row, col = square
    if not (0 <= row < 8 and 0 <= col < 8):
        raise ValueError(f"Invalid square: {square}")


def _validate_source_square(position: Position, source: tuple[int, int], piece_type: int) -> None:
    _validate_square(source)
    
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
    moves.extend(_castling_moves(position, source))
    return moves


def _castling_moves(position: Position, source: tuple[int, int]) -> list[Move]:
    home_row = 7 if position.is_white_to_move else 0
    enemy_is_white = not position.is_white_to_move
    if source != (home_row, 4) or is_square_attacked(position, source, enemy_is_white):
        return []

    moves = []
    for rook_col, transit_col, target_col, empty_cols in (
        (7, 5, 6, (5, 6)),
        (0, 3, 2, (1, 2, 3))
    ):
        rook, right = CASTLING_ROOKS[home_row, rook_col]
        if not position.castle_options & right or position.board[home_row, rook_col] != rook:
            continue
        if any(position.board[home_row, col] != Piece.EMPTY for col in empty_cols):
            continue

        transit = (home_row, transit_col)
        trial = Position(position)
        trial.apply_move_unchecked(Move(source, transit))
        if not is_square_attacked(trial, transit, enemy_is_white):
            moves.append(Move(source, (home_row, target_col)))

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
            elif (
                target == Piece.EMPTY
                and position.en_passant_square == (new_row, new_col)
                and row == (3 if position.is_white_to_move else 4)
                and position.board[row, new_col] == (-Piece.PAWN if position.is_white_to_move else Piece.PAWN)
            ):
                moves.append(Move(from_square=source, to_square=(new_row, new_col)))
    if new_row in (0, 7):
        return [
            Move(move.from_square, move.to_square, promotion)
            for move in moves
            for promotion in PROMOTION_PIECES
        ]
    return moves


def rook_moves(position: Position, source: tuple[int, int]) -> list[Move]:
    _validate_source_square(position, source, Piece.ROOK)
    row, col = source
    moves = []
    for dr, dc in ROOK_DIRECTIONS:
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
    for dr, dc in BISHOP_DIRECTIONS:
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
    for dr, dc in ROOK_DIRECTIONS + BISHOP_DIRECTIONS:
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


def is_square_attacked(position: Position, square: tuple[int, int], by_white: bool) -> bool:
    _validate_square(square)
    row, col = square
    sign = 1 if by_white else -1

    pawn_row = row + sign
    for pawn_col in (col - 1, col + 1):
        if 0 <= pawn_row < 8 and 0 <= pawn_col < 8:
            if position.board[pawn_row, pawn_col] == sign * Piece.PAWN:
                return True

    for dr, dc in KNIGHT_OFFSETS:
        attack_row, attack_col = row + dr, col + dc
        if 0 <= attack_row < 8 and 0 <= attack_col < 8:
            if position.board[attack_row, attack_col] == sign * Piece.KNIGHT:
                return True

    for dr, dc in ROOK_DIRECTIONS + BISHOP_DIRECTIONS:
        attack_row, attack_col = row + dr, col + dc
        if 0 <= attack_row < 8 and 0 <= attack_col < 8:
            if position.board[attack_row, attack_col] == sign * Piece.KING:
                return True

    for directions, attackers in (
        (ROOK_DIRECTIONS, (Piece.ROOK, Piece.QUEEN)),
        (BISHOP_DIRECTIONS, (Piece.BISHOP, Piece.QUEEN))
    ):
        for dr, dc in directions:
            attack_row, attack_col = row + dr, col + dc
            while 0 <= attack_row < 8 and 0 <= attack_col < 8:
                piece = position.board[attack_row, attack_col]
                if piece != Piece.EMPTY:
                    if (piece > 0) == by_white and abs(piece) in attackers:
                        return True
                    break
                attack_row += dr
                attack_col += dc

    return False


_MOVE_GENERATORS: dict[int, Callable[[Position, tuple[int, int]], list[Move]]] = {
    Piece.PAWN: pawn_moves,
    Piece.KNIGHT: knight_moves,
    Piece.BISHOP: bishop_moves,
    Piece.ROOK: rook_moves,
    Piece.QUEEN: queen_moves,
    Piece.KING: king_moves,
}


def legal_moves(position: Position, source: tuple[int, int]) -> list[Move]:
    _validate_square(source)
    piece = int(position.board[source])
    generator = _MOVE_GENERATORS.get(abs(piece))
    if generator is None:
        raise ValueError(f"Source square {source} has no supported piece: {piece}")
    candidates = generator(position, source)

    king = Piece.KING if position.is_white_to_move else -Piece.KING
    king_rows, king_cols = (position.board == king).nonzero()
    if len(king_rows) != 1:
        raise ValueError("The side to move must have exactly one king")
    king_square = (int(king_rows[0]), int(king_cols[0]))

    moves = []
    for move in candidates:
        trial = Position(position)
        trial.apply_move_unchecked(move)
        trial_king = move.to_square if abs(piece) == Piece.KING else king_square
        if not is_square_attacked(trial, trial_king, by_white=not position.is_white_to_move):
            moves.append(move)

    return moves
