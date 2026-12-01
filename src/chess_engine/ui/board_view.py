import pygame
from pathlib import Path
from ..core.position import PROMOTION_PIECES, Piece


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

    def draw(self, screen, board, selected_square=None, dragged_square=None, cursor_pos=(0,0), legal_squares=(), checked_squares=(), promotion_square=None):
        self._draw_board(screen)
        if selected_square is not None and selected_square not in checked_squares:
            self._highlight_square(screen, selected_square)
        self._draw_check_highlights(screen, checked_squares)
        self._draw_pieces(screen, board, dragged_square)
        self._draw_legal_moves(screen, legal_squares)
        if dragged_square is not None:
            self._draw_drag_preview(screen, board, dragged_square, cursor_pos)
        if promotion_square is not None:
            self._draw_promotion_picker(screen, promotion_square, cursor_pos)
        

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

    def _draw_legal_moves(self, screen, legal_squares):
        if not legal_squares:
            return

        marker = pygame.Surface((self.square_size, self.square_size), pygame.SRCALPHA)
        center = (self.square_size // 2, self.square_size // 2)
        color = (40, 110, 20, 160)
        pygame.draw.circle(marker, color, center, self.square_size // 7)

        for row, col in legal_squares:
            screen.blit(marker, (col * self.square_size, row * self.square_size))

    def _draw_check_highlights(self, screen, checked_squares):
        for square in checked_squares:
            self._highlight_square(screen, square, color=(220, 40, 40, 170))

    def _promotion_options(self, square):
        row, col = square
        direction = 1 if row == 0 else -1
        for index, piece in enumerate(PROMOTION_PIECES):
            rect = pygame.Rect(
                col * self.square_size, (row + index * direction) * self.square_size,
                self.square_size, self.square_size,
            )
            yield piece, rect

    def _draw_promotion_picker(self, screen, square, cursor_pos):
        shade = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 110))
        screen.blit(shade, (0, 0))
        sign = 1 if square[0] == 0 else -1
        for piece, rect in self._promotion_options(square):
            color = (190, 210, 165) if rect.collidepoint(cursor_pos) else (245, 240, 229)
            pygame.draw.rect(screen, color, rect)
            screen.blit(self.piece_images[sign * piece], rect)
            pygame.draw.rect(screen, (65, 60, 55), rect, width=1)

    def get_promotion_at_mouse(self, pos, square) -> Piece | None:
        for piece, rect in self._promotion_options(square):
            if rect.collidepoint(pos):
                return piece
        return None

    def _highlight_square(self, screen, square, color=(40, 110, 20, 100)):
        row, col = square
        s = pygame.Surface((self.square_size, self.square_size), pygame.SRCALPHA)
        s.fill(color)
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
