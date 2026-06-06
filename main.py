from enum import Enum, auto
from dataclasses import dataclass
from typing import Sequence
import random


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

"""
## Interface Between Game and Player

`Player` is the only one who knows their `hand`. `Game` only knows how many cards each `Player` has.

- `Game` `begin`s and:
  - shuffles `market` and empties `stack`
  - gives each `player` `receive_card`s
  - keeps track of number of cards in each `player`'s `hand`
  - sets `top_card` from `market`
  - selects `current_player` to start

- On each turn:
  - `Game` sends `top_card` to `current_player`
  - `current_player` `think`s and responds with `card` or `pass`
  - `Game` checks if `card` is a `valid_move` against `top_card`
  - `Game` updates `market` or `stack` accordingly
  - `Game` updates its count of `current_player`'s `hand`
  - `Game` checks for win condition (empty `hand`) and ends if met
  - Otherwise, `Game` handles any special card effects (e.g., skip, reverse, draw)
  - `Game` moves to next `current_player` if turn continues
"""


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
    
    def think(self, top_card: WhotCard, required_shape: CardShape | None, required_defense: bool, rules: "Sequence[WhotRules]", double_deck_number: int | None = None) -> WhotCard | None | tuple[WhotCard, CardShape]:
        raise NotImplementedError
    
    def release_card(self, card: WhotCard):
        self._hand.remove(card)
    
    def total_hand(self) -> int:
        return sum(2*card.number if card.shape == CardShape.STAR else card.number for card in self._hand)


class WhotRules(Enum):
    PICK_THREE       = auto()
    SUSPENSION       = auto()
    DOUBLE_DECKING   = auto()
    COMPOUND_DEFENSE = auto()


class WhotGame:
    
    n_deals: int
    players: Sequence[WhotPlayer]
    market: list[WhotCard]
    stack: list[WhotCard]
    n_cards: dict[str, int]
    current_player_index: int
    required_shape: CardShape | None
    required_defense: bool
    defense_penalty: int
    rules: Sequence[WhotRules]
    
    
    def __init__(self, players: Sequence[WhotPlayer], n_deals: int = 5, rules: Sequence[WhotRules] | None = None):
        
        assert len(players) >= 2, "At least 2 players are required"
        assert n_deals > 0, "At least 1 card must be dealt to each player"
        
        names = set()
        for player in players:
            assert player.name not in names, f"Duplicate player name: {player.name}"
            names.add(player.name)
        
        self.players = players
        self.n_deals = n_deals
        self.rules = rules or []
        self._reset()
    
    def _reset(self):
        self.market = ALL_CARDS.copy()
        random.shuffle(self.market)
        self.stack = []
        self.n_cards = {player.name: 0 for player in self.players}
        self.current_player_index = 0
        self.required_shape = None
        self.required_defense = False
        self.defense_penalty = 0

    def begin(self):
        self._reset()
        for _ in range(self.n_deals):
            for player in self.players:
                player.receive_cards(self._pop_from_market())
                self.n_cards[player.name] += 1
        self.stack += self._pop_from_market()
    
    @property
    def top_card(self) -> WhotCard:
        return self.stack[-1]
    
    @property
    def current_player(self) -> WhotPlayer:
        return self.players[self.current_player_index]
    
    def _pop_from_market(self, n: int = 1) -> list[WhotCard]:
        rem = 0

        if len(self.market) < n:
            rem = n - len(self.market)
            n = len(self.market)
        cards = [self.market.pop() for _ in range(n)]

        if rem > 0 and len(self.stack) > 1:
            self.market = self.stack[:-1]
            self.stack = [self.stack[-1]]
            random.shuffle(self.market)
            available = min(rem, len(self.market))
            cards += [self.market.pop() for _ in range(available)]

        return cards

    def _give_player_cards(self, player: WhotPlayer, n: int):
        for _ in range(n):
            received = self._pop_from_market()
            if not received:
                break
            player.receive_cards(received)
            self.n_cards[player.name] += 1
    
    def _pass_turn(self):

        if self.required_defense:
            print(f"{self.current_player.name} failed to defend against {self.top_card}")
            self._give_player_cards(self.current_player, self.defense_penalty)
            self.required_defense = False
            self.defense_penalty = 0
        else:
            self._give_player_cards(self.current_player, 1)

        self._rotate_turn()

    def _rotate_turn(self, n: int = 1):
        self.current_player_index = (self.current_player_index + n) % len(self.players)
    
    def play_turn(self) -> tuple[WhotPlayer, WhotCard | None | tuple[WhotCard, CardShape] | list[WhotCard]]:
        player = self.current_player
        valid_moves = player._valid_moves(self.top_card, self.required_shape, self.required_defense)
        if not valid_moves:
            self._pass_turn()
            return player, None

        move = player.think(self.top_card, self.required_shape, self.required_defense, self.rules)
        new_shape = None
        if isinstance(move, tuple):
            move, new_shape = move
            if not move.shape == CardShape.WHOT or new_shape is None:
                print(f"Invalid move by {player.name}: {move} with new shape {new_shape}")
                self._pass_turn()
                return player, None

        if move is None:
            self._pass_turn()
            return player, None

        self.record_move(move)
        first_move = move

        double_decked: list[WhotCard] = []
        if WhotRules.DOUBLE_DECKING in self.rules and move.shape != CardShape.WHOT:
            while any(c.number == move.number and c.shape != CardShape.WHOT for c in player._hand):
                dd = player.think(self.top_card, self.required_shape, self.required_defense, self.rules, double_deck_number=move.number)
                if not isinstance(dd, WhotCard) or dd.number != move.number or dd.shape == CardShape.WHOT:
                    break
                self.record_move(dd)
                double_decked.append(dd)
                if WhotRules.COMPOUND_DEFENSE in self.rules:
                    if move.number == 2:
                        self.defense_penalty += 2
                    elif move.number == 5 and WhotRules.PICK_THREE in self.rules:
                        self.defense_penalty += 3
                move = dd

        self._process_move(move, new_shape)
        if self.n_cards[player.name] == 1:
            print(f">>> {player.name} has one card left!")
        if double_decked:
            return player, [first_move] + double_decked
        if new_shape is not None:
            return player, (first_move, new_shape)
        return player, first_move

    def record_move(self, move):
        self.stack.append(move)
        self.current_player.release_card(move)
        self.n_cards[self.current_player.name] -= 1

    def _process_move(self, move: WhotCard, new_shape: CardShape | None):
        self.required_shape = None
        self.required_defense = False
        if move.shape == CardShape.WHOT:
            # Player requires a specific shape
            assert new_shape is not None
            self.required_shape = new_shape
            self._rotate_turn()
        elif move.number == 1:
            # Still the same player's turn
            pass
        elif move.number == 2:
            self._rotate_turn()
            self.required_defense = True
            if WhotRules.COMPOUND_DEFENSE in self.rules:
                self.defense_penalty += 2
            else:
                self.defense_penalty = 2
        elif move.number == 5:
            self._rotate_turn()
            if WhotRules.PICK_THREE in self.rules:
                self.required_defense = True
                if WhotRules.COMPOUND_DEFENSE in self.rules:
                    self.defense_penalty += 3
                else:
                    self.defense_penalty = 3
        elif move.number == 8:
            # Next player misses a turn
            self._rotate_turn(2 if WhotRules.SUSPENSION in self.rules else 1)
        elif move.number == 14:
            # General market: all other players take a card
            for player in self.players:
                if player is not self.current_player:
                    self._give_player_cards(player, 1)
            # Current player gets another turn
        else:
            # No special action, just rotate turn
            self._rotate_turn()
    
    def game_over(self) -> bool:
        if any(n == 0 for n in self.n_cards.values()):
            return True
        return len(self.market) == 0 and len(self.stack) <= 1
    
    def print_state(self):
        print(f"Top card: {self.top_card}")
        print(f"Market size: {len(self.market)}")
        print()
        
        for player in self.players:
            print(player)
        
        print()
        print(f"Required shape: {self.required_shape}")
        print(f"Required defense: {self.required_defense}")
        print(f"Defense penalty: {self.defense_penalty}")
        print("-" * 20)
    
    def end(self):
        rank = sorted(self.players, key=lambda p: p.total_hand())
        return [(player.name, player.total_hand()) for player in rank]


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
        move = random.choice(valid_moves + [None])  # Randomly choose to pass sometimes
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
    """
    Always plays the highest number card possible, prioritizing twenties for flexibility.
    When playing a twenty, always requests the shape for which they have the highest total number of cards to maximize future playability.
    """
    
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
    """
    Like Greedy but prioritizes cards that hurt the next player:
    2 (pick 2), 5 with PICK_THREE (pick 3), 8 with SUSPENSION (skip turn), 14 (general market).
    Falls back to highest card when no punishing move is available.
    """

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

    def think(self, top_card: WhotCard, required_shape: CardShape | None, required_defense: bool, rules: Sequence[WhotRules], double_deck_number: int | None = None) -> WhotCard | None | tuple[WhotCard, CardShape]:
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


if __name__ == "__main__":
    players = [
        RandomWhotPlayer(),
        RandomWhotPlayer(),
        GreedyWhotPlayer(),
        GreedyWhotPlayer(),
        WickedWhotPlayer(),
        WickedWhotPlayer(),
        HumanWhotPlayer()
    ]
    random.shuffle(players)
    
    game = WhotGame(players, rules=[
        WhotRules.PICK_THREE,
        WhotRules.SUSPENSION,
        WhotRules.DOUBLE_DECKING,
        WhotRules.COMPOUND_DEFENSE
    ])
    
    game.begin()
    game.print_state()
    
    while not game.game_over():
        player, move = game.play_turn()
        if move is None:
            print(f"{player.name} passes")
        elif isinstance(move, list):
            print(f"{player.name} plays {', '.join(str(c) for c in move)}")
        elif isinstance(move, tuple):
            card, new_shape = move
            print(f"{player.name} plays {card} and requests {new_shape}")
        else:
            print(f"{player.name} plays {move}")
        print("-" * 20)
        game.print_state()
    
    print("Game over!")
    rankings = game.end()
    for i, (name, score) in enumerate(rankings):
        print(f"{i+1}. {name} with {score} points")