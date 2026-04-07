from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Literal, Optional, Set
import random

from .cards import Card, shuffled_deck
from .eval import best_omaha_score, evaluate_five_card_hand
from .pots import build_side_pots, split_amount_evenly

Phase = Literal["preflop", "flop", "draw", "turn", "river", "showdown", "complete"]
Action = Literal["fold", "check", "call", "bet", "raise", "draw"]


@dataclass
class PlayerState:
    player_id: str
    stack: int
    hand: List[Card] = field(default_factory=list)
    folded: bool = False
    all_in: bool = False
    total_contribution: int = 0
    street_contribution: int = 0


@dataclass
class GameState:
    players: List[PlayerState]
    deck: List[Card]
    board: List[Card]
    muck: List[Card]
    phase: Phase
    current_turn: str
    dealer_index: int
    current_bet: int = 0
    min_raise: int = 1
    to_act: Set[str] = field(default_factory=set)
    action_log: List[dict] = field(default_factory=list)
    winner_payouts: Dict[str, int] = field(default_factory=dict)
    seed: int = 0

    def as_dict(self) -> dict:
        return {
            "players": [
                {
                    "player_id": p.player_id,
                    "stack": p.stack,
                    "folded": p.folded,
                    "all_in": p.all_in,
                    "total_contribution": p.total_contribution,
                    "street_contribution": p.street_contribution,
                    "hand": [c.as_dict() for c in p.hand],
                }
                for p in self.players
            ],
            "deck_count": len(self.deck),
            "board": [c.as_dict() for c in self.board],
            "muck_count": len(self.muck),
            "phase": self.phase,
            "current_turn": self.current_turn,
            "dealer_index": self.dealer_index,
            "current_bet": self.current_bet,
            "min_raise": self.min_raise,
            "to_act": sorted(self.to_act),
            "action_log": self.action_log,
            "winner_payouts": self.winner_payouts,
            "seed": self.seed,
        }


def _idx_of(players: List[PlayerState], player_id: str) -> int:
    for i, p in enumerate(players):
        if p.player_id == player_id:
            return i
    raise ValueError(f"Unknown player {player_id}")


def _next_eligible_player(players: List[PlayerState], start_idx: int) -> str:
    n = len(players)
    for step in range(1, n + 1):
        p = players[(start_idx + step) % n]
        if not p.folded and not p.all_in:
            return p.player_id
    return players[start_idx].player_id


def _active_players(state: GameState) -> List[PlayerState]:
    return [p for p in state.players if not p.folded]


def _reset_betting_round(state: GameState) -> None:
    state.current_bet = 0
    state.min_raise = 1
    for p in state.players:
        p.street_contribution = 0
    state.to_act = {p.player_id for p in state.players if not p.folded and not p.all_in}


def _draw_from_deck(state: GameState, count: int) -> List[Card]:
    drawn: List[Card] = []
    while len(drawn) < count:
        if not state.deck:
            if not state.muck:
                raise RuntimeError("No cards left to draw")
            rng = random.Random(state.seed + len(state.action_log))
            rng.shuffle(state.muck)
            state.deck.extend(state.muck)
            state.muck = []
        drawn.append(state.deck.pop())
    return drawn


def create_new_game(
    player_ids: List[str],
    starting_stack: int = 1000,
    seed: int = 1,
    small_blind: int = 5,
    big_blind: int = 10,
) -> GameState:
    if len(player_ids) < 2:
        raise ValueError("At least two players required")
    deck = shuffled_deck(seed)
    players = [PlayerState(player_id=pid, stack=starting_stack) for pid in player_ids]
    for _ in range(5):
        for p in players:
            p.hand.append(deck.pop())
    dealer_index = 0
    sb_idx = (dealer_index + 1) % len(players)
    bb_idx = (dealer_index + 2) % len(players)
    first_to_act_idx = (bb_idx + 1) % len(players)
    current_turn = players[first_to_act_idx].player_id
    state = GameState(
        players=players,
        deck=deck,
        board=[],
        muck=[],
        phase="preflop",
        current_turn=current_turn,
        dealer_index=dealer_index,
        seed=seed,
    )
    _reset_betting_round(state)

    # Use only two forced blinds (SB + BB), unlike 3-blind Sviten variants.
    _commit_chips(players[sb_idx], small_blind)
    _commit_chips(players[bb_idx], big_blind)
    state.current_bet = players[bb_idx].street_contribution
    state.min_raise = big_blind
    state.to_act = {
        p.player_id
        for i, p in enumerate(players)
        if i != bb_idx and not p.folded and not p.all_in
    }
    state.action_log.append(
        {
            "system": "blinds_posted",
            "small_blind_player": players[sb_idx].player_id,
            "big_blind_player": players[bb_idx].player_id,
            "small_blind": players[sb_idx].street_contribution,
            "big_blind": players[bb_idx].street_contribution,
        }
    )
    return state


def _advance_phase(state: GameState) -> None:
    if len(_active_players(state)) <= 1:
        state.phase = "showdown"
        resolve_showdown(state)
        return

    if state.phase == "preflop":
        state.board.extend(_draw_from_deck(state, 3))
        state.phase = "flop"
        _reset_betting_round(state)
    elif state.phase == "flop":
        state.phase = "draw"
        state.to_act = {p.player_id for p in state.players if not p.folded}
    elif state.phase == "draw":
        state.board.extend(_draw_from_deck(state, 1))
        state.phase = "turn"
        _reset_betting_round(state)
    elif state.phase == "turn":
        state.board.extend(_draw_from_deck(state, 1))
        state.phase = "river"
        _reset_betting_round(state)
    elif state.phase == "river":
        state.phase = "showdown"
        resolve_showdown(state)
        return

    current_idx = _idx_of(state.players, state.current_turn)
    state.current_turn = _next_eligible_player(state.players, current_idx)


def _complete_betting_if_done(state: GameState) -> None:
    contenders = [p for p in state.players if not p.folded and not p.all_in]
    if len(_active_players(state)) <= 1:
        _advance_phase(state)
        return
    if not contenders:
        _advance_phase(state)
        return
    if state.to_act:
        return
    if any(p.street_contribution != state.current_bet for p in contenders):
        return
    _advance_phase(state)


def _commit_chips(p: PlayerState, amount: int) -> int:
    if amount < 0:
        raise ValueError("Negative chip commit")
    actual = min(amount, p.stack)
    p.stack -= actual
    p.total_contribution += actual
    p.street_contribution += actual
    if p.stack == 0:
        p.all_in = True
    return actual


def apply_action(
    state: GameState,
    player_id: str,
    action: Action,
    amount: int = 0,
    discard_indices: Optional[List[int]] = None,
) -> GameState:
    if state.phase in ("showdown", "complete"):
        raise ValueError("No actions allowed after showdown")
    if player_id != state.current_turn:
        raise ValueError("Not player's turn")

    p = state.players[_idx_of(state.players, player_id)]
    if p.folded or p.all_in:
        raise ValueError("Inactive player cannot act")

    if state.phase == "draw":
        if action != "draw":
            raise ValueError("Only draw action is allowed in draw phase")
        discards = sorted(set(discard_indices or []), reverse=True)
        if len(discards) > 5:
            raise ValueError("Cannot discard more than 5 cards")
        for idx in discards:
            if idx < 0 or idx >= len(p.hand):
                raise ValueError("Invalid discard index")
            state.muck.append(p.hand.pop(idx))
        p.hand.extend(_draw_from_deck(state, len(discards)))
        state.to_act.discard(player_id)
        state.action_log.append({"player_id": player_id, "action": "draw", "count": len(discards)})
        idx = _idx_of(state.players, player_id)
        state.current_turn = _next_eligible_player(state.players, idx)
        if not state.to_act:
            _advance_phase(state)
        return state

    to_call = max(0, state.current_bet - p.street_contribution)
    if action == "fold":
        p.folded = True
        state.to_act.discard(player_id)
    elif action == "check":
        if to_call != 0:
            raise ValueError("Cannot check facing a bet")
        state.to_act.discard(player_id)
    elif action == "call":
        _commit_chips(p, to_call)
        state.to_act.discard(player_id)
    elif action in ("bet", "raise"):
        if action == "bet" and state.current_bet != 0:
            raise ValueError("Cannot bet after bet exists; use raise")
        if action == "raise" and state.current_bet == 0:
            raise ValueError("Cannot raise before bet; use bet")
        target = amount
        if target <= state.current_bet:
            raise ValueError("Raise target must exceed current bet")
        raise_size = target - state.current_bet
        if raise_size < state.min_raise:
            raise ValueError("Raise below minimum")
        add_amount = target - p.street_contribution
        committed = _commit_chips(p, add_amount)
        actual_target = p.street_contribution
        if committed < add_amount:
            actual_target = p.street_contribution
        state.min_raise = max(state.min_raise, actual_target - state.current_bet)
        state.current_bet = max(state.current_bet, actual_target)
        state.to_act = {
            other.player_id
            for other in state.players
            if not other.folded and not other.all_in and other.player_id != player_id
        }
    else:
        raise ValueError(f"Unsupported action {action}")

    state.action_log.append(
        {"player_id": player_id, "action": action, "amount": amount, "to_call": to_call}
    )
    idx = _idx_of(state.players, player_id)
    state.current_turn = _next_eligible_player(state.players, idx)
    _complete_betting_if_done(state)
    return state


def get_player_view(state: GameState, player_id: str) -> dict:
    if player_id not in [p.player_id for p in state.players]:
        raise ValueError("Unknown player")
    players_view = []
    for p in state.players:
        item = {
            "player_id": p.player_id,
            "stack": p.stack,
            "folded": p.folded,
            "all_in": p.all_in,
            "total_contribution": p.total_contribution,
            "street_contribution": p.street_contribution,
        }
        if p.player_id == player_id:
            item["hand"] = [c.as_dict() for c in p.hand]
        else:
            item["hand"] = [{"hidden": True}] * len(p.hand)
        players_view.append(item)
    return {
        "players": players_view,
        "board": [c.as_dict() for c in state.board],
        "phase": state.phase,
        "current_turn": state.current_turn,
        "current_bet": state.current_bet,
        "to_act": sorted(state.to_act),
        "deck_count": len(state.deck),
        "muck_count": len(state.muck),
        "action_log": list(state.action_log),
    }


def resolve_showdown(state: GameState) -> Dict[str, int]:
    live = [p for p in state.players if not p.folded]
    if len(live) == 1:
        winner = live[0].player_id
        total = sum(p.total_contribution for p in state.players)
        live[0].stack += total
        state.winner_payouts = {winner: total}
        state.phase = "complete"
        return state.winner_payouts

    board = state.board
    if len(board) != 5:
        raise ValueError("Showdown requires 5 board cards")

    contributions = {p.player_id: p.total_contribution for p in state.players}
    active_ids = {p.player_id for p in live}
    pots = build_side_pots(contributions, active_ids)
    payouts: Dict[str, int] = {p.player_id: 0 for p in state.players}

    draw_scores = {p.player_id: evaluate_five_card_hand(p.hand) for p in live}
    omaha_scores = {p.player_id: best_omaha_score(p.hand, board) for p in live}

    for pot in pots:
        draw_eligible = {pid: draw_scores[pid] for pid in pot.eligible_players}
        omaha_eligible = {pid: omaha_scores[pid] for pid in pot.eligible_players}
        best_draw = max(draw_eligible.values())
        best_omaha = max(omaha_eligible.values())
        draw_winners = [pid for pid, s in draw_eligible.items() if s == best_draw]
        omaha_winners = [pid for pid, s in omaha_eligible.items() if s == best_omaha]

        draw_half = pot.amount // 2
        omaha_half = pot.amount - draw_half
        for pid, amt in split_amount_evenly(draw_half, draw_winners).items():
            payouts[pid] += amt
        for pid, amt in split_amount_evenly(omaha_half, omaha_winners).items():
            payouts[pid] += amt

    for p in state.players:
        p.stack += payouts[p.player_id]
    state.winner_payouts = {k: v for k, v in payouts.items() if v > 0}
    state.phase = "complete"
    return state.winner_payouts
