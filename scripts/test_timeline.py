"""Tests for narration-scaled scene timing; no Blender or rendering required."""
import unittest
from pathlib import Path

from src.timeline import scale_frame

ROOT = Path(__file__).resolve().parents[1]


class ScaleFrameTests(unittest.TestCase):
    def test_preserves_first_and_last_frames(self):
        self.assertEqual(scale_frame(1, 960, 720), 1)
        self.assertEqual(scale_frame(960, 960, 720), 720)

    def test_scales_midpoint_proportionally(self):
        mapped = scale_frame(481, 960, 720)
        self.assertIn(mapped, (360, 361))

    def test_preserves_monotonic_keyframe_order(self):
        source = [1, 80, 230, 390, 560, 740, 960]
        mapped = [scale_frame(frame, 960, 840) for frame in source]
        self.assertEqual(mapped, sorted(mapped))
        self.assertEqual(len(mapped), len(set(mapped)))

    def test_supports_shorter_and_longer_narrations(self):
        self.assertLess(scale_frame(810, 960, 720), 810)
        self.assertGreater(scale_frame(810, 960, 1080), 810)

    def test_rejects_invalid_timeline_endpoints(self):
        with self.assertRaises(ValueError):
            scale_frame(1, 1, 100)
        with self.assertRaises(ValueError):
            scale_frame(1, 100, 1)

    def test_rejects_frame_outside_source_timeline(self):
        with self.assertRaises(ValueError):
            scale_frame(961, 960, 720)


class SceneTimelineIntegrationTests(unittest.TestCase):
    def test_assembly_repairs_missing_frames_before_validation(self):
        main = (ROOT / "src" / "main.py").read_text(encoding="utf-8")
        self.assertIn('missing_frames=[n for n in range(1,target_frames+1) if n not in present]', main)
        self.assertIn('"Repair missing frames"', main)

    def test_scene_frame_end_tracks_narration_duration(self):
        scene = (ROOT / "src" / "in_this_town_scene.py").read_text(encoding="utf-8")
        self.assertIn("TARGET_END=max(2, math.ceil((narration_seconds+0.25)*24))", scene)
        self.assertIn('s.frame_end=int(os.getenv("FRAME_END",str(TARGET_END)))', scene)

    def test_scene_supports_repairing_specific_missing_frames(self):
        scene = (ROOT / "src" / "in_this_town_scene.py").read_text(encoding="utf-8")
        self.assertIn('RENDER_MODE=="repair"', scene)
        self.assertIn('FRAME_LIST', scene)
        self.assertIn('write_still=True', scene)

    def test_every_scene_keyframe_uses_scaled_timing(self):
        scene = (ROOT / "src" / "in_this_town_scene.py").read_text(encoding="utf-8")
        self.assertEqual(scene.count("keyframe_insert("), scene.count("frame=timeline_frame(f)"))

    def test_final_video_renders_at_native_vertical_resolution(self):
        scene = (ROOT / "src" / "in_this_town_scene.py").read_text(encoding="utf-8")
        self.assertIn('s.render.resolution_percentage=55 if RENDER_MODE=="preview" else 100', scene)
        self.assertNotIn('s.render.resolution_percentage=50', scene)

    def test_door_uses_a_real_hinge_pivot(self):
        scene = (ROOT / "src" / "in_this_town_scene.py").read_text(encoding="utf-8")
        self.assertIn('Door hinge pivot', scene)
        self.assertIn('hinge.rotation_euler[2]=ang', scene)


if __name__ == "__main__":
    unittest.main()
