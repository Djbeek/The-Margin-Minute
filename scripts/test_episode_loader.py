"""No-render tests for episode selection and output naming."""
import unittest
from pathlib import Path

from src.episode_loader import EPISODE_IDS, load_episode, output_filename

ROOT = Path(__file__).resolve().parents[1]


class EpisodeLoaderTests(unittest.TestCase):
    def test_pilot_remains_the_default_episode(self):
        episode = load_episode(ROOT)
        self.assertEqual(episode["episode_id"], "pilot")
        self.assertEqual(
            episode["title"],
            "In This Town, Every Sound Gets Twice as Loud",
        )

    def test_every_configured_episode_id_loads(self):
        for episode_id in EPISODE_IDS:
            with self.subTest(episode_id=episode_id):
                episode = load_episode(ROOT, episode_id)
                self.assertTrue(episode["title"])
                self.assertTrue(episode["narration"].startswith("In this town,"))
                self.assertTrue(episode["sources"] is not None)

    def test_season_episode_ids_map_to_the_correct_titles(self):
        first = load_episode(ROOT, "season-1-episode-1")
        last = load_episode(ROOT, "season-1-episode-10")
        self.assertIn("Every Lie", first["title"])
        self.assertIn("Finish Every Sentence", last["title"])

    def test_unknown_episode_id_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unknown episode ID"):
            load_episode(ROOT, "season-2-episode-1")

    def test_out_of_range_season_episode_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "does not exist"):
            load_episode(ROOT, "season-1-episode-11")

    def test_output_filename_is_safe_and_does_not_repeat_channel_name(self):
        self.assertEqual(
            output_filename("In This Town, Every Sound Gets Twice as Loud"),
            "in-this-town-every-sound-gets-twice-as-loud.mp4",
        )
        self.assertEqual(output_filename("???"), "in-this-town-episode.mp4")


if __name__ == "__main__":
    unittest.main()
