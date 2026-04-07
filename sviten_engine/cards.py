from __future__ import annotations

from dataclasses import dataclass
import random
from typing import List

RANKS = list(range(2, 15))
SUITS = ["c", "d", "h", "s"]


@dataclass(frozen=True)
class Card:
    rank: int
    suit: str

    def as_dict(self) -> dict:
        return {"rank": self.rank, "suit": self.suit}


def build_deck() -> List[Card]:
    return [Card(rank=r, suit=s) for s in SUITS for r in RANKS]


def shuffled_deck(seed: int) -> List[Card]:
    deck = build_deck()
    rng = random.Random(seed)
    rng.shuffle(deck)
    return deck
