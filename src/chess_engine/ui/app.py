import pygame
from .board_view import BoardView
from ..core.position import Position


def main():
    pygame.init()
    screen = pygame.display.set_mode((640, 640))
    pygame.display.set_caption("Chess")
    clock = pygame.time.Clock()

    position = Position()
    board_view = BoardView()

    selected_square = None
    pressed_square = None
    press_pos = None
    dragged_square = None
    cursor_pos = (0, 0)

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                square = board_view.get_square_at_mouse(event.pos)
                if square is None or square == selected_square:
                    selected_square = None
                elif position.board[square] != 0:
                    selected_square = square
                else:
                    selected_square = None

                if square is not None and position.board[square] != 0:
                    pressed_square = square
                    press_pos = event.pos
                else:
                    pressed_square = None
                    press_pos = None
            elif event.type == pygame.MOUSEMOTION:
                cursor_pos = event.pos
                if pressed_square is not None and press_pos is not None and dragged_square is None and event.buttons[0]:
                    dragged_square = pressed_square
                    selected_square = pressed_square
                    board_view.begin_drag(position.board[dragged_square])
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                if dragged_square is not None:
                    board_view.end_drag()
                    dragged_square = None
                pressed_square = None
                press_pos = None

        screen.fill((22, 21, 18))
        board_view.draw(screen, position.board, selected_square, dragged_square, cursor_pos)
        pygame.display.flip()
        clock.tick(60)

    pygame.quit()

if __name__ == "__main__":
    main()
