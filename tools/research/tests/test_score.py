import datetime as dt
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from niche import score  # noqa: E402


class Formulas(unittest.TestCase):
    def test_pct_ranks_with_ties(self):
        self.assertEqual(score.pct_ranks([10, 20, 20, 30]), [0.0, 0.5, 0.5, 1.0])
        self.assertEqual(score.pct_ranks([5]), [1.0])

    def test_top_earning_weight(self):
        self.assertEqual(score.te_weight(1, 100), 1.0)
        self.assertAlmostEqual(score.te_weight(100, 100), 0.01)

    def test_weighted_score_and_equal_weights(self):
        rows = [{"a": 1, "b": 3}, {"a": 2, "b": 2}, {"a": 3, "b": 1}]
        score.weighted_score(rows, {"a": 0.75, "b": 0.25})
        self.assertEqual(rows[0]["a"], 3)  # best on the heavier measure ranks first
        self.assertEqual(rows[0]["score"], 75.0)
        self.assertEqual(rows[0]["score_equal_weights"], 50.0)

    def test_labels(self):
        self.assertEqual(score.parse_rating("93% (30K votes)"), (93, 30000))
        self.assertEqual(score.parse_rating("82% (100+ votes)"), (82, 100))
        self.assertEqual(score.parse_rating(""), (None, None))
        self.assertEqual(score.parse_count("Showing 1000 results"), 1000)
        self.assertEqual(score.parse_usd("$4.99"), 4.99)
        self.assertEqual(score.parse_date("May 15, 2016").year, 2016)
        self.assertEqual(score.parse_date("2026-12-23T16:25:26.048Z").day, 23)

    def test_game_niches_counts_new_top_earners(self):
        now = dt.datetime(2026, 12, 23, tzinfo=dt.timezone.utc)
        charts = [
            {"sort_slug": "top-earning", "device": "computer", "rank": "1", "universe_id": "1", "rating_pct": "90"},
            {"sort_slug": "top-earning", "device": "computer", "rank": "2", "universe_id": "2", "rating_pct": "80"},
            {"sort_slug": "up-and-coming", "device": "computer", "rank": "1", "universe_id": "3", "rating_pct": ""},
        ]
        base = {"genre_l1": "Simulation", "genre_l2": "Tycoon", "visits": 1000, "favoritedCount": 10,
                "maxPlayers": 10, "universeAvatarType": "MorphToR15"}
        games = {
            "1": dict(base, id=1, name="Old", playing=100, created="2020-01-01T00:00:00Z", creator_name="a"),
            "2": dict(base, id=2, name="New", playing=50, created="2026-11-01T00:00:00Z", creator_name="b"),
            "3": dict(base, id=3, name="Newer", playing=50, created="2026-12-01T00:00:00Z", creator_name="c"),
        }
        ranked, rest, _ = score.game_niches(charts, games, now)
        r = ranked[0]
        self.assertEqual((r["n_games"], r["n_top_earning"], r["n_new_top_earning"]), (3, 2, 1))
        self.assertEqual(r["momentum"], 1)
        self.assertAlmostEqual(r["money"], 1.0 + 0.5)
        self.assertAlmostEqual(r["new_money"], 0.5)
        self.assertEqual(r["top1_share"], 0.5)


if __name__ == "__main__":
    unittest.main()
