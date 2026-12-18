import unittest

from server import normalize_game, normalize_games, positive_id, validate_thumbnail_url


class GameNormalizationTests(unittest.TestCase):
    def test_normalizes_game_fields_used_by_the_browser(self):
        game = normalize_game(
            {
                "universeId": 12,
                "rootPlaceId": 34,
                "name": "Example",
                "playerCount": 56,
                "creatorName": "Creator",
                "genreL1": "Adventure",
            }
        )
        self.assertEqual(
            game,
            {
                "universeId": 12,
                "rootPlaceId": 34,
                "name": "Example",
                "playerCount": 56,
                "creatorName": "Creator",
                "genre": "Adventure",
            },
        )

    def test_ignores_invalid_and_duplicate_games(self):
        games = normalize_games(
            [
                {"universeId": 1, "rootPlaceId": 2, "name": "First"},
                {"universeId": 1, "rootPlaceId": 2, "name": "Duplicate"},
                {"universeId": 0, "rootPlaceId": 2},
                None,
            ]
        )
        self.assertEqual(len(games), 1)
        self.assertEqual(games[0]["name"], "First")

    def test_rejects_non_positive_or_out_of_range_ids(self):
        for value in ("0", "-1", "not-a-number", str(1 << 64)):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    positive_id(value)

    def test_accepts_positive_id(self):
        self.assertEqual(positive_id("123"), 123)

    def test_thumbnail_proxy_only_accepts_https_roblox_cdn_urls(self):
        source = "https://tr.rbxcdn.com/thumbnail.png"
        self.assertEqual(validate_thumbnail_url(source), source)
        for value in (
            "http://tr.rbxcdn.com/thumbnail.png",
            "https://rbxcdn.com.attacker.test/thumbnail.png",
            "https://tr.rbxcdn.com.attacker.test/thumbnail.png",
            "https://user@tr.rbxcdn.com/thumbnail.png",
            "https://tr.rbxcdn.com:443/thumbnail.png",
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    validate_thumbnail_url(value)


if __name__ == "__main__":
    unittest.main()
