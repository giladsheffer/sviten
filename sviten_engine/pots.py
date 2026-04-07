from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Set


@dataclass
class Pot:
    amount: int
    eligible_players: List[str]


def build_side_pots(contributions: Dict[str, int], active_players: Set[str]) -> List[Pot]:
    levels = sorted({v for v in contributions.values() if v > 0})
    if not levels:
        return []

    pots: List[Pot] = []
    prev = 0
    for level in levels:
        contributors_at_level = [pid for pid, c in contributions.items() if c >= level]
        width = level - prev
        amount = width * len(contributors_at_level)
        elig = [pid for pid in contributors_at_level if pid in active_players]
        if amount > 0 and elig:
            pots.append(Pot(amount=amount, eligible_players=elig))
        prev = level
    return pots


def split_amount_evenly(amount: int, winners: List[str]) -> Dict[str, int]:
    if not winners:
        return {}
    each = amount // len(winners)
    rem = amount % len(winners)
    ordered = sorted(winners)
    payouts = {pid: each for pid in ordered}
    for i in range(rem):
        payouts[ordered[i]] += 1
    return payouts
