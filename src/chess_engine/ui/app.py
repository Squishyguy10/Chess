import pygame
from .board_view import BoardView
from ..core.game import Game
from ..core.move import Move
from ..core.position import Piece, Position
from ..core.rules import is_square_attacked, legal_moves


def _checked_king_squares(position: Position) -> list[tuple[int, int]]:
    checked = []
    for king in (Piece.KING, -Piece.KING):
        rows, cols = (position.board == king).nonzero()
        for row, col in zip(rows, cols):
            square = (int(row), int(col))
            if is_square_attacked(position, square, by_white=king < 0):
                checked.append(square)
    return checked


def main():
    pygame.init()
    screen = pygame.display.set_mode((640, 640))
    pygame.display.set_caption("Chess - White to move")
    clock = pygame.time.Clock()

    game = Game()
    position = game.position
    board_view = BoardView()
    checked_squares = _checked_king_squares(position)

    selected_square: tuple[int, int] | None = None
    available_moves: dict[tuple[int, int], list[Move]] = {}
    pending_promotions: list[Move] = []
    pressed_square: tuple[int, int] | None = None
    press_pos: tuple[int, int] | None = None
    dragged_square: tuple[int, int] | None = None
    cursor_pos = (0, 0)

    def select_square(square: tuple[int, int] | None) -> None:
        nonlocal selected_square, available_moves
        selected_square = square
        available_moves = {}
        turn = "White" if position.is_white_to_move else "Black"
        pygame.display.set_caption(f"Chess - {turn} to move")
        if square is not None:
            piece = position.board[square]
            if piece != 0 and (piece > 0) == position.is_white_to_move:
                for move in legal_moves(position, square):
                    available_moves.setdefault(move.to_square, []).append(move)

    def cancel_drag() -> None:
        nonlocal pressed_square, press_pos, dragged_square
        pressed_square = None
        press_pos = None
        dragged_square = None
        board_view.end_drag()

    def play_move(move: Move) -> None:
        nonlocal checked_squares, pending_promotions
        game.play_move(move)
        pending_promotions = []
        checked_squares = _checked_king_squares(position)
        cancel_drag()
        select_square(None)

    def choose_destination(square: tuple[int, int]) -> None:
        nonlocal pending_promotions
        choices = available_moves[square]
        if choices[0].promotion is not None:
            pending_promotions = choices
            cancel_drag()
            select_square(None)
            turn = "White" if position.is_white_to_move else "Black"
            pygame.display.set_caption(f"Chess - {turn}: choose promotion (Esc to cancel)")
        else:
            play_move(choices[0])

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                break
            elif pending_promotions:
                if event.type == pygame.MOUSEMOTION:
                    cursor_pos = event.pos
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    cursor_pos = event.pos
                    promotion = board_view.get_promotion_at_mouse(event.pos, pending_promotions[0].to_square)
                    if promotion is not None:
                        move = next(move for move in pending_promotions if move.promotion == promotion)
                        play_move(move)
                    else:
                        pending_promotions = []
                        select_square(None)
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    pending_promotions = []
                    select_square(None)
                continue
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                cancel_drag()
                cursor_pos = event.pos
                square = board_view.get_square_at_mouse(event.pos)
                if square is not None and square in available_moves:
                    choose_destination(square)
                    continue

                if square is None or square == selected_square:
                    select_square(None)
                elif position.board[square] != 0:
                    select_square(square)
                else:
                    select_square(None)

                if square is not None:
                    piece = position.board[square]
                    if piece != 0 and (piece > 0) == position.is_white_to_move:
                        pressed_square = square
                        press_pos = event.pos
            elif event.type == pygame.MOUSEMOTION:
                cursor_pos = event.pos
                if not event.buttons[0]:
                    cancel_drag()
                elif pressed_square is not None and press_pos is not None and dragged_square is None:
                    dx = cursor_pos[0] - press_pos[0]
                    dy = cursor_pos[1] - press_pos[1]
                    if dx * dx + dy * dy >= 16:
                        dragged_square = pressed_square
                        if selected_square != pressed_square:
                            select_square(pressed_square)
                        board_view.begin_drag(position.board[dragged_square])
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                if dragged_square is not None:
                    square = board_view.get_square_at_mouse(event.pos)
                    if square is not None and square in available_moves:
                        choose_destination(square)
                cancel_drag()
            elif event.type == pygame.WINDOWFOCUSLOST:
                cancel_drag()

        screen.fill((22, 21, 18))
        board_view.draw(
            screen, position.board, selected_square, dragged_square, cursor_pos,
            legal_squares=available_moves.keys(), checked_squares=checked_squares,
            promotion_square=pending_promotions[0].to_square if pending_promotions else None,
        )
        pygame.display.flip()
        clock.tick(60)

    pygame.quit()

if __name__ == "__main__":
    main()
