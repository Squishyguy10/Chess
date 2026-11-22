import pygame
from pathlib import Path
from ..core.position import Piece


class BoardView:
    def __init__(self):
        self.square_size = 80
        self.piece_images = self._load_piece_images()

    def _load_piece_images(self):
        assets_path = Path(__file__).resolve().parents[3].joinpath("assets", "pieces")
        piece_images = {}
        for piece in Piece:
            if piece == Piece.EMPTY:
                continue

            for sign, color in ((1, "w"), (-1, "b")):
                filename = f"{piece.name.lower()}-{color}.svg"
                image = pygame.image.load(str(assets_path.joinpath(filename))).convert_alpha()
                piece_images[piece * sign] = pygame.transform.smoothscale(image, (self.square_size, self.square_size))

        return piece_images

    def draw(self, screen, board):
        self._draw_board(screen)
        self._draw_pieces(screen, board)

    def _draw_board(self, screen):
            colors = [(235, 209, 166), (165, 136, 97)]
            for row in range(8):
                for col in range(8):
                    color = colors[(row + col) % 2]
                    pygame.draw.rect(screen, color, pygame.Rect(col * self.square_size, row * self.square_size, self.square_size, self.square_size))
    
    def _draw_one_piece(self, screen, row, col, piece):
        piece_image = self.piece_images[piece]
        screen.blit(piece_image, (col * self.square_size, row * self.square_size))

    def _draw_pieces(self, screen, board):
        for row in range(8):
            for col in range(8):
                piece = board[row, col]
                if piece != 0:
                    self._draw_one_piece(screen, row, col, piece)
    