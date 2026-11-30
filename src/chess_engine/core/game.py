from .position import Position
from .move import Move


class Game:
    def __init__(self):
        self.position = Position()
        self.moves: list[Move] = []
