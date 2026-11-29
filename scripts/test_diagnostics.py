"""Unit tests for final-video validation; no Blender or rendering required."""
import json
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from src.diagnostics import PipelineError, validate_video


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


if __name__ == "__main__":
    unittest.main()
