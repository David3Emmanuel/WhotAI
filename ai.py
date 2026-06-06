from player import WhotPlayer
from cards import WhotCard, CardShape
from rules import WhotRule
from typing import Sequence, Callable, Type, TypeVar
from enum import Enum

import torch
from torch import nn

class MLP(nn.Module):
    
    layers: nn.ModuleList
    hidden_activation: Callable
    output_activation: Callable
    
    def __init__(
        self,
        input: int, output: int,
        hidden: Sequence[int] | None = None,
        hidden_activation: Callable | None = None,
        output_activation: Callable | None = None,
    ):
        super().__init__()
        
        sizes = [input, *(hidden or []), output]
        self.layers = nn.ModuleList([nn.Linear(i,j) for i,j in zip(sizes[:-1], sizes[1:])])
        self.hidden_activation = hidden_activation or nn.functional.leaky_relu
        self.output_activation = output_activation or (lambda x: x)
    
    def forward(self, x):
        for layer in self.layers[:-1]:
            x = self.hidden_activation(layer(x))
        return self.output_activation(self.layers[-1](x))


def WhotModel() -> MLP:
    
    # def think(
    #     self,
    #     top_card: WhotCard,
    #     required_shape: CardShape | None,
    #     required_defense: bool,
    #     rules: Sequence[WhotRules],
    #     double_deck_number: int | None = None
    # ) -> WhotCard | None | tuple[WhotCard, CardShape]
    
    # Shape: categorical (5+1 = 6)
    # Number: categorical (14+1 = 15)
    # Card: shape + number (6+15 = 21)
    # Rule: categorical (n)
    
    N_SHAPE  = len(CardShape)
    N_NUMBER = 15
    N_CARD   = N_SHAPE + N_NUMBER
    N_RULE   = len(WhotRule)
    
    # Input is think parameters + particular card
    # Output is value of playing that card
    
    base_input_size = N_CARD + N_SHAPE + 1 + N_RULE + N_NUMBER
    input_size = base_input_size + N_CARD
    output_size = 1
    
    # Hidden layers half input size until output size
    hidden_sizes = []
    size = input_size
    while size > 2*output_size:
        size //= 2
        hidden_sizes.append(size)
    
    return MLP(
        input_size, output_size, hidden_sizes,
        output_activation=nn.functional.sigmoid
    )


def enum_to_vector(
    enum: Enum | None = None,
    cls: Type[Enum] | None = None
) -> torch.Tensor:
    values = list(type(enum)) if enum else list(cls) if cls else []
    vector = torch.tensor(
        [1 if e == enum else 0 for e in values],
        dtype=torch.float32
    )
    return vector

T = TypeVar("T", bound=Enum)

def enum_list_to_vector(enums: Sequence[T]) -> torch.Tensor:
    if not enums:
        return torch.tensor([], dtype=torch.float32)

    values = list(type(enums[0]))
    vector = torch.tensor(
        [1 if e in enums else 0 for e in values],
        dtype=torch.float32
    )
    return vector



def card_to_vector(card: WhotCard) -> torch.Tensor:
    shape_vector = enum_to_vector(card.shape)
    number_vector = card_number_to_vector(card.number)
    return torch.cat((shape_vector, number_vector))

def card_number_to_vector(number: int | None) -> torch.Tensor:
    number_vector = torch.zeros(15, dtype=torch.float32)
    if number is None: return number_vector
    idx = 0 if number == 20 else number
    number_vector[idx] = 1.0
    return number_vector


class StatelessAIWhotPlayer(WhotPlayer):
    
    count = 1
    model: nn.Module

    def __init__(self, model: nn.Module | None = None):
        super().__init__(f"StatelessAI#{StatelessAIWhotPlayer.count}")
        StatelessAIWhotPlayer.count += 1
        
        self.model = model or WhotModel()
    
    def think(
        self,
        top_card: WhotCard,
        required_shape: CardShape | None,
        required_defense: bool,
        rules: Sequence[WhotRule],
        double_deck_number: int | None = None
    ) -> WhotCard | None | tuple[WhotCard, CardShape]:
        
        valid_moves = self._valid_moves(top_card, required_shape, required_defense)
        
        if not valid_moves:
            return None
        
        def build_input(options: Sequence[WhotCard]):
            base_input = torch.cat((
                card_to_vector(top_card),
                enum_to_vector(required_shape, CardShape),
                torch.tensor([required_defense], dtype=torch.float32),
                enum_list_to_vector(rules),
                card_number_to_vector(double_deck_number)
            ))
            
            return torch.stack([
                torch.cat((base_input, card_to_vector(card)))
                for card in options
            ])
            
        def select_best_move(valid_moves):
            input = build_input(valid_moves)
            values: torch.Tensor = self.model(input)
            best_idx = torch.argmax(values).item()
            best_move = valid_moves[int(best_idx)]
            return best_move
        
        best_move = select_best_move(valid_moves)
        
        # Check for 20
        if best_move.shape == CardShape.WHOT:
            assert best_move.number == 20
            options = [WhotCard(shape, 20) for shape in CardShape if shape != CardShape.WHOT]
            best_option = select_best_move(options)
            return best_move, best_option.shape
        
        return best_move
