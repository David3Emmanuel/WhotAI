from enum import Enum
from dataclasses import dataclass


class CardShape(Enum):
    CIRCLE   = "CIRCLE"
    CROSS    = "CROSS"
    TRIANGLE = "TRIANGLE"
    SQUARE   = "SQUARE"
    STAR     = "STAR"
    WHOT     = "WHOT"


@dataclass
class WhotCard:
    shape : CardShape
    number: int

    def __str__(self):
        return f"{self.shape.value}({self.number})"


def TwentyWhotCard() -> WhotCard:
    return WhotCard(CardShape.WHOT, 20)


ALL_CARDS = [
    *[WhotCard(CardShape.CIRCLE,   n) for n in [1, 2, 3, 4, 5, 7, 8, 10, 11, 12, 13, 14]],
    *[WhotCard(CardShape.TRIANGLE, n) for n in [1, 2, 3, 4, 5, 7, 8, 10, 11, 12, 13, 14]],
    *[WhotCard(CardShape.CROSS,    n) for n in [1, 2, 3, 5, 7, 10, 11, 13, 14]],
    *[WhotCard(CardShape.SQUARE,   n) for n in [1, 2, 3, 5, 7, 10, 11, 13, 14]],
    *[WhotCard(CardShape.STAR,     n) for n in [1, 2, 3, 4, 5, 7, 8]],
    *[TwentyWhotCard() for _ in range(5)],
]
