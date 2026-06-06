from typing import Sequence
from cards import CardShape, WhotCard
from rules import WhotRule


def is_valid_move(card: WhotCard, top_card: WhotCard, required_shape: CardShape | None, required_defense: bool) -> bool:
    if required_defense:
        return card.number == top_card.number

    if card.shape == CardShape.WHOT: return True

    if required_shape:
        return card.shape == required_shape

    return card.shape == top_card.shape or card.number == top_card.number


def best_one_with_followup(hand: list[WhotCard], valid_moves: list[WhotCard]) -> WhotCard | None:
    for one in (c for c in valid_moves if c.number == 1):
        if any(c is not one and is_valid_move(c, one, None, False) for c in hand):
            return one
    return None


class WhotPlayer:

    name : str
    _hand: list[WhotCard]

    def __init__(self, name: str):
        self.name = name
        self._hand = []

    def __str__(self):
        return f"{self.name}: {len(self._hand)} cards"

    def receive_cards(self, card: WhotCard | list[WhotCard]):
        if isinstance(card, list):
            self._hand.extend(card)
        else:
            self._hand.append(card)

    def _valid_moves(self, top_card: WhotCard, required_shape: CardShape | None, required_defense: bool) -> list[WhotCard]:
        return [card for card in self._hand if is_valid_move(card, top_card, required_shape, required_defense)]

    def think(
        self,
        top_card: WhotCard,
        required_shape: CardShape | None,
        required_defense: bool,
        rules: Sequence[WhotRule],
        double_deck_number: int | None = None
    ) -> WhotCard | None | tuple[WhotCard, CardShape]:
        raise NotImplementedError

    def release_card(self, card: WhotCard):
        self._hand.remove(card)

    def total_hand(self) -> int:
        return sum(2*card.number if card.shape == CardShape.STAR else card.number for card in self._hand)
