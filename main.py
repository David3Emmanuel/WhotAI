import random
from game import WhotGame
from rules import WhotRule
from players import RandomWhotPlayer, GreedyWhotPlayer, WickedWhotPlayer, HumanWhotPlayer
from ai import StatelessAIWhotPlayer

players = [
    # RandomWhotPlayer(),
    # RandomWhotPlayer(),
    # GreedyWhotPlayer(),
    # GreedyWhotPlayer(),
    # WickedWhotPlayer(),
    # WickedWhotPlayer(),
    # HumanWhotPlayer(),
    StatelessAIWhotPlayer(),
    StatelessAIWhotPlayer(),
    StatelessAIWhotPlayer(),
    StatelessAIWhotPlayer(),
]
random.shuffle(players)

game = WhotGame(players, rules=[
    WhotRule.PICK_THREE,
    WhotRule.SUSPENSION,
    WhotRule.DOUBLE_DECKING,
    WhotRule.COMPOUND_DEFENSE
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
