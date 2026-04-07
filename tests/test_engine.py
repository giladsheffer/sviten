import unittest

from sviten_engine.cards import Card
from sviten_engine.engine import (
    GameState,
    PlayerState,
    apply_action,
    create_new_game,
    get_player_view,
    resolve_showdown,
)


class TestEngine(unittest.TestCase):
    def test_new_game_posts_two_blinds_only(self) -> None:
        state = create_new_game(["a", "b", "c"], starting_stack=100, seed=11)
        players = {p.player_id: p for p in state.players}
        self.assertEqual(players["b"].street_contribution, 5)
        self.assertEqual(players["c"].street_contribution, 10)
        self.assertEqual(players["a"].street_contribution, 0)
        self.assertEqual(state.current_bet, 10)
        self.assertEqual(state.current_turn, "a")

    def test_player_view_hides_other_hands(self) -> None:
        state = create_new_game(["p1", "p2", "p3"], seed=42)
        view = get_player_view(state, "p1")
        p1_row = next(p for p in view["players"] if p["player_id"] == "p1")
        p2_row = next(p for p in view["players"] if p["player_id"] == "p2")
        self.assertEqual(len(p1_row["hand"]), 5)
        self.assertEqual(p2_row["hand"][0], {"hidden": True})

    def test_full_game_simulation(self) -> None:
        state = create_new_game(["a", "b", "c"], starting_stack=100, seed=7)

        # Preflop
        apply_action(state, state.current_turn, "call")
        apply_action(state, state.current_turn, "call")
        self.assertEqual(state.phase, "flop")

        # Flop
        apply_action(state, state.current_turn, "check")
        apply_action(state, state.current_turn, "check")
        apply_action(state, state.current_turn, "check")
        self.assertEqual(state.phase, "draw")

        # Draw
        apply_action(state, state.current_turn, "draw", discard_indices=[0, 1])
        apply_action(state, state.current_turn, "draw", discard_indices=[])
        apply_action(state, state.current_turn, "draw", discard_indices=[2])
        self.assertEqual(state.phase, "turn")

        # Turn
        apply_action(state, state.current_turn, "check")
        apply_action(state, state.current_turn, "check")
        apply_action(state, state.current_turn, "check")
        self.assertEqual(state.phase, "river")

        # River
        apply_action(state, state.current_turn, "check")
        apply_action(state, state.current_turn, "check")
        apply_action(state, state.current_turn, "check")
        self.assertEqual(state.phase, "complete")
        self.assertEqual(sum(state.winner_payouts.values()), 30)

    def test_showdown_split_pot(self) -> None:
        players = [
            PlayerState("a", stack=0, total_contribution=100),
            PlayerState("b", stack=0, total_contribution=100),
        ]
        players[0].hand = [Card(14, "s"), Card(14, "d"), Card(9, "c"), Card(8, "d"), Card(7, "h")]
        players[1].hand = [Card(13, "s"), Card(13, "d"), Card(6, "c"), Card(5, "d"), Card(4, "h")]
        board = [Card(2, "s"), Card(3, "s"), Card(10, "s"), Card(11, "s"), Card(12, "s")]
        state = GameState(
            players=players,
            deck=[],
            board=board,
            muck=[],
            phase="showdown",
            current_turn="a",
            dealer_index=0,
        )
        payouts = resolve_showdown(state)
        self.assertEqual(sum(payouts.values()), 200)
        self.assertTrue("a" in payouts or "b" in payouts)


if __name__ == "__main__":
    unittest.main()
