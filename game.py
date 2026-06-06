import random
from typing import Sequence
from cards import ALL_CARDS, CardShape, WhotCard
from rules import WhotRules
from player import WhotPlayer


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

    def record_move(self, move: WhotCard):
        self.stack.append(move)
        self.current_player.release_card(move)
        self.n_cards[self.current_player.name] -= 1

    def _process_move(self, move: WhotCard, new_shape: CardShape | None):
        self.required_shape = None
        self.required_defense = False
        if move.shape == CardShape.WHOT:
            assert new_shape is not None
            self.required_shape = new_shape
            self._rotate_turn()
        elif move.number == 1:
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
            self._rotate_turn(2 if WhotRules.SUSPENSION in self.rules else 1)
        elif move.number == 14:
            for player in self.players:
                if player is not self.current_player:
                    self._give_player_cards(player, 1)
        else:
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
