import unittest

from sviten_server.room import RoomManager


class TestRoomManager(unittest.TestCase):
    def test_create_join_start_and_action(self) -> None:
        mgr = RoomManager()
        room = mgr.get_room()
        room.add_player("manager")
        room.add_player("p2")
        room.start_hand(seed=7, starting_stack=100, small_blind=5, big_blind=10)

        state = room.ensure_game()
        self.assertEqual(state.phase, "preflop")
        self.assertEqual(state.current_bet, 10)

        # first to act should be left of big blind in 2-blind setup
        room.apply_player_action(player_id=state.current_turn, action="call")
        room.apply_player_action(player_id=state.current_turn, action="check")
        self.assertEqual(state.phase, "flop")

    def test_player_view_is_filtered(self) -> None:
        mgr = RoomManager()
        room = mgr.get_room()
        room.add_player("a")
        room.add_player("b")
        room.start_hand(seed=12)
        view = room.player_view("a")
        my_row = next(p for p in view["players"] if p["player_id"] == "a")
        other_row = next(p for p in view["players"] if p["player_id"] == "b")
        self.assertEqual(len(my_row["hand"]), 5)
        self.assertEqual(other_row["hand"][0], {"hidden": True})


if __name__ == "__main__":
    unittest.main()
