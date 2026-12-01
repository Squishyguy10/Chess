import unittest

import numpy as np

from src.chess_engine.core.game import Game
from src.chess_engine.core.move import Move
from src.chess_engine.core.notation import move_to_uci
from src.chess_engine.core.position import Piece, Position
from src.chess_engine.core.rules import is_square_attacked, legal_moves


class GameMoveTests(unittest.TestCase):
    def setUp(self):
        self.game = Game()

    def assert_position_equal(self, expected):
        np.testing.assert_array_equal(self.game.position.board, expected.board)
        for field in ("is_white_to_move", "castle_options", "en_passant_square", "halfmove_clock", "fullmove_number"):
            self.assertEqual(getattr(self.game.position, field), getattr(expected, field))

    def test_opening_updates_board_turn_clocks_and_history(self):
        moves = [
            Move((6, 4), (4, 4)),
            Move((1, 4), (3, 4)),
            Move((7, 6), (5, 5)),
            Move((0, 1), (2, 2))
        ]
        position = self.game.position
        board = position.board
        expected = [
            (False, (5, 4), 0, 1),
            (True, (2, 4), 0, 2),
            (False, None, 1, 2),
            (True, None, 2, 3)
        ]
        for index, (move, state) in enumerate(zip(moves, expected)):
            with self.subTest(move=move):
                piece = int(board[move.from_square])
                self.game.play_move(move)
                self.assertIs(self.game.position, position)
                self.assertIs(position.board, board)
                self.assertEqual(board[move.from_square], Piece.EMPTY)
                self.assertEqual(board[move.to_square], piece)
                self.assertEqual(
                    (position.is_white_to_move, position.en_passant_square,
                     position.halfmove_clock, position.fullmove_number),
                    state
                )
                self.assertEqual(self.game.moves, moves[:index + 1])
        self.assertEqual(position.castle_options, 0b1111)

    def test_pawn_capture_removes_opponent_and_resets_clock(self):
        for move in (Move((6, 4), (4, 4)), Move((1, 3), (3, 3))):
            self.game.play_move(move)
        self.game.position.halfmove_clock = 8
        self.game.play_move(Move((4, 4), (3, 3)))
        position = self.game.position
        self.assertEqual(position.board[3, 3], Piece.PAWN)
        self.assertEqual(position.board[4, 4], Piece.EMPTY)
        self.assertEqual(np.count_nonzero(position.board > 0), 16)
        self.assertEqual(np.count_nonzero(position.board < 0), 15)
        self.assertEqual(position.halfmove_clock, 0)
        self.assertIsNone(position.en_passant_square)
        self.assertFalse(position.is_white_to_move)
        self.assertEqual(position.fullmove_number, 2)

    def setup_castling_position(self, white=True):
        self.game = Game()
        position = self.game.position
        position.board.fill(0)
        position.board[7, 4] = Piece.KING
        position.board[0, 4] = -Piece.KING
        for row, sign in ((7, 1), (0, -1)):
            for col in (0, 7):
                position.board[row, col] = sign * Piece.ROOK
        position.is_white_to_move = white

    def test_king_and_rook_moves_clear_the_correct_castling_rights(self):
        for white, source, destination, expected in (
            (True, (7, 4), (7, 5), 0b1100),
            (False, (0, 4), (0, 5), 0b0011),
            (True, (7, 7), (6, 7), 0b1110),
            (True, (7, 0), (6, 0), 0b1101),
            (False, (0, 7), (1, 7), 0b1011),
            (False, (0, 0), (1, 0), 0b0111)
        ):
            with self.subTest(source=source):
                self.setup_castling_position(white)
                self.game.play_move(Move(source, destination))
                self.assertEqual(self.game.position.castle_options, expected)

    def test_rook_capture_clears_both_rights_and_resets_clock(self):
        for white, source, destination, expected in (
            (True, (7, 0), (0, 0), 0b0101),
            (False, (0, 7), (7, 7), 0b1010)
        ):
            with self.subTest(source=source):
                self.setup_castling_position(white)
                self.game.position.halfmove_clock = 5
                self.game.play_move(Move(source, destination))
                self.assertEqual(self.game.position.castle_options, expected)
                self.assertEqual(self.game.position.halfmove_clock, 0)

    def test_rook_return_does_not_restore_castling_right(self):
        self.setup_castling_position()
        for move in (
            Move((7, 7), (6, 7)),
            Move((0, 0), (1, 0)),
            Move((6, 7), (7, 7))
        ):
            self.game.play_move(move)
        self.assertEqual(self.game.position.castle_options, 0b0110)

    def test_invalid_moves_are_atomic(self):
        for move in (
            Move((6, 4), (3, 4)),
            Move((1, 4), (3, 4)),
            Move((4, 4), (3, 4)),
            Move((6, 4), (-1, 4)),
            Move((6, 4), (4, 4), Piece.QUEEN)
        ):
            with self.subTest(move=move):
                before = Position(self.game.position)
                with self.assertRaises(ValueError):
                    self.game.play_move(move)
                self.assert_position_equal(before)
                self.assertEqual(self.game.moves, [])

    def test_move_exposing_king_is_rejected(self):
        position = self.game.position
        position.board.fill(0)
        position.board[7, 4] = Piece.KING
        position.board[6, 4] = Piece.ROOK
        position.board[0, 4] = -Piece.ROOK
        position.board[0, 0] = -Piece.KING
        before = Position(position)
        with self.assertRaisesRegex(ValueError, "Illegal move"):
            self.game.play_move(Move((6, 4), (6, 3)))
        self.assert_position_equal(before)
        self.assertEqual(self.game.moves, [])

    def test_promotions_replace_pawn_and_update_capture_state_history_and_check(self):
        for sign, row, target_row in ((1, 1, 0), (-1, 6, 7)):
            for capture in (False, True):
                for piece, suffix in ((Piece.QUEEN, "q"), (Piece.ROOK, "r"), (Piece.BISHOP, "b"), (Piece.KNIGHT, "n")):
                    with self.subTest(sign=sign, capture=capture, piece=piece):
                        self.game = Game()
                        position = self.game.position
                        position.board.fill(0)
                        position.is_white_to_move = sign == 1
                        position.board[7, 7] = Piece.KING
                        position.board[0, 7] = -Piece.KING
                        source = (row, 1)
                        target = (target_row, 0 if capture else 1)
                        position.board[source] = sign * Piece.PAWN
                        if capture:
                            position.board[target] = -sign * Piece.ROOK
                        position.halfmove_clock = 5
                        position.fullmove_number = 12
                        position.en_passant_square = (2 if sign == 1 else 5, 3)
                        move = Move(source, target, piece)
                        self.game.play_move(move)
                        self.assertEqual(position.board[source], Piece.EMPTY)
                        self.assertEqual(position.board[target], sign * piece)
                        self.assertEqual(np.count_nonzero(position.board), 3)
                        self.assertEqual(position.halfmove_clock, 0)
                        self.assertIsNone(position.en_passant_square)
                        self.assertEqual(position.is_white_to_move, sign != 1)
                        self.assertEqual(position.fullmove_number, 12 if sign == 1 else 13)
                        expected_rights = 0b1111
                        if capture:
                            expected_rights &= ~(0b1000 if sign == 1 else 0b0010)
                        self.assertEqual(position.castle_options, expected_rights)
                        self.assertEqual(self.game.moves, [move])
                        self.assertEqual(move_to_uci(self.game.moves[0]), f"b{8 - row}{'a' if capture else 'b'}{8 - target_row}{suffix}")
                        self.assertEqual(is_square_attacked(position, (target_row, 7), by_white=sign == 1), piece in (Piece.QUEEN, Piece.ROOK))

    def test_missing_and_invalid_promotion_choices_preserve_state_and_history(self):
        for sign, row, target_row in ((1, 1, 0), (-1, 6, 7)):
            self.game = Game()
            position = self.game.position
            position.board.fill(0)
            position.is_white_to_move = sign == 1
            position.board[7, 7] = Piece.KING
            position.board[0, 7] = -Piece.KING
            position.board[row, 0] = sign * Piece.PAWN
            before = Position(position)
            for promotion in (None, Piece.EMPTY, Piece.PAWN, Piece.KING, -Piece.QUEEN, 99):
                with self.subTest(sign=sign, promotion=promotion):
                    with self.assertRaisesRegex(ValueError, "Illegal move"):
                        self.game.play_move(Move((row, 0), (target_row, 0), promotion))
                    self.assert_position_equal(before)
                    self.assertEqual(self.game.moves, [])

    def test_castling_relocates_rook_and_updates_state_for_both_sides(self):
        for white, home, sign in ((True, 7, 1), (False, 0, -1)):
            for target_col, rook_col, rook_target in ((6, 7, 5), (2, 0, 3)):
                with self.subTest(white=white, target=target_col):
                    self.setup_castling_position(white)
                    position = self.game.position
                    position.halfmove_clock = 5
                    position.en_passant_square = (2, 3)
                    move = Move((home, 4), (home, target_col))
                    self.game.play_move(move)
                    self.assertEqual(position.board[home, target_col], sign * Piece.KING)
                    self.assertEqual(position.board[home, rook_target], sign * Piece.ROOK)
                    self.assertEqual(position.board[home, 4], Piece.EMPTY)
                    self.assertEqual(position.board[home, rook_col], Piece.EMPTY)
                    self.assertEqual(np.count_nonzero(position.board), 6)
                    self.assertEqual(position.castle_options, 0b1100 if white else 0b0011)
                    self.assertIsNone(position.en_passant_square)
                    self.assertEqual(position.halfmove_clock, 6)
                    self.assertEqual(position.fullmove_number, 1 if white else 2)
                    self.assertEqual(position.is_white_to_move, not white)
                    self.assertEqual(self.game.moves, [move])

    def test_invalid_castling_does_not_change_position_or_history(self):
        for condition in ("no-rights", "blocked", "missing-rook", "attacked-transit"):
            with self.subTest(condition=condition):
                self.setup_castling_position()
                position = self.game.position
                if condition == "no-rights":
                    position.castle_options = 0
                elif condition == "blocked":
                    position.board[7, 5] = Piece.KNIGHT
                elif condition == "missing-rook":
                    position.board[7, 7] = Piece.EMPTY
                else:
                    position.board[4, 5] = -Piece.ROOK
                before = Position(position)
                with self.assertRaisesRegex(ValueError, "Illegal move"):
                    self.game.play_move(Move((7, 4), (7, 6)))
                self.assert_position_equal(before)
                self.assertEqual(self.game.moves, [])

    def test_en_passant_play_from_real_move_sequences(self):
        for moves, source, target, captured, sign in (
            (
                [Move((6, 4), (4, 4)), Move((1, 0), (2, 0)),
                 Move((4, 4), (3, 4)), Move((1, 3), (3, 3))],
                (3, 4), (2, 3), (3, 3), 1,
            ),
            (
                [Move((6, 0), (5, 0)), Move((1, 4), (3, 4)),
                 Move((5, 0), (4, 0)), Move((3, 4), (4, 4)),
                 Move((6, 3), (4, 3))],
                (4, 4), (5, 3), (4, 3), -1,
            ),
        ):
            with self.subTest(sign=sign):
                self.game = Game()
                for move in moves:
                    self.game.play_move(move)
                position = self.game.position
                self.assertEqual(position.en_passant_square, target)
                capture = Move(source, target)
                self.assertIn(capture, legal_moves(position, source))
                self.game.play_move(capture)
                self.assertEqual(position.board[source], Piece.EMPTY)
                self.assertEqual(position.board[captured], Piece.EMPTY)
                self.assertEqual(position.board[target], sign * Piece.PAWN)
                self.assertEqual(np.count_nonzero(position.board), 31)
                self.assertIsNone(position.en_passant_square)
                self.assertEqual(position.halfmove_clock, 0)
                self.assertEqual(position.is_white_to_move, sign != 1)
                self.assertEqual(position.fullmove_number, 3 if sign == 1 else 4)
                self.assertEqual(self.game.moves, moves + [capture])

    def test_en_passant_expires_after_one_reply(self):
        for move in (
            Move((6, 4), (4, 4)), Move((1, 0), (2, 0)),
            Move((4, 4), (3, 4)), Move((1, 3), (3, 3)),
        ):
            self.game.play_move(move)
        capture = Move((3, 4), (2, 3))
        self.assertIn(capture, legal_moves(self.game.position, (3, 4)))
        self.game.play_move(Move((6, 0), (5, 0)))
        self.assertIsNone(self.game.position.en_passant_square)
        self.game.play_move(Move((2, 0), (3, 0)))
        before = Position(self.game.position)
        history = self.game.moves.copy()
        with self.assertRaisesRegex(ValueError, "Illegal move"):
            self.game.play_move(capture)
        self.assert_position_equal(before)
        self.assertEqual(self.game.moves, history)

    def test_king_unsafe_en_passant_is_rejected_without_state_change(self):
        position = self.game.position
        position.board.fill(0)
        position.board[3, 7] = Piece.KING
        position.board[0, 7] = -Piece.KING
        position.board[3, 6] = Piece.PAWN
        position.board[3, 5] = -Piece.PAWN
        position.board[3, 0] = -Piece.ROOK
        position.en_passant_square = (2, 5)
        before = Position(position)
        with self.assertRaisesRegex(ValueError, "Illegal move"):
            self.game.play_move(Move((3, 6), (2, 5)))
        self.assert_position_equal(before)
        self.assertEqual(self.game.moves, [])


if __name__ == "__main__":
    unittest.main()
