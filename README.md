# WhotAI

A simulator for Whot!, the Nigerian card game, with computer players that range from random to a
small neural network. You can watch them play each other or join in from the terminal.

The neural network player isn't trained yet. It picks its moves with random starting weights, so for
now the rule-based players are the ones worth playing against.

## Running it

You need Python 3.13 or later and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run main.py
```

By default, four neural network players play one game, and each turn is printed as it happens.
[`sample`](sample) shows the output of a full game.

To choose who plays, edit the `players` list in `main.py`. Add `HumanWhotPlayer()` to play yourself.

## Players

| Player                  | How it plays                                                       |
| ----------------------- | ------------------------------------------------------------------ |
| `RandomWhotPlayer`      | Picks any valid move, and sometimes passes                         |
| `GreedyWhotPlayer`      | Gets rid of its highest cards first                                |
| `WickedWhotPlayer`      | Prefers cards that hurt the other players, such as pick two        |
| `StatelessAIWhotPlayer` | Scores each valid card with a neural network and plays the highest |
| `HumanWhotPlayer`       | Asks you for each move                                             |

"Stateless" means the network sees only the current turn: the top card, any requested shape or
penalty, the rules in play and the card it is considering. It doesn't remember earlier turns or
count the other players' cards.

## Rules

Everyone starts with five cards. You play a card that matches the top card's shape or number, or
draw one from the market if you can't. A Whot card (20) can be played on anything except a penalty,
and lets you request a shape.

| Card | Effect                                               |
| ---- | ---------------------------------------------------- |
| 1    | Play again                                           |
| 2    | The next player draws two, or defends with another 2 |
| 14   | Everyone else draws one                              |

These rules are optional. Turn them on in the `rules` list in `main.py`:

| Rule               | Effect                                                         |
| ------------------ | -------------------------------------------------------------- |
| `PICK_THREE`       | A 5 makes the next player draw three, or defend with another 5 |
| `SUSPENSION`       | An 8 skips the next player                                     |
| `DOUBLE_DECKING`   | You can play several cards of the same number in one turn      |
| `COMPOUND_DEFENSE` | Penalties add up when players defend                           |

The game ends when someone runs out of cards. Players are ranked by the total left in their hands,
lowest first, and stars count double.

## Code

- `game.py` runs the game: dealing, turns, penalties and scoring
- `players.py` has the rule-based and human players
- `ai.py` has the neural network and the player that uses it
- `player.py`, `cards.py` and `rules.py` define the shared pieces

## Next

- Train the network by having it play against the rule-based players
- Measure each player's win rate over many games
