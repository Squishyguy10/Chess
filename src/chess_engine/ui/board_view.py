import pygame
from pathlib import Path
from ..core.position import Piece


class BoardView:
    def __init__(self):
        self.square_size = 80
        self.piece_images = self._load_piece_images()
        self.ghost_image = None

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

    def draw(self, screen, board, selected_square=None, dragged_square=None, cursor_pos=(0,0)):
        self._draw_board(screen)
        if selected_square is not None:
            self._highlight_square(screen, selected_square)
        self._draw_pieces(screen, board, dragged_square)
        if dragged_square is not None:
            self._draw_drag_preview(screen, board, dragged_square, cursor_pos)
        

    def _draw_board(self, screen):
            colors = [(235, 209, 166), (165, 136, 97)]
            for row in range(8):
                for col in range(8):
                    color = colors[(row + col) % 2]
                    pygame.draw.rect(screen, color, pygame.Rect(col * self.square_size, row * self.square_size, self.square_size, self.square_size))
    
    def _draw_one_piece(self, screen, row, col, piece):
        piece_image = self.piece_images[piece]
        screen.blit(piece_image, (col * self.square_size, row * self.square_size))

    def _draw_pieces(self, screen, board, dragged_square=None):
        for row in range(8):
            for col in range(8):
                piece = board[row, col]
                if piece != 0 and (row, col) != dragged_square:
                    self._draw_one_piece(screen, row, col, piece)

    def _draw_drag_preview(self, screen, board, dragged_square, cursor_pos):
        row, col = dragged_square
        screen.blit(self.ghost_image, (col * self.square_size, row * self.square_size))
        image = self.piece_images[board[dragged_square]]
        screen.blit(image, image.get_rect(center=cursor_pos))

    def _highlight_square(self, screen, square):
        row, col = square
        highlight_color = (40, 110, 20, 100)
        s = pygame.Surface((self.square_size, self.square_size), pygame.SRCALPHA)
        s.fill(highlight_color)
        screen.blit(s, (col * self.square_size, row * self.square_size))

    def get_square_at_mouse(self, pos):
        x, y = pos
        col = x // self.square_size
        row = y // self.square_size
        if 0 <= row < 8 and 0 <= col < 8:
            return row, col
        return None

    def begin_drag(self, piece):
        self.ghost_image = self.piece_images[piece].copy()
        self.ghost_image.set_alpha(110)

    def end_drag(self):
        self.ghost_image = None
