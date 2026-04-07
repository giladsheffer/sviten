from __future__ import annotations

from itertools import combinations
from collections import Counter
from typing import Iterable, List, Tuple

from .cards import Card

HandScore = Tuple[int, Tuple[int, ...]]


def _is_straight(ranks: List[int]) -> tuple[bool, int]:
    uniq = sorted(set(ranks), reverse=True)
    if len(uniq) != 5:
        return (False, 0)
    if uniq == [14, 5, 4, 3, 2]:
        return (True, 5)
    for i in range(4):
        if uniq[i] - 1 != uniq[i + 1]:
            return (False, 0)
    return (True, uniq[0])


def evaluate_five_card_hand(cards: Iterable[Card]) -> HandScore:
    hand = list(cards)
    if len(hand) != 5:
        raise ValueError("Exactly 5 cards required")
    ranks = sorted((c.rank for c in hand), reverse=True)
    suits = [c.suit for c in hand]
    rank_counts = Counter(ranks)
    counts_desc = sorted(rank_counts.items(), key=lambda x: (-x[1], -x[0]))
    is_flush = len(set(suits)) == 1
    is_st, high_st = _is_straight(ranks)

    if is_flush and is_st:
        return (8, (high_st,))
    if counts_desc[0][1] == 4:
        quad = counts_desc[0][0]
        kicker = counts_desc[1][0]
        return (7, (quad, kicker))
    if counts_desc[0][1] == 3 and counts_desc[1][1] == 2:
        return (6, (counts_desc[0][0], counts_desc[1][0]))
    if is_flush:
        return (5, tuple(ranks))
    if is_st:
        return (4, (high_st,))
    if counts_desc[0][1] == 3:
        trips = counts_desc[0][0]
        kickers = sorted([r for r in ranks if r != trips], reverse=True)
        return (3, (trips, *kickers))
    if counts_desc[0][1] == 2 and counts_desc[1][1] == 2:
        high_pair = max(counts_desc[0][0], counts_desc[1][0])
        low_pair = min(counts_desc[0][0], counts_desc[1][0])
        kicker = counts_desc[2][0]
        return (2, (high_pair, low_pair, kicker))
    if counts_desc[0][1] == 2:
        pair = counts_desc[0][0]
        kickers = sorted([r for r in ranks if r != pair], reverse=True)
        return (1, (pair, *kickers))
    return (0, tuple(ranks))


def compare_scores(a: HandScore, b: HandScore) -> int:
    if a > b:
        return 1
    if b > a:
        return -1
    return 0


def best_omaha_score(hole: List[Card], board: List[Card]) -> HandScore:
    if len(hole) != 5:
        raise ValueError("Sviten hole hand must have 5 cards")
    if len(board) != 5:
        raise ValueError("Board must have 5 cards")
    best: HandScore | None = None
    for h2 in combinations(hole, 2):
        for b3 in combinations(board, 3):
            score = evaluate_five_card_hand((*h2, *b3))
            if best is None or score > best:
                best = score
    if best is None:
        raise RuntimeError("No Omaha combination found")
    return best
