from __future__ import annotations

import argparse
import random
from typing import List

from sviten_engine.engine import apply_action, create_new_game, get_player_view
from sviten_engine.cards import Card


RANK_LABELS = {
    14: "A",
    13: "K",
    12: "Q",
    11: "J",
    10: "T",
    9: "9",
    8: "8",
    7: "7",
    6: "6",
    5: "5",
    4: "4",
    3: "3",
    2: "2",
}


def format_card(card: Card) -> str:
    return f"{RANK_LABELS[card.rank]}{card.suit}"


def format_cards(cards: List[Card]) -> str:
    return " ".join(format_card(c) for c in cards)


def print_player_prompt(state, player_id: str) -> None:
    view = get_player_view(state, player_id)
    me = next(p for p in view["players"] if p["player_id"] == player_id)
    print("")
    print("=" * 64)
    print(f"Turn: {player_id} | Phase: {view['phase']} | Current bet: {view['current_bet']}")
    print(f"Board: {format_cards(state.board) if state.board else '-'}")
    print(f"Your stack: {me['stack']} | Your hand: {format_cards(state.players[[p.player_id for p in state.players].index(player_id)].hand)}")
    print("Players:")
    for p in view["players"]:
        marker = " <- acting" if p["player_id"] == player_id else ""
        print(
            f"  {p['player_id']}: stack={p['stack']} folded={p['folded']} "
            f"all_in={p['all_in']} street={p['street_contribution']}{marker}"
        )
    print("Commands: check | call | fold | bet <to> | raise <to> | draw <idx,idx,...> | state | help")
    print("=" * 64)


def print_full_state(state) -> None:
    print("")
    print(f"Phase={state.phase} CurrentTurn={state.current_turn} CurrentBet={state.current_bet}")
    print(f"Board: {format_cards(state.board) if state.board else '-'}")
    for p in state.players:
        print(
            f"  {p.player_id}: stack={p.stack} folded={p.folded} all_in={p.all_in} "
            f"street={p.street_contribution} total={p.total_contribution}"
        )


def parse_discard_indices(token: str) -> List[int]:
    if not token.strip():
        return []
    return [int(v.strip()) for v in token.split(",") if v.strip() != ""]


def run_cli(player_ids: List[str], stack: int, seed: int, sb: int, bb: int) -> None:
    state = create_new_game(player_ids, starting_stack=stack, seed=seed, small_blind=sb, big_blind=bb)
    print("Sviten CLI started.")
    print("Discard indices are zero-based (0..4), e.g. draw 0,3")
    print_full_state(state)

    while state.phase != "complete":
        actor = state.current_turn
        print_player_prompt(state, actor)
        raw = input(f"{actor}> ").strip()
        if raw == "":
            continue

        cmd, *rest = raw.split(" ", 1)
        arg = rest[0] if rest else ""

        if cmd == "help":
            print("check | call | fold | bet <to> | raise <to> | draw <idx,idx,...> | state")
            continue
        if cmd == "state":
            print_full_state(state)
            continue

        try:
            if cmd == "check":
                apply_action(state, actor, "check")
            elif cmd == "call":
                apply_action(state, actor, "call")
            elif cmd == "fold":
                apply_action(state, actor, "fold")
            elif cmd == "bet":
                apply_action(state, actor, "bet", amount=int(arg))
            elif cmd == "raise":
                apply_action(state, actor, "raise", amount=int(arg))
            elif cmd == "draw":
                indices = parse_discard_indices(arg)
                apply_action(state, actor, "draw", discard_indices=indices)
            else:
                print(f"Unknown command: {cmd}")
        except Exception as exc:  # noqa: BLE001
            print(f"Invalid action: {exc}")

    print("")
    print("Hand complete.")
    print(f"Winner payouts: {state.winner_payouts}")
    print("Final stacks:")
    for p in state.players:
        print(f"  {p.player_id}: {p.stack}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Play a local Sviten hand in terminal.")
    parser.add_argument("--players", default="p1,p2,p3", help="Comma-separated player ids")
    parser.add_argument("--stack", type=int, default=200, help="Starting stack per player")
    parser.add_argument("--seed", type=int, default=None, help="Shuffle seed (default: random)")
    parser.add_argument("--sb", type=int, default=5, help="Small blind")
    parser.add_argument("--bb", type=int, default=10, help="Big blind")
    args = parser.parse_args()

    player_ids = [p.strip() for p in args.players.split(",") if p.strip()]
    if len(player_ids) < 2:
        raise ValueError("Need at least 2 players")
    seed = args.seed if args.seed is not None else random.SystemRandom().randint(1, 2_147_483_647)
    print(f"Using seed: {seed}")
    run_cli(player_ids, args.stack, seed, args.sb, args.bb)


if __name__ == "__main__":
    main()
