import unittest

from sviten_engine.pots import build_side_pots


class TestPots(unittest.TestCase):
    def test_side_pot_building(self) -> None:
        contributions = {"a": 100, "b": 200, "c": 200}
        active = {"a", "b", "c"}
        pots = build_side_pots(contributions, active)
        self.assertEqual(len(pots), 2)
        self.assertEqual(pots[0].amount, 300)
        self.assertEqual(set(pots[0].eligible_players), {"a", "b", "c"})
        self.assertEqual(pots[1].amount, 200)
        self.assertEqual(set(pots[1].eligible_players), {"b", "c"})


if __name__ == "__main__":
    unittest.main()
