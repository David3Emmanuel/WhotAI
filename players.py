import random
from typing import Sequence
from cards import CardShape, WhotCard
from rules import WhotRules
from player import WhotPlayer, best_one_with_followup


class RandomWhotPlayer(WhotPlayer):

    count = 1

    def __init__(self):
        super().__init__(f"Random#{RandomWhotPlayer.count}")
        RandomWhotPlayer.count += 1

    def think(self, top_card: WhotCard, required_shape: CardShape | None, required_defense: bool, rules: Sequence[WhotRules], double_deck_number: int | None = None) -> WhotCard | None | tuple[WhotCard, CardShape]:
        if double_deck_number is not None:
            valid_moves = [c for c in self._hand if c.number == double_deck_number and c.shape != CardShape.WHOT]
        else:
            valid_moves = self._valid_moves(top_card, required_shape, required_defense)
        if not valid_moves: return None
        move = random.choice(valid_moves + [None])
        if move is None: return None
        if move.shape == CardShape.WHOT:
            new_shape = random.choice([shape for shape in CardShape if shape != CardShape.WHOT])
            return move, new_shape
        return move


class IdiotWhotPlayer(WhotPlayer):

    count = 1

    def __init__(self):
        super().__init__(f"Idiot#{IdiotWhotPlayer.count}")
        IdiotWhotPlayer.count += 1

    def think(self, top_card: WhotCard, required_shape: CardShape | None, required_defense: bool, rules: Sequence[WhotRules], double_deck_number: int | None = None) -> WhotCard | None | tuple[WhotCard, CardShape]:
        return None


class GreedyWhotPlayer(WhotPlayer):

    count = 1

    def __init__(self):
        super().__init__(f"Greedy#{GreedyWhotPlayer.count}")
        GreedyWhotPlayer.count += 1

    def think(self, top_card: WhotCard, required_shape: CardShape | None, required_defense: bool, rules: Sequence[WhotRules], double_deck_number: int | None = None) -> WhotCard | None | tuple[WhotCard, CardShape]:
        if double_deck_number is not None:
            same_number = [c for c in self._hand if c.number == double_deck_number and c.shape != CardShape.WHOT]
            return same_number[0] if same_number else None

        valid_moves = self._valid_moves(top_card, required_shape, required_defense)
        if not valid_moves: return None

        whot_move = next((card for card in valid_moves if card.shape == CardShape.WHOT), None)
        if whot_move:
            shape_counts = {
                shape: sum(card.number for card in self._hand if card.shape == shape)
                for shape in CardShape if shape != CardShape.WHOT
            }
            best_shape = max(shape_counts, key=lambda shape: shape_counts[shape])
            return whot_move, best_shape

        one_play = best_one_with_followup(self._hand, valid_moves)
        if one_play:
            return one_play

        return max(valid_moves, key=lambda c: c.number)


class WickedWhotPlayer(WhotPlayer):

    count = 1

    def __init__(self):
        super().__init__(f"Wicked#{WickedWhotPlayer.count}")
        WickedWhotPlayer.count += 1

    def _evil_score(self, card: WhotCard, rules: Sequence[WhotRules]) -> int:
        if card.number == 2:
            return 200
        if card.number == 5 and WhotRules.PICK_THREE in rules:
            return 190
        if card.number == 8 and WhotRules.SUSPENSION in rules:
            return 180
        if card.number == 14:
            return 150
        return card.number

    def think(self, top_card: WhotCard, required_shape: CardShape | None, required_defense: bool, rules: Sequence[WhotRules], double_deck_number: int | None = None) -> WhotCard | None | tuple[WhotCard, CardShape]:
        if double_deck_number is not None:
            same_number = [c for c in self._hand if c.number == double_deck_number and c.shape != CardShape.WHOT]
            return same_number[0] if same_number else None

        valid_moves = self._valid_moves(top_card, required_shape, required_defense)
        if not valid_moves: return None

        whot_move = next((card for card in valid_moves if card.shape == CardShape.WHOT), None)
        if whot_move:
            shape_counts = {
                shape: sum(card.number for card in self._hand if card.shape == shape)
                for shape in CardShape if shape != CardShape.WHOT
            }
            best_shape = max(shape_counts, key=lambda shape: shape_counts[shape])
            return whot_move, best_shape

        one_play = best_one_with_followup(self._hand, valid_moves)
        if one_play:
            return one_play

        return max(valid_moves, key=lambda c: self._evil_score(c, rules))


class HumanWhotPlayer(WhotPlayer):

    def __init__(self, name: str = "Human"):
        super().__init__(name)

    def think(self, top_card: WhotCard, required_shape: CardShape | None, required_defense: bool, _rules: Sequence[WhotRules], double_deck_number: int | None = None) -> WhotCard | None | tuple[WhotCard, CardShape]:
        if double_deck_number is not None:
            options = [c for c in self._hand if c.number == double_deck_number and c.shape != CardShape.WHOT]
            if not options:
                return None
            print(f"\nDouble-deck! Play another {double_deck_number}?")
            for i, card in enumerate(options):
                print(f"  [{i}] {card}")
            raw = input("Enter card number (or Enter to stop): ").strip()
            if not raw:
                return None
            try:
                return options[int(raw)]
            except (ValueError, IndexError):
                return None

        valid_moves = self._valid_moves(top_card, required_shape, required_defense)
        top_label = f"{top_card}" + (f" (calls {required_shape.value})" if required_shape else "")
        if required_defense:
            top_label += " [DEFEND]"
        print(f"\nTop card: {top_label}")
        print(f"Your hand: {', '.join(str(c) for c in self._hand)}")
        print(f"Valid moves:")
        for i, card in enumerate(valid_moves):
            print(f"  [{i}] {card}")
        raw = input("Enter move number (or Enter to pass): ").strip()
        if not raw:
            return None
        try:
            move = valid_moves[int(raw)]
        except (ValueError, IndexError):
            print("Invalid input, passing.")
            return None

        if move.shape == CardShape.WHOT:
            shapes = [s for s in CardShape if s != CardShape.WHOT]
            print("Call a shape:")
            for i, shape in enumerate(shapes):
                print(f"  [{i}] {shape.value}")
            try:
                new_shape = shapes[int(input("Enter shape number: ").strip())]
            except (ValueError, IndexError):
                new_shape = shapes[0]
            return move, new_shape

        return move
