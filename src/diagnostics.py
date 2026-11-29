"""Deterministic preflight, diagnostics, and output validation for the Shorts renderer."""
import json
import os
import shutil
import subprocess
from pathlib import Path


class PipelineError(RuntimeError):
    pass


def require_tool(name):
    path = shutil.which(name)
    if not path:
        raise PipelineError(f"Missing executable: {name}. Install it before rendering.")
    return path


def preflight(root, output):
    report = {"checks": [], "repairs": [], "errors": []}
    for tool in ("blender", "ffmpeg", "ffprobe"):
        path = require_tool(tool)
        report["checks"].append(f"{tool}: {path}")
    blender = subprocess.run(["blender", "--version"], capture_output=True, text=True, check=True)
    ffmpeg = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True, check=True)
    version = blender.stdout.splitlines()[0] if blender.stdout else "Blender version unknown"
    report["checks"].append(version)
    for codec in ("libx264", "aac"):
        if codec == "libx264" and "libx264" not in ffmpeg.stdout:
            raise PipelineError("FFmpeg is missing the libx264 encoder.")
        if codec == "aac" and " aac " not in ffmpeg.stdout:
            raise PipelineError("FFmpeg is missing the AAC encoder.")
    report["checks"].append("FFmpeg encoders: libx264, AAC")
    for lib in ("libEGL.so.1", "libGL.so.1"):
        found = any(Path(p).exists() for p in (f"/usr/lib/x86_64-linux-gnu/{lib}", f"/lib/x86_64-linux-gnu/{lib}"))
        if not found:
            raise PipelineError(f"Missing graphics runtime library: {lib}")
        report["checks"].append(f"{lib}: present")
    output.mkdir(parents=True, exist_ok=True)
    for stale in output.glob("frame_*.png"):
        stale.unlink()
    for stale in (output / "in-this-town-pilot.mp4", output / "render.log"):
        stale.unlink(missing_ok=True)
    os.environ.setdefault("LIBGL_ALWAYS_SOFTWARE", "1")
    os.environ.setdefault("EGL_PLATFORM", "surfaceless")
    os.environ.setdefault("PYOPENGL_PLATFORM", "egl")
    report["checks"].append("Headless software-rendering environment configured")
    return report


def run_logged(command, log_path, label, env=None):
    with open(log_path, "w", encoding="utf-8") as log:
        log.write("$ " + " ".join(map(str, command)) + "\\n")
        log.flush()
        result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, text=True, env=env)
    if result.returncode:
        tail = Path(log_path).read_text(encoding="utf-8", errors="replace")[-7000:]
        hints = []
        lowered = tail.lower()
        patterns = {
            "libegl": "Graphics runtime is incomplete: install libegl1 and libgl1.",
            "no such file or directory": "A required input or runtime file is missing; inspect the first missing path above.",
            "unknown render engine": "The Blender build does not support the configured render engine.",
            "fcurves": "A Blender animation API compatibility issue was detected.",
            "encoder": "The requested FFmpeg encoder may be unavailable.",
            "no frames": "Blender did not produce the expected image sequence.",
        }
        for needle, hint in patterns.items():
            if needle in lowered:
                hints.append(hint)
        raise PipelineError(f"{label} failed (exit {result.returncode}).\n" + "\\n".join(hints) + "\\nLog tail:\\n" + tail)
    return result


def validate_frames(output):
    frames = sorted(output.glob("frame_*.png"))
    if not frames:
        raise PipelineError("Blender completed but produced zero frame_*.png files.")
    numbers = []
    for frame in frames:
        try:
            numbers.append(int(frame.stem.rsplit("_", 1)[1]))
        except ValueError:
            raise PipelineError(f"Unexpected frame filename: {frame.name}")
    expected = list(range(numbers[0], numbers[-1] + 1))
    if numbers != expected:
        missing = sorted(set(expected) - set(numbers))
        raise PipelineError(f"Frame sequence has gaps. First missing frame numbers: {missing[:12]}")
    return numbers[0], len(frames)


def validate_video(video, expected_frames):
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,avg_frame_rate",
         "-show_entries", "format=duration,size", "-of", "json", str(video)],
        capture_output=True, text=True
    )
    if probe.returncode:
        raise PipelineError("ffprobe could not open the rendered MP4: " + probe.stderr[-2000:])
    info = json.loads(probe.stdout)
    streams = info.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video"), None)
    a = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if not v or not a:
        raise PipelineError("Final MP4 must contain both video and audio streams.")
    if (v.get("width"), v.get("height")) != (720, 1280):
        raise PipelineError(f"Unexpected video dimensions: {v.get('width')}x{v.get('height')}")
    duration = float(info.get("format", {}).get("duration", 0))
    size = int(info.get("format", {}).get("size", 0))
    if duration <= 1 or size < 100_000:
        raise PipelineError(f"Output MP4 appears incomplete (duration={duration:.2f}s, size={size} bytes).")
    return {"duration_seconds": round(duration, 2), "size_bytes": size,
            "resolution": "720x1280", "frame_rate": v.get("avg_frame_rate"),
            "audio": True, "video": True, "source_frames": expected_frames}
