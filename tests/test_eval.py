import unittest

from sviten_engine.cards import Card
from sviten_engine.eval import evaluate_five_card_hand, best_omaha_score


class TestEval(unittest.TestCase):
    def test_hand_ranking_order(self) -> None:
        straight_flush = [
            Card(10, "h"),
            Card(11, "h"),
            Card(12, "h"),
            Card(13, "h"),
            Card(14, "h"),
        ]
        four_kind = [Card(9, "h"), Card(9, "d"), Card(9, "s"), Card(9, "c"), Card(2, "h")]
        full_house = [Card(8, "h"), Card(8, "d"), Card(8, "s"), Card(3, "c"), Card(3, "h")]

        self.assertGreater(evaluate_five_card_hand(straight_flush), evaluate_five_card_hand(four_kind))
        self.assertGreater(evaluate_five_card_hand(four_kind), evaluate_five_card_hand(full_house))

    def test_omaha_uses_exactly_two_hole_cards(self) -> None:
        hole = [Card(14, "s"), Card(14, "d"), Card(13, "c"), Card(2, "h"), Card(3, "h")]
        board = [Card(14, "h"), Card(14, "c"), Card(7, "s"), Card(8, "s"), Card(9, "s")]
        score = best_omaha_score(hole, board)
        self.assertEqual(score[0], 7)  # four-of-a-kind aces


if __name__ == "__main__":
    unittest.main()
