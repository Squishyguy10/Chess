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

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
        screen.fill((22, 21, 18))
        board_view.draw(screen, position.board)
        pygame.display.flip()
        clock.tick(24)

    pygame.quit()

if __name__ == "__main__":
    main()
