import unittest

import numpy as np

from src.chess_engine.core.move import Move
from src.chess_engine.core.position import Piece, Position
from src.chess_engine.core.rules import is_square_attacked, legal_moves


class AttackTests(unittest.TestCase):
    def setUp(self):
        self.position = Position()
        self.position.board.fill(0)

    def test_pawns_attack_empty_diagonals_not_forward_squares(self):
        for sign in (1, -1):
            for col in (0, 4, 7):
                with self.subTest(sign=sign, col=col):
                    self.position.board.fill(0)
                    self.position.is_white_to_move = sign != 1
                    self.position.board[4, col] = sign * Piece.PAWN
                    for target_col in range(8):
                        self.assertEqual(is_square_attacked(self.position, (4 - sign, target_col), sign == 1), abs(target_col - col) == 1)
                    self.assertFalse(is_square_attacked(self.position, (4 + sign, col), sign == 1))

    def test_knights_and_kings_attack_geometrically(self):
        for kind in (Piece.KNIGHT, Piece.KING):
            for sign in (1, -1):
                for source in ((0, 0), (3, 4), (7, 7)):
                    self.position.board.fill(0)
                    self.position.board[source] = sign * kind
                    for row in range(8):
                        for col in range(8):
                            dr, dc = abs(row - source[0]), abs(col - source[1])
                            expected = (
                                sorted((dr, dc)) == [1, 2]
                                if kind == Piece.KNIGHT
                                else max(dr, dc) == 1
                            )
                            with self.subTest(kind=kind, sign=sign, source=source, target=(row, col)):
                                self.assertEqual(is_square_attacked(self.position, (row, col), sign == 1), expected)

    def test_sliders_stop_at_first_occupied_square(self):
        for kind in (Piece.ROOK, Piece.BISHOP, Piece.QUEEN):
            for sign in (1, -1):
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1), 
                               (-1, -1), (-1, 1), (1, -1), (1, 1)):
                    straight = dr == 0 or dc == 0
                    aligned = (
                        kind == Piece.QUEEN
                        or (kind == Piece.ROOK and straight)
                        or (kind == Piece.BISHOP and not straight)
                    )
                    for blocker in (0, sign * Piece.KNIGHT, -sign * Piece.KNIGHT):
                        with self.subTest(kind=kind, sign=sign, direction=(dr, dc), blocker=blocker):
                            self.position.board.fill(0)
                            self.position.board[3 + 3 * dr, 3 + 3 * dc] = sign * kind
                            self.position.board[3 + dr, 3 + dc] = blocker
                            self.assertEqual(is_square_attacked(self.position, (3, 3), sign == 1), aligned and blocker == 0)
                            self.assertFalse(is_square_attacked(self.position, (3, 3), sign != 1))

    def test_defended_square_counts_as_attacked(self):
        self.position.board[4, 0] = Piece.ROOK
        self.position.board[4, 4] = Piece.PAWN
        self.assertTrue(is_square_attacked(self.position, (4, 4), by_white=True))
        self.assertFalse(is_square_attacked(self.position, (4, 5), by_white=True))

    def test_invalid_target_raises(self):
        for square in ((-1, 0), (0, -1), (8, 0), (0, 8)):
            with self.subTest(square=square):
                with self.assertRaisesRegex(ValueError, "Invalid square"):
                    is_square_attacked(self.position, square, by_white=True)


class LegalMoveTests(unittest.TestCase):
    def setUp(self):
        self.position = Position()
        self.position.board.fill(0)
        self.position.board[7, 4] = Piece.KING
        self.position.board[0, 7] = -Piece.KING

    def targets(self, source):
        return {move.to_square for move in legal_moves(self.position, source)}

    def test_initial_position_has_exactly_twenty_moves(self):
        for white, pawn_row, next_row, double_row, back_row, knight_row in (
            (True, 6, 5, 4, 7, 5),
            (False, 1, 2, 3, 0, 2)
        ):
            with self.subTest(white=white):
                position = Position()
                position.is_white_to_move = white
                actual = []
                for row in range(8):
                    for col in range(8):
                        piece = position.board[row, col]
                        if piece != 0 and (piece > 0) == white:
                            actual.extend(legal_moves(position, (row, col)))
                expected = {
                    Move((pawn_row, col), (target_row, col))
                    for col in range(8)
                    for target_row in (next_row, double_row)
                }
                expected.update({
                    Move((back_row, 1), (knight_row, 0)),
                    Move((back_row, 1), (knight_row, 2)),
                    Move((back_row, 6), (knight_row, 5)),
                    Move((back_row, 6), (knight_row, 7))
                })
                self.assertEqual(len(actual), 20)
                self.assertEqual(set(actual), expected)

    def test_pinned_rook_stays_on_pin_line_and_knight_cannot_move(self):
        for sign, king_row, piece_row, enemy_row in ((1, 7, 6, 0), (-1, 0, 1, 7)):
            with self.subTest(sign=sign):
                self.position.board.fill(0)
                self.position.is_white_to_move = sign == 1
                self.position.board[king_row, 4] = sign * Piece.KING
                self.position.board[enemy_row, 0] = -sign * Piece.KING
                self.position.board[enemy_row, 4] = -sign * Piece.ROOK
                self.position.board[piece_row, 4] = sign * Piece.ROOK
                self.assertEqual(
                    self.targets((piece_row, 4)),
                    {(row, 4) for row in range(8) if row not in (king_row, piece_row)}
                )
                self.position.board[piece_row, 4] = sign * Piece.KNIGHT
                self.assertEqual(self.targets((piece_row, 4)), set())

    def test_check_can_be_blocked_or_checker_captured(self):
        self.position.board[0, 4] = -Piece.ROOK
        self.position.board[5, 2] = Piece.BISHOP
        self.assertEqual(self.targets((5, 2)), {(3, 4)})

        self.position.board[0, 4] = 0
        self.position.board[5, 2] = 0
        self.position.board[5, 5] = -Piece.KNIGHT
        self.position.board[5, 0] = Piece.ROOK
        self.assertEqual(self.targets((5, 0)), {(5, 5)})

    def test_double_check_cannot_be_ignored_by_another_piece(self):
        self.position.board[0, 4] = -Piece.ROOK
        self.position.board[4, 1] = -Piece.BISHOP
        self.position.board[6, 0] = Piece.ROOK
        self.assertEqual(self.targets((6, 0)), set())

    def test_king_cannot_move_into_pawn_attacks_or_adjacent_to_king(self):
        self.position.board[7, 4] = 0
        self.position.board[4, 4] = Piece.KING
        self.position.board[2, 3] = -Piece.PAWN
        self.assertNotIn((3, 4), self.targets((4, 4)))

        self.position.board[2, 3] = 0
        self.position.board[0, 7] = 0
        self.position.board[2, 4] = -Piece.KING
        self.assertNotIn((3, 4), self.targets((4, 4)))
        self.assertIn((5, 4), self.targets((4, 4)))

    def test_king_vacating_square_exposes_sliding_attack(self):
        self.position.board[7, 4] = 0
        self.position.board[4, 4] = Piece.KING
        self.position.board[4, 0] = -Piece.ROOK
        self.assertFalse(is_square_attacked(self.position, (4, 5), by_white=False))
        self.assertNotIn((4, 5), self.targets((4, 4)))
        self.assertIn((3, 4), self.targets((4, 4)))

    def test_king_can_capture_only_undefended_piece(self):
        self.position.board[7, 4] = 0
        self.position.board[4, 4] = Piece.KING
        self.position.board[4, 5] = -Piece.ROOK
        self.assertIn((4, 5), self.targets((4, 4)))
        self.position.board[2, 4] = -Piece.KNIGHT
        self.assertNotIn((4, 5), self.targets((4, 4)))

    def test_pinned_enemy_still_attacks_king_destination(self):
        self.position.board.fill(0)
        self.position.board[0, 4] = -Piece.KING
        self.position.board[1, 4] = -Piece.KNIGHT
        self.position.board[7, 4] = Piece.ROOK
        self.position.board[3, 6] = Piece.KING
        self.assertTrue(is_square_attacked(self.position, (2, 6), by_white=False))
        self.assertNotIn((2, 6), self.targets((3, 6)))

    def test_king_has_no_moves_in_mate_or_stalemate(self):
        for queen_row in (5, 6):
            with self.subTest(queen_row=queen_row):
                self.position.board.fill(0)
                self.position.board[7, 0] = Piece.KING
                self.position.board[5, 2] = -Piece.KING
                self.position.board[queen_row, 1] = -Piece.QUEEN
                self.assertEqual(self.targets((7, 0)), set())

    def test_position_and_metadata_are_preserved(self):
        self.position = Position()
        self.position.castle_options = 0b0101
        self.position.en_passant_square = (2, 3)
        self.position.halfmove_clock = 7
        self.position.fullmove_number = 12
        before = Position(self.position)
        board = self.position.board
        self.targets((6, 4))
        self.assertIs(self.position.board, board)
        np.testing.assert_array_equal(self.position.board, before.board)
        for field in ("is_white_to_move", "castle_options", "en_passant_square", "halfmove_clock", "fullmove_number"):
            self.assertEqual(getattr(self.position, field), getattr(before, field))

    def test_invalid_sources_and_king_counts_raise(self):
        self.position = Position()
        for source in ((-1, 0), (8, 0), (0, -1), (0, 8), (4, 4), (1, 4)):
            with self.subTest(source=source):
                with self.assertRaises(ValueError):
                    legal_moves(self.position, source)
        self.position.board[7, 4] = 0
        with self.assertRaisesRegex(ValueError, "exactly one king"):
            legal_moves(self.position, (6, 4))
        self.position.board[7, 4] = Piece.KING
        self.position.board[4, 0] = Piece.KING
        with self.assertRaisesRegex(ValueError, "exactly one king"):
            legal_moves(self.position, (6, 4))

    def test_quiet_and_capture_promotions_offer_all_four_pieces(self):
        for sign, row, target_row in ((1, 1, 0), (-1, 6, 7)):
            with self.subTest(sign=sign):
                self.position.board.fill(0)
                self.position.is_white_to_move = sign == 1
                self.position.board[7, 7] = Piece.KING
                self.position.board[0, 7] = -Piece.KING
                self.position.board[row, 1] = sign * Piece.PAWN
                self.position.board[target_row, 0] = -sign * Piece.ROOK
                self.position.board[target_row, 2] = -sign * Piece.ROOK
                before = Position(self.position)
                expected = [
                    Move((row, 1), (target_row, col), piece)
                    for col in (0, 1, 2)
                    for piece in (Piece.QUEEN, Piece.ROOK, Piece.BISHOP, Piece.KNIGHT)
                ]
                self.assertCountEqual(legal_moves(self.position, (row, 1)), expected)
                np.testing.assert_array_equal(self.position.board, before.board)
                for field in ("is_white_to_move", "castle_options", "en_passant_square", "halfmove_clock", "fullmove_number"):
                    self.assertEqual(getattr(self.position, field), getattr(before, field))

    def test_pinned_pawn_can_only_promote_by_capturing_the_pinning_piece(self):
        for sign, row, target_row, king_row in ((1, 1, 0, 2), (-1, 6, 7, 5)):
            with self.subTest(sign=sign):
                self.position.board.fill(0)
                self.position.is_white_to_move = sign == 1
                self.position.board[king_row, 2] = sign * Piece.KING
                self.position.board[target_row, 7] = -sign * Piece.KING
                self.position.board[row, 1] = sign * Piece.PAWN
                self.position.board[target_row, 0] = -sign * Piece.BISHOP
                self.position.board[target_row, 2] = -sign * Piece.KNIGHT
                self.assertCountEqual(legal_moves(self.position, (row, 1)), [
                    Move((row, 1), (target_row, 0), piece)
                    for piece in (Piece.QUEEN, Piece.ROOK, Piece.BISHOP, Piece.KNIGHT)
                ])


class CastlingTests(unittest.TestCase):
    @staticmethod
    def position(white):
        position = Position()
        position.board.fill(0)
        home, enemy_home, sign = (7, 0, 1) if white else (0, 7, -1)
        position.is_white_to_move = white
        position.board[home, 4] = sign * Piece.KING
        position.board[home, 0] = position.board[home, 7] = sign * Piece.ROOK
        position.board[enemy_home, 4] = -sign * Piece.KING
        return position, home, sign

    def test_both_sides_available_without_mutating_the_position(self):
        for white in (True, False):
            with self.subTest(white=white):
                position, home, _ = self.position(white)
                before = Position(position)
                moves = legal_moves(position, (home, 4))
                self.assertIn(Move((home, 4), (home, 6)), moves)
                self.assertIn(Move((home, 4), (home, 2)), moves)
                np.testing.assert_array_equal(position.board, before.board)
                self.assertEqual(position.castle_options, before.castle_options)
                self.assertEqual(position.is_white_to_move, before.is_white_to_move)

    def test_rights_and_matching_rook_are_required(self):
        for white in (True, False):
            for rook_col, target_col, white_bit in ((7, 6, 1), (0, 2, 2)):
                for condition in ("no-right", "missing", "wrong-color", "wrong-piece"):
                    with self.subTest(white=white, rook_col=rook_col, condition=condition):
                        position, home, sign = self.position(white)
                        if condition == "no-right":
                            position.castle_options &= ~(white_bit if white else white_bit << 2)
                        else:
                            position.board[home, rook_col] = {
                                "missing": Piece.EMPTY,
                                "wrong-color": -sign * Piece.ROOK,
                                "wrong-piece": sign * Piece.KNIGHT
                            }[condition]
                        self.assertNotIn(Move((home, 4), (home, target_col)), legal_moves(position, (home, 4)))

    def test_every_square_between_king_and_rook_must_be_empty(self):
        for white in (True, False):
            for target_col, path in ((6, (5, 6)), (2, (1, 2, 3))):
                for col in path:
                    for friendly in (True, False):
                        with self.subTest(white=white, target=target_col, blocker=col, friendly=friendly):
                            position, home, sign = self.position(white)
                            position.board[home, col] = sign * Piece.KNIGHT * (1 if friendly else -1)
                            self.assertNotIn(Move((home, 4), (home, target_col)), legal_moves(position, (home, 4)))

    def test_king_cannot_castle_out_of_through_or_into_check(self):
        for white in (True, False):
            for target_col, transit_col in ((6, 5), (2, 3)):
                for attacked_col in (4, transit_col, target_col):
                    with self.subTest(white=white, target=target_col, attacked=attacked_col):
                        position, home, sign = self.position(white)
                        position.board[home - 3 * sign, attacked_col] = -sign * Piece.ROOK
                        self.assertNotIn(Move((home, 4), (home, target_col)), legal_moves(position, (home, 4)))

    def test_attacked_rook_or_b_file_does_not_prevent_castling(self):
        for white in (True, False):
            for target_col, attacked_col in ((6, 7), (2, 0), (2, 1)):
                with self.subTest(white=white, target=target_col, attacked=attacked_col):
                    position, home, sign = self.position(white)
                    position.board[home - 3 * sign, attacked_col] = -sign * Piece.ROOK
                    self.assertIn(Move((home, 4), (home, target_col)), legal_moves(position, (home, 4)))

    def test_king_must_be_on_its_starting_square(self):
        for white in (True, False):
            position, home, sign = self.position(white)
            position.board[home, 4] = Piece.EMPTY
            source = (home - sign, 4)
            position.board[source] = sign * Piece.KING
            for move in legal_moves(position, source):
                self.assertLessEqual(abs(move.to_square[1] - source[1]), 1)


class EnPassantTests(unittest.TestCase):
    @staticmethod
    def position(white, source_col=4, captured_col=3):
        position = Position()
        position.board.fill(0)
        position.is_white_to_move = white
        position.board[7, 7] = Piece.KING
        position.board[0, 7] = -Piece.KING
        row, sign = (3, 1) if white else (4, -1)
        source = (row, source_col)
        target = (row - sign, captured_col)
        position.board[source] = sign * Piece.PAWN
        position.board[row, captured_col] = -sign * Piece.PAWN
        position.en_passant_square = target
        return position, source, target, sign

    def test_both_colors_and_directions_including_edge_files(self):
        for white in (True, False):
            for source_col, captured_col in ((4, 3), (4, 5), (0, 1), (7, 6)):
                with self.subTest(white=white, source_col=source_col, captured_col=captured_col):
                    position, source, target, _ = self.position(white, source_col, captured_col)
                    before = Position(position)
                    self.assertIn(Move(source, target), legal_moves(position, source))
                    np.testing.assert_array_equal(position.board, before.board)
                    self.assertEqual(position.en_passant_square, target)
                    self.assertEqual(position.is_white_to_move, white)

    def test_target_adjacent_enemy_pawn_and_correct_rank_are_required(self):
        for white in (True, False):
            for condition in ("expired", "missing", "friendly", "not-pawn", "occupied-target", "wrong-rank"):
                with self.subTest(white=white, condition=condition):
                    position, source, target, sign = self.position(white)
                    if condition == "expired":
                        position.en_passant_square = None
                    elif condition == "occupied-target":
                        position.board[target] = sign * Piece.KNIGHT
                    elif condition == "wrong-rank":
                        position.board[source] = Piece.EMPTY
                        position.board[source[0], target[1]] = Piece.EMPTY
                        source = (source[0] + sign, source[1])
                        target = (source[0] - sign, target[1])
                        position.board[source] = sign * Piece.PAWN
                        position.board[source[0], target[1]] = -sign * Piece.PAWN
                        position.en_passant_square = target
                    else:
                        position.board[source[0], target[1]] = {
                            "missing": Piece.EMPTY,
                            "friendly": sign * Piece.PAWN,
                            "not-pawn": -sign * Piece.KNIGHT,
                        }[condition]
                    self.assertNotIn(Move(source, target), legal_moves(position, source))

    def test_removing_both_pawns_cannot_expose_horizontal_check(self):
        for white in (True, False):
            with self.subTest(white=white):
                position, source, target, sign = self.position(white, 6, 5)
                position.board[7 if white else 0, 7] = Piece.EMPTY
                position.board[source[0], 7] = sign * Piece.KING
                position.board[source[0], 0] = -sign * Piece.ROOK
                self.assertFalse(is_square_attacked(position, (source[0], 7), not white))
                self.assertNotIn(Move(source, target), legal_moves(position, source))

    def test_pinned_pawn_cannot_capture_en_passant(self):
        for white in (True, False):
            with self.subTest(white=white):
                position, source, target, sign = self.position(white)
                home, enemy_home = (7, 0) if white else (0, 7)
                position.board[home, 7] = Piece.EMPTY
                position.board[home, 4] = sign * Piece.KING
                position.board[enemy_home, 4] = -sign * Piece.ROOK
                self.assertNotIn(Move(source, target), legal_moves(position, source))

    def test_en_passant_can_capture_the_pawn_giving_check(self):
        for white in (True, False):
            with self.subTest(white=white):
                position, source, target, sign = self.position(white)
                position.board[7 if white else 0, 7] = Piece.EMPTY
                king_square = (source[0] + sign, source[1])
                position.board[king_square] = sign * Piece.KING
                self.assertTrue(is_square_attacked(position, king_square, not white))
                self.assertIn(Move(source, target), legal_moves(position, source))


if __name__ == "__main__":
    unittest.main()
