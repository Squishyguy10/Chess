import os
import unittest
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

import numpy as np
import pygame

from src.chess_engine.core.game import Game
from src.chess_engine.core.move import Move
from src.chess_engine.core.position import Piece, Position
from src.chess_engine.core.rules import legal_moves
from src.chess_engine.ui import app
from src.chess_engine.ui.board_view import BoardView


class MarkerRenderingTests(unittest.TestCase):
    def setUp(self):
        pygame.display.init()
        self.screen = pygame.display.set_mode((640, 640))
        self.view = BoardView()
        self.position = Position()

    def tearDown(self):
        pygame.quit()

    def test_captures_use_the_same_small_dot_as_empty_destinations(self):
        self.view.draw(self.screen, self.position.board, (6, 4))
        baseline = pygame.surfarray.array3d(self.screen)
        destinations = [(5, 4), (4, 4), (1, 4)]
        self.view.draw(self.screen, self.position.board, (6, 4), legal_squares=destinations)
        marked = pygame.surfarray.array3d(self.screen)

        for row, col in destinations:
            cell_changed = np.any(
                marked[col * 80:(col + 1) * 80, row * 80:(row + 1) * 80]
                != baseline[col * 80:(col + 1) * 80, row * 80:(row + 1) * 80]
            )
            self.assertTrue(cell_changed, (row, col))

        pixel = self.screen.get_at((360, 440))
        self.assertGreater(pixel.g, pixel.r)
        self.assertGreater(pixel.g, pixel.b)
        np.testing.assert_array_equal(marked[380, 440], baseline[380, 440])
        self.assertFalse(np.array_equal(marked[360, 120], baseline[360, 120]))
        np.testing.assert_array_equal(marked[396, 120], baseline[396, 120])
        quiet_mask = np.any(marked[320:400, 400:480] != baseline[320:400, 400:480], axis=2)
        capture_mask = np.any(marked[320:400, 80:160] != baseline[320:400, 80:160], axis=2)
        np.testing.assert_array_equal(capture_mask, quiet_mask)

        allowed = np.zeros((640, 640), dtype=bool)
        for row, col in destinations:
            allowed[col * 80:(col + 1) * 80, row * 80:(row + 1) * 80] = True
        changed = np.any(marked != baseline, axis=2)
        self.assertFalse(np.any(changed & ~allowed))

        self.view.draw(self.screen, self.position.board, (6, 4), legal_squares=[])
        np.testing.assert_array_equal(pygame.surfarray.array3d(self.screen), baseline)

    def test_dragged_piece_is_drawn_over_destination_marker(self):
        self.view.begin_drag(Piece.PAWN)
        self.view.draw(self.screen, self.position.board, (6, 4), (6, 4), (360, 360), legal_squares=[(4, 4)])
        image = self.view.piece_images[Piece.PAWN]
        opaque = pygame.surfarray.array_alpha(image) == 255
        image_pixels = pygame.surfarray.array3d(image)
        screen_pixels = pygame.surfarray.array3d(self.screen)[320:400, 320:400]
        self.assertTrue(np.any(opaque))
        np.testing.assert_array_equal(screen_pixels[opaque], image_pixels[opaque])
        self.assertEqual(self.view.ghost_image.get_alpha(), 110)
        self.assertEqual(image.get_alpha(), 255)
        self.assertEqual(self.position.board[6, 4], Piece.PAWN)

    def test_check_is_red_under_either_king_and_overrides_selection(self):
        for square, piece in (((7, 4), Piece.KING), ((0, 4), -Piece.KING)):
            with self.subTest(square=square):
                self.view.draw(self.screen, self.position.board)
                baseline = pygame.surfarray.array3d(self.screen)
                self.view.draw(self.screen, self.position.board, checked_squares=[square])
                red = pygame.surfarray.array3d(self.screen)
                row, col = square
                pixel = self.screen.get_at((col * 80 + 2, row * 80 + 2))
                self.assertGreater(pixel.r, pixel.g)
                self.assertGreater(pixel.r, pixel.b)

                image = self.view.piece_images[piece]
                opaque = pygame.surfarray.array_alpha(image) == 255
                king_pixels = red[col * 80:(col + 1) * 80, row * 80:(row + 1) * 80]
                np.testing.assert_array_equal(king_pixels[opaque], pygame.surfarray.array3d(image)[opaque])
                changed = np.any(red != baseline, axis=2)
                changed[col * 80:(col + 1) * 80, row * 80:(row + 1) * 80] = False
                self.assertFalse(np.any(changed))

                self.view.draw(self.screen, self.position.board, square, checked_squares=[square])
                np.testing.assert_array_equal(pygame.surfarray.array3d(self.screen), red)
                self.view.draw(self.screen, self.position.board)
                np.testing.assert_array_equal(pygame.surfarray.array3d(self.screen), baseline)

    def test_check_background_stays_on_source_while_king_is_dragged(self):
        self.view.begin_drag(Piece.KING)
        self.view.draw(self.screen, self.position.board, (7, 4), (7, 4), (360, 360), checked_squares=[(7, 4)])
        pixel = self.screen.get_at((322, 562))
        self.assertGreater(pixel.r, pixel.g)
        self.assertGreater(pixel.r, pixel.b)
        image = self.view.piece_images[Piece.KING]
        opaque = pygame.surfarray.array_alpha(image) == 255
        cursor_pixels = pygame.surfarray.array3d(self.screen)[320:400, 320:400]
        np.testing.assert_array_equal(cursor_pixels[opaque], pygame.surfarray.array3d(image)[opaque])

    def test_promotion_picker_draws_and_hit_tests_all_choices_at_board_edges(self):
        for target_row, sign, direction in ((0, 1, 1), (7, -1, -1)):
            for col in (0, 7):
                with self.subTest(target_row=target_row, col=col):
                    target = (target_row, col)
                    self.view.draw(self.screen, self.position.board, promotion_square=target)
                    pixels = pygame.surfarray.array3d(self.screen)
                    for index, piece in enumerate((Piece.QUEEN, Piece.ROOK, Piece.BISHOP, Piece.KNIGHT)):
                        row = target_row + index * direction
                        center = (col * 80 + 40, row * 80 + 40)
                        self.assertEqual(self.view.get_promotion_at_mouse(center, target), piece)
                        image = self.view.piece_images[sign * piece]
                        opaque = pygame.surfarray.array_alpha(image) == 255
                        option = pixels[col * 80:(col + 1) * 80, row * 80:(row + 1) * 80]
                        np.testing.assert_array_equal(option[opaque], pygame.surfarray.array3d(image)[opaque])
                    for outside in ((-1, 0), (640, 640), (320, 320), (col * 80 + 40, (target_row + 4 * direction) * 80 + 40)):
                        self.assertIsNone(self.view.get_promotion_at_mouse(outside, target))


class SelectionMarkerTests(unittest.TestCase):
    def run_frames(self, position, event_frames):
        frames = []
        before = position.board.copy()
        self.game = Game()
        self.game.position = position

        class RecordingView(BoardView):
            def draw(self, screen, board, selected_square=None, dragged_square=None, cursor_pos=(0, 0), legal_squares=(), checked_squares=(), promotion_square=None):
                frames.append({
                    "selected": selected_square,
                    "dragged": dragged_square,
                    "legal": set(legal_squares),
                    "board": board.copy(),
                    "caption": pygame.display.get_caption()[0],
                    "ghost": self.ghost_image is not None,
                    "checked": set(checked_squares),
                    "promotion": promotion_square,
                    "white_to_move": position.is_white_to_move,
                })
                super().draw(
                    screen, board, selected_square, dragged_square, cursor_pos,
                    legal_squares=legal_squares, checked_squares=checked_squares,
                    promotion_square=promotion_square,
                )

        events = event_frames + [[pygame.event.Event(pygame.QUIT)]]
        try:
            with (
                patch.object(app, "Game", return_value=self.game),
                patch.object(app, "BoardView", RecordingView),
                patch.object(app, "legal_moves", wraps=legal_moves) as generate,
                patch.object(pygame.event, "get", side_effect=events),
                patch.object(pygame.time, "Clock")
            ):
                app.main()
                count = generate.call_count
        finally:
            pygame.quit()
        if not self.game.moves:
            np.testing.assert_array_equal(position.board, before)
        return frames, count

    @staticmethod
    def click(row, col):
        return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(col * 80 + 40, row * 80 + 40))

    def test_selection_refreshes_markers_and_clears_stale_destinations(self):
        frames, count = self.run_frames(Position(), [
            [self.click(6, 4)],
            [],
            [],
            [self.click(7, 1)],
            [self.click(7, 1)],
            [self.click(6, 4)],
            [self.click(1, 0)],
            [self.click(4, 4)],
            [self.click(6, 4)],
            [pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(-1, 0))]
        ])
        self.assertEqual(frames[0]["legal"], {(5, 4), (4, 4)})
        self.assertEqual(frames[1]["legal"], frames[0]["legal"])
        self.assertEqual(frames[3]["legal"], {(5, 0), (5, 2)})
        for index in (4, 6, 7, 9):
            self.assertEqual(frames[index]["legal"], set())
        self.assertEqual(count, 4)

    def test_pins_are_filtered_before_display(self):
        position = Position()
        position.board.fill(0)
        position.board[7, 4] = Piece.KING
        position.board[6, 4] = Piece.ROOK
        position.board[0, 4] = -Piece.ROOK
        position.board[0, 0] = -Piece.KING
        frames, count = self.run_frames(position, [[self.click(6, 4)]])
        self.assertEqual(frames[0]["legal"], {(row, 4) for row in range(6)})
        self.assertEqual(count, 1)

    def test_black_turn_and_blocked_piece_selection(self):
        position = Position()
        position.is_white_to_move = False
        frames, count = self.run_frames(position, [
            [self.click(0, 1)],
            [self.click(0, 0)],
            [self.click(6, 0)]
        ])
        self.assertEqual(frames[0]["legal"], {(2, 0), (2, 2)})
        self.assertEqual(frames[1]["legal"], set())
        self.assertEqual(frames[2]["legal"], set())
        self.assertEqual(count, 2)

    def test_drag_restores_selection_and_keeps_markers_until_deselection(self):
        release = pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=(360, 520))
        motion = pygame.event.Event(pygame.MOUSEMOTION, pos=(360, 400), rel=(0, -120), buttons=(1, 0, 0))
        frames, count = self.run_frames(Position(), [
            [self.click(6, 4)],
            [release],
            [self.click(6, 4)],
            [motion],
            [motion],
            [release],
            [self.click(6, 4)]
        ])
        expected = {(5, 4), (4, 4)}
        self.assertEqual(frames[2]["legal"], set())
        for index in (3, 4, 5):
            self.assertEqual(frames[index]["legal"], expected)
        self.assertEqual(frames[3]["dragged"], (6, 4))
        self.assertIsNone(frames[5]["dragged"])
        self.assertEqual(frames[6]["legal"], set())
        self.assertEqual(count, 2)

    @staticmethod
    def release(row, col):
        return pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=(col * 80 + 40, row * 80 + 40))

    @staticmethod
    def motion(row, col, held=True):
        return pygame.event.Event(
            pygame.MOUSEMOTION, pos=(col * 80 + 40, row * 80 + 40),
            rel=(0, 0), buttons=(held, False, False)
        )

    def test_click_moves_alternate_turns_and_clear_markers(self):
        frames, _ = self.run_frames(Position(), [
            [self.click(6, 4)],
            [self.release(6, 4)],
            [self.click(4, 4)],
            [self.release(4, 4)],
            [self.click(6, 3)],
            [self.release(6, 3)],
            [self.click(4, 3)],
            [self.click(1, 4)],
            [self.click(3, 4)],
            [self.click(4, 4)]
        ])
        self.assertEqual(self.game.moves, [
            Move((6, 4), (4, 4)),
            Move((1, 4), (3, 4))
        ])
        self.assertEqual(frames[2]["board"][4, 4], Piece.PAWN)
        self.assertEqual(frames[2]["board"][6, 4], Piece.EMPTY)
        self.assertIsNone(frames[2]["selected"])
        self.assertEqual(frames[2]["legal"], set())
        self.assertIn("Black to move", frames[2]["caption"])
        self.assertEqual(frames[4]["legal"], set())
        self.assertEqual(frames[6]["board"][6, 3], Piece.PAWN)
        self.assertEqual(frames[9]["legal"], set())
        self.assertIn("White to move", frames[9]["caption"])

    def test_drag_moves_and_captures_use_the_same_game_history(self):
        frames, _ = self.run_frames(Position(), [
            [self.click(6, 4), self.motion(4, 4), self.release(4, 4)],
            [self.click(1, 3), self.motion(3, 3), self.release(3, 3)],
            [self.click(4, 4)],
            [self.motion(3, 3)],
            [self.release(3, 3)]
        ])
        self.assertEqual(self.game.moves, [
            Move((6, 4), (4, 4)),
            Move((1, 3), (3, 3)),
            Move((4, 4), (3, 3))
        ])
        self.assertTrue(frames[3]["ghost"])
        self.assertEqual(frames[3]["board"][4, 4], Piece.PAWN)
        self.assertFalse(frames[4]["ghost"])
        self.assertIsNone(frames[4]["dragged"])
        self.assertEqual(frames[4]["board"][4, 4], Piece.EMPTY)
        self.assertEqual(frames[4]["board"][3, 3], Piece.PAWN)
        self.assertEqual(frames[4]["legal"], set())

    def test_click_capture_and_batched_clicks(self):
        self.run_frames(Position(), [[
            self.click(6, 4), self.click(4, 4),
            self.click(1, 3), self.click(3, 3),
            self.click(4, 4), self.click(3, 3)
        ]])
        self.assertEqual(self.game.moves[-1], Move((4, 4), (3, 3)))
        self.assertEqual(len(self.game.moves), 3)
        self.assertEqual(self.game.position.board[3, 3], Piece.PAWN)

    def test_illegal_and_outside_drops_preserve_board_and_clear_ghost(self):
        for row, col in ((6, 4), (3, 4), (7, 4), (-1, 4), (8, 8)):
            with self.subTest(destination=(row, col)):
                frames, _ = self.run_frames(Position(), [
                    [self.click(6, 4)],
                    [self.motion(row, col)],
                    [self.release(row, col)]
                ])
                self.assertEqual(self.game.moves, [])
                self.assertFalse(frames[2]["ghost"])
                self.assertIsNone(frames[2]["dragged"])

    def test_king_unsafe_destination_cannot_be_clicked(self):
        position = Position()
        position.board.fill(0)
        position.board[7, 4] = Piece.KING
        position.board[6, 4] = Piece.ROOK
        position.board[0, 4] = -Piece.ROOK
        position.board[0, 0] = -Piece.KING
        self.run_frames(position, [[self.click(6, 4)], [self.click(6, 3)]])
        self.assertEqual(self.game.moves, [])

    def test_focus_loss_or_missed_release_cancels_drop(self):
        for cancel in (
            pygame.event.Event(pygame.WINDOWFOCUSLOST),
            self.motion(4, 4, held=False),
        ):
            with self.subTest(event_type=cancel.type):
                frames, _ = self.run_frames(Position(), [
                    [self.click(6, 4)],
                    [self.motion(4, 4)],
                    [cancel],
                    [self.release(4, 4)]
                ])
                self.assertEqual(self.game.moves, [])
                self.assertFalse(frames[2]["ghost"])
                self.assertIsNone(frames[2]["dragged"])

    def test_small_motion_does_not_turn_click_into_drag(self):
        frames, _ = self.run_frames(Position(), [
            [self.click(6, 4)],
            [pygame.event.Event(pygame.MOUSEMOTION, pos=(363, 520), rel=(3, 0), buttons=(1, 0, 0))],
            [self.release(6, 4)]
        ])
        self.assertEqual(self.game.moves, [])
        self.assertIsNone(frames[1]["dragged"])
        self.assertEqual(frames[2]["selected"], (6, 4))

    @staticmethod
    def promotion_position(sign=1, capture=False):
        position = Position()
        position.board.fill(0)
        position.is_white_to_move = sign == 1
        position.board[7, 7] = Piece.KING
        position.board[0, 7] = -Piece.KING
        source = (1 if sign == 1 else 6, 1)
        target = (0 if sign == 1 else 7, 0 if capture else 1)
        position.board[source] = sign * Piece.PAWN
        if capture:
            position.board[target] = -sign * Piece.ROOK
        return position, source, target

    def test_click_and_drag_promotions_wait_for_choice_then_commit_once(self):
        for sign in (1, -1):
            for drag in (False, True):
                for index, piece in enumerate((Piece.QUEEN, Piece.ROOK, Piece.BISHOP, Piece.KNIGHT)):
                    with self.subTest(sign=sign, drag=drag, piece=piece):
                        position, source, target = self.promotion_position(sign, capture=drag)
                        before = position.board.copy()
                        choice_square = (target[0] + index * sign, target[1])
                        action = (
                            [self.motion(*target), self.release(*target)]
                            if drag else [self.click(*target), self.release(*target)]
                        )
                        frames, _ = self.run_frames(position, [
                            [self.click(*source)],
                            action,
                            [self.release(*target), self.motion(*target, held=False)],
                            [self.click(*choice_square), self.release(*choice_square)],
                            [self.click(target[0], 7)],
                        ])
                        self.assertIn(target, frames[0]["legal"])
                        for frame in frames[1:3]:
                            np.testing.assert_array_equal(frame["board"], before)
                            self.assertEqual(frame["promotion"], target)
                            self.assertEqual(frame["white_to_move"], sign == 1)
                            self.assertIn("choose promotion", frame["caption"])
                            self.assertIsNone(frame["dragged"])
                            self.assertFalse(frame["ghost"])
                        self.assertEqual(self.game.moves, [Move(source, target, piece)])
                        self.assertEqual(position.board[source], Piece.EMPTY)
                        self.assertEqual(position.board[target], sign * piece)
                        self.assertEqual(frames[3]["white_to_move"], sign != 1)
                        self.assertIsNone(frames[3]["promotion"])
                        self.assertEqual(frames[3]["legal"], set())
                        self.assertFalse(frames[3]["ghost"])
                        self.assertEqual(frames[3]["checked"], {(target[0], 7)} if piece in (Piece.QUEEN, Piece.ROOK) else set())
                        self.assertTrue(frames[4]["legal"])

    def test_promotion_picker_is_modal_and_can_be_cancelled_and_reopened(self):
        escape = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)
        for cancel in (escape, self.click(7, 7)):
            with self.subTest(cancel=cancel.type):
                position, source, target = self.promotion_position()
                before = Position(position)
                frames, _ = self.run_frames(position, [
                    [self.click(*source)],
                    [self.click(*target)],
                    [self.motion(7, 7), self.release(7, 7),
                     pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE),
                     pygame.event.Event(pygame.WINDOWFOCUSLOST)],
                    [cancel],
                    [self.release(7, 7)],
                    [self.click(*source)],
                    [self.click(*target)],
                    [escape],
                ])
                for index in (1, 2, 6):
                    self.assertEqual(frames[index]["promotion"], target)
                for index in (3, 4, 7):
                    self.assertIsNone(frames[index]["promotion"])
                    self.assertIsNone(frames[index]["selected"])
                    self.assertFalse(frames[index]["ghost"])
                    self.assertIn("White to move", frames[index]["caption"])
                self.assertEqual(self.game.moves, [])
                for field in ("is_white_to_move", "castle_options", "en_passant_square", "halfmove_clock", "fullmove_number"):
                    self.assertEqual(getattr(position, field), getattr(before, field))

    def test_quitting_during_promotion_leaves_move_uncommitted(self):
        position, source, target = self.promotion_position()
        frames, _ = self.run_frames(position, [
            [self.click(*source)],
            [self.click(*target)],
        ])
        self.assertEqual(self.game.moves, [])
        self.assertEqual(frames[1]["promotion"], target)
        self.assertTrue(position.is_white_to_move)

    def test_check_highlight_updates_after_moves_and_survives_invalid_drops(self):
        for attacking_white, king_row, rook_row in ((True, 0, 2), (False, 7, 5)):
            with self.subTest(attacking_white=attacking_white):
                position = Position()
                position.board.fill(0)
                position.is_white_to_move = attacking_white
                sign = 1 if attacking_white else -1
                position.board[7 if attacking_white else 0, 7] = sign * Piece.KING
                position.board[king_row, 4] = -sign * Piece.KING
                position.board[rook_row, 0] = sign * Piece.ROOK
                unsafe_row = king_row + (1 if king_row == 0 else -1)
                frames, _ = self.run_frames(position, [
                    [],
                    [self.click(rook_row, 0)],
                    [self.click(rook_row, 4)],
                    [self.click(king_row, 4)],
                    [self.motion(unsafe_row, 4)],
                    [self.release(unsafe_row, 4)],
                    [self.click(king_row, 5)],
                ])
                self.assertEqual(frames[0]["checked"], set())
                for index in (2, 3, 4, 5):
                    self.assertEqual(frames[index]["checked"], {(king_row, 4)})
                self.assertEqual(frames[6]["checked"], set())
                self.assertEqual(self.game.moves, [
                    Move((rook_row, 0), (rook_row, 4)),
                    Move((king_row, 4), (king_row, 5)),
                ])

    def test_initial_check_detection_respects_blockers(self):
        for blocked in (True, False):
            with self.subTest(blocked=blocked):
                position = Position()
                position.board.fill(0)
                position.board[7, 4] = Piece.KING
                position.board[0, 0] = -Piece.KING
                position.board[0, 4] = -Piece.ROOK
                if blocked:
                    position.board[6, 4] = Piece.PAWN
                frames, _ = self.run_frames(position, [[]])
                self.assertEqual(frames[0]["checked"], set() if blocked else {(7, 4)})

    def test_castling_by_click_and_drag_moves_both_pieces(self):
        for target_col, rook_col, rook_target, drag in ((6, 7, 5, False), (2, 0, 3, True)):
            with self.subTest(target_col=target_col):
                position = Position()
                position.board.fill(0)
                position.board[7, 4] = Piece.KING
                position.board[7, 0] = position.board[7, 7] = Piece.ROOK
                position.board[0, 4] = -Piece.KING
                action = (
                    [self.motion(7, target_col), self.release(7, target_col)]
                    if drag else [self.click(7, target_col), self.release(7, target_col)]
                )
                frames, _ = self.run_frames(position, [[self.click(7, 4)], action])
                self.assertIn((7, target_col), frames[0]["legal"])
                self.assertEqual(self.game.moves, [Move((7, 4), (7, target_col))])
                self.assertEqual(position.board[7, target_col], Piece.KING)
                self.assertEqual(position.board[7, rook_target], Piece.ROOK)
                self.assertEqual(position.board[7, 4], Piece.EMPTY)
                self.assertEqual(position.board[7, rook_col], Piece.EMPTY)
                self.assertEqual(frames[1]["legal"], set())
                self.assertFalse(frames[1]["ghost"])

    def test_en_passant_by_click_and_drag_removes_the_adjacent_pawn(self):
        for drag in (False, True):
            with self.subTest(drag=drag):
                position = Position()
                position.board.fill(0)
                position.board[7, 7] = Piece.KING
                position.board[0, 7] = -Piece.KING
                position.board[3, 4] = Piece.PAWN
                position.board[3, 3] = -Piece.PAWN
                position.en_passant_square = (2, 3)
                action = (
                    [self.motion(2, 3), self.release(2, 3)]
                    if drag else [self.click(2, 3), self.release(2, 3)]
                )
                frames, _ = self.run_frames(position, [[self.click(3, 4)], action])
                self.assertIn((2, 3), frames[0]["legal"])
                self.assertEqual(self.game.moves, [Move((3, 4), (2, 3))])
                self.assertEqual(position.board[2, 3], Piece.PAWN)
                self.assertEqual(position.board[3, 3], Piece.EMPTY)
                self.assertEqual(position.board[3, 4], Piece.EMPTY)
                self.assertFalse(position.is_white_to_move)
                self.assertIsNone(position.en_passant_square)
                self.assertFalse(frames[1]["ghost"])


if __name__ == "__main__":
    unittest.main()
