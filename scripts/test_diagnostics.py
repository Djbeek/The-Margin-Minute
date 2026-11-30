"""Unit tests for final-video validation; no Blender or rendering required."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace

from src.diagnostics import PipelineError, validate_frames, validate_video, clear_previous_outputs, preflight


def probe_result(format_duration=40.0, video_duration=40.0, audio_duration=40.0, frame_rate="24/1"):
    payload = {
        "streams": [
            {"codec_type": "video", "width": 720, "height": 1280,
             "avg_frame_rate": frame_rate, "duration": str(video_duration)},
            {"codec_type": "audio", "duration": str(audio_duration)},
        ],
        "format": {"duration": str(format_duration), "size": "250000"},
    }
    return SimpleNamespace(returncode=0, stdout=json.dumps(payload), stderr="")


class ValidateVideoTests(unittest.TestCase):
    @patch("src.diagnostics.subprocess.run")
    def test_accepts_complete_vertical_24fps_video(self, run):
        run.return_value = probe_result()
        result = validate_video("pilot.mp4", expected_frames=960, expected_duration=40.0)
        self.assertEqual(result["resolution"], "720x1280")
        self.assertEqual(result["frame_rate"], "24/1")
        self.assertEqual(result["duration_delta_seconds"], 0.0)

    @patch("src.diagnostics.subprocess.run")
    def test_rejects_video_shorter_than_narration(self, run):
        run.return_value = probe_result(format_duration=39.0, video_duration=39.0, audio_duration=39.0)
        with self.assertRaisesRegex(PipelineError, "may have been truncated"):
            validate_video("pilot.mp4", expected_frames=960, expected_duration=42.0)

    @patch("src.diagnostics.subprocess.run")
    def test_rejects_wrong_frame_rate(self, run):
        run.return_value = probe_result(frame_rate="30/1")
        with self.assertRaisesRegex(PipelineError, "frame rate"):
            validate_video("pilot.mp4", expected_frames=960, expected_duration=40.0)

    @patch("src.diagnostics.subprocess.run")
    def test_rejects_short_video_stream_even_when_container_duration_matches(self, run):
        run.return_value = probe_result(format_duration=42.0, video_duration=39.0, audio_duration=42.0)
        with self.assertRaisesRegex(PipelineError, "Stream too short"):
            validate_video("pilot.mp4", expected_frames=960, expected_duration=42.0)



class ValidateFramesTests(unittest.TestCase):
    def make_frames(self, folder, numbers):
        for number in numbers:
            (Path(folder) / f"frame_{number:04d}.png").touch()

    def test_accepts_complete_sequence_covering_narration(self):
        with tempfile.TemporaryDirectory() as folder:
            self.make_frames(folder, [1, 2, 3])
            self.assertEqual(validate_frames(folder, expected_duration=0.125), (1, 3))

    def test_rejects_sequence_with_gap(self):
        with tempfile.TemporaryDirectory() as folder:
            self.make_frames(folder, [1, 3])
            with self.assertRaisesRegex(PipelineError, "gaps"):
                validate_frames(folder, expected_duration=0.05)

    def test_rejects_sequence_missing_first_frame(self):
        with tempfile.TemporaryDirectory() as folder:
            self.make_frames(folder, [2, 3])
            with self.assertRaisesRegex(PipelineError, "start at frame 1"):
                validate_frames(folder, expected_duration=0.05)

    def test_rejects_sequence_shorter_than_narration(self):
        with tempfile.TemporaryDirectory() as folder:
            self.make_frames(folder, [1, 2])
            with self.assertRaisesRegex(PipelineError, "too short for narration"):
                validate_frames(folder, expected_duration=0.125)

    def test_rejects_duplicate_numeric_frame_names(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "frame_1.png").touch()
            (Path(folder) / "frame_0001.png").touch()
            with self.assertRaisesRegex(PipelineError, "duplicate frame numbers"):
                validate_frames(folder, expected_duration=0.01)



class ClearPreviousOutputsTests(unittest.TestCase):
    def test_preserve_frames_option_keeps_assembled_inputs(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            frame = root / "frame_0001.png"
            video = root / "old.mp4"
            frame.touch()
            video.touch()
            clear_previous_outputs(root, preserve_frames=True)
            self.assertTrue(frame.exists())
            self.assertFalse(video.exists())


    def test_removes_stale_frames_videos_and_metadata_but_keeps_unrelated_files(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            stale_names = [
                "frame_0001.png", "in-this-town-pilot.mp4",
                "in-this-town-every-lie-becomes-visible.mp4",
                "narration.wav", "captions.ass", "metadata.json",
                "diagnostics.json", "blender.log", "ffmpeg.log",
            ]
            for name in stale_names:
                (root / name).touch()
            keep = root / "notes.txt"
            keep.touch()

            clear_previous_outputs(root)

            self.assertTrue(keep.exists())
            self.assertFalse(any((root / name).exists() for name in stale_names))


if __name__ == "__main__":
    unittest.main()
