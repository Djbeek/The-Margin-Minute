"""Zero-render tests for camera-cut timing and Blender scene integration."""
import unittest
from pathlib import Path

from src.shot_plan import (
    BASELINE_END,
    CAMERA_PRESETS,
    MAX_SHOT_FRAMES,
    MIN_SHOT_FRAMES,
    SHOT_CUTS,
    scaled_shot_plan,
    validate_shot_plan,
)

ROOT = Path(__file__).resolve().parents[1]


class ShotPlanTests(unittest.TestCase):
    def test_source_shots_follow_two_to_four_second_pacing(self):
        self.assertTrue(validate_shot_plan())
        frames = [frame for frame, _ in SHOT_CUTS]
        gaps = [b - a for a, b in zip(frames, frames[1:])]
        gaps.append(BASELINE_END - frames[-1])
        self.assertEqual(len(SHOT_CUTS), 12)
        self.assertTrue(all(MIN_SHOT_FRAMES <= gap <= MAX_SHOT_FRAMES for gap in gaps))

    def test_every_cut_references_a_defined_camera(self):
        self.assertTrue(all(name in CAMERA_PRESETS for _, name in SHOT_CUTS))

    def test_scaled_cuts_remain_ordered_and_well_spaced(self):
        mapped = scaled_shot_plan(840)
        frames = [frame for frame, _ in mapped]
        gaps = [b - a for a, b in zip(frames, frames[1:])]
        gaps.append(840 - frames[-1])
        self.assertEqual(frames[0], 1)
        self.assertEqual(len(frames), len(set(frames)))
        self.assertTrue(all(MIN_SHOT_FRAMES <= gap <= MAX_SHOT_FRAMES for gap in gaps))

    def test_rejects_timeline_too_short_for_readable_shots(self):
        with self.assertRaisesRegex(ValueError, "Scaled shot spacing"):
            scaled_shot_plan(600)

    def test_scene_uses_camera_markers_instead_of_only_lens_zooms(self):
        scene = (ROOT / "src" / "in_this_town_scene.py").read_text(encoding="utf-8")
        self.assertIn("from src.shot_plan import CAMERA_PRESETS, scaled_shot_plan", scene)
        self.assertIn("marker.camera = cameras[camera_name]", scene)
        self.assertIn("s.timeline_markers.new", scene)
        self.assertNotIn("cam.data.keyframe_insert(data_path=\"lens\"", scene)


if __name__ == "__main__":
    unittest.main()
