import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from niche import catalog, games, store  # noqa: E402


class Normalize(unittest.TestCase):
    def test_games(self):
        raw = {
            "chart_rows": [{"sort_slug": "top-earning", "universe_id": "1", "_seed_file": "x"}],
            "details": [{"id": 1, "name": "G", "creator": {"name": "C", "type": "User", "hasVerifiedBadge": True},
                         "genre_l1": "Action", "description": "long"}],
        }
        charts, rows = games.normalize(raw, "t")
        self.assertNotIn("_seed_file", charts[0])
        self.assertEqual(rows[0]["creator_name"], "C")
        self.assertNotIn("description", rows[0])

    def test_catalog(self):
        raw = {"lists": [{"asset_type": "Hat", "items": [{"id": 5, "price": 50, "taxonomy": [{"taxonomyName": "Head"}],
                                                          "description": "x"}]}]}
        rows = catalog.normalize(raw, "t")
        self.assertEqual((rows[0]["rank"], rows[0]["asset_type_name"], rows[0]["taxonomy"]), (1, "Hat", ["Head"]))

    def test_store_price_and_votes(self):
        raw = {"searches": [{
            "label": "Plugins > Animation", "category_path": "plugins/animation",
            "request": {"minPriceCents": 1, "sortCategory": "Top"}, "totalResults": 116,
            "assets": [{"voting": {"voteCount": 300, "upVotePercent": 90},
                        "creatorStoreProduct": {"purchasePrice": {"quantity": {"significand": 499, "exponent": -2}}},
                        "asset": {"name": "P", "id": 9}, "creator": {"name": "C"}}],
        }]}
        rows = store.normalize(raw, "t")
        self.assertEqual(rows[0]["subcategory"], "Animation")
        self.assertEqual(rows[0]["price_label"], "$4.99")
        self.assertEqual(rows[0]["rating_label"], "90% (300 votes)")


if __name__ == "__main__":
    unittest.main()
